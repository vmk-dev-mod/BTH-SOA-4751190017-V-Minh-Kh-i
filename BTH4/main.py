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

# Khởi tạo bảng orders và order_items trong CSDL riêng
models.Base.metadata.create_all(bind=engine)

PRODUCT_SERVICE_URL = os.getenv("PRODUCT_SERVICE_URL", "http://localhost:8001")

app = FastAPI(
    title="BTH4 - Dịch vụ Quản lý Đơn hàng",
    description="RESTful API quản lý đơn hàng và chi tiết đơn hàng, kiểm tra tồn kho từ BTH3",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def check_product_stock(product_id: int, quantity: int, auth_header: str) -> dict:
    """Kiểm tra sản phẩm tồn tại và đủ số lượng tồn kho từ BTH3."""
    async with httpx.AsyncClient() as client:
        try:
            res = await client.get(
                f"{PRODUCT_SERVICE_URL}/products/{product_id}",
                headers={"Authorization": auth_header},
                timeout=5.0,
            )
        except httpx.RequestError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Không thể kết nối tới dịch vụ sản phẩm BTH3 (cổng 8001)",
            )

        if res.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Sản phẩm ID {product_id} không tồn tại bên BTH3",
            )

        product_data = res.json()
        stock = product_data.get("quantity", 0)
        if stock < quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Sản phẩm '{product_data.get('name')}' chỉ còn {stock} trong kho",
            )
        return product_data


# ==================== API ĐƠN HÀNG (ORDERS) ====================


@app.get("/orders", response_model=List[schemas.OrderResponse])
def get_orders(db: Session = Depends(get_db), _: str = Depends(verify_token)):
    """Lấy danh sách tất cả các đơn hàng."""
    return db.query(models.Order).all()


@app.get("/orders/{id}", response_model=schemas.OrderResponse)
def get_order(id: int, db: Session = Depends(get_db), _: str = Depends(verify_token)):
    """Lấy thông tin chi tiết một đơn hàng."""
    order = db.query(models.Order).filter(models.Order.id == id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")
    return order


@app.post("/orders", response_model=schemas.OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    order: schemas.OrderCreate,
    db: Session = Depends(get_db),
    auth_header: str = Depends(verify_token),
):
    """Tạo đơn hàng mới (hỗ trợ tạo kèm danh sách mặt hàng và kiểm tra tồn kho)."""
    db_order = models.Order(
        customer_name=order.customer_name,
        customer_email=order.customer_email,
        status="pending",
        total_amount=0.0,
    )
    db.add(db_order)
    db.flush()

    total_amount = 0.0
    if order.items:
        for item in order.items:
            product_data = await check_product_stock(
                item.product_id, item.quantity, auth_header
            )
            unit_price = item.unit_price or float(product_data.get("price", 0.0))
            product_name = item.product_name or product_data.get(
                "name", f"SP #{item.product_id}"
            )
            total_price = item.quantity * unit_price
            db_item = models.OrderItem(
                order_id=db_order.id,
                product_id=item.product_id,
                product_name=product_name,
                quantity=item.quantity,
                unit_price=unit_price,
                total_price=total_price,
            )
            db.add(db_item)
            total_amount += total_price

    db_order.total_amount = total_amount
    db.commit()
    db.refresh(db_order)
    return db_order


@app.put("/orders/{id}", response_model=schemas.OrderResponse)
def update_order_status(
    id: int,
    status_update: schemas.OrderStatusUpdate,
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    """Cập nhật trạng thái đơn hàng (pending, completed, cancelled)."""
    order = db.query(models.Order).filter(models.Order.id == id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")

    if order.status == "cancelled" and status_update.status == "completed":
        raise HTTPException(
            status_code=400, detail="Không thể hoàn tất đơn hàng đã hủy"
        )

    order.status = status_update.status
    db.commit()
    db.refresh(order)
    return order


@app.delete("/orders/{id}", status_code=status.HTTP_200_OK)
def delete_order(id: int, db: Session = Depends(get_db), _: str = Depends(verify_token)):
    """Xóa một đơn hàng."""
    order = db.query(models.Order).filter(models.Order.id == id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")

    db.delete(order)
    db.commit()
    return {"message": f"Đã xóa đơn hàng ID {id}"}


# ==================== API CHI TIẾT ĐƠN HÀNG (ORDER ITEMS) ====================


@app.get("/order_items", response_model=List[schemas.OrderItemResponse])
def get_order_items(db: Session = Depends(get_db), _: str = Depends(verify_token)):
    """Lấy danh sách tất cả mặt hàng trong các đơn hàng."""
    return db.query(models.OrderItem).all()


@app.get("/order_items/{id}", response_model=schemas.OrderItemResponse)
def get_order_item(
    id: int, db: Session = Depends(get_db), _: str = Depends(verify_token)
):
    """Lấy thông tin chi tiết một mặt hàng."""
    item = db.query(models.OrderItem).filter(models.OrderItem.id == id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy mặt hàng")
    return item


@app.post(
    "/order_items",
    response_model=schemas.OrderItemResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_order_item(
    item: schemas.OrderItemCreate,
    db: Session = Depends(get_db),
    auth_header: str = Depends(verify_token),
):
    """Thêm mặt hàng vào đơn hàng sau khi kiểm tra tồn kho ở BTH3."""
    order = db.query(models.Order).filter(models.Order.id == item.order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Đơn hàng không tồn tại")
    if order.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="Chỉ có thể thêm mặt hàng vào đơn đang ở trạng thái chờ (pending)",
        )

    product_data = await check_product_stock(item.product_id, item.quantity, auth_header)
    product_name = item.product_name or product_data.get("name", f"SP #{item.product_id}")
    total_price = item.quantity * item.unit_price

    db_item = models.OrderItem(
        order_id=item.order_id,
        product_id=item.product_id,
        product_name=product_name,
        quantity=item.quantity,
        unit_price=item.unit_price,
        total_price=total_price,
    )
    db.add(db_item)
    order.total_amount += total_price

    db.commit()
    db.refresh(db_item)
    return db_item


@app.put("/order_items/{id}", response_model=schemas.OrderItemResponse)
async def update_order_item(
    id: int,
    item_update: schemas.OrderItemUpdate,
    db: Session = Depends(get_db),
    auth_header: str = Depends(verify_token),
):
    """Cập nhật số lượng hoặc đơn giá mặt hàng trong đơn."""
    item = db.query(models.OrderItem).filter(models.OrderItem.id == id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy mặt hàng")

    if item_update.quantity is not None:
        await check_product_stock(item.product_id, item_update.quantity, auth_header)
        item.quantity = item_update.quantity

    if item_update.unit_price is not None:
        item.unit_price = item_update.unit_price

    old_total = item.total_price
    item.total_price = item.quantity * item.unit_price

    order = db.query(models.Order).filter(models.Order.id == item.order_id).first()
    if order:
        order.total_amount = order.total_amount - old_total + item.total_price

    db.commit()
    db.refresh(item)
    return item


@app.delete("/order_items/{id}", status_code=status.HTTP_200_OK)
def delete_order_item(
    id: int, db: Session = Depends(get_db), _: str = Depends(verify_token)
):
    """Xóa một mặt hàng khỏi đơn hàng."""
    item = db.query(models.OrderItem).filter(models.OrderItem.id == id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy mặt hàng")

    order = db.query(models.Order).filter(models.Order.id == item.order_id).first()
    if order:
        order.total_amount = max(0.0, order.total_amount - item.total_price)

    db.delete(item)
    db.commit()
    return {"message": f"Đã xóa mặt hàng ID {id}"}
