# BTH5 - Dịch vụ Báo cáo (Reporting Service)

## Mục tiêu
- Xây dựng dịch vụ báo cáo thống kê hàng tồn, số lượng bán, doanh thu, chi phí và lợi nhuận trên cổng riêng (`8003`) và CSDL riêng (`reports.db`).
- Mọi API đều xác thực JWT qua dịch vụ **BTH2**.

## Cách chạy
1. Đảm bảo **BTH2** (`8000`), **BTH3** (`8001`), **BTH4** (`8002`) đang chạy.
2. Chạy dịch vụ BTH5:
```bash
cd BTH5
uvicorn main:app --reload --port 8003
```

## Danh sách API (yêu cầu `Authorization: Bearer <token>`)
- Báo cáo đơn hàng: `GET /reports/orders`, `GET /reports/orders/{id}`, `POST /reports/orders`, `DELETE /reports/orders/{id}`
- Báo cáo sản phẩm: `GET /reports/products`, `GET /reports/products/{id}`, `POST /reports/products`, `DELETE /reports/products/{id}`

## Liên kết với bài khác
- Gọi **BTH2** (`http://localhost:8000/auth`) để xác thực JWT.
- Gọi **BTH3** (`http://localhost:8001/products/{id}`) để lấy giá nhập, giá bán và tồn kho.
- Gọi **BTH4** (`http://localhost:8002/orders`) để lấy dữ liệu đơn hàng và số lượng đã bán.
- Được **BTH6** gọi để lập báo cáo sau khi hoàn tất đơn hàng và hiển thị thống kê.
