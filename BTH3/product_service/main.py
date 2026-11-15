from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

import models, schemas
from database import engine, get_db

# Khởi tạo các bảng trong Database
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Product Management Service")

# 1. GET /products - Lấy danh sách tất cả các sản phẩm
@app.get("/products", response_model=List[schemas.ProductResponse])
def get_all_products(db: Session = Depends(get_db)):
    products = db.query(models.Product).all()
    return products

# 2. GET /products/{id} - Lấy thông tin chi tiết một sản phẩm[cite: 1]
@app.get("/products/{id}", response_model=schemas.ProductResponse)
def get_product_by_id(id: int, db: Session = Depends(get_db)):
    product = db.query(models.Product).filter(models.Product.id == id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail=f"Sản phẩm với ID {id} không tồn tại"
        )
    return product

# 3. POST /products - Thêm một sản phẩm mới[cite: 1]
@app.post("/products", response_model=schemas.ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(product: schemas.ProductCreate, db: Session = Depends(get_db)):
    db_product = models.Product(**product.dict())
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product

# 4. PUT /products/{id} - Cập nhật thông tin sản phẩm[cite: 1]
@app.put("/products/{id}", response_model=schemas.ProductResponse)
def update_product(id: int, product_update: schemas.ProductUpdate, db: Session = Depends(get_db)):
    query = db.query(models.Product).filter(models.Product.id == id)
    db_product = query.first()

    if not db_product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail=f"Sản phẩm với ID {id} không tồn tại"
        )

    # Cập nhật các trường có dữ liệu gửi lên
    update_data = product_update.dict(exclude_unset=True)
    query.filter(models.Product.id == id).update(update_data, synchronize_session=False)
    db.commit()
    db.refresh(db_product)
    return db_product

# 5. DELETE /products/{id} - Xóa một sản phẩm[cite: 1]
@app.delete("/products/{id}", status_code=status.HTTP_200_OK)
def delete_product(id: int, db: Session = Depends(get_db)):
    product = db.query(models.Product).filter(models.Product.id == id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail=f"Sản phẩm với ID {id} không tồn tại"
        )
    
    db.delete(product)
    db.commit()
    return {"message": f"Xóa thành công sản phẩm có ID {id}"}