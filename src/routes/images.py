import os
from io import BytesIO
from typing import Annotated, Literal

import httpx
from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response
from PIL import Image, UnidentifiedImageError
from pymongo.errors import DuplicateKeyError

image_router = APIRouter()
MAX_IMAGE_BYTES = 5 * 1024 * 1024
IDENTIFIER = r"^[A-Za-z0-9_-]{1,64}$"

def current_user(authorization: Annotated[str | None, Header()] = None) -> str | None:
    if not authorization:
        return None
    if not authorization.startswith("Bearer ") or len(authorization) > 8192:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    try:
        result = httpx.get(f"{os.environ['AUTH_SERVICE_URL'].rstrip('/')}/api/v1/auth/me", headers={"Authorization": authorization}, timeout=3.0, follow_redirects=False)
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Authentication service unavailable")
    if result.status_code in (401, 403):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if result.status_code != 200:
        raise HTTPException(status_code=503, detail="Authentication service unavailable")
    try:
        username = result.json()["username"]
        if not isinstance(username, str) or not username:
            raise ValueError("Invalid user")
        return username
    except (ValueError, KeyError, TypeError):
        raise HTTPException(status_code=503, detail="Invalid authentication service response")

@image_router.get("/image")
def get_image(request: Request, user_id: Annotated[str, Query(pattern=IDENTIFIER)],
              system_name: Annotated[str, Query(pattern=IDENTIFIER)],
              prop_type: Annotated[str, Query(pattern=IDENTIFIER)],
              position: Annotated[int, Query(ge=0, le=1000)],
              username: Annotated[str | None, Depends(current_user)]):
    image = request.app.state.images.find_one({"owner": user_id, "system_name": system_name, "prop_type": prop_type, "position": position})
    # Do not reveal whether an inaccessible private image exists.
    if not image or (image.get("visibility") != "public" and username != image.get("owner")):
        raise HTTPException(status_code=404, detail="Image not found")
    return Response(bytes(image["data"]), media_type=image["content_type"], headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})

@image_router.post("/image", status_code=201)
async def post_image(request: Request, username: Annotated[str | None, Depends(current_user)],
                     image: Annotated[UploadFile, File()],
                     system_name: Annotated[str, Form(pattern=IDENTIFIER)],
                     prop_type: Annotated[str, Form(pattern=IDENTIFIER)],
                     position: Annotated[int, Form(ge=0, le=1000)],
                     visibility: Annotated[Literal["public", "private"], Form()] = "private"):
    if not username:
        raise HTTPException(status_code=401, detail="Authentication required")
    data = await image.read(MAX_IMAGE_BYTES + 1)
    await image.close()
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image too large")
    try:
        with Image.open(BytesIO(data)) as parsed:
            image_format = parsed.format
            if image_format not in ("JPEG", "PNG") or parsed.width * parsed.height > 20_000_000:
                raise ValueError("Unsupported image")
            parsed.verify()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(status_code=400, detail="Invalid or unsupported image")
    document = {"owner": username, "system_name": system_name, "prop_type": prop_type, "position": position,
                "visibility": visibility, "content_type": "image/png" if image_format == "PNG" else "image/jpeg", "data": data}
    try:
        request.app.state.images.insert_one(document)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Image already exists")
    return {"status": "created"}
