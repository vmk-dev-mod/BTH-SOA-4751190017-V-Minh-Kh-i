from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

import models
import schemas
from auth_utils import create_jwt_token, md5_hash, verify_client_password
from database import get_db

router = APIRouter(tags=["Xác thực JWT"])
bearer_scheme = HTTPBearer(auto_error=False)


def _handle_login(payload: schemas.LoginRequest, db: Session):
    """Xử lý kiểm tra tài khoản, sinh JWT và lưu vào bảng User."""
    user = (
        db.query(models.User)
        .filter(models.User.UserName == payload.userName)
        .first()
    )
    if not user or not verify_client_password(payload.password, user.Password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tài khoản hoặc mật khẩu không chính xác",
        )

    token = create_jwt_token(user.IdUser, user.UserName)
    user.Token = token
    db.commit()
    db.refresh(user)

    return schemas.TokenResponse(
        message="Đăng nhập thành công",
        token=token,
    )


@router.post("/", response_model=schemas.TokenResponse)
def login_root(payload: schemas.LoginRequest, db: Session = Depends(get_db)):
    """API đăng nhập theo đường dẫn gốc localhost:8000/."""
    return _handle_login(payload, db)


@router.post("/login", response_model=schemas.TokenResponse)
def login_alias(payload: schemas.LoginRequest, db: Session = Depends(get_db)):
    """API đăng nhập qua đường dẫn /login."""
    return _handle_login(payload, db)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: schemas.RegisterRequest, db: Session = Depends(get_db)):
    """Đăng ký tài khoản người dùng mới (lưu mật khẩu dạng MD5)."""
    existed = (
        db.query(models.User)
        .filter(models.User.UserName == payload.userName)
        .first()
    )
    if existed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tên đăng nhập đã tồn tại",
        )

    # Nếu client chưa băm MD5 (độ dài khác 32 ký tự hex), tự động băm MD5 để lưu
    stored_pw = (
        payload.password
        if len(payload.password) == 32
        else md5_hash(payload.password)
    )
    user = models.User(UserName=payload.userName, Password=stored_pw)
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"message": "Đăng ký thành công", "IdUser": user.IdUser, "UserName": user.UserName}


@router.get("/auth")
def verify_auth(
    request: Request,
    _: HTTPAuthorizationCredentials = Depends(bearer_scheme),
):
    """API xác thực token (được bảo vệ bởi Middleware JWT)."""
    return {
        "message": "Xác thực token thành công",
        "userData": request.state.user,
    }


@router.get("/auth/verify")
def verify_auth_alias(
    request: Request,
    _: HTTPAuthorizationCredentials = Depends(bearer_scheme),
):
    """Đường dẫn phụ xác thực token cho các dịch vụ khác gọi tới."""
    return {
        "message": "Xác thực token thành công",
        "userData": request.state.user,
    }


@router.get("/hello")
def hello_protected(
    request: Request,
    _: HTTPAuthorizationCredentials = Depends(bearer_scheme),
):
    """API Hello World từ BTH1 được bảo vệ bởi Middleware JWT."""
    username = request.state.user.get("userName", "")
    return {"message": f"Hello World! Xin chào {username}"}
