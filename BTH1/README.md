# BTH1 - Cài đặt môi trường và Hello World với FastAPI

## Mục tiêu
- Cấu hình môi trường Python với FastAPI và Uvicorn.
- Chạy API đầu tiên trả về `"Hello World"`, kiểm thử bằng Swagger hoặc Postman.

## Cách chạy
```bash
cd BTH1
uvicorn main:app --reload --port 8000
```

## Kiểm thử
- Mở trình duyệt: `http://localhost:8000/` -> trả về `{"message": "Hello World"}`
- Mở Swagger: `http://localhost:8000/docs`

## Liên kết với bài khác
- API `"Hello World"` ở bài này được bảo vệ bằng Middleware JWT ở **BTH2** (`GET /hello`).
