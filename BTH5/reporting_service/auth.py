from fastapi import Header, HTTPException, status
import httpx

# Đổi cổng & đường dẫn khớp với Auth Service (Bài TH2) của bạn
AUTH_SERVICE_URL = "http://localhost:8002/auth/verify" 

async def verify_token(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Thiếu header Authorization hoặc sai định dạng Bearer token"
        )
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                AUTH_SERVICE_URL,
                headers={"Authorization": authorization},
                timeout=5.0
            )
            if response.status_code != 200:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token không hợp lệ hoặc đã hết hạn"
                )
            # Trả về nguyên chuỗi Authorization để tái sử dụng khi gọi Product/Order Service
            return authorization
        except httpx.RequestError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Không thể kết nối tới Auth Service (Bài TH2)"
            )