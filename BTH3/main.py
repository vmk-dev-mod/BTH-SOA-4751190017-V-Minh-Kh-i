from typing import List
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

import models
import schemas
from auth import verify_token
from database import SessionLocal, engine, get_db

# Tạo bảng products trong cơ sở dữ liệu riêng
models.Base.metadata.create_all(bind=engine)


def seed_sample_products():
    """Tạo dữ liệu sản phẩm mẫu nếu bảng products còn trống."""
    db = SessionLocal()
    try:
        if db.query(models.Product).count() == 0:
            samples = [
                models.Product(
                    name="Laptop Dell XPS 13",
                    description="Laptop mỏng nhẹ hiệu năng cao",
                    price=25000000,
                    cost_price=21000000,
                    quantity=15,
                ),
                models.Product(
                    name="Chuột Logitech MX Master 3S",
                    description="Chuột không dây văn phòng cao cấp",
                    price=2400000,
                    cost_price=1800000,
                    quantity=40,
                ),
                models.Product(
                    name="Bàn phím cơ Keychron K2",
                    description="Bàn phím cơ không dây 75%",
                    price=1950000,
                    cost_price=1400000,
                    quantity=25,
                ),
            ]
            db.add_all(samples)
            db.commit()
    finally:
        db.close()


seed_sample_products()

app = FastAPI(
    title="BTH3 - Dịch vụ Quản lý Sản phẩm",
    description="RESTful API quản lý sản phẩm, xác thực qua BTH2",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/products", response_model=List[schemas.ProductResponse])
def get_all_products(
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    """Lấy danh sách tất cả sản phẩm."""
    return db.query(models.Product).all()


@app.get("/products/{id}", response_model=schemas.ProductResponse)
def get_product_by_id(
    id: int,
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    """Lấy thông tin chi tiết một sản phẩm theo ID."""
    product = db.query(models.Product).filter(models.Product.id == id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy sản phẩm có ID {id}",
        )
    return product


@app.post(
    "/products",
    response_model=schemas.ProductResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_product(
    product: schemas.ProductCreate,
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    """Thêm một sản phẩm mới."""
    db_product = models.Product(**product.model_dump())
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product


@app.put("/products/{id}", response_model=schemas.ProductResponse)
def update_product(
    id: int,
    product_update: schemas.ProductUpdate,
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    """Cập nhật thông tin hoặc số lượng tồn kho của sản phẩm."""
    db_product = db.query(models.Product).filter(models.Product.id == id).first()
    if not db_product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy sản phẩm có ID {id}",
        )

    update_data = product_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_product, field, value)

    db.commit()
    db.refresh(db_product)
    return db_product


@app.delete("/products/{id}", status_code=status.HTTP_200_OK)
def delete_product(
    id: int,
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    """Xóa một sản phẩm theo ID."""
    product = db.query(models.Product).filter(models.Product.id == id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy sản phẩm có ID {id}",
        )
    db.delete(product)
    db.commit()
    return {"message": f"Đã xóa sản phẩm ID {id}"}
