from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from decimal import Decimal
import httpx

import models, schemas
from database import engine, get_db
from auth import verify_token

# Tạo bảng trong DB riêng
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Reporting Service - Bài TH 5", version="1.0.0")

# Cấu hình URL của các service khác (Sửa lại cổng đúng với máy của bạn)
PRODUCT_SERVICE_URL = "http://localhost:8000/products"
ORDER_SERVICE_URL = "http://localhost:8001/orders"

# ==========================================
# 1. API BÁO CÁO ĐƠN HÀNG (ORDERS REPORTS)
# ==========================================

@app.get("/reports/orders", response_model=List[schemas.OrderReportResponse])
def get_all_order_reports(
    db: Session = Depends(get_db),
    token: str = Depends(verify_token)
):
    return db.query(models.OrderReport).all()


@app.get("/reports/orders/{id}", response_model=schemas.OrderReportResponse)
def get_order_report_by_id(
    id: int,
    db: Session = Depends(get_db),
    token: str = Depends(verify_token)
):
    report = db.query(models.OrderReport).filter(models.OrderReport.id == id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo đơn hàng")
    return report


@app.post("/reports/orders", response_model=schemas.OrderReportResponse, status_code=status.HTTP_201_CREATED)
async def create_order_report(
    payload: schemas.OrderReportCreate,
    db: Session = Depends(get_db),
    token: str = Depends(verify_token)
):
    headers = {"Authorization": token}
    
    async with httpx.AsyncClient() as client:
        # Bước 1: Gọi Order Service lấy chi tiết đơn hàng
        order_res = await client.get(f"{ORDER_SERVICE_URL}/{payload.order_id}", headers=headers)
        if order_res.status_code != 200:
            raise HTTPException(status_code=404, detail=f"Không tìm thấy đơn hàng ID={payload.order_id} từ Order Service")
        
        order_data = order_res.json()
        # Giả định JSON đơn hàng có danh sách items: [{"product_id": 1, "quantity": 2, "price": 50000}, ...]
        items = order_data.get("items", [])
        
        total_revenue = Decimal("0.00")
        total_cost = Decimal("0.00")

        # Bước 2: Lặp qua từng sản phẩm trong đơn, gọi Product Service lấy giá nhập
        for item in items:
            prod_id = item["product_id"]
            qty = Decimal(str(item["quantity"]))
            
            prod_res = await client.get(f"{PRODUCT_SERVICE_URL}/{prod_id}", headers=headers)
            if prod_res.status_code != 200:
                continue
            prod_data = prod_res.json()

            # Lấy giá bán từ item đơn hàng (hoặc giá hiện tại của sản phẩm)
            sell_price = Decimal(str(item.get("price", prod_data.get("price", 0))))
            # Lấy giá nhập (import_price hoặc cost_price tùy tên cột bên Product Service của bạn)
            import_price = Decimal(str(prod_data.get("import_price", prod_data.get("cost_price", 0))))

            total_revenue += qty * sell_price
            total_cost += qty * import_price

    total_profit = total_revenue - total_cost

    # Bước 3: Lưu vào DB riêng của Reporting Service
    new_report = models.OrderReport(
        order_id=payload.order_id,
        total_revenue=total_revenue,
        total_cost=total_cost,
        total_profit=total_profit
    )
    db.add(new_report)
    db.commit()
    db.refresh(new_report)
    return new_report


@app.delete("/reports/orders/{id}")
def delete_order_report(
    id: int,
    db: Session = Depends(get_db),
    token: str = Depends(verify_token)
):
    report = db.query(models.OrderReport).filter(models.OrderReport.id == id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo đơn hàng")
    db.delete(report)
    db.commit()
    return {"message": f"Đã xóa báo cáo đơn hàng ID={id}"}


# ==========================================
# 2. API BÁO CÁO SẢN PHẨM (PRODUCT REPORTS)
# ==========================================

@app.get("/reports/products", response_model=List[schemas.ProductReportResponse])
def get_all_product_reports(
    db: Session = Depends(get_db),
    token: str = Depends(verify_token)
):
    return db.query(models.ProductReport).all()


@app.get("/reports/products/{id}", response_model=schemas.ProductReportResponse)
def get_product_report_by_id(
    id: int,
    db: Session = Depends(get_db),
    token: str = Depends(verify_token)
):
    report = db.query(models.ProductReport).filter(models.ProductReport.id == id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo sản phẩm")
    return report


@app.post("/reports/products", response_model=schemas.ProductReportResponse, status_code=status.HTTP_201_CREATED)
async def create_product_report(
    payload: schemas.ProductReportCreate,
    db: Session = Depends(get_db),
    token: str = Depends(verify_token)
):
    headers = {"Authorization": token}

    async with httpx.AsyncClient() as client:
        # Bước 1: Lấy thông tin sản phẩm (giá bán, giá nhập, tồn kho) từ Product Service
        prod_res = await client.get(f"{PRODUCT_SERVICE_URL}/{payload.product_id}", headers=headers)
        if prod_res.status_code != 200:
            raise HTTPException(status_code=404, detail=f"Không tìm thấy sản phẩm ID={payload.product_id}")
        prod_data = prod_res.json()

        sell_price = Decimal(str(prod_data.get("price", 0)))
        import_price = Decimal(str(prod_data.get("import_price", prod_data.get("cost_price", 0))))
        stock_remaining = prod_data.get("stock", prod_data.get("quantity", 0))

        # Bước 2: Lấy danh sách đơn hàng từ Order Service để tính tổng số lượng đã bán
        orders_res = await client.get(ORDER_SERVICE_URL, headers=headers)
        if orders_res.status_code != 200:
            raise HTTPException(status_code=502, detail="Lỗi khi lấy dữ liệu từ Order Service")
        orders_data = orders_res.json()

        total_sold = 0
        for order in orders_data:
            # Nếu có truyền order_report_id, có thể lọc theo đúng đơn hàng đó nếu cần
            for item in order.get("items", []):
                if item.get("product_id") == payload.product_id:
                    total_sold += int(item.get("quantity", 0))

    revenue = Decimal(total_sold) * sell_price
    cost = Decimal(total_sold) * import_price
    profit = revenue - cost

    # Bước 3: Lưu vào DB riêng
    new_report = models.ProductReport(
        order_report_id=payload.order_report_id,
        product_id=payload.product_id,
        total_sold=total_sold,
        revenue=revenue,
        cost=cost,
        profit=profit
    )
    db.add(new_report)
    db.commit()
    db.refresh(new_report)

    # Gắn thêm thông tin tồn kho trả về cho client
    response_data = schemas.ProductReportResponse.model_validate(new_report)
    response_data.stock_remaining = stock_remaining
    return response_data


@app.delete("/reports/products/{id}")
def delete_product_report(
    id: int,
    db: Session = Depends(get_db),
    token: str = Depends(verify_token)
):
    report = db.query(models.ProductReport).filter(models.ProductReport.id == id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo sản phẩm")
    db.delete(report)
    db.commit()
    return {"message": f"Đã xóa báo cáo sản phẩm ID={id}"}