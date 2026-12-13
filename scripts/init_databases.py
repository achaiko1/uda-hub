import argparse
import json
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from data.models import cultpass, udahub


ROOT = Path(__file__).resolve().parents[1]
SEED_DIR = ROOT / "data" / "external"

ACCOUNT_ID = "cultpass"
ACCOUNT_NAME = "CultPass Card"

# Preserve the customer fixtures used in our evaluation.
SUBSCRIPTION_FIXTURES = {
    "a4ab87": ("active", "basic", 6),
    "f556c0": ("cancelled", "premium", 4),
    "88382b": ("cancelled", "premium", 5),
    "888fb2": ("cancelled", "basic", 7),
    "f1f10d": ("active", "basic", 9),
    "e6376d": ("active", "premium", 9),
}


def stable_id(value: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, value))


def load_jsonl(filename: str) -> list[dict]:
    with (SEED_DIR / filename).open(
        encoding="utf-8"
    ) as file:
        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]


def seed_external(session: Session) -> None:
    users = load_jsonl("cultpass_users.jsonl")
    experiences = load_jsonl(
        "cultpass_experiences.jsonl"
    )

    now = datetime.now()
    experience_ids = []

    for index, item in enumerate(experiences):
        experience_id = stable_id(
            f"cultpass:experience:{index}"
        )
        experience_ids.append(experience_id)

        session.add(
            cultpass.Experience(
                experience_id=experience_id,
                title=item["title"],
                description=item["description"],
                location=item["location"],
                when=now + timedelta(days=index + 1),
                slots_available=10 + index % 20,
                is_premium=index % 2 == 0,
            )
        )

    for item in users:
        user_id = item["id"]

        status, tier, quota = (
            SUBSCRIPTION_FIXTURES[user_id]
        )

        session.add(
            cultpass.User(
                user_id=user_id,
                full_name=item["name"],
                email=item["email"],
                is_blocked=item["is_blocked"],
            )
        )

        session.add(
            cultpass.Subscription(
                subscription_id=stable_id(
                    f"cultpass:subscription:{user_id}"
                ),
                user_id=user_id,
                status=status,
                tier=tier,
                monthly_quota=quota,
                started_at=now,
            )
        )

    session.flush()

    for index, experience_id in enumerate(
        experience_ids[:2]
    ):
        session.add(
            cultpass.Reservation(
                reservation_id=stable_id(
                    f"cultpass:reservation:{index}"
                ),
                user_id=users[0]["id"],
                experience_id=experience_id,
                status="reserved",
            )
        )


def seed_core(session: Session) -> None:
    articles = load_jsonl(
        "cultpass_articles.jsonl"
    )

    if len(articles) < 14:
        raise ValueError(
            "Expected at least 14 knowledge articles"
        )

    session.add(
        udahub.Account(
            account_id=ACCOUNT_ID,
            account_name=ACCOUNT_NAME,
        )
    )

    for index, article in enumerate(articles):
        session.add(
            udahub.Knowledge(
                article_id=stable_id(
                    f"udahub:article:{index}"
                ),
                account_id=ACCOUNT_ID,
                title=article["title"],
                content=article["content"],
                tags=article["tags"],
            )
        )


def initialize_database(
    path: Path,
    metadata,
    seed_function,
) -> None:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if path.exists():
        print(f"Preserving existing database: {path}")
        return

    # Build the database separately so a failed
    # initialization does not leave a partial database.
    temporary_path = path.with_name(
        f"{path.name}.{uuid.uuid4().hex}.tmp"
    )

    engine = create_engine(
        f"sqlite:///{temporary_path.as_posix()}"
    )

    try:
        metadata.create_all(engine)

        with Session(engine) as session:
            with session.begin():
                seed_function(session)

        engine.dispose()
        temporary_path.replace(path)

        print(f"Initialized database: {path}")

    finally:
        engine.dispose()
        temporary_path.unlink(missing_ok=True)


def initialize(data_dir: Path) -> None:
    initialize_database(
        data_dir / "external" / "cultpass.db",
        cultpass.Base.metadata,
        seed_external,
    )

    initialize_database(
        data_dir / "core" / "udahub.db",
        udahub.Base.metadata,
        seed_core,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Initialize UDA-Hub databases "
            "without deleting existing data."
        )
    )

    parser.add_argument(
        "--data-dir",
        type=Path,
        default=ROOT / "data",
        help="Destination for generated databases.",
    )

    args = parser.parse_args()
    initialize(args.data_dir.resolve())

    print("Database initialization complete.")


if __name__ == "__main__":
    main()
