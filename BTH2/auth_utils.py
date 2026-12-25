import base64
import hashlib
from datetime import datetime, timedelta, timezone
import jwt

# Khóa bí mật và thuật toán ký JWT
SECRET_KEY = "soa_secret_key_bth"
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 120


def md5_hash(text: str) -> str:
    """Băm chuỗi bằng thuật toán MD5."""
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def verify_client_password(raw_input: str, stored_md5: str) -> bool:
    """Kiểm tra mật khẩu client gửi lên (hỗ trợ MD5, Base64 hoặc chuỗi gốc)."""
    if raw_input == stored_md5:
        return True
    if md5_hash(raw_input) == stored_md5:
        return True
    try:
        decoded = base64.b64decode(raw_input.encode("utf-8")).decode("utf-8")
        if md5_hash(decoded) == stored_md5:
            return True
    except Exception:
        pass
    return False


def create_jwt_token(user_id: int, username: str) -> str:
    """Tạo chuỗi JWT chứa thông tin người dùng và thời gian hết hạn."""
    now = datetime.now(timezone.utc)
    payload = {
        "id": user_id,
        "userName": username,
        "iat": now,
        "exp": now + timedelta(minutes=TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_jwt_token(token: str) -> dict:
    """Giải mã và kiểm tra tính hợp lệ của JWT."""
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
