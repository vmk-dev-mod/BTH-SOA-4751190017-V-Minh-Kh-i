import os
from pathlib import Path
from typing import List
import httpx
from fastapi import FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

# Địa chỉ các dịch vụ thành phần trong kiến trúc SOA
AUTH_URL = os.getenv("AUTH_SERVICE_URL", "http://localhost:8000")
PRODUCT_URL = os.getenv("PRODUCT_SERVICE_URL", "http://localhost:8001")
ORDER_URL = os.getenv("ORDER_SERVICE_URL", "http://localhost:8002")
REPORT_URL = os.getenv("REPORT_SERVICE_URL", "http://localhost:8003")

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="BTH6 - Kết nối Quy trình Bán hàng SOA",
    description="Điều phối quy trình mua hàng, thanh toán, cập nhật kho và báo cáo qua BTH2-BTH5",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class LoginInput(BaseModel):
    """Dữ liệu đăng nhập gửi sang BTH2."""

    userName: str
    password: str


class CartItemInput(BaseModel):
    """Mặt hàng khách chọn mua."""

    product_id: int
    quantity: int = Field(gt=0)


class CheckoutRequest(BaseModel):
    """Yêu cầu đặt hàng hoàn chỉnh theo quy trình BTH6."""

    customer_name: str
    customer_email: str
    items: List[CartItemInput]


def _require_auth(authorization: str | None) -> dict:
    """Kiểm tra và tạo header Authorization."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Vui lòng đăng nhập để lấy Bearer token",
        )
    return {"Authorization": authorization}


@app.get("/", include_in_schema=False)
def serve_client():
    """Phục vụ giao diện người dùng thân thiện cho quy trình bán hàng."""
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.post("/api/login")
async def proxy_login(payload: LoginInput):
    """Bước 0: Đăng nhập qua BTH2 để nhận JWT."""
    async with httpx.AsyncClient() as client:
        try:
            res = await client.post(
                f"{AUTH_URL}/login", json=payload.model_dump(), timeout=5.0
            )
        except httpx.RequestError:
            raise HTTPException(503, "Không kết nối được dịch vụ BTH2 (cổng 8000)")
        if res.status_code != 200:
            raise HTTPException(res.status_code, res.json().get("detail", "Lỗi đăng nhập"))
        return res.json()


@app.get("/api/products")
async def get_products(authorization: str | None = Header(None)):
    """Bước 1: Lấy danh sách sản phẩm từ BTH3."""
    headers = _require_auth(authorization)
    async with httpx.AsyncClient() as client:
        try:
            res = await client.get(f"{PRODUCT_URL}/products", headers=headers, timeout=5.0)
        except httpx.RequestError:
            raise HTTPException(503, "Không kết nối được dịch vụ BTH3 (cổng 8001)")
        if res.status_code != 200:
            raise HTTPException(res.status_code, res.text)
        return res.json()


@app.post("/api/checkout", status_code=status.HTTP_201_CREATED)
async def checkout_flow(
    payload: CheckoutRequest,
    authorization: str | None = Header(None),
):
    """Thực hiện trọn vẹn quy trình mua hàng -> trừ kho -> hoàn tất -> tạo báo cáo."""
    if not payload.items:
        raise HTTPException(400, "Giỏ hàng không được để trống")

    headers = _require_auth(authorization)

    async with httpx.AsyncClient(timeout=10.0) as client:
        # 1. Kiểm tra thông tin & tồn kho từng sản phẩm từ BTH3
        selected_products = []
        for item in payload.items:
            p_res = await client.get(
                f"{PRODUCT_URL}/products/{item.product_id}", headers=headers
            )
            if p_res.status_code != 200:
                raise HTTPException(404, f"Không tìm thấy sản phẩm ID {item.product_id}")
            prod = p_res.json()
            if prod["quantity"] < item.quantity:
                raise HTTPException(
                    400,
                    f"Sản phẩm '{prod['name']}' chỉ còn {prod['quantity']} sản phẩm",
                )
            selected_products.append((prod, item.quantity))

        # 2. Tạo đơn hàng mới ở BTH4
        o_res = await client.post(
            f"{ORDER_URL}/orders",
            json={
                "customer_name": payload.customer_name,
                "customer_email": payload.customer_email,
            },
            headers=headers,
        )
        if o_res.status_code not in (200, 201):
            raise HTTPException(o_res.status_code, "Lỗi tạo đơn hàng ở BTH4")
        order = o_res.json()
        order_id = order["id"]

        # 3. Thêm từng mặt hàng vào BTH4 & cập nhật giảm tồn kho ở BTH3
        for prod, qty in selected_products:
            oi_res = await client.post(
                f"{ORDER_URL}/order_items",
                json={
                    "order_id": order_id,
                    "product_id": prod["id"],
                    "product_name": prod["name"],
                    "quantity": qty,
                    "unit_price": prod["price"],
                },
                headers=headers,
            )
            if oi_res.status_code not in (200, 201):
                raise HTTPException(oi_res.status_code, "Lỗi thêm chi tiết đơn hàng")

            new_qty = prod["quantity"] - qty
            u_res = await client.put(
                f"{PRODUCT_URL}/products/{prod['id']}",
                json={"quantity": new_qty},
                headers=headers,
            )
            if u_res.status_code != 200:
                raise HTTPException(u_res.status_code, "Lỗi cập nhật tồn kho BTH3")

        # 4. Cập nhật trạng thái đơn hàng thành 'completed' ở BTH4
        done_res = await client.put(
            f"{ORDER_URL}/orders/{order_id}",
            json={"status": "completed"},
            headers=headers,
        )
        if done_res.status_code != 200:
            raise HTTPException(done_res.status_code, "Lỗi cập nhật trạng thái đơn hàng")
        completed_order = done_res.json()

        # 5. Tạo báo cáo đơn hàng & báo cáo từng sản phẩm ở BTH5
        or_res = await client.post(
            f"{REPORT_URL}/reports/orders",
            json={"order_id": order_id},
            headers=headers,
        )
        if or_res.status_code not in (200, 201):
            raise HTTPException(or_res.status_code, "Lỗi tạo báo cáo đơn hàng BTH5")
        order_report = or_res.json()

        product_reports = []
        for prod, qty in selected_products:
            revenue = qty * prod["price"]
            cost = qty * prod.get("cost_price", 0.0)
            pr_res = await client.post(
                f"{REPORT_URL}/reports/products",
                json={
                    "order_report_id": order_report["id"],
                    "product_id": prod["id"],
                    "total_sold": qty,
                    "revenue": revenue,
                    "cost": cost,
                },
                headers=headers,
            )
            if pr_res.status_code in (200, 201):
                product_reports.append(pr_res.json())

    return {
        "message": "Đặt hàng, thanh toán và lập báo cáo thành công",
        "order": completed_order,
        "order_report": order_report,
        "product_reports": product_reports,
    }


@app.get("/api/reports")
async def get_reports(authorization: str | None = Header(None)):
    """Bước 5: Lấy thống kê báo cáo đơn hàng và sản phẩm từ BTH5."""
    headers = _require_auth(authorization)
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            o_res = await client.get(f"{REPORT_URL}/reports/orders", headers=headers)
            p_res = await client.get(f"{REPORT_URL}/reports/products", headers=headers)
            ord_res = await client.get(f"{ORDER_URL}/orders", headers=headers)
        except httpx.RequestError:
            raise HTTPException(503, "Không kết nối được tới dịch vụ BTH4/BTH5")

    return {
        "order_reports": o_res.json() if o_res.status_code == 200 else [],
        "product_reports": p_res.json() if p_res.status_code == 200 else [],
        "orders": ord_res.json() if ord_res.status_code == 200 else [],
    }
