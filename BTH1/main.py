from fastapi import FastAPI

# Khởi tạo ứng dụng FastAPI cho Bài Thực Hành 1
app = FastAPI(
    title="BTH1 - Dịch vụ Hello World",
    description="Dịch vụ RESTful API đầu tiên với FastAPI",
    version="1.0.0",
)


@app.get("/")
def hello_world():
    """Trả về thông điệp Hello World."""
    return {"message": "Hello World"}
