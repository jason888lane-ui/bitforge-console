import hmac

from fastapi import Header, HTTPException, status

from bitforge_pool.config import get_settings


async def require_api_token(authorization: str | None = Header(default=None)) -> None:
    expected = get_settings().bitforge_api_token.get_secret_value()
    scheme, _, supplied = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not supplied or not hmac.compare_digest(supplied, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
            headers={"WWW-Authenticate": "Bearer"},
        )
