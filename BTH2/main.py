import jwt
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import models
from auth_utils import decode_jwt_token, md5_hash
from database import SessionLocal, engine
from routes import router

# Khởi tạo bảng User trong cơ sở dữ liệu
models.Base.metadata.create_all(bind=engine)


def seed_default_user():
    """Tạo tài khoản mẫu admin / 123 (lưu dạng MD5) nếu bảng User còn trống."""
    db = SessionLocal()
    try:
        if not db.query(models.User).filter(models.User.UserName == "admin").first():
            admin_user = models.User(
                UserName="admin",
                Password=md5_hash("123"),
                Token=None,
            )
            db.add(admin_user)
            db.commit()
    finally:
        db.close()


seed_default_user()

app = FastAPI(
    title="BTH2 - Dịch vụ Xác thực JWT",
    description="Router, Middleware và bảo mật JWT trong RESTful API",
    version="1.0.0",
)

# Cho phép gọi API từ giao diện web BTH6
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Các đường dẫn công khai không cần kiểm tra token
PUBLIC_PATHS = {"/", "/login", "/register", "/docs", "/openapi.json", "/redoc"}


@app.middleware("http")
async def jwt_auth_middleware(request: Request, call_next):
    """Middleware kiểm tra Bearer JWT cho các đường dẫn cần bảo vệ."""
    if request.method == "OPTIONS" or request.url.path in PUBLIC_PATHS:
        return await call_next(request)

    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return JSONResponse(
            status_code=401,
            content={"detail": "Thiếu hoặc sai định dạng Bearer Token"},
        )

    token = auth_header.split(" ", 1)[1].strip()
    try:
        payload = decode_jwt_token(token)
        request.state.user = payload
    except jwt.ExpiredSignatureError:
        return JSONResponse(
            status_code=401,
            content={"detail": "Token đã hết hạn"},
        )
    except jwt.InvalidTokenError:
        return JSONResponse(
            status_code=401,
            content={"detail": "Token không hợp lệ"},
        )

    return await call_next(request)


app.include_router(router)
