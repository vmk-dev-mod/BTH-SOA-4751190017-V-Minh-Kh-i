from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class OrderItemBase(BaseModel):
    """Thông tin cơ bản của mặt hàng trong đơn."""

    order_id: int
    product_id: int
    product_name: Optional[str] = None
    quantity: int = Field(gt=0)
    unit_price: float = Field(gt=0)


class OrderItemCreate(OrderItemBase):
    """Dữ liệu thêm mặt hàng mới vào đơn."""

    pass


class OrderItemUpdate(BaseModel):
    """Dữ liệu cập nhật mặt hàng trong đơn."""

    quantity: Optional[int] = Field(default=None, gt=0)
    unit_price: Optional[float] = Field(default=None, gt=0)


class OrderItemResponse(BaseModel):
    """Dữ liệu chi tiết mặt hàng trả về."""

    id: int
    order_id: int
    product_id: int
    product_name: str
    quantity: int
    unit_price: float
    total_price: float

    class Config:
        from_attributes = True


class OrderItemInline(BaseModel):
    """Mặt hàng truyền kèm khi tạo đơn hàng."""

    product_id: int
    product_name: Optional[str] = None
    quantity: int = Field(gt=0)
    unit_price: Optional[float] = Field(default=None, gt=0)


class OrderCreate(BaseModel):
    """Dữ liệu tạo đơn hàng mới (có thể kèm danh sách mặt hàng)."""

    customer_name: str
    customer_email: str
    items: Optional[List[OrderItemInline]] = None


class OrderStatusUpdate(BaseModel):
    """Dữ liệu cập nhật trạng thái đơn hàng."""

    status: Literal["pending", "completed", "cancelled"]


class OrderResponse(BaseModel):
    """Dữ liệu đơn hàng trả về kèm danh sách mặt hàng."""

    id: int
    customer_name: str
    customer_email: str
    total_amount: float
    status: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    items: List[OrderItemResponse] = []

    class Config:
        from_attributes = True
