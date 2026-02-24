"""Path sanitization and security utilities for storage backends."""

from __future__ import annotations

import os
import re
import unicodedata
from pathlib import PurePosixPath

ALLOWED_EXTENSIONS = {
    ".csv",
    ".xlsx",
    ".xls",
    ".json",
    ".txt",
    ".pdf",
    ".zip",
}
MAX_FILE_SIZE_BYTES = 100 * 1024 * 1024
VALID_AREAS = {"inputs", "outputs", "output_share"}
UNSAFE_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


# Compatibility alias for older code.
ALLOWED_AREAS = VALID_AREAS


def validate_area(area: str) -> str:
    if area not in VALID_AREAS:
        allowed = ", ".join(sorted(VALID_AREAS))
        raise ValueError(f"Invalid storage area: '{area}'. Must be one of: {allowed}")
    return area


def ensure_area(area: str) -> str:
    return validate_area(area)


def normalize_storage_path(path: str) -> str:
    path = (path or "").replace("\\", "/")
    path = re.sub(r"/+", "/", path)
    path = path.strip("/")
    if not path:
        return ""
    parts = [part for part in path.split("/") if part and part != "."]
    return "/".join(parts)


def sanitize_path(path: str) -> str:
    return normalize_storage_path(path)


def sanitize_filename(filename: str) -> str:
    if not filename:
        raise ValueError("Filename cannot be empty")

    clean = unicodedata.normalize("NFKD", filename)
    clean = UNSAFE_FILENAME_CHARS.sub("", clean)
    clean = re.sub(r"\s+", "_", clean)
    clean = clean.strip(". ")

    if not clean:
        raise ValueError("Filename is empty after sanitization")
    return clean


def validate_file_extension(filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise ValueError(f"File type '{ext}' not allowed. Permitted types: {allowed}")
    return ext


def validate_file_size(size: int) -> None:
    if size > MAX_FILE_SIZE_BYTES:
        max_mb = MAX_FILE_SIZE_BYTES / (1024 * 1024)
        actual_mb = size / (1024 * 1024)
        raise ValueError(f"File size ({actual_mb:.1f}MB) exceeds maximum ({max_mb:.0f}MB)")


def safe_join(base_path: str, *parts: str) -> str:
    base = PurePosixPath(str(base_path).replace("\\", "/"))

    clean_parts: list[str] = []
    for part in parts:
        if not part:
            continue
        normalized = str(part).replace("\\", "/").lstrip("/")
        segments = normalized.split("/")
        for segment in segments:
            if not segment or segment == ".":
                continue
            if segment == "..":
                raise ValueError(f"Path traversal detected: '{part}'")
            if segment.startswith("~"):
                raise ValueError(f"Home directory reference not allowed: '{part}'")
            clean_parts.append(segment)

    result = base
    for segment in clean_parts:
        result = result / segment

    base_str = str(base)
    result_str = str(result)
    if result_str != base_str and not result_str.startswith(f"{base_str}/"):
        raise ValueError(f"Path escapes base directory: '{result_str}'")

    return result_str


def get_content_type(filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    content_types = {
        ".csv": "text/csv",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".xls": "application/vnd.ms-excel",
        ".json": "application/json",
        ".txt": "text/plain",
        ".pdf": "application/pdf",
        ".zip": "application/zip",
    }
    return content_types.get(ext, "application/octet-stream")
