# Blog example

A self-contained FastAPI app exercising the whole MarzyIfy stack on SQLite
(no external services needed).

What it shows:

| Feature | Where |
|---|---|
| One `Application` bootstrap + `.attach(app)` | `app.py` |
| DI session via `FromDishka[AsyncSession]` | `list_posts`, `create_post` |
| Casbin RBAC with `@requires("posts", "create")` | `create_post` |
| Model **Policy** via `Gate.cannot("update", post)` | `update_post`, `policies.py` |
| Model **Observer** (trim title, log on create) | `policies.py` |
| **Factory** seeding on startup | `lifespan`, `factories.py` |

## Run

```bash
uv run --extra all --extra casbin --extra factories \
    uvicorn examples.blog.app:app --reload
```

## Try it

```bash
# Seeded posts (author "alice")
curl localhost:8000/posts

# alice has the "author" role → allowed
curl -X POST localhost:8000/posts -H "X-User: alice" \
    -H "Content-Type: application/json" -d '{"title":" Hello ","body":"hi"}'

# unknown user → 403 (Casbin RBAC)
curl -X POST localhost:8000/posts -H "X-User: intruder" \
    -H "Content-Type: application/json" -d '{"title":"x","body":"y"}'

# bob editing alice's post → 403 (PostPolicy)
curl -X PATCH localhost:8000/posts/1 -H "X-User: bob" \
    -H "Content-Type: application/json" -d '{"title":"hacked","body":"z"}'
```
