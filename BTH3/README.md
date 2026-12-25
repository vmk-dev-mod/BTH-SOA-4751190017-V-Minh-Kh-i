# BTH3 - Dịch vụ Quản lý Sản phẩm (Product Management)

## Mục tiêu
- Xây dựng dịch vụ CRUD sản phẩm hoạt động độc lập trên cổng riêng (`8001`) và CSDL riêng (`products.db`).
- Mọi API đều xác thực JWT thông qua dịch vụ **BTH2**.

## Cách chạy
1. Đảm bảo **BTH2** đang chạy tại `http://localhost:8000`.
2. Chạy dịch vụ BTH3:
```bash
cd BTH3
uvicorn main:app --reload --port 8001
```

## Danh sách API (yêu cầu `Authorization: Bearer <token>`)
- `GET /products`: Lấy danh sách tất cả sản phẩm.
- `GET /products/{id}`: Lấy chi tiết một sản phẩm.
- `POST /products`: Thêm sản phẩm mới.
- `PUT /products/{id}`: Cập nhật thông tin / số lượng tồn kho sản phẩm.
- `DELETE /products/{id}`: Xóa sản phẩm.

## Liên kết với bài khác
- Gọi **BTH2** (`http://localhost:8000/auth`) để xác thực JWT.
- Được **BTH4** gọi để kiểm tra tồn kho sản phẩm.
- Được **BTH5** gọi để lấy giá bán, giá gốc và tồn kho làm báo cáo.
- Được **BTH6** gọi trong quy trình mua hàng và cập nhật tồn kho.
