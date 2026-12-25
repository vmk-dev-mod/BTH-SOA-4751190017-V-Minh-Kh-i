# BTH2 - Router, Middleware và bảo mật với JWT

## Mục tiêu
- Xây dựng dịch vụ đăng nhập và xác thực người dùng bằng JWT.
- Dùng `APIRouter` để tổ chức API và Middleware để bảo vệ các route.
- Bảo vệ API `"Hello World"` của **BTH1** bằng Middleware JWT.

## Bảng dữ liệu (`auth.db`)
- Bảng `User`: `IdUser`, `UserName`, `Password` (lưu MD5), `Token`.
- Tài khoản mẫu tạo sẵn: `userName = "admin"`, mật khẩu gốc `"123"` (client có thể gửi `"123"`, chuỗi MD5 `"202cb962ac59075b964b07152d234b70"`, hoặc Base64 `"MTIz"`).

## Cách chạy
```bash
cd BTH2
uvicorn main:app --reload --port 8000
```

## Danh sách API
- `POST /` hoặc `POST /login`: Đăng nhập, kiểm tra tài khoản và sinh JWT.
- `POST /register`: Đăng ký tài khoản mới.
- `GET /auth` hoặc `GET /auth/verify`: Xác thực Bearer JWT (dùng cho các dịch vụ khác).
- `GET /hello`: In `"Hello World"` (bắt buộc có `Authorization: Bearer <token>`).

## Liên kết với bài khác
- Bảo vệ API `"Hello World"` từ **BTH1**.
- Cung cấp API `GET http://localhost:8000/auth` để **BTH3**, **BTH4**, **BTH5** và **BTH6** xác thực token.
