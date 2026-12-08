# security.py - Admin JWT token creation and verification
import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


class AuthManager:
    # [INIT] Load secret key and admin credentials from environment
    def __init__(self):
        self.secret_key = os.getenv("JWT_SECRET_KEY", "replace-with-32-byte-secret-key")
        self.admin_email = os.getenv("ADMIN_EMAIL", "admin@mlys.gg")
        self.admin_password = os.getenv("ADMIN_PASSWORD", "ChangeMe@123")
        self.algorithm = "HS256"

    # [ISSUE] Generate a 24-hour signed JWT token for admin
    def issue_token(self, email: str) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "sub": email,
            "role": "admin",
            "iat": now,
            "exp": now + timedelta(hours=24),
        }
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)

    # [VERIFY] Validate Bearer token on protected admin routes
    def require_admin(
        self, credentials: HTTPAuthorizationCredentials = Depends(HTTPBearer())
    ) -> dict:
        try:
            payload = jwt.decode(
                credentials.credentials,
                self.secret_key,
                algorithms=[self.algorithm],
            )
            if payload.get("role") != "admin":
                raise HTTPException(status_code=403, detail="Admin access required")
            return payload
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token expired")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid token")