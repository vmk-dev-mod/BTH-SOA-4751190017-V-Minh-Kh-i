import os
import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

# Đường dẫn dịch vụ xác thực BTH2
AUTH_SERVICE_URL = os.getenv("AUTH_SERVICE_URL", "http://localhost:8000/auth")
bearer_scheme = HTTPBearer(auto_error=False)


async def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> str:
    """Xác thực Bearer token thông qua dịch vụ BTH2."""
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Thiếu header Authorization hoặc sai định dạng Bearer",
        )

    auth_header = f"Bearer {credentials.credentials}"
    async with httpx.AsyncClient() as client:
        try:
            res = await client.get(
                AUTH_SERVICE_URL,
                headers={"Authorization": auth_header},
                timeout=5.0,
            )
            if res.status_code != 200:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token không hợp lệ hoặc đã hết hạn",
                )
            return auth_header
        except httpx.RequestError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Không thể kết nối tới dịch vụ xác thực BTH2 (cổng 8000)",
            )
