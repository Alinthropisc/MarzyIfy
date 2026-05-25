# MarzyIfy

Powerful Laravel/Django-style async batteries for **FastAPI**, **Litestar** and
**Aiogram**. One DI core (Dishka), one config (pydantic-settings), one set of
models/migrations that runs on PostgreSQL, MySQL, MSSQL and SQLite — plus
Laravel-style facades, policies, observers, factories, seeders and an
`artisan`-like CLI on top.

## Core ideas

- **One bootstrap, any framework.** `Application` builds the Dishka container,
  configures logging, and wires a framework via `.attach(app)`. Swap the
  `Integration` to move the same domain between FastAPI / Litestar / Aiogram.
- **One model, every database.** SQLAlchemy 2.0 models + Alembic migrations.
  `DB_DRIVER` switches backend; `render_as_batch` + the fluent `Schema` builder
  keep migrations portable.
- **Facades *and* DI.** `await DB.session()` / `Log.info(...)` / `Gate.can(...)`
  for convenience, or `FromDishka[AsyncSession]` for explicit injection. Both
  work together.
- **No leaked connections.** Sessions come from an async context manager that
  always commits/rolls-back and closes.

## Feature map

| Area | What you get | Module |
|---|---|---|
| Bootstrap | `Application`, unified `Integration` | `marzyify.application`, `marzyify.integrations` |
| Config | `pydantic-settings`, multi-DB DSN factory | `marzyify.config` |
| Database | async engine, session/transaction CMs, `Base`, `TimestampMixin` | `marzyify.database` |
| Data access | generic `Repository[Model]`, optional `Service` base | `marzyify.database.repository`, `.service` |
| Migrations | Alembic glue, fluent `Schema` builder | `marzyify.database.schema`, CLI |
| Factories / Seeders | `Factory[Model]` (Faker), `Seeder` | `marzyify.database.factory`, `.seeder` |
| Authorization | Casbin RBAC/ABAC, `Gate`, `@requires`, `Policy` | `marzyify.security` |
| Model events | `Observer` (`creating`/`created`/…) | `marzyify.database.observer` |
| Logging | Loguru + stdlib intercept, `Log` facade | `marzyify.logging` |
| Runtime | `Platform` — uvloop/winloop auto-select | `marzyify.runtime` |
| CLI | `marzyify` / `marzy` (Typer) | `marzyify.cli` |

## Quickstart

```python
from fastapi import FastAPI
from marzyify import Application
from marzyify.integrations import FastAPIIntegration

app = FastAPI()
application = Application(integration=FastAPIIntegration())
application.attach(app)
```

Target another framework — the app side is identical:

```python
from marzyify.integrations import LitestarIntegration, AiogramIntegration
application = Application(integration=LitestarIntegration())  # or Aiogram
```

## CLI (`marzyify` or `marzy`)

```bash
# Generators (artisan-style make:)
marzy craft model Post -mfs      # model + migration + factory + seeder

# Migrations (cross-database)
marzy db init                    # scaffold migrations/
marzy db makemigrations -m "create posts"
marzy db migrate                 # apply to head
marzy db rollback                # one step back
marzy db current | history

# Seeding
marzy db seed                    # runs seeders.DatabaseSeeder
```

## Authorization (Casbin + facades)

```python
from marzyify.security import Gate, requires, SecurityProvider

application = Application(providers=[SecurityProvider()], integration=...)

# Casbin RBAC on the current subject
@requires("posts", "create")
async def create_post(...): ...

# Laravel-style model policy
from marzyify.security import Policy, PolicyRegistry

class PostPolicy(Policy):
    def update(self, subject, post) -> bool:
        return post.author == subject

PolicyRegistry.register(Post, PostPolicy())
if await Gate.cannot("update", post, subject="alice"):
    ...  # deny
```

## Repository & Service

Use a **Repository** to keep query details out of handlers — it shares the
request-scoped session, so no extra connections are opened. A **Service** is
optional: add one when logic spans several repositories/steps; for plain CRUD,
call the repository directly.

```python
from marzyify.database.repository import Repository

class PostRepository(Repository[Post]):
    model = Post
    async def published(self): return await self.find_by(published=True)

# in a handler
repo = PostRepository(session)            # session injected via Dishka
posts = await repo.published()
```

For work outside a request (CLI, background jobs) use the explicit context
managers — connections always return to the pool:

```python
async with db.transaction() as session:   # BEGIN … COMMIT/ROLLBACK
    await PostRepository(session).create(author="alice", title="hi", body="x")

async with db.connection() as conn:        # raw Core connection
    await conn.execute(...)
```

Pool exhaustion is bounded by `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` /
`DB_POOL_TIMEOUT` / `DB_POOL_PRE_PING` in settings.

## Model observers

```python
from marzyify.database.observer import Observer, observes

@observes(Post)
class PostObserver(Observer):
    def creating(self, post): post.title = post.title.strip()
    def created(self, post): ...
```

## Migrations with the fluent Schema builder

```python
from marzyify.database.schema import Schema, Blueprint

def upgrade():
    def build(t: Blueprint):
        t.id()
        t.string("email", unique=True)
        t.boolean("active", default=True)
        t.timestamps()
    Schema.create("users", build)   # same migration on pg / mysql / mssql / sqlite
```

## Fast event loop

```python
from marzyify import Platform

Platform.run(main())   # uvloop on Linux/macOS, winloop on Windows, else asyncio
```

## Examples

- [`examples/blog`](examples/blog) — full stack on **FastAPI** (DI, RBAC,
  policy, observer, factory seeding).
- [`examples/blog_litestar`](examples/blog_litestar) — the **same domain** on
  **Litestar**, showing one set of models across frameworks.
- [`examples/blog_aiogram`](examples/blog_aiogram) — the **same domain** as a
  **Telegram bot** (shared service layer, RBAC by username).

## Configuration

Everything is environment-driven (see [`.env.example`](.env.example)). Switch
databases by changing `DB_DRIVER` — the models and migrations stay the same.

## Development

```bash
uv sync --all-extras --dev
uv run ruff check . && uv run ruff format --check .
uv run ty check
uv run pytest
```
