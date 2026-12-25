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

        # 3. Lấy danh sách sản phẩm từ BTH3
        r = client.get(f"{PRODUCT_URL}/products", headers=headers)
        assert r.status_code == 200 and len(r.json()) > 0, "BTH3 không có sản phẩm"
        first_product = r.json()[0]
        print(f"[OK] BTH3 - Sản phẩm đầu tiên: {first_product['name']} (tồn: {first_product['quantity']})")

        # 4. Chạy quy trình mua hàng hoàn chỉnh qua BTH6
        r = client.post(
            f"{GATEWAY_URL}/api/checkout",
            headers=headers,
            json={
                "customer_name": "Trần Kiểm Thử",
                "customer_email": "test@example.com",
                "items": [{"product_id": first_product["id"], "quantity": 1}],
            },
        )
        assert r.status_code == 201, f"Lỗi checkout BTH6: {r.text}"
        data = r.json()
        print(f"[OK] BTH6 - Đã hoàn tất đơn #{data['order']['id']}, lợi nhuận: {data['order_report']['total_profit']}")

        # 5. Kiểm tra tồn kho BTH3 đã giảm
        r = client.get(f"{PRODUCT_URL}/products/{first_product['id']}", headers=headers)
        assert r.json()["quantity"] == first_product["quantity"] - 1
        print("[OK] BTH3 - Tồn kho đã được cập nhật chính xác")

        # 6. Kiểm tra thống kê báo cáo từ BTH5
        r = client.get(f"{REPORT_URL}/reports/orders", headers=headers)
        assert r.status_code == 200 and len(r.json()) >= 1
        print(f"[OK] BTH5 - Tổng số báo cáo đơn hàng: {len(r.json())}")


if __name__ == "__main__":
    main()
