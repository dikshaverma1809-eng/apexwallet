from datetime import datetime
from decimal import Decimal
from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column
from .database import Base


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(10), default="user")


class Wallet(Base):
    __tablename__ = "wallets"
    # The database itself refuses a negative balance
    __table_args__ = (CheckConstraint("balance >= 0", name="ck_balance_non_negative"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    balance: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0.00"))


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_amount_positive"),
        UniqueConstraint("initiated_by", "idempotency_key", name="uq_idempotency"),
        Index("ix_tx_sender_time", "sender_wallet_id", "created_at"),
        Index("ix_tx_receiver_time", "receiver_wallet_id", "created_at"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    sender_wallet_id: Mapped[int | None] = mapped_column(ForeignKey("wallets.id"))  # NULL = deposit
    receiver_wallet_id: Mapped[int] = mapped_column(ForeignKey("wallets.id"))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    initiated_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    idempotency_key: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
