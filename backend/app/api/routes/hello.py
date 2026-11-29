from fastapi import APIRouter

router = APIRouter()


@router.get("/helloworld")
def hello_world() -> str:
    return "Hello, World!"
