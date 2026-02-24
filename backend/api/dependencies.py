from fastapi import Depends

from backend.auth.security import get_current_user
from backend.database import get_db
from backend.storage import get_storage_backend


def get_storage():
    return get_storage_backend()


__all__ = ['get_db', 'get_storage', 'get_current_user', 'Depends']
