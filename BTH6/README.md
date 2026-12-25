# BTH6 - Kết nối quy trình và kiểm thử các dịch vụ

## Mục tiêu
- Kết nối các dịch vụ **BTH2**, **BTH3**, **BTH4**, **BTH5** thành một quy trình bán hàng hoàn chỉnh.
- Cung cấp giao diện web tiếng Việt thân thiện cho người dùng (`http://localhost:8004/`).
- Kiểm thử toàn bộ luồng từ đăng nhập -> chọn sản phẩm -> đặt hàng -> trừ tồn kho -> hoàn tất đơn -> lập báo cáo.

## Cách chạy
1. Khởi động lần lượt 4 dịch vụ nền (mỗi dịch vụ trên 1 cửa sổ terminal):
   - **BTH2** (cổng `8000`): `cd BTH2 && uvicorn main:app --port 8000`
   - **BTH3** (cổng `8001`): `cd BTH3 && uvicorn main:app --port 8001`
   - **BTH4** (cổng `8002`): `cd BTH4 && uvicorn main:app --port 8002`
   - **BTH5** (cổng `8003`): `cd BTH5 && uvicorn main:app --port 8003`
2. Khởi động **BTH6** (cổng `8004`):
```bash
cd BTH6
uvicorn main:app --reload --port 8004
```
3. Mở trình duyệt truy cập `http://localhost:8004/` (hoặc chạy `python test_flow.py` để kiểm thử tự động).

## Liên kết với bài khác
- Gọi **BTH2** (`8000`) để đăng nhập và lấy JWT.
- Gọi **BTH3** (`8001`) để lấy danh sách sản phẩm và cập nhật giảm tồn kho sau khi đặt.
- Gọi **BTH4** (`8002`) để tạo đơn hàng, thêm chi tiết đơn và chuyển trạng thái `completed`.
- Gọi **BTH5** (`8003`) để tạo báo cáo đơn hàng, báo cáo sản phẩm và hiển thị thống kê.
