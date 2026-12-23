"""Money movement: every change happens inside one database transaction."""
from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from .models import Transaction, Wallet


def move_money(db: Session, *, sender_id: int | None, receiver_id: int,
               amount: Decimal, user_id: int, key: str) -> Transaction:
    ids = sorted(i for i in (sender_id, receiver_id) if i is not None)
    # SELECT ... FOR UPDATE, always in ID order, so opposite transfers cannot deadlock
    rows = db.scalars(
        select(Wallet).where(Wallet.id.in_(ids)).order_by(Wallet.id)
        .with_for_update().execution_options(populate_existing=True)
    )
    wallets = {w.id: w for w in rows}
    if len(wallets) != len(ids):
        raise HTTPException(404, "Wallet not found")

    # A retried request returns the original result instead of paying twice
    old = db.scalar(select(Transaction).where(
        Transaction.initiated_by == user_id, Transaction.idempotency_key == key))
    if old:
        if (old.sender_wallet_id, old.receiver_wallet_id, old.amount) != (sender_id, receiver_id, amount):
            raise HTTPException(409, "Idempotency key already used for a different request")
        return old

    if sender_id is not None:
        if wallets[sender_id].balance < amount:
            raise HTTPException(400, "Insufficient funds")
        wallets[sender_id].balance -= amount
    wallets[receiver_id].balance += amount

    tx = Transaction(sender_wallet_id=sender_id, receiver_wallet_id=receiver_id,
                     amount=amount, initiated_by=user_id, idempotency_key=key)
    db.add(tx)
    db.commit()  # balances and ledger row are saved together, or not at all
    db.refresh(tx)
    return tx
