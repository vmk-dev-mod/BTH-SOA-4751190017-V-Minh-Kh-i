from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ProductBase(BaseModel):
    """Thông tin cơ bản của sản phẩm."""

    name: str
    description: Optional[str] = None
    price: float = Field(gt=0)
    cost_price: float = Field(default=0.0, ge=0)
    quantity: int = Field(default=0, ge=0)


class ProductCreate(ProductBase):
    """Dữ liệu tạo mới sản phẩm."""

    pass


class ProductUpdate(BaseModel):
    """Dữ liệu cập nhật sản phẩm (chỉ cập nhật trường được gửi)."""

    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = Field(default=None, gt=0)
    cost_price: Optional[float] = Field(default=None, ge=0)
    quantity: Optional[int] = Field(default=None, ge=0)


class ProductResponse(ProductBase):
    """Dữ liệu sản phẩm trả về cho client."""

    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
