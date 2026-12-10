"""Idempotent seed data."""

import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.repositories.service_repository import ServiceRepository

SEED_DIR = Path(__file__).resolve().parent / "seed_data"


def seed_services(session: Session, path: Path = SEED_DIR / "services.json") -> int:
    """Insert or update the service catalogue; return the number of services."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    repo = ServiceRepository(session)
    for item in payload["services"]:
        repo.upsert(item)
    return len(payload["services"])
