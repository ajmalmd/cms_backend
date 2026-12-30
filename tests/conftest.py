import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings


@pytest.fixture(scope="session")
def test_engine():
    settings = get_settings()

    if not settings.test_database_url:
        pytest.fail("TEST_DATABASE_URL is not configured.")

    database_url = settings.test_database_url

    if "test_cms_db" not in database_url:
        pytest.fail(
            "Safety check failed: TEST_DATABASE_URL must point to test_cms_db."
        )

    if "-pooler" in database_url.split("@")[-1].split("/")[0]:
        pytest.fail("Use a direct, non-pooled URL for the test database.")

    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        poolclass=None,
    )

    with engine.connect() as connection:
        database_name = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

        if database_name != "test_cms_db":
            pytest.fail(
                f"Connected to unexpected database: {database_name}"
            )

    yield engine
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    connection = test_engine.connect()
    transaction = connection.begin()

    TestingSessionLocal = sessionmaker(
        bind=connection,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
