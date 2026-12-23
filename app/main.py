from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from . import schemas
from .database import Base, engine, get_db
from .ledger import move_money
from .models import Transaction, User, Wallet
from .security import admin_only, create_token, current_user, hash_password, verify_password


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="ApexWallet - Secure Fintech Ledger API", lifespan=lifespan)


def own_wallet(db: Session, user: User) -> Wallet:
    return db.scalar(select(Wallet).where(Wallet.user_id == user.id))


@app.post("/auth/register", response_model=schemas.WalletOut, status_code=201)
def register(data: schemas.UserCreate, db: Session = Depends(get_db)):
    user = User(email=data.email.lower(), password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "Email already registered")
    wallet = Wallet(user_id=user.id)
    db.add(wallet)
    db.commit()
    return wallet


@app.post("/auth/login", response_model=schemas.Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == form.username.lower()))
    if not user or not verify_password(form.password, user.password_hash):
        raise HTTPException(401, "Wrong email or password")
    return schemas.Token(access_token=create_token(user.id))


@app.get("/wallet", response_model=schemas.WalletOut)
def my_wallet(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return own_wallet(db, user)


@app.post("/transfers", response_model=schemas.TransactionOut)
def transfer(data: schemas.TransferIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    sender = own_wallet(db, user)  # sender always comes from the token, never the request
    if sender.id == data.receiver_wallet_id:
        raise HTTPException(400, "Cannot transfer to yourself")
    return move_money(db, sender_id=sender.id, receiver_id=data.receiver_wallet_id,
                      amount=data.amount, user_id=user.id, key=data.idempotency_key)


@app.get("/transactions", response_model=list[schemas.TransactionOut])
def history(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0),
            user: User = Depends(current_user), db: Session = Depends(get_db)):
    wid = own_wallet(db, user).id
    return db.scalars(
        select(Transaction)
        .where(or_(Transaction.sender_wallet_id == wid, Transaction.receiver_wallet_id == wid))
        .order_by(Transaction.created_at.desc(), Transaction.id.desc())
        .limit(limit).offset(offset)).all()


@app.post("/admin/deposit", response_model=schemas.TransactionOut)
def deposit(data: schemas.DepositIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    return move_money(db, sender_id=None, receiver_id=data.wallet_id,
                      amount=data.amount, user_id=admin.id, key=data.idempotency_key)


@app.get("/admin/transactions", response_model=list[schemas.TransactionOut])
def all_transactions(limit: int = Query(50, ge=1, le=200),
                     admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    return db.scalars(select(Transaction).order_by(Transaction.id.desc()).limit(limit)).all()
