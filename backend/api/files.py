from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse

from backend.api.dependencies import get_storage
from backend.auth.security import get_current_user
from backend.utils.path_utils import get_content_type, normalize_storage_path, validate_area

router = APIRouter()


def _raise_http_error(exc: Exception) -> None:
    if isinstance(exc, HTTPException):
        raise exc
    if isinstance(exc, FileNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
    if isinstance(exc, ValueError):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Storage operation failed")


@router.get("/list")
async def list_files(
    path: str = Query(default=""),
    recursive: bool = Query(default=False),
    area: str = Query(default="inputs"),
    storage=Depends(get_storage),
    current_user=Depends(get_current_user),
):
    del current_user
    try:
        area = validate_area(area)
        files = await storage.list(path=path, recursive=recursive, area=area)
        return {
            "path": normalize_storage_path(path),
            "area": area,
            "recursive": recursive,
            "count": len(files),
            "files": files,
        }
    except Exception as exc:  # noqa: BLE001
        _raise_http_error(exc)


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    path: str = Query(default=""),
    area: str = Query(default="inputs"),
    storage=Depends(get_storage),
    current_user=Depends(get_current_user),
):
    del current_user
    try:
        area = validate_area(area)
        content = await file.read()
        result = await storage.upload(path=path, filename=file.filename or "unnamed", content=content, area=area)
        return result
    except Exception as exc:  # noqa: BLE001
        _raise_http_error(exc)


@router.get("/download/{file_path:path}")
async def download_file(
    file_path: str,
    area: str = Query(default="inputs"),
    storage=Depends(get_storage),
    current_user=Depends(get_current_user),
):
    del current_user
    try:
        area = validate_area(area)
        stream = await storage.download(file_path=file_path, area=area)
        if stream is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")

        filename = normalize_storage_path(file_path).split("/")[-1]
        return StreamingResponse(
            stream,
            media_type=get_content_type(filename),
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except Exception as exc:  # noqa: BLE001
        _raise_http_error(exc)


@router.get("/url/{file_path:path}")
async def get_file_url(
    file_path: str,
    area: str = Query(default="inputs"),
    expires_in: int = Query(default=3600, ge=60, le=86400),
    storage=Depends(get_storage),
    current_user=Depends(get_current_user),
):
    del current_user
    try:
        area = validate_area(area)
        return await storage.url(file_path=file_path, area=area, expires_in=expires_in)
    except Exception as exc:  # noqa: BLE001
        _raise_http_error(exc)


@router.delete("/{file_path:path}")
async def delete_file(
    file_path: str,
    area: str = Query(default="inputs"),
    storage=Depends(get_storage),
    current_user=Depends(get_current_user),
):
    del current_user
    try:
        area = validate_area(area)
        return await storage.delete(file_path=file_path, area=area)
    except Exception as exc:  # noqa: BLE001
        _raise_http_error(exc)


@router.post("/mkdir")
async def mkdir(
    path: str = Query(..., min_length=1),
    area: str = Query(default="inputs"),
    storage=Depends(get_storage),
    current_user=Depends(get_current_user),
):
    del current_user
    try:
        area = validate_area(area)
        return await storage.mkdir(path=path, area=area)
    except Exception as exc:  # noqa: BLE001
        _raise_http_error(exc)
