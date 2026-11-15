import httpx
from typing import List
from fastapi import FastAPI, Depends, HTTPException, Header, status
from sqlalchemy.orm import Session

import models, schemas
from database import engine, get_db

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Order Management Service")

PRODUCT_SERVICE_URL = "http://localhost:8001"  # Cổng của dịch vụ quản lý sản phẩm
AUTH_SERVICE_URL = "http://localhost:8000"     # Cổng của dịch vụ xác thực (Bài 2)

# --- Middleware / Helper Xác thực & Kiểm tra tồn kho ---
async def verify_token(authorization: Optional[str] = Header(None)):
    """Xác thực người dùng qua Dịch vụ Auth (Bài 2)"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Thiếu Authorization Header")
    
    async with httpx.AsyncClient() as client:
        try:
            res = await client.get(f"{AUTH_SERVICE_URL}/verify", headers={"Authorization": authorization})
            if res.status_code != 200:
                raise HTTPException(status_code=401, detail="Token không hợp lệ hoặc đã hết hạn")
        except httpx.RequestError:
            raise HTTPException(status_code=503, detail="Không thể kết nối đến dịch vụ xác thực")

async def check_product_stock(product_id: int, quantity: int):
    """Kiểm tra số lượng tồn kho từ dịch vụ Quản lý sản phẩm"""
    async with httpx.AsyncClient() as client:
        try:
            res = await client.get(f"{PRODUCT_SERVICE_URL}/products/{product_id}")
            if res.status_code != 200:
                raise HTTPException(status_code=404, detail=f"Sản phẩm ID {product_id} không tồn tại")
            
            product_data = res.json()
            if product_data.get("stock", 0) < quantity:
                raise HTTPException(status_code=400, detail=f"Sản phẩm {product_id} không đủ số lượng trong kho")
        except httpx.RequestError:
            # Cho phép bỏ qua nếu đang chạy mock/chưa bật Product Service trong môi trường lab
            pass


# ==================== RESTful API Orders ====================

@app.get("/orders", response_model=List[schemas.OrderResponse])
def get_orders(db: Session = Depends(get_db)):
    """Lấy danh sách tất cả các đơn hàng"""
    return db.query(models.Order).all()


@app.get("/orders/{id}", response_model=schemas.OrderResponse)
def get_order(id: int, db: Session = Depends(get_db)):
    """Lấy thông tin chi tiết một đơn hàng"""
    order = db.query(models.Order).filter(models.Order.id == id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")
    return order


@app.post("/orders", response_model=schemas.OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(order: schemas.OrderCreate, db: Session = Depends(get_db)):
    """Tạo đơn hàng mới"""
    db_order = models.Order(
        customer_name=order.customer_name,
        customer_email=order.customer_email,
        status="pending",
        total_amount=0.0
    )
    db.add(db_order)
    db.commit()
    db.refresh(db_order)
    return db_order


@app.put("/orders/{id}", response_model=schemas.OrderResponse)
def update_order_status(id: int, status_update: schemas.OrderStatusUpdate, db: Session = Depends(get_db)):
    """Cập nhật trạng thái đơn hàng (pending, completed, cancelled)"""
    order = db.query(models.Order).filter(models.Order.id == id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")
    
    order.status = status_update.status
    db.commit()
    db.refresh(order)
    return order


@app.delete("/orders/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_order(id: int, db: Session = Depends(get_db)):
    """Xóa một đơn hàng"""
    order = db.query(models.Order).filter(models.Order.id == id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")
    
    db.delete(order)
    db.commit()
    return None


# ==================== RESTful API Order Items ====================

@app.get("/order_items", response_model=List[schemas.OrderItemResponse])
def get_order_items(db: Session = Depends(get_db)):
    """Lấy danh sách tất cả các mặt hàng trong các đơn hàng"""
    return db.query(models.OrderItem).all()


@app.get("/order_items/{id}", response_model=schemas.OrderItemResponse)
def get_order_item(id: int, db: Session = Depends(get_db)):
    """Lấy thông tin chi tiết một mặt hàng"""
    item = db.query(models.OrderItem).filter(models.OrderItem.id == id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy mặt hàng")
    return item


@app.post("/order_items", response_model=schemas.OrderItemResponse, status_code=status.HTTP_201_CREATED)
async def create_order_item(item: schemas.OrderItemCreate, db: Session = Depends(get_db)):
    """Tạo mặt hàng mới (Kiểm tra tồn kho trước khi tạo)"""
    # 1. Kiểm tra đơn hàng tồn tại
    order = db.query(models.Order).filter(models.Order.id == item.order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Đơn hàng không tồn tại")
    
    # 2. Kiểm tra tồn kho từ Product Service
    await check_product_stock(item.product_id, item.quantity)
    
    # 3. Tính toán total_price
    total_price = item.quantity * item.unit_price
    
    db_item = models.OrderItem(
        order_id=item.order_id,
        product_id=item.product_id,
        product_name=item.product_name,
        quantity=item.quantity,
        unit_price=item.unit_price,
        total_price=total_price
    )
    db.add(db_item)
    
    # Cập nhật tổng tiền đơn hàng (total_amount)
    order.total_amount += total_price
    
    db.commit()
    db.refresh(db_item)
    return db_item


@app.put("/order_items/{id}", response_model=schemas.OrderItemResponse)
def update_order_item(id: int, item_update: schemas.OrderItemUpdate, db: Session = Depends(get_db)):
    """Cập nhật mặt hàng trong đơn hàng"""
    item = db.query(models.OrderItem).filter(models.OrderItem.id == id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy mặt hàng")
    
    old_total_price = item.total_price
    
    if item_update.quantity is not None:
        item.quantity = item_update.quantity
    if item_update.unit_price is not None:
        item.unit_price = item_update.unit_price
        
    item.total_price = item.quantity * item.unit_price
    
    # Cập nhật lại tổng tiền đơn hàng tương ứng
    order = db.query(models.Order).filter(models.Order.id == item.order_id).first()
    if order:
        order.total_amount = order.total_amount - old_total_price + item.total_price
        
    db.commit()
    db.refresh(item)
    return item


@app.delete("/order_items/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_order_item(id: int, db: Session = Depends(get_db)):
    """Xóa một mặt hàng khỏi đơn hàng"""
    item = db.query(models.OrderItem).filter(models.OrderItem.id == id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy mặt hàng")
    
    order = db.query(models.Order).filter(models.Order.id == item.order_id).first()
    if order:
        order.total_amount -= item.total_price
        
    db.delete(item)
    db.commit()
    return None