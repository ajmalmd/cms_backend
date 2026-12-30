# CMS Backend — Phase 1

FastAPI + SQLAlchemy 2.0 + PostgreSQL (Neon) foundation for the CMS.

## Setup

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set `DATABASE_URL` in `.env`. Use the Neon pooled connection URL for normal application traffic. For Alembic migrations, use a Neon direct connection URL when required by your Neon configuration. Both should use the `postgresql+psycopg://` SQLAlchemy driver form and TLS (`sslmode=require`).

## Run the API

```bash
uvicorn app.main:app --reload
```

Health endpoint: `GET http://127.0.0.1:8000/health`  
OpenAPI docs: `http://127.0.0.1:8000/docs`

## Database migration

```bash
alembic upgrade head
```

To create a later migration after changing models:

```bash
alembic revision --autogenerate -m "describe change"
```

Review every generated migration before applying it. The initial migration explicitly creates `posts` before `post_attachments`, then adds the cover-image foreign key after both tables exist.

## Tests

```bash
pytest -q
```

The Phase 1 tests validate model registration and key PostgreSQL metadata. Database integration tests should be added with the service and API behavior in subsequent milestones.

## Initial model set

- `users`
- `posts`
- `post_attachments`
- `comments`
- `post_likes`
- `post_views`
- `refresh_tokens`

User deletion is deliberately restricted where retained content/history references the user. Deactivate accounts instead. Refresh-token rows are removed with their user. Post deletion cascades its comments, likes, views and attachments; a cover-image reference is set to NULL when the attachment is removed.

## Notes

- Public registration must assign `role="user"` in the service layer; never trust a client-supplied role.
- The view-count transaction/upsert algorithm belongs in the interaction service phase, not in ORM model hooks.
- This phase does not yet implement authentication, business APIs, R2 uploads, or view-counting behavior.
