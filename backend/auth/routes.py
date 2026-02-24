from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.auth.schemas import Token, UserCreate, UserResponse, UserUpdate
from backend.auth.security import create_access_token, get_current_user, hash_password, verify_password
from backend.auth.validators import admin_required
from backend.database import get_db
from backend.models import User

router = APIRouter()


@router.post('/login', response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    user = (await db.execute(select(User).where(User.username == form_data.username))).scalar_one_or_none()
    if user is None or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid credentials')
    token = create_access_token({'sub': user.username})
    return Token(access_token=token, user=UserResponse.model_validate(user))


@router.get('/me', response_model=UserResponse)
async def me(current_user=Depends(get_current_user)):
    return current_user


@router.post('/register', response_model=UserResponse, status_code=201)
async def register_user(
    payload: UserCreate,
    db: AsyncSession = Depends(get_db),
    _admin=Depends(admin_required),
):
    email_exists = (await db.execute(select(User).where(User.email == payload.email))).scalar_one_or_none()
    username_exists = (await db.execute(select(User).where(User.username == payload.username))).scalar_one_or_none()
    if email_exists or username_exists:
        raise HTTPException(status_code=409, detail='User already exists')

    user = User(
        email=payload.email,
        username=payload.username,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role=payload.role.value,
        sales_team_id=payload.sales_team_id,
        is_active=True,
    )
    db.add(user)
    await db.flush()
    return user


@router.put('/users/{user_id}', response_model=UserResponse)
async def update_user(
    user_id: int,
    payload: UserUpdate,
    db: AsyncSession = Depends(get_db),
    _admin=Depends(admin_required),
):
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail='User not found')

    data = payload.model_dump(exclude_none=True)
    password = data.pop('password', None)
    if password:
        user.hashed_password = hash_password(password)
    for key, value in data.items():
        if key == 'role' and value is not None:
            setattr(user, key, value.value)
        else:
            setattr(user, key, value)
    await db.flush()
    return user


@router.get('/users', response_model=list[UserResponse])
async def list_users(
    skip: int = 0,
    limit: int = 100,
    role: str | None = None,
    sales_team_id: int | None = None,
    db: AsyncSession = Depends(get_db),
    _admin=Depends(admin_required),
):
    query = select(User).offset(skip).limit(limit)
    if role:
        query = query.where(User.role == role)
    if sales_team_id is not None:
        query = query.where(User.sales_team_id == sales_team_id)
    users = (await db.execute(query.order_by(User.id.asc()))).scalars().all()
    return list(users)
