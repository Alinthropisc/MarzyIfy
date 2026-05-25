# Blog example (Litestar)

The **same blog domain** as [`examples/blog`](../blog) — same models, factory,
policy and observer — running under **Litestar** instead of FastAPI. The only
difference is the integration (`LitestarIntegration`) and that handlers use
honest DI (`FromDishka` + `@inject`) rather than the facades.

This is the point of MarzyIfy: write your domain once, attach it to any
framework.

## Run

```bash
uv run --extra all --extra casbin --extra factories \
    litestar --app examples.blog_litestar.app:app run --reload
```

## Try it

```bash
curl localhost:8000/posts                                   # 3 seeded posts

curl -X POST localhost:8000/posts -H "X-User: alice" \
    -H "Content-Type: application/json" -d '{"title":" Hi ","body":"x"}'   # 201

curl -X POST localhost:8000/posts -H "X-User: intruder" \
    -H "Content-Type: application/json" -d '{"title":"x","body":"y"}'      # 401

curl -X PATCH localhost:8000/posts/1 -H "X-User: bob" \
    -H "Content-Type: application/json" -d '{"title":"hacked","body":"z"}' # 401
```
