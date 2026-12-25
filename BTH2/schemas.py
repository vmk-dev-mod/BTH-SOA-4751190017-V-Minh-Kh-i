from pydantic import BaseModel


class LoginRequest(BaseModel):
    """Dữ liệu đăng nhập từ client (mật khẩu mã hóa MD5 hoặc Base64)."""

    userName: str
    password: str


class RegisterRequest(BaseModel):
    """Dữ liệu đăng ký tài khoản mới."""

    userName: str
    password: str


class TokenResponse(BaseModel):
    """Kết quả trả về khi đăng nhập thành công."""

    message: str
    token: str
    token_type: str = "Bearer"
