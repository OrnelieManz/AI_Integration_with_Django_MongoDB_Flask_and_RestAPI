# AI_Integration

Backends: Mongo Database and Django application

Frontend: JavaScript

microservice: Sentiment Analyzer AI

## Local Compose stack

Use a fresh checkout for this test stack. From the repository root, build the
React frontend with `npm --prefix server/frontend ci` followed by
`npm --prefix server/frontend run build`. Set `DJANGO_SECRET_KEY` in your shell
to a newly generated local key, then run:

```sh
docker compose -f server/database/docker-compose.yml up --build
```

Open http://127.0.0.1:8000. Django is the only published service. Express,
MongoDB, and the sentiment service communicate on internal networks. Use
synthetic data for now because the legacy Express startup reseeds collections.
