from pydantic import BaseModel
from typing import Optional
from decimal import Decimal

class OrderReportCreate(BaseModel):
    order_id: int

class OrderReportResponse(BaseModel):
    id: int
    order_id: int
    total_revenue: Decimal
    total_cost: Decimal
    total_profit: Decimal

    class Config:
        from_attributes = True

class ProductReportCreate(BaseModel):
    product_id: int
    order_report_id: Optional[int] = None

class ProductReportResponse(BaseModel):
    id: int
    order_report_id: Optional[int]
    product_id: int
    total_sold: int
    revenue: Decimal
    cost: Decimal
    profit: Decimal
    stock_remaining: Optional[int] = None # Bổ sung hiển thị tồn kho từ Product Service

    class Config:
        from_attributes = True