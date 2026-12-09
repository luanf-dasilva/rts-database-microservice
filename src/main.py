import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pymongo import MongoClient, ASCENDING
from pymongo.errors import PyMongoError
from .routes.images import image_router

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("images")

@asynccontextmanager
async def lifespan(app: FastAPI):
    client = MongoClient(os.environ["MONGODB_URI"], serverSelectionTimeoutMS=3000)
    app.state.mongo = client
    app.state.images = client[os.getenv("DB_NAME", "rah_images")]["images"]
    app.state.images.create_index([("owner", ASCENDING), ("system_name", ASCENDING), ("prop_type", ASCENDING), ("position", ASCENDING)], unique=True)
    yield
    client.close()

app = FastAPI(lifespan=lifespan)
app.include_router(image_router)

@app.get("/health/live")
def live():
    return {"status": "ok"}

@app.get("/health/ready")
def ready():
    try:
        app.state.mongo.admin.command("ping")
    except PyMongoError:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return {"status": "ok"}
