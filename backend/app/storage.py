from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.orm import Session

from app.models import Job, Skill

BATCH_SIZE = 500


def upsert_jobs(session: Session, values: list[dict[str, object]]) -> None:
    """Insert jobs or update them without changing first_seen."""
    for start in range(0, len(values), BATCH_SIZE):
        batch = values[start : start + BATCH_SIZE]
        if not batch:
            continue
        statement = mysql_insert(Job).values(batch)
        updates = {
            key: getattr(statement.inserted, key)
            for key in batch[0]
            if key not in {"source", "source_job_id", "first_seen"}
        }
        session.execute(statement.on_duplicate_key_update(**updates))


def upsert_skills(session: Session, names: list[str]) -> None:
    """Insert unique skill names without changing existing spellings."""
    for start in range(0, len(names), BATCH_SIZE):
        batch = [{"name": name} for name in names[start : start + BATCH_SIZE]]
        if not batch:
            continue
        statement = mysql_insert(Skill).values(batch)
        session.execute(
            statement.on_duplicate_key_update(name=Skill.name)
        )
