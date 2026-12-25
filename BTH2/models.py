from sqlalchemy import Column, Integer, String
from database import Base


class User(Base):
    """Bảng người dùng theo phụ lục BTH2."""

    __tablename__ = "User"

    IdUser = Column(Integer, primary_key=True, index=True, autoincrement=True)
    UserName = Column(String(255), unique=True, nullable=False, index=True)
    Password = Column(String(255), nullable=False)
    Token = Column(String(255), nullable=True)
