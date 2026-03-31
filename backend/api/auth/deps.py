from uuid import UUID

from fastapi import Cookie, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.auth import verify_access_token
from core.security import hash_api_key
from db.models import ApiKey, User
from db.session import get_db


async def get_current_user_from_token(
    db: AsyncSession,
    token: str | None,
) -> User | None:
    if not token:
        return None
    sub = verify_access_token(token)
    if not sub:
        return None
    result = await db.execute(select(User).where(User.id == UUID(sub)))
    user = result.scalar_one_or_none()
    return user


async def get_current_user_optional(
    db: AsyncSession = Depends(get_db),
    authorization: str | None = Header(None),
    access_token: str | None = Cookie(None, alias="access_token"),
) -> User | None:
    token = access_token
    if authorization and authorization.startswith("Bearer "):
        token = authorization[7:]
    return await get_current_user_from_token(db, token)


async def get_current_user(
    user: User | None = Depends(get_current_user_optional),
) -> User:
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


async def get_current_user_or_api_key(
    db: AsyncSession = Depends(get_db),
    x_api_key: str | None = Header(None),
    authorization: str | None = Header(None),
    access_token: str | None = Cookie(None, alias="access_token"),
) -> User:
    if x_api_key:
        key_hash = hash_api_key(x_api_key)
        result = await db.execute(
            select(ApiKey).where(ApiKey.key_hash == key_hash)
        )
        api_key = result.scalar_one_or_none()
        if api_key:
            result = await db.execute(select(User).where(User.id == api_key.user_id))
            u = result.scalar_one_or_none()
            if u:
                return u
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )
    token = access_token
    if authorization and authorization.startswith("Bearer "):
        token = authorization[7:]
    user = await get_current_user_from_token(db, token)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user
