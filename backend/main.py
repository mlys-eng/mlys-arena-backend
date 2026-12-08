# main.py - FastAPI routes connecting database, security, and final bracket logic
# main.py - ഡാറ്റാബേസ്, സെക്യൂരിറ്റി, ഫൈനൽ ബ്രാക്കറ്റ് എന്നിവ ബന്ധിപ്പിക്കുന്ന FastAPI റൂട്ടുകൾ

import sqlite3
from typing import Literal

import psycopg2
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from bracket import BracketManager
from database import DatabaseConnection
from security import AuthManager


# [SCHEMA] Admin login request payload / അഡ്മിൻ ലോഗിൻ ഡാറ്റ മോഡൽ
class AdminLoginRequest(BaseModel):
    email: str
    password: str


# [SCHEMA] Public player registration request payload / പ്ലെയർ രജിസ്ട്രേഷൻ ഡാറ്റ മോഡൽ
class PlayerRegisterRequest(BaseModel):
    player_name: str = Field(..., min_length=2, max_length=60)
    ign: str = Field(..., min_length=2, max_length=40)
    player_tag: str = Field(..., min_length=3, max_length=20)
    town_hall: int = Field(..., ge=1, le=20)
    whatsapp: str = Field(..., min_length=8, max_length=20)


# [SCHEMA] Admin tournament configuration update payload / ടൂർണമെന്റ് സെറ്റിംഗ്സ് അപ്‌ഡേറ്റ് മോഡൽ
class TournamentConfigRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=100)
    subtitle: str = Field(..., min_length=3, max_length=120)
    event_date: str = Field(..., min_length=3, max_length=40)
    event_time: str = Field(..., min_length=3, max_length=40)
    max_players: int = Field(..., ge=2, le=256)
    prize_text: str = Field(..., min_length=3, max_length=140)
    is_registration_open: bool = True


# [SCHEMA] Admin player qualification status update payload / പ്ലെയർ സ്റ്റാറ്റസ്, പോയിന്റ് അപ്‌ഡേറ്റ് മോഡൽ
class PlayerStatusRequest(BaseModel):
    status: Literal["PENDING", "QUALIFIED", "REJECTED"]
    points: int = Field(default=0, ge=0, le=100000)


# [SCHEMA] Admin last-2 final match update payload / ഫൈനൽ മാച്ച്, വിന്നർ അപ്‌ഡേറ്റ് മോഡൽ
class FinalMatchRequest(BaseModel):
    finalist_one_tag: str
    finalist_two_tag: str
    winner_tag: str | None = None
    match_status: Literal["UPCOMING", "LIVE", "COMPLETED"] = "UPCOMING"


# [APP] Initialize FastAPI application and helper instances / FastAPI ആപ്പും ഹെൽപ്പർ ക്ലാസുകളും തുടങ്ങുന്നു
app = FastAPI(title="MLYS Dragon Arena API", version="1.0.0")
db = DatabaseConnection()
auth = AuthManager()

# [CORS] Restrict origins to your deployed frontend domain in production / ഫ്രണ്ട്‌എൻഡ് ഡൊമൈനിൽ നിന്ന് API വിളിക്കാൻ CORS അനുവദിക്കുന്നു
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["*"],
)


# [AUTH] Authenticate admin credentials and issue Bearer token / അഡ്മിൻ ലോഗിൻ പരിശോധിച്ച് ടോക്കൺ നൽകുന്നു
@app.post("/api/admin/login")
def admin_login(payload: AdminLoginRequest):
    if payload.email != auth.admin_email or payload.password != auth.admin_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin credentials",
        )
    token = auth.issue_token(payload.email)
    return {"access_token": token, "token_type": "bearer"}


# [CONFIG] Fetch current tournament title, schedule, and slot limits / നിലവിലെ ടൂർണമെന്റ് വിവരങ്ങൾ എടുക്കുന്നു
@app.get("/api/tournament")
def get_tournament_config():
    conn = db.connect()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM tournament_config WHERE id = 1;")
            config = cur.fetchone()
            return {"tournament": config}
    finally:
        conn.close()


# [PLAYERS] Return exact registered player rows for dynamic frontend table / രജിസ്റ്റർ ചെയ്ത പ്ലെയർമാരുടെ ലിസ്റ്റ് നൽകുന്നു
@app.get("/api/players")
def get_dynamic_players():
    conn = db.connect()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, player_name, ign, player_tag, town_hall, status, points
                FROM players
                ORDER BY points DESC, created_at ASC;
                """
            )
            rows = cur.fetchall()
            return {"total_registered": len(rows), "players": rows}
    finally:
        conn.close()


# [REGISTER] Register a new player and return created record / പുതിയ പ്ലെയറെ രജിസ്റ്റർ ചെയ്ത് വിവരങ്ങൾ തിരികെ നൽകുന്നു
@app.post("/api/players/register", status_code=status.HTTP_201_CREATED)
def register_player(payload: PlayerRegisterRequest):
    conn = db.connect()
    clean_ign = payload.ign.strip()
    clean_tag = payload.player_tag.strip().upper()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO players (player_name, ign, player_tag, town_hall, whatsapp)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id, ign, player_tag, town_hall, status;
                """,
                (
                    payload.player_name.strip(),
                    clean_ign,
                    clean_tag,
                    payload.town_hall,
                    payload.whatsapp.strip(),
                ),
            )
            created = cur.fetchone()
            conn.commit()
            if not created:
                created = {
                    "ign": clean_ign,
                    "player_tag": clean_tag,
                    "town_hall": payload.town_hall,
                    "status": "PENDING",
                }
            return {"player": created}
    except (psycopg2.IntegrityError, sqlite3.IntegrityError):
        conn.rollback()
        raise HTTPException(status_code=409, detail="Player tag already registered")
    finally:
        conn.close()


# [ADMIN-CONFIG] Update tournament title, date, time, and registration status / അഡ്മിൻ വഴി ടൂർണമെന്റ് വിവരങ്ങൾ മാറ്റുന്നു
@app.patch("/api/admin/config")
def update_tournament_config(
    payload: TournamentConfigRequest,
    _admin: dict = Depends(auth.require_admin),
):
    conn = db.connect()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE tournament_config
                SET title = %s,
                    subtitle = %s,
                    event_date = %s,
                    event_time = %s,
                    max_players = %s,
                    prize_text = %s,
                    is_registration_open = %s
                WHERE id = 1
                RETURNING *;
                """,
                (
                    payload.title.strip(),
                    payload.subtitle.strip(),
                    payload.event_date.strip(),
                    payload.event_time.strip(),
                    payload.max_players,
                    payload.prize_text.strip(),
                    payload.is_registration_open,
                ),
            )
            updated = cur.fetchone()
            conn.commit()
            return {"tournament": updated}
    finally:
        conn.close()


# [ADMIN-PLAYER] Approve/qualify player and update points / പ്ലെയറുടെ സ്റ്റാറ്റസും പോയിന്റും അപ്‌ഡേറ്റ് ചെയ്യുന്നു
@app.patch("/api/admin/players/{player_tag}")
def update_player_status(
    player_tag: str,
    payload: PlayerStatusRequest,
    _admin: dict = Depends(auth.require_admin),
):
    conn = db.connect()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE players
                SET status = %s, points = %s
                WHERE player_tag = %s
                RETURNING id, ign, player_tag, town_hall, status, points;
                """,
                (payload.status, payload.points, player_tag.strip().upper()),
            )
            updated = cur.fetchone()
            if not updated:
                raise HTTPException(status_code=404, detail="Player not found")
            conn.commit()
            return {"player": updated}
    finally:
        conn.close()


# [ADMIN-FINAL] Set last 2 finalists and declare champion after final match / ഫൈനലിസ്റ്റുകളെയും ചാമ്പ്യനെയും സെറ്റ് ചെയ്യുന്നു
@app.patch("/api/admin/final")
def update_final_match(
    payload: FinalMatchRequest,
    _admin: dict = Depends(auth.require_admin),
):
    try:
        final_state = BracketManager.create_final_match(
            finalist_one_tag=payload.finalist_one_tag,
            finalist_two_tag=payload.finalist_two_tag,
            winner_tag=payload.winner_tag,
            match_status=payload.match_status,
        )
        return {"final": final_state}
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))