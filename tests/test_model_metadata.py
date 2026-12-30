from app.db.base import Base
from app import models  # noqa: F401


def test_all_seven_tables_are_registered() -> None:
    assert set(Base.metadata.tables) == {
        "users", "posts", "post_attachments", "comments",
        "post_likes", "post_views", "refresh_tokens",
    }


def test_post_view_identity_indexes_and_check_exist() -> None:
    table = Base.metadata.tables["post_views"]
    assert "ck_post_views_exactly_one_identity" in {c.name for c in table.constraints}
    index_names = {index.name for index in table.indexes}
    assert "uq_post_views_post_user" in index_names
    assert "uq_post_views_post_visitor" in index_names


def test_post_content_uses_jsonb() -> None:
    content_type = Base.metadata.tables["posts"].c.content.type
    assert content_type.__class__.__name__ == "JSONB"
