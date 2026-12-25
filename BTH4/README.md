# BTH4 - Dịch vụ Quản lý Đơn hàng (Order Management)

## Mục tiêu
- Xây dựng dịch vụ quản lý đơn hàng và chi tiết đơn hàng trên cổng riêng (`8002`) và CSDL riêng (`orders.db`).
- Tự động kiểm tra số lượng tồn kho sản phẩm từ dịch vụ **BTH3**.
- Mọi API đều xác thực JWT qua dịch vụ **BTH2**.

## Cách chạy
1. Đảm bảo **BTH2** (cổng `8000`) và **BTH3** (cổng `8001`) đang chạy.
2. Chạy dịch vụ BTH4:
```bash
cd BTH4
uvicorn main:app --reload --port 8002
```

## Danh sách API (yêu cầu `Authorization: Bearer <token>`)
- Đơn hàng: `GET /orders`, `GET /orders/{id}`, `POST /orders`, `PUT /orders/{id}`, `DELETE /orders/{id}`
- Chi tiết đơn hàng: `GET /order_items`, `GET /order_items/{id}`, `POST /order_items`, `PUT /order_items/{id}`, `DELETE /order_items/{id}`

## Liên kết với bài khác
- Gọi **BTH2** (`http://localhost:8000/auth`) để xác thực JWT.
- Gọi **BTH3** (`http://localhost:8001/products/{id}`) để kiểm tra tồn kho khi tạo/cập nhật mặt hàng.
- Được **BTH5** gọi để tổng hợp dữ liệu báo cáo.
- Được **BTH6** gọi trong quy trình đặt hàng và cập nhật trạng thái đơn hàng.
