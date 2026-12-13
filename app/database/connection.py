from collections.abc import Generator

from sqlalchemy import Engine, create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.database.models import Base


def _is_libsql_url(database_url: str) -> bool:
    return database_url.startswith(("libsql://", "https://"))


class _LibsqlConnectionWrapper:
    """Thin DBAPI wrapper so SQLAlchemy's sqlite dialect works with libsql."""

    def __init__(self, connection: object) -> None:
        self._connection = connection

    def create_function(self, *args: object, **kwargs: object) -> None:
        # libsql remote connections do not expose sqlite3.Connection.create_function.
        return None

    def __getattr__(self, name: str) -> object:
        return getattr(self._connection, name)


def create_database_engine(database_url: str, auth_token: str | None = None) -> Engine:
    if _is_libsql_url(database_url):
        import libsql

        return create_engine(
            "sqlite://",
            creator=lambda: _LibsqlConnectionWrapper(
                libsql.connect(database_url, auth_token=auth_token)
            ),
            pool_pre_ping=True,
        )

    url = make_url(database_url)
    connect_args = {"check_same_thread": False} if url.drivername.startswith("sqlite") else {}
    return create_engine(database_url, connect_args=connect_args)


_settings = get_settings()
engine = create_database_engine(_settings.database_url, auth_token=_settings.turso_auth_token)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def init_db(database_engine: Engine | None = None) -> None:
    selected_engine = database_engine or engine
    Base.metadata.create_all(bind=selected_engine)
    if selected_engine.dialect.name == "sqlite":
        with selected_engine.begin() as connection:
            columns = {
                column["name"]
                for column in inspect(connection).get_columns("learning_resources")
            }
            if "scientific_accuracy_indicators" not in columns:
                connection.execute(
                    text(
                        "ALTER TABLE learning_resources "
                        "ADD COLUMN scientific_accuracy_indicators JSON "
                        "NOT NULL DEFAULT '[]'"
                    )
                )
            if "verification_note" not in columns:
                connection.execute(
                    text(
                        "ALTER TABLE learning_resources "
                        "ADD COLUMN verification_note TEXT"
                    )
                )
    with selected_engine.connect() as connection:
        connection.execute(text("SELECT 1"))
