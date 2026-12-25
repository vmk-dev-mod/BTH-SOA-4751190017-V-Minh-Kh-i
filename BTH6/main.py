import os
from pathlib import Path
from typing import List, Optional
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
    description="Điều phối quy trình mua hàng, quản lý sản phẩm, đơn hàng và báo cáo qua BTH2-BTH5",
    version="1.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AuthInput(BaseModel):
    """Dữ liệu đăng nhập / đăng ký gửi sang BTH2."""

    userName: str
    password: str


class ProductInput(BaseModel):
    """Dữ liệu thêm hoặc cập nhật sản phẩm gửi sang BTH3."""

    name: str
    description: Optional[str] = ""
    price: float = Field(gt=0)
    cost_price: float = Field(default=0.0, ge=0)
    quantity: int = Field(default=0, ge=0)


class CartItemInput(BaseModel):
    """Mặt hàng khách chọn mua."""

    product_id: int
    quantity: int = Field(gt=0)


class CheckoutRequest(BaseModel):
    """Yêu cầu đặt hàng theo quy trình BTH6."""

    customer_name: str
    customer_email: str
    items: List[CartItemInput]
    complete_immediately: bool = True


def _require_auth(authorization: str | None) -> dict:
    """Kiểm tra và tạo header Authorization."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Vui lòng đăng nhập để lấy Bearer token",
        )
    return {"Authorization": authorization}


def _raise_upstream_error(res: httpx.Response, default_msg: str):
    """Chuyển tiếp thông báo lỗi rõ ràng từ dịch vụ thành phần."""
    try:
        detail = res.json().get("detail", default_msg)
    except Exception:
        detail = default_msg
    raise HTTPException(status_code=res.status_code, detail=detail)


@app.get("/", include_in_schema=False)
def serve_client():
    """Phục vụ giao diện người dùng thân thiện cho quy trình bán hàng."""
    return FileResponse(BASE_DIR / "static" / "index.html")


# ==================== XÁC THỰC (BTH2) ====================


@app.post("/api/login")
async def proxy_login(payload: AuthInput):
    """Đăng nhập qua BTH2 để nhận JWT."""
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            res = await client.post(f"{AUTH_URL}/login", json=payload.model_dump())
        except httpx.RequestError:
            raise HTTPException(503, "Không kết nối được dịch vụ BTH2 (cổng 8000)")
        if res.status_code != 200:
            _raise_upstream_error(res, "Lỗi đăng nhập")
        return res.json()


@app.post("/api/register", status_code=status.HTTP_201_CREATED)
async def proxy_register(payload: AuthInput):
    """Đăng ký tài khoản mới qua BTH2."""
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            res = await client.post(f"{AUTH_URL}/register", json=payload.model_dump())
        except httpx.RequestError:
            raise HTTPException(503, "Không kết nối được dịch vụ BTH2 (cổng 8000)")
        if res.status_code not in (200, 201):
            _raise_upstream_error(res, "Lỗi đăng ký tài khoản")
        return res.json()


@app.get("/api/hello")
async def proxy_hello(authorization: str | None = Header(None)):
    """Kiểm tra API Hello World được bảo vệ JWT ở BTH2."""
    headers = _require_auth(authorization)
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            res = await client.get(f"{AUTH_URL}/hello", headers=headers)
        except httpx.RequestError:
            raise HTTPException(503, "Không kết nối được dịch vụ BTH2 (cổng 8000)")
        if res.status_code != 200:
            _raise_upstream_error(res, "Token không hợp lệ")
        return res.json()


# ==================== QUẢN LÝ SẢN PHẨM (BTH3) ====================


@app.get("/api/products")
async def get_products(authorization: str | None = Header(None)):
    """Lấy danh sách sản phẩm từ BTH3."""
    headers = _require_auth(authorization)
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            res = await client.get(f"{PRODUCT_URL}/products", headers=headers)
        except httpx.RequestError:
            raise HTTPException(503, "Không kết nối được dịch vụ BTH3 (cổng 8001)")
        if res.status_code != 200:
            _raise_upstream_error(res, "Lỗi lấy danh sách sản phẩm")
        return res.json()


@app.post("/api/products", status_code=status.HTTP_201_CREATED)
async def create_product(
    payload: ProductInput, authorization: str | None = Header(None)
):
    """Thêm sản phẩm mới qua BTH3."""
    headers = _require_auth(authorization)
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            res = await client.post(
                f"{PRODUCT_URL}/products", json=payload.model_dump(), headers=headers
            )
        except httpx.RequestError:
            raise HTTPException(503, "Không kết nối được dịch vụ BTH3 (cổng 8001)")
        if res.status_code not in (200, 201):
            _raise_upstream_error(res, "Lỗi thêm sản phẩm")
        return res.json()


@app.put("/api/products/{product_id}")
async def update_product(
    product_id: int,
    payload: ProductInput,
    authorization: str | None = Header(None),
):
    """Cập nhật thông tin sản phẩm qua BTH3."""
    headers = _require_auth(authorization)
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            res = await client.put(
                f"{PRODUCT_URL}/products/{product_id}",
                json=payload.model_dump(),
                headers=headers,
            )
        except httpx.RequestError:
            raise HTTPException(503, "Không kết nối được dịch vụ BTH3 (cổng 8001)")
        if res.status_code != 200:
            _raise_upstream_error(res, "Lỗi cập nhật sản phẩm")
        return res.json()


@app.delete("/api/products/{product_id}")
async def delete_product(
    product_id: int, authorization: str | None = Header(None)
):
    """Xóa sản phẩm qua BTH3."""
    headers = _require_auth(authorization)
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            res = await client.delete(
                f"{PRODUCT_URL}/products/{product_id}", headers=headers
            )
        except httpx.RequestError:
            raise HTTPException(503, "Không kết nối được dịch vụ BTH3 (cổng 8001)")
        if res.status_code != 200:
            _raise_upstream_error(res, "Lỗi xóa sản phẩm")
        return res.json()


# ==================== QUY TRÌNH ĐẶT HÀNG & ĐƠN HÀNG (BTH4 + BTH5) ====================


async def _create_reports_for_order(
    client: httpx.AsyncClient, order: dict, headers: dict
) -> tuple[dict, list]:
    """Tạo báo cáo đơn hàng và báo cáo từng sản phẩm ở BTH5."""
    or_res = await client.post(
        f"{REPORT_URL}/reports/orders",
        json={"order_id": order["id"]},
        headers=headers,
    )
    if or_res.status_code not in (200, 201):
        _raise_upstream_error(or_res, "Lỗi tạo báo cáo đơn hàng BTH5")
    order_report = or_res.json()

    product_reports = []
    for item in order.get("items", []):
        prod_id = item["product_id"]
        qty = item["quantity"]
        p_res = await client.get(f"{PRODUCT_URL}/products/{prod_id}", headers=headers)
        cost_price = p_res.json().get("cost_price", 0.0) if p_res.status_code == 200 else 0.0
        pr_res = await client.post(
            f"{REPORT_URL}/reports/products",
            json={
                "order_report_id": order_report["id"],
                "product_id": prod_id,
                "total_sold": qty,
                "revenue": qty * item["unit_price"],
                "cost": qty * cost_price,
            },
            headers=headers,
        )
        if pr_res.status_code in (200, 201):
            product_reports.append(pr_res.json())
    return order_report, product_reports


@app.post("/api/checkout", status_code=status.HTTP_201_CREATED)
async def checkout_flow(
    payload: CheckoutRequest,
    authorization: str | None = Header(None),
):
    """Quy trình mua hàng -> trừ tồn kho -> (tùy chọn) hoàn tất & lập báo cáo."""
    if not payload.items:
        raise HTTPException(400, "Giỏ hàng không được để trống")

    headers = _require_auth(authorization)

    async with httpx.AsyncClient(timeout=10.0) as client:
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

        o_res = await client.post(
            f"{ORDER_URL}/orders",
            json={
                "customer_name": payload.customer_name,
                "customer_email": payload.customer_email,
            },
            headers=headers,
        )
        if o_res.status_code not in (200, 201):
            _raise_upstream_error(o_res, "Lỗi tạo đơn hàng ở BTH4")
        order = o_res.json()
        order_id = order["id"]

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
                _raise_upstream_error(oi_res, "Lỗi thêm chi tiết đơn hàng")

            u_res = await client.put(
                f"{PRODUCT_URL}/products/{prod['id']}",
                json={"quantity": prod["quantity"] - qty},
                headers=headers,
            )
            if u_res.status_code != 200:
                _raise_upstream_error(u_res, "Lỗi cập nhật tồn kho BTH3")

        if not payload.complete_immediately:
            get_res = await client.get(f"{ORDER_URL}/orders/{order_id}", headers=headers)
            return {
                "message": "Đã tạo đơn hàng (chờ thanh toán)",
                "order": get_res.json(),
                "order_report": None,
                "product_reports": [],
            }

        done_res = await client.put(
            f"{ORDER_URL}/orders/{order_id}",
            json={"status": "completed"},
            headers=headers,
        )
        if done_res.status_code != 200:
            _raise_upstream_error(done_res, "Lỗi cập nhật trạng thái đơn hàng")
        completed_order = done_res.json()

        order_report, product_reports = await _create_reports_for_order(
            client, completed_order, headers
        )

    return {
        "message": "Đặt hàng, thanh toán và lập báo cáo thành công",
        "order": completed_order,
        "order_report": order_report,
        "product_reports": product_reports,
    }


@app.post("/api/orders/{order_id}/complete")
async def complete_pending_order(
    order_id: int, authorization: str | None = Header(None)
):
    """Hoàn tất thanh toán đơn hàng đang chờ và tự động lập báo cáo ở BTH5."""
    headers = _require_auth(authorization)
    async with httpx.AsyncClient(timeout=10.0) as client:
        done_res = await client.put(
            f"{ORDER_URL}/orders/{order_id}",
            json={"status": "completed"},
            headers=headers,
        )
        if done_res.status_code != 200:
            _raise_upstream_error(done_res, "Lỗi hoàn tất đơn hàng")
        completed_order = done_res.json()
        order_report, product_reports = await _create_reports_for_order(
            client, completed_order, headers
        )
    return {
        "message": f"Đã hoàn tất đơn #{order_id} và lập báo cáo",
        "order": completed_order,
        "order_report": order_report,
        "product_reports": product_reports,
    }


@app.post("/api/orders/{order_id}/cancel")
async def cancel_order_and_restore_stock(
    order_id: int, authorization: str | None = Header(None)
):
    """Hủy đơn hàng đang chờ và hoàn trả số lượng tồn kho về BTH3."""
    headers = _require_auth(authorization)
    async with httpx.AsyncClient(timeout=10.0) as client:
        o_res = await client.get(f"{ORDER_URL}/orders/{order_id}", headers=headers)
        if o_res.status_code != 200:
            _raise_upstream_error(o_res, "Không tìm thấy đơn hàng")
        order = o_res.json()
        if order["status"] != "pending":
            raise HTTPException(400, "Chỉ có thể hủy đơn hàng đang ở trạng thái chờ")

        for item in order.get("items", []):
            p_res = await client.get(
                f"{PRODUCT_URL}/products/{item['product_id']}", headers=headers
            )
            if p_res.status_code == 200:
                prod = p_res.json()
                await client.put(
                    f"{PRODUCT_URL}/products/{prod['id']}",
                    json={"quantity": prod["quantity"] + item["quantity"]},
                    headers=headers,
                )

        c_res = await client.put(
            f"{ORDER_URL}/orders/{order_id}",
            json={"status": "cancelled"},
            headers=headers,
        )
        if c_res.status_code != 200:
            _raise_upstream_error(c_res, "Lỗi hủy đơn hàng")
        return {"message": f"Đã hủy đơn #{order_id} và hoàn trả tồn kho", "order": c_res.json()}


@app.delete("/api/orders/{order_id}")
async def delete_order(order_id: int, authorization: str | None = Header(None)):
    """Xóa đơn hàng qua BTH4."""
    headers = _require_auth(authorization)
    async with httpx.AsyncClient(timeout=5.0) as client:
        res = await client.delete(f"{ORDER_URL}/orders/{order_id}", headers=headers)
        if res.status_code != 200:
            _raise_upstream_error(res, "Lỗi xóa đơn hàng")
        return res.json()


# ==================== BÁO CÁO & THỐNG KÊ (BTH5) ====================


@app.get("/api/reports")
async def get_reports(authorization: str | None = Header(None)):
    """Lấy thống kê báo cáo đơn hàng, sản phẩm (BTH5) và danh sách đơn hàng (BTH4)."""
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


@app.delete("/api/reports/orders/{report_id}")
async def delete_order_report(
    report_id: int, authorization: str | None = Header(None)
):
    """Xóa báo cáo đơn hàng qua BTH5."""
    headers = _require_auth(authorization)
    async with httpx.AsyncClient(timeout=5.0) as client:
        res = await client.delete(
            f"{REPORT_URL}/reports/orders/{report_id}", headers=headers
        )
        if res.status_code != 200:
            _raise_upstream_error(res, "Lỗi xóa báo cáo đơn hàng")
        return res.json()


@app.delete("/api/reports/products/{report_id}")
async def delete_product_report(
    report_id: int, authorization: str | None = Header(None)
):
    """Xóa báo cáo sản phẩm qua BTH5."""
    headers = _require_auth(authorization)
    async with httpx.AsyncClient(timeout=5.0) as client:
        res = await client.delete(
            f"{REPORT_URL}/reports/products/{report_id}", headers=headers
        )
        if res.status_code != 200:
            _raise_upstream_error(res, "Lỗi xóa báo cáo sản phẩm")
        return res.json()
