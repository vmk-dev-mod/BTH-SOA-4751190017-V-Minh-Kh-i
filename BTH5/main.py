import os
from typing import List
import httpx
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

import models
import schemas
from auth import verify_token
from database import engine, get_db

# Khởi tạo bảng báo cáo trong CSDL riêng
models.Base.metadata.create_all(bind=engine)

PRODUCT_SERVICE_URL = os.getenv("PRODUCT_SERVICE_URL", "http://localhost:8001")
ORDER_SERVICE_URL = os.getenv("ORDER_SERVICE_URL", "http://localhost:8002")

app = FastAPI(
    title="BTH5 - Dịch vụ Báo cáo (Reporting)",
    description="Thống kê tồn kho, số lượng bán, doanh thu, chi phí và lợi nhuận",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== BÁO CÁO ĐƠN HÀNG (ORDERS REPORTS) ====================


@app.get("/reports/orders", response_model=List[schemas.OrderReportResponse])
def get_all_order_reports(
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    """Lấy danh sách tất cả báo cáo theo đơn hàng."""
    return db.query(models.OrderReport).all()


@app.get("/reports/orders/{id}", response_model=schemas.OrderReportResponse)
def get_order_report_by_id(
    id: int,
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    """Lấy chi tiết báo cáo của một đơn hàng theo ID báo cáo."""
    report = db.query(models.OrderReport).filter(models.OrderReport.id == id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo đơn hàng")
    return report


@app.post(
    "/reports/orders",
    response_model=schemas.OrderReportResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_order_report(
    payload: schemas.OrderReportCreate,
    db: Session = Depends(get_db),
    auth_header: str = Depends(verify_token),
):
    """Tạo báo cáo đơn hàng dựa trên dữ liệu từ BTH4 và BTH3."""
    headers = {"Authorization": auth_header}

    async with httpx.AsyncClient() as client:
        try:
            order_res = await client.get(
                f"{ORDER_SERVICE_URL}/orders/{payload.order_id}",
                headers=headers,
                timeout=5.0,
            )
        except httpx.RequestError:
            raise HTTPException(
                status_code=503,
                detail="Không thể kết nối tới dịch vụ đơn hàng BTH4 (cổng 8002)",
            )

        if order_res.status_code != 200:
            raise HTTPException(
                status_code=404,
                detail=f"Không tìm thấy đơn hàng ID {payload.order_id} từ BTH4",
            )

        order_data = order_res.json()
        items = order_data.get("items", [])
        total_revenue = 0.0
        total_cost = 0.0

        for item in items:
            qty = int(item.get("quantity", 0))
            sell_price = float(item.get("unit_price", 0))
            prod_id = item.get("product_id")

            import_price = 0.0
            try:
                prod_res = await client.get(
                    f"{PRODUCT_SERVICE_URL}/products/{prod_id}",
                    headers=headers,
                    timeout=5.0,
                )
                if prod_res.status_code == 200:
                    prod_data = prod_res.json()
                    import_price = float(prod_data.get("cost_price", 0.0))
            except httpx.RequestError:
                pass

            total_revenue += qty * sell_price
            total_cost += qty * import_price

    total_profit = total_revenue - total_cost

    # Nếu đơn hàng đã có báo cáo thì cập nhật lại để tránh trùng lặp
    existing_report = (
        db.query(models.OrderReport)
        .filter(models.OrderReport.order_id == payload.order_id)
        .first()
    )
    if existing_report:
        existing_report.total_revenue = round(total_revenue, 2)
        existing_report.total_cost = round(total_cost, 2)
        existing_report.total_profit = round(total_profit, 2)
        db.commit()
        db.refresh(existing_report)
        return existing_report

    new_report = models.OrderReport(
        order_id=payload.order_id,
        total_revenue=round(total_revenue, 2),
        total_cost=round(total_cost, 2),
        total_profit=round(total_profit, 2),
    )
    db.add(new_report)
    db.commit()
    db.refresh(new_report)
    return new_report


@app.delete("/reports/orders/{id}", status_code=status.HTTP_200_OK)
def delete_order_report(
    id: int,
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    """Xóa báo cáo đơn hàng theo ID."""
    report = db.query(models.OrderReport).filter(models.OrderReport.id == id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo đơn hàng")
    db.delete(report)
    db.commit()
    return {"message": f"Đã xóa báo cáo đơn hàng ID {id}"}


# ==================== BÁO CÁO SẢN PHẨM (PRODUCT REPORTS) ====================


@app.get("/reports/products", response_model=List[schemas.ProductReportResponse])
def get_all_product_reports(
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    """Lấy danh sách tất cả báo cáo theo sản phẩm."""
    return db.query(models.ProductReport).all()


@app.get("/reports/products/{id}", response_model=schemas.ProductReportResponse)
def get_product_report_by_id(
    id: int,
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    """Lấy chi tiết báo cáo của một sản phẩm theo ID báo cáo."""
    report = db.query(models.ProductReport).filter(models.ProductReport.id == id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo sản phẩm")
    return report


@app.post(
    "/reports/products",
    response_model=schemas.ProductReportResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_product_report(
    payload: schemas.ProductReportCreate,
    db: Session = Depends(get_db),
    auth_header: str = Depends(verify_token),
):
    """Tạo báo cáo sản phẩm từ BTH3 + BTH4 hoặc từ số liệu truyền trực tiếp."""
    headers = {"Authorization": auth_header}
    stock_remaining = None

    async with httpx.AsyncClient() as client:
        # Lấy thông tin tồn kho và giá gốc/giá bán từ BTH3
        prod_data = {}
        try:
            prod_res = await client.get(
                f"{PRODUCT_SERVICE_URL}/products/{payload.product_id}",
                headers=headers,
                timeout=5.0,
            )
            if prod_res.status_code == 200:
                prod_data = prod_res.json()
                stock_remaining = prod_data.get("quantity")
        except httpx.RequestError:
            if payload.total_sold is None:
                raise HTTPException(
                    status_code=503,
                    detail="Không thể kết nối tới dịch vụ sản phẩm BTH3 (cổng 8001)",
                )

        if (
            payload.total_sold is not None
            and payload.revenue is not None
            and payload.cost is not None
        ):
            total_sold = payload.total_sold
            revenue = float(payload.revenue)
            cost = float(payload.cost)
        else:
            if not prod_data:
                raise HTTPException(
                    status_code=404,
                    detail=f"Không tìm thấy sản phẩm ID {payload.product_id} từ BTH3",
                )

            sell_price = float(prod_data.get("price", 0.0))
            import_price = float(prod_data.get("cost_price", 0.0))

            try:
                orders_res = await client.get(
                    f"{ORDER_SERVICE_URL}/orders",
                    headers=headers,
                    timeout=5.0,
                )
            except httpx.RequestError:
                raise HTTPException(
                    status_code=503,
                    detail="Không thể kết nối tới dịch vụ đơn hàng BTH4 (cổng 8002)",
                )

            if orders_res.status_code != 200:
                raise HTTPException(
                    status_code=502, detail="Lỗi khi lấy danh sách đơn hàng từ BTH4"
                )

            total_sold = 0
            for order in orders_res.json():
                if order.get("status") == "cancelled":
                    continue
                for item in order.get("items", []):
                    if item.get("product_id") == payload.product_id:
                        total_sold += int(item.get("quantity", 0))

            revenue = total_sold * sell_price
            cost = total_sold * import_price

    profit = revenue - cost

    new_report = models.ProductReport(
        order_report_id=payload.order_report_id,
        product_id=payload.product_id,
        total_sold=total_sold,
        revenue=round(revenue, 2),
        cost=round(cost, 2),
        profit=round(profit, 2),
    )
    db.add(new_report)
    db.commit()
    db.refresh(new_report)

    res = schemas.ProductReportResponse.model_validate(new_report)
    res.stock_remaining = stock_remaining
    return res


@app.delete("/reports/products/{id}", status_code=status.HTTP_200_OK)
def delete_product_report(
    id: int,
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    """Xóa báo cáo sản phẩm theo ID."""
    report = db.query(models.ProductReport).filter(models.ProductReport.id == id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo sản phẩm")
    db.delete(report)
    db.commit()
    return {"message": f"Đã xóa báo cáo sản phẩm ID {id}"}
