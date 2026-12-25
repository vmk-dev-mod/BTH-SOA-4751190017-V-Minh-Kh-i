from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Cơ sở dữ liệu SQLite riêng của dịch vụ sản phẩm
SQLALCHEMY_DATABASE_URL = "sqlite:///./products.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """Cung cấp phiên làm việc CSDL cho mỗi yêu cầu."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
