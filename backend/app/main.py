from fastapi import FastAPI

from app.api.routes import hello
from app.api.routes import generate

app = FastAPI(title="Generator liczb losowych API")

app.include_router(hello.router)
app.include_router(generate.router)
