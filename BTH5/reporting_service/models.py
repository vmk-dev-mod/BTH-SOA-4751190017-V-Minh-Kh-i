from sqlalchemy import Column, Integer, Numeric, ForeignKey
from database import Base

class OrderReport(Base):
    __tablename__ = "orders_reports"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    order_id = Column(Integer, nullable=False)
    total_revenue = Column(Numeric(10, 2), default=0.00)
    total_cost = Column(Numeric(10, 2), default=0.00)
    total_profit = Column(Numeric(10, 2), default=0.00)


class ProductReport(Base):
    __tablename__ = "product_reports"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    order_report_id = Column(Integer, ForeignKey("orders_reports.id"), nullable=True)
    product_id = Column(Integer, nullable=False)
    total_sold = Column(Integer, default=0)
    revenue = Column(Numeric(10, 2), default=0.00)
    cost = Column(Numeric(10, 2), default=0.00)
    profit = Column(Numeric(10, 2), default=0.00)   