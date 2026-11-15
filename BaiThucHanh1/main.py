from fastapi import FastAPI

app = FastAPI(title="Bài Thực Hành 1 - FastAPI")

@app.get("/")
def read_root():
    return {"message": "Hello World"}

