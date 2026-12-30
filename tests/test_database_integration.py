
import json
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError


def _create_user(db_session):
    user_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    db_session.execute(
        text("""
            INSERT INTO users (
                id, name, email, password_hash, role,
                is_active, created_at, updated_at
            )
            VALUES (
                :id, :name, :email, :password_hash, :role,
                :is_active, :created_at, :updated_at
            )
        """),
        {
            "id": user_id,
            "name": "Integration Test User",
            "email": f"{user_id}@example.com",
            "password_hash": "test-password-hash",
            "role": "user",
            "is_active": True,
            "created_at": now,
            "updated_at": now,
        },
    )

    return user_id


def _create_post(db_session, author_id):
    post_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    content = {
        "type": "doc",
        "content": [
            {
                "type": "paragraph",
                "content": [
                    {"type": "text", "text": "Integration test content"}
                ],
            }
        ],
    }

    db_session.execute(
        text("""
            INSERT INTO posts (
                id, author_id, title, slug, excerpt,
                content, cover_image_id, status, views_count,
                published_at, created_at, updated_at
            )
            VALUES (
                :id, :author_id, :title, :slug, :excerpt,
                CAST(:content AS jsonb), NULL, :status, 0,
                NULL, :created_at, :updated_at
            )
        """),
        {
            "id": post_id,
            "author_id": author_id,
            "title": "Integration Test Post",
            "slug": f"integration-test-{post_id}",
            "excerpt": "Test excerpt",
            "content": json.dumps(content),
            "status": "draft",
            "created_at": now,
            "updated_at": now,
        },
    )

    return post_id


# --------------------------------------------------
# Existing integration tests
# --------------------------------------------------

def test_test_database_connection(db_session):
    database_name = db_session.execute(
        text("SELECT current_database()")
    ).scalar_one()

    assert database_name == "test_cms_db"


def test_all_seven_tables_exist(db_session):
    result = db_session.execute(
        text("""
            SELECT tablename
            FROM pg_tables
            WHERE schemaname = 'public'
        """)
    )

    existing_tables = {row[0] for row in result}

    expected_tables = {
        "users",
        "posts",
        "post_attachments",
        "comments",
        "post_likes",
        "post_views",
        "refresh_tokens",
    }

    assert expected_tables.issubset(existing_tables)


def test_post_content_column_is_jsonb(db_session):
    result = db_session.execute(
        text("""
            SELECT data_type
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name = 'posts'
              AND column_name = 'content'
        """)
    ).scalar_one()

    assert result == "jsonb"


# --------------------------------------------------
# New database integration tests
# --------------------------------------------------

def test_create_user_and_post_with_tiptap_jsonb(db_session):
    user_id = _create_user(db_session)
    post_id = _create_post(db_session, user_id)

    result = db_session.execute(
        text("""
            SELECT content
            FROM posts
            WHERE id = :post_id
        """),
        {"post_id": post_id},
    ).scalar_one()

    assert result["type"] == "doc"
    assert result["content"][0]["type"] == "paragraph"


def test_new_comment_has_pending_status(db_session):
    user_id = _create_user(db_session)
    post_id = _create_post(db_session, user_id)
    comment_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    db_session.execute(
        text("""
            INSERT INTO comments (
                id, post_id, user_id, content,
                status, created_at, updated_at
            )
            VALUES (
                :id, :post_id, :user_id, :content,
                :status, :created_at, :updated_at
            )
        """),
        {
            "id": comment_id,
            "post_id": post_id,
            "user_id": user_id,
            "content": "Test comment",
            "status": "pending",
            "created_at": now,
            "updated_at": now,
        },
    )

    status = db_session.execute(
        text("SELECT status FROM comments WHERE id = :id"),
        {"id": comment_id},
    ).scalar_one()

    assert status == "pending"


def test_duplicate_like_is_rejected(db_session):
    user_id = _create_user(db_session)
    post_id = _create_post(db_session, user_id)

    like_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    db_session.execute(
        text("""
            INSERT INTO post_likes (id, post_id, user_id, created_at)
            VALUES (:id, :post_id, :user_id, :created_at)
        """),
        {
            "id": like_id,
            "post_id": post_id,
            "user_id": user_id,
            "created_at": now,
        },
    )

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.execute(
                text("""
                    INSERT INTO post_likes (
                        id, post_id, user_id, created_at
                    )
                    VALUES (:id, :post_id, :user_id, :created_at)
                """),
                {
                    "id": uuid.uuid4(),
                    "post_id": post_id,
                    "user_id": user_id,
                    "created_at": now,
                },
            )


def test_duplicate_visitor_view_is_rejected(db_session):
    user_id = _create_user(db_session)
    post_id = _create_post(db_session, user_id)

    visitor_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    db_session.execute(
        text("""
            INSERT INTO post_views (
                id, post_id, user_id, visitor_id, viewed_at
            )
            VALUES (
                :id, :post_id, NULL, :visitor_id, :viewed_at
            )
        """),
        {
            "id": uuid.uuid4(),
            "post_id": post_id,
            "visitor_id": visitor_id,
            "viewed_at": now,
        },
    )

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.execute(
                text("""
                    INSERT INTO post_views (
                        id, post_id, user_id, visitor_id, viewed_at
                    )
                    VALUES (
                        :id, :post_id, NULL, :visitor_id, :viewed_at
                    )
                """),
                {
                    "id": uuid.uuid4(),
                    "post_id": post_id,
                    "visitor_id": visitor_id,
                    "viewed_at": now,
                },
            )


def test_user_deletion_is_restricted_when_user_authored_post(
    db_session,
):
    user_id = _create_user(db_session)
    _create_post(db_session, user_id)

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.execute(
                text("DELETE FROM users WHERE id = :user_id"),
                {"user_id": user_id},
            )


def test_timestamps_are_timezone_aware(db_session):
    user_id = _create_user(db_session)

    created_at = db_session.execute(
        text("SELECT created_at FROM users WHERE id = :user_id"),
        {"user_id": user_id},
    ).scalar_one()

    assert created_at.tzinfo is not None
    assert created_at.utcoffset().total_seconds() == 0
