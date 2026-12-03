from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StrictInt

from bonuses.orders import OrderServiceError
from bonuses.rules import BonusError
from bonuses.service import BonusService


class OrderRequest(BaseModel):
    userId: str = Field(min_length=1)
    orderId: str = Field(min_length=1)
    operationId: str = Field(min_length=1)


class SpendRequest(OrderRequest):
    amount: StrictInt


def create_app(service: BonusService) -> FastAPI:
    app = FastAPI(title="Bonus Program")

    @app.exception_handler(BonusError)
    def bonus_error(request: Request, error: BonusError) -> JSONResponse:
        code = str(error)
        status = 409 if code == "operation_conflict" else 400
        return JSONResponse(status_code=status, content={"detail": code})

    @app.exception_handler(OrderServiceError)
    def order_error(request: Request, error: OrderServiceError) -> JSONResponse:
        return JSONResponse(status_code=502, content={"detail": str(error)})

    @app.get("/users/{user_id}/balance")
    def get_balance(user_id: str) -> dict[str, int]:
        return {"balance": service.balance(user_id)}

    @app.post("/bonuses/earn")
    def earn(data: OrderRequest) -> dict[str, int]:
        return {"balance": service.earn(data.userId, data.orderId, data.operationId)}

    @app.post("/bonuses/spend")
    def spend(data: SpendRequest) -> dict[str, int]:
        balance = service.spend(data.userId, data.orderId, data.operationId, data.amount)
        return {"balance": balance}

    @app.post("/bonuses/refund")
    def refund(data: OrderRequest) -> dict[str, int]:
        return {"balance": service.refund(data.userId, data.orderId, data.operationId)}

    return app
