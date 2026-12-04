import json
from uuid import uuid4
from pathlib import Path

from sqlalchemy import create_engine

from data.models.udahub import (
    User,
    Ticket,
    TicketMetadata,
    TicketMessage,
    RoleEnum
)

from agentic.tools.support_tools import lookup_account
from utils import get_session


DB_PATH = (
    Path(__file__).resolve().parents[2]
    / "data" / "core" / "udahub.db"
)

engine = create_engine(f"sqlite:///{DB_PATH.as_posix()}")


def get_or_create_user(email, account_id="cultpass"):
    account = lookup_account(email)

    if not account["success"]:
        return None

    with get_session(engine) as session:
        user = session.query(User).filter_by(
            account_id=account_id,
            external_user_id=account["user_id"]
        ).first()

        if user is None:
            user = User(
                user_id=str(uuid4()),
                account_id=account_id,
                external_user_id=account["user_id"],
                user_name=account["full_name"]
            )
            session.add(user)
            session.flush()

        return user.user_id


def load_history(email, account_id="cultpass"):
    user_id = get_or_create_user(email, account_id)

    if user_id is None:
        return []

    with get_session(engine) as session:
        tickets = session.query(Ticket).filter_by(
            user_id=user_id,
            account_id=account_id
        ).order_by(Ticket.created_at.desc()).limit(5).all()

        history = []

        for ticket in tickets:
            metadata = ticket.ticket_metadata

            history.append({
                "ticket_id": ticket.ticket_id,
                "status": metadata.status if metadata else None,
                "details": metadata.tags if metadata else None,
                "messages": [
                    {
                        "role": message.role.value,
                        "content": message.content
                    }
                    for message in sorted(
                        ticket.messages,
                        key=lambda m: m.created_at
                    )
                ]
            })

        return history


def save_interaction(
    email,
    question,
    answer,
    status,
    classification,
    escalation_summary="",
    preferences="",
    account_id="cultpass",
    channel="chat"
):
    user_id = get_or_create_user(email, account_id)

    if user_id is None:
        return None

    ticket_id = str(uuid4())

    with get_session(engine) as session:
        ticket = Ticket(
            ticket_id=ticket_id,
            account_id=account_id,
            user_id=user_id,
            channel=channel
        )

        metadata = TicketMetadata(
            ticket_id=ticket_id,
            status=status,
            main_issue_type=classification,
            tags=json.dumps({
                "escalation_summary": escalation_summary,
                "preferences": preferences
            })
        )

        user_message = TicketMessage(
            message_id=str(uuid4()),
            ticket_id=ticket_id,
            role=RoleEnum.user,
            content=question
        )

        ai_message = TicketMessage(
            message_id=str(uuid4()),
            ticket_id=ticket_id,
            role=RoleEnum.ai,
            content=answer
        )

        ticket.ticket_metadata = metadata
        ticket.messages.extend([user_message, ai_message])

        session.add(ticket)

    return ticket_id
