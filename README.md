# rts-database-microservice

FastAPI image service for RAH-TH. See [the server README](../rah-th-server/README.md) for the complete stack, local seed, checks, and security and migration limitations.

Set `MONGODB_URI`, `DB_NAME`, and `AUTH_SERVICE_URL`; run `uvicorn src.main:app`. `/health/live` and `/health/ready` expose liveness and MongoDB readiness. `GET /image` takes `user_id`, `system_name`, `prop_type`, and `position`. Public images are readable anonymously; private images are readable only by their owner using a bearer token. `POST /image` is a multipart upload with `image`, `system_name`, `prop_type`, `position`, and optional `visibility` (`private` by default). It takes the owner from the validated token, never from the request body. JPEG and PNG are accepted up to 5 MiB. Keep the service private and impose request-size and rate limits at the edge in any deployment.

Use the hash-locked requirements and `python -m pytest -q` for unit checks. New images use a MongoDB collection, not the legacy GridFS schema; existing data requires a deliberate migration.
