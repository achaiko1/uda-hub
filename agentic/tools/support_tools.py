from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from agentic.exceptions import DatabaseError
from data.models.cultpass import User, Subscription
from utils import get_session


DB_PATH = (
    Path(__file__).resolve().parents[2]
    / "data" / "external" / "cultpass.db"
)

engine = create_engine(f"sqlite:///{DB_PATH.as_posix()}")


def lookup_account(email: str) -> dict:
    if not isinstance(email, str) or "@" not in email:
        return {"success": False, "error": "Invalid email address"}

    try:
        with get_session(engine) as session:
            user = session.query(User).filter_by(
                email=email.strip()
            ).first()

            if user is None:
                return {"success": False, "error": "User not found"}

            return {
                "success": True,
                "user_id": user.user_id,
                "full_name": user.full_name,
                "email": user.email,
                "is_blocked": user.is_blocked
            }

    except SQLAlchemyError as e:
        raise DatabaseError(
            "CultPass database operation failed"
        ) from e


def check_subscription(email: str) -> dict:
    if not isinstance(email, str) or "@" not in email:
        return {"success": False, "error": "Invalid email address"}

    try:
        with get_session(engine) as session:
            user = session.query(User).filter_by(
                email=email.strip()
            ).first()

            if user is None:
                return {"success": False, "error": "User not found"}

            subscription = session.query(Subscription).filter_by(
                user_id=user.user_id
            ).first()

            if subscription is None:
                return {"success": False, "error": "Subscription not found"}

            return {
                "success": True,
                "status": subscription.status,
                "tier": subscription.tier,
                "monthly_quota": subscription.monthly_quota
            }

    except SQLAlchemyError as e:
        raise DatabaseError(
            "CultPass database operation failed"
        ) from e
