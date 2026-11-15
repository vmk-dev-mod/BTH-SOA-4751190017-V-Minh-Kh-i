from sqlalchemy import Column, Integer, String, Text, Float, DateTime
from sqlalchemy.sql import func
from database import Base

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True) # ID duy nhất
    name = Column(String(255), nullable=False)                            # Tên sản phẩm
    description = Column(Text, nullable=True)                              # Mô tả
    price = Column(Float, nullable=False)                                  # Giá sản phẩm
    quantity = Column(Integer, default=0)                                  # Số lượng kho
    created_at = Column(DateTime(timezone=True), server_default=func.now()) # Ngày tạo
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now()) # Ngày cập nhật