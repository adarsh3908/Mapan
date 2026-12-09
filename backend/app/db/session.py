import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base

# On Vercel serverless, only /tmp is writable unless an external DATABASE_URL is configured
if os.getenv("DATABASE_URL"):
    DATABASE_URL = os.getenv("DATABASE_URL")
elif os.getenv("VERCEL"):
    DATABASE_URL = "sqlite:////tmp/mapan.db"
else:
    DATABASE_URL = "sqlite:///./mapan.db"

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def ensure_schema_columns():
    """Safely adds newer columns to existing SQLite databases without destructive migrations."""
    if not DATABASE_URL.startswith("sqlite"):
        return
    with engine.begin() as conn:
        cand_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(candidates)")).fetchall()}
        if "full_name" not in cand_cols:
            conn.execute(text("ALTER TABLE candidates ADD COLUMN full_name VARCHAR"))

        item_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(items)")).fetchall()}
        if "role_focus" not in item_cols:
            conn.execute(text("ALTER TABLE items ADD COLUMN role_focus VARCHAR"))


def get_db():
    """Dependency for API endpoints to get a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
