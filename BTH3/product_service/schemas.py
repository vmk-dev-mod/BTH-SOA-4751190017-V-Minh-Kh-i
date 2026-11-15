from pydantic import BaseModel
from typing import Optional
from datetime import datetime

# Structure dữ liệu chung cho sản phẩm
class ProductBase(BaseModel):
    name: str
    description: Optional[str] = None
    price: float
    quantity: int

# Schema cho request THÊM MỚI sản phẩm
class ProductCreate(ProductBase):
    pass

# Schema cho request CẬP NHẬT sản phẩm (tất cả trường là option)
class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    quantity: Optional[int] = None

# Schema cho RESPONSE trả về thông tin chi tiết
class ProductResponse(ProductBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True