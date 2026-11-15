from pydantic import BaseModel, EmailStr
from typing import List, Optional
from datetime import datetime

# --- OrderItem Schemas ---
class OrderItemBase(BaseModel):
    product_id: int
    product_name: str
    quantity: int
    unit_price: float

class OrderItemCreate(OrderItemBase):
    order_id: int

class OrderItemUpdate(BaseModel):
    quantity: Optional[int] = None
    unit_price: Optional[float] = None

class OrderItemResponse(OrderItemBase):
    id: int
    order_id: int
    total_price: float

    class Config:
        from_attributes = True


# --- Order Schemas ---
class OrderBase(BaseModel):
    customer_name: str
    customer_email: str

class OrderCreate(OrderBase):
    pass

class OrderStatusUpdate(BaseModel):
    status: str  # pending, completed, cancelled

class OrderResponse(OrderBase):
    id: int
    total_amount: float
    status: str
    created_at: datetime
    updated_at: datetime
    items: List[OrderItemResponse] = []

    class Config:
        from_attributes = True