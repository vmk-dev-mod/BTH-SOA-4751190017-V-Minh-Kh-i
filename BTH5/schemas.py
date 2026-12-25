from typing import Optional
from pydantic import BaseModel, Field


class OrderReportCreate(BaseModel):
    """Dữ liệu yêu cầu tạo báo cáo đơn hàng."""

    order_id: int


class OrderReportResponse(BaseModel):
    """Dữ liệu báo cáo đơn hàng trả về."""

    id: int
    order_id: int
    total_revenue: float
    total_cost: float
    total_profit: float

    class Config:
        from_attributes = True


class ProductReportCreate(BaseModel):
    """Dữ liệu yêu cầu tạo báo cáo sản phẩm (tự tính từ dịch vụ hoặc truyền trực tiếp)."""

    product_id: int
    order_report_id: Optional[int] = None
    total_sold: Optional[int] = Field(default=None, ge=0)
    revenue: Optional[float] = Field(default=None, ge=0)
    cost: Optional[float] = Field(default=None, ge=0)


class ProductReportResponse(BaseModel):
    """Dữ liệu báo cáo sản phẩm trả về."""

    id: int
    order_report_id: Optional[int] = None
    product_id: int
    total_sold: int
    revenue: float
    cost: float
    profit: float
    stock_remaining: Optional[int] = None

    class Config:
        from_attributes = True
