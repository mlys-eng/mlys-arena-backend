# bracket.py - Last-2 finalists rule and champion resolution logic
from typing import Literal


class BracketManager:
    # [FINAL] Build a final match strictly between the last 2 finalists
    @staticmethod
    def create_final_match(
        finalist_one_tag: str,
        finalist_two_tag: str,
        winner_tag: str | None = None,
        match_status: Literal["UPCOMING", "LIVE", "COMPLETED"] = "UPCOMING",
    ) -> dict:
        # [NORMALIZE] Standardize player tags for safe comparison
        p1 = (finalist_one_tag or "").strip().upper()
        p2 = (finalist_two_tag or "").strip().upper()
        win = winner_tag.strip().upper() if winner_tag else None

        # [VALIDATE] Require two distinct finalists
        if not p1 or not p2 or p1 == p2:
            raise ValueError("Final requires two distinct players.")

        # [CHAMPION] Only one of the last 2 finalists can win the final
        champion = win if win in (p1, p2) else None
        resolved_status = "COMPLETED" if champion else match_status

        return {
            "stage": "FINAL",
            "finalists": [p1, p2],
            "winner": champion,
            "status": resolved_status,
        }