# from sqlalchemy import create_engine
# from sqlalchemy.orm import sessionmaker

# from app.core.config import settings


# engine = create_engine(
#     settings.database_url,
#     pool_pre_ping=True,
# )

# SessionLocal = sessionmaker(
#     bind=engine,
#     autoflush=False,
#     autocommit=False,
# )

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

# Note: with `psycopg[binary]` (psycopg3), the SQLAlchemy URL scheme is
# "postgresql+psycopg://", not "postgresql+psycopg2://". Supabase's
# dashboard gives you a plain "postgresql://" URL — see .env.example
# for how to adapt it.
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,  # guards against Supabase closing idle connections
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()