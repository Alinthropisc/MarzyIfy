# Blog example (Aiogram)

The **same blog domain** as [`examples/blog`](../blog), exposed as a Telegram
bot. Reuses the models, factory and `PostPolicy`, plus a shared
[`service.py`](service.py) layer so the business logic is framework-agnostic
and unit-testable without Telegram.

Handlers receive dependencies via Dishka (`FromDishka`, with
`auto_inject=True`), and the Telegram username is the authorization subject.

## Run

```bash
BOT_TOKEN=123:abc uv run --extra all --extra casbin --extra factories \
    python -m examples.blog_aiogram.app
```

## Commands

| Command | Effect |
|---|---|
| `/posts` | list published posts |
| `/create <title> \| <body>` | create a post (needs the `author` role) |

`alice` is seeded with the `author` role; anyone else gets `⛔` from the Casbin
RBAC check — the same rule the FastAPI and Litestar examples enforce.
