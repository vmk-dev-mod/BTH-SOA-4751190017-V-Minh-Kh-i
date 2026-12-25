from sqlalchemy import Column, Float, ForeignKey, Integer
from sqlalchemy.orm import relationship
from database import Base


class OrderReport(Base):
    """Bảng báo cáo đơn hàng (orders_reports) theo phụ lục BTH5."""

    __tablename__ = "orders_reports"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    order_id = Column(Integer, nullable=False, index=True)
    total_revenue = Column(Float, nullable=False, default=0.0)
    total_cost = Column(Float, nullable=False, default=0.0)
    total_profit = Column(Float, nullable=False, default=0.0)

    product_reports = relationship(
        "ProductReport", back_populates="order_report", cascade="all, delete-orphan"
    )


class ProductReport(Base):
    """Bảng báo cáo sản phẩm (product_reports) theo phụ lục BTH5."""

    __tablename__ = "product_reports"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    order_report_id = Column(Integer, ForeignKey("orders_reports.id"), nullable=True)
    product_id = Column(Integer, nullable=False, index=True)
    total_sold = Column(Integer, nullable=False, default=0)
    revenue = Column(Float, nullable=False, default=0.0)
    cost = Column(Float, nullable=False, default=0.0)
    profit = Column(Float, nullable=False, default=0.0)

    order_report = relationship("OrderReport", back_populates="product_reports")
