from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, EmailStr, Field

Amount = Field(gt=0, max_digits=18, decimal_places=2)


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class WalletOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    balance: Decimal


class TransferIn(BaseModel):
    receiver_wallet_id: int
    amount: Decimal = Amount
    idempotency_key: str = Field(min_length=8, max_length=64)


class DepositIn(BaseModel):
    wallet_id: int
    amount: Decimal = Amount
    idempotency_key: str = Field(min_length=8, max_length=64)


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sender_wallet_id: int | None
    receiver_wallet_id: int
    amount: Decimal
    created_at: datetime
