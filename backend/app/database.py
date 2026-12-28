from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from .config import DATABASE_URL

if DATABASE_URL.startswith("sqlite"):
    options = {"connect_args": {"check_same_thread": False}}
else:
    # Neon's free tier suspends after about 5 idle minutes and drops open connections.
    # Without the ping, the next request picks up a dead one from the pool and gets a 500.
    options = {"pool_pre_ping": True, "pool_recycle": 240}

engine = create_engine(DATABASE_URL, **options)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
