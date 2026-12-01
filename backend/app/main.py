from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import hello
from app.api.routes import generate

app = FastAPI(title="Generator liczb losowych API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(hello.router)
app.include_router(generate.router)
