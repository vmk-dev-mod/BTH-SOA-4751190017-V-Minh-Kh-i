# Tổng hợp Bài Thực Hành SOA (BTH1 - BTH6) bằng Python FastAPI

## Cấu trúc thư mục
| Thư mục | Nội dung | Cổng mặc định | Liên kết với bài khác |
| :--- | :--- | :---: | :--- |
| [BTH1](./BTH1/README.md) | Cài đặt môi trường & Hello World | `8000` | API `/` được bảo vệ lại ở **BTH2** (`/hello`) |
| [BTH2](./BTH2/README.md) | Router, Middleware & Xác thực JWT | `8000` | Bảo vệ **BTH1**, cấp & xác thực JWT cho **BTH3, BTH4, BTH5, BTH6** |
| [BTH3](./BTH3/README.md) | Dịch vụ Quản lý Sản phẩm | `8001` | Xác thực qua **BTH2**; cung cấp sản phẩm & tồn kho cho **BTH4, BTH5, BTH6** |
| [BTH4](./BTH4/README.md) | Dịch vụ Quản lý Đơn hàng | `8002` | Xác thực qua **BTH2**; kiểm tra tồn kho từ **BTH3**; cấp đơn hàng cho **BTH5, BTH6** |
| [BTH5](./BTH5/README.md) | Dịch vụ Báo cáo | `8003` | Xác thực qua **BTH2**; tổng hợp dữ liệu từ **BTH3** và **BTH4** |
| [BTH6](./BTH6/README.md) | Kết nối quy trình & Giao diện Web | `8004` | Điều phối toàn bộ quy trình qua **BTH2, BTH3, BTH4, BTH5** |

## Cài đặt thư viện
```bash
pip install -r requirements.txt
```

## Hướng dẫn chạy toàn bộ hệ thống (BTH2 -> BTH6)
Mở 5 cửa sổ terminal tại thư mục gốc và chạy lần lượt:
```bash
# Terminal 1 - BTH2 (Xác thực JWT)
cd BTH2 && uvicorn main:app --port 8000

# Terminal 2 - BTH3 (Quản lý sản phẩm)
cd BTH3 && uvicorn main:app --port 8001

# Terminal 3 - BTH4 (Quản lý đơn hàng)
cd BTH4 && uvicorn main:app --port 8002

# Terminal 4 - BTH5 (Dịch vụ báo cáo)
cd BTH5 && uvicorn main:app --port 8003

# Terminal 5 - BTH6 (Giao diện & Quy trình bán hàng)
cd BTH6 && uvicorn main:app --port 8004
```

> Lưu ý: **BTH1** và **BTH2** đều dùng cổng `8000` (BTH2 mở rộng từ BTH1). Khi chạy **BTH1** riêng lẻ thì dừng **BTH2** trước.

## Kiểm thử nhanh
- Giao diện Web: `http://localhost:8004/` (tài khoản mẫu: `admin` / `123`).
- Kiểm thử tự động toàn bộ quy trình:
```bash
cd BTH6
python test_flow.py
```
