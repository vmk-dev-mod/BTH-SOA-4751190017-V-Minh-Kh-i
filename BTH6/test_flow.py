"""Kịch bản kiểm thử tự động toàn bộ quy trình BTH2 -> BTH3 -> BTH4 -> BTH5 -> BTH6."""
import httpx

AUTH_URL = "http://localhost:8000"
PRODUCT_URL = "http://localhost:8001"
ORDER_URL = "http://localhost:8002"
REPORT_URL = "http://localhost:8003"
GATEWAY_URL = "http://localhost:8004"


def main():
    with httpx.Client(timeout=10.0) as client:
        # 1. Đăng nhập lấy JWT ở BTH2
        r = client.post(f"{AUTH_URL}/login", json={"userName": "admin", "password": "123"})
        assert r.status_code == 200, f"Lỗi đăng nhập BTH2: {r.text}"
        token = r.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        print("[OK] BTH2 - Đăng nhập thành công")

        # 2. Kiểm tra /hello được bảo vệ ở BTH2
        r = client.get(f"{AUTH_URL}/hello", headers=headers)
        assert r.status_code == 200, f"Lỗi /hello: {r.text}"
        print("[OK] BTH2 - /hello:", r.json()["message"])

        # 3. Thêm sản phẩm mới qua BTH6 -> BTH3
        r = client.post(
            f"{GATEWAY_URL}/api/products",
            headers=headers,
            json={
                "name": "Tai nghe Sony WH-1000XM5",
                "description": "Tai nghe chống ồn",
                "price": 7500000,
                "cost_price": 5800000,
                "quantity": 10,
            },
        )
        assert r.status_code == 201, f"Lỗi thêm sản phẩm: {r.text}"
        prod = r.json()
        print(f"[OK] BTH3 - Đã thêm sản phẩm mới: {prod['name']} (tồn: {prod['quantity']})")

        # 4. Tạo đơn hàng chờ (pending) rồi hủy để kiểm tra hoàn tồn kho
        r = client.post(
            f"{GATEWAY_URL}/api/checkout",
            headers=headers,
            json={
                "customer_name": "Lê Thử Hủy",
                "customer_email": "cancel@example.com",
                "items": [{"product_id": prod["id"], "quantity": 2}],
                "complete_immediately": False,
            },
        )
        assert r.status_code == 201
        pending_id = r.json()["order"]["id"]
        r = client.post(f"{GATEWAY_URL}/api/orders/{pending_id}/cancel", headers=headers)
        assert r.status_code == 200
        r_check = client.get(f"{PRODUCT_URL}/products/{prod['id']}", headers=headers)
        assert r_check.json()["quantity"] == 10
        print("[OK] BTH4/BTH6 - Hủy đơn hoàn trả tồn kho chính xác")

        # 5. Chạy quy trình mua hàng & thanh toán ngay qua BTH6
        r = client.post(
            f"{GATEWAY_URL}/api/checkout",
            headers=headers,
            json={
                "customer_name": "Trần Kiểm Thử",
                "customer_email": "test@example.com",
                "items": [{"product_id": prod["id"], "quantity": 2}],
                "complete_immediately": True,
            },
        )
        assert r.status_code == 201, f"Lỗi checkout BTH6: {r.text}"
        data = r.json()
        print(f"[OK] BTH6 - Đã hoàn tất đơn #{data['order']['id']}, lợi nhuận: {data['order_report']['total_profit']}")

        # 6. Kiểm tra tồn kho BTH3 đã giảm còn 8
        r = client.get(f"{PRODUCT_URL}/products/{prod['id']}", headers=headers)
        assert r.json()["quantity"] == 8
        print("[OK] BTH3 - Tồn kho đã được cập nhật chính xác (còn 8)")

        # 7. Kiểm tra thống kê báo cáo từ BTH5
        r = client.get(f"{REPORT_URL}/reports/orders", headers=headers)
        assert r.status_code == 200 and len(r.json()) >= 1
        print(f"[OK] BTH5 - Tổng số báo cáo đơn hàng: {len(r.json())}")


if __name__ == "__main__":
    main()
