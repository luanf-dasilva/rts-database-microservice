# rts-database-microservice (FastAPI)

FastAPI microservice for storing and retrieving user images in MongoDB. Runs alongside the authentication service and MongoDB via docker-compose in `rah-th-server`.

## Prerequisites

- Python 3.10+
- pip or pipenv
- MongoDB (local or via docker-compose)

## Environment

Create a `.env` file with values referenced by the service (examples):

- `MONGODB_URI=mongodb://user:pass@localhost:27017/dbname`
- `RAH_TH_SIGHT=http://localhost:3000`
- `USER_URI=http://localhost:3000`
- `CSRF_URI=http://localhost:3000`

Ensure these map to your frontend and compose network settings.

## Install and Run (local)

Using pipenv:

```
pipenv install --dev
pipenv shell
uvicorn --factory src.main:main --reload
```

Using pip:

```
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn --factory src.main:main --reload
```

Note: The app is created by a factory function `main()` that returns a FastAPI instance. Use `uvicorn --factory src.main:main` to run it.

## Healthcheck

Expose a simple health endpoint (e.g., `/healthz`) and use it in docker-compose for readiness/liveness.

## Docker/Compose

This service is referenced in `rah-th-server/docker-compose.yml` as `database-ms` and exposed on port 8000. Variables are loaded from `rah-th-server/rah-th.env` in compose.

## Notes

- Validate environment at startup (Pydantic Settings recommended).
- Use connection pooling and retry for MongoDB.