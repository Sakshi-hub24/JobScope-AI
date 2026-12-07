from app.db import engine
from app.models import Base


def main() -> None:
    """Create missing tables from the SQLAlchemy models."""
    Base.metadata.create_all(bind=engine)
    print("Database tables created.")


if __name__ == "__main__":
    main()
