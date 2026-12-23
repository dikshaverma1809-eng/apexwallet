# ApexWallet: Secure Fintech Ledger API

REST API for wallets and money transfers, built with FastAPI, PostgreSQL and SQLAlchemy.

## Features
- Atomic (ACID) transfers: balances and ledger row commit together
- Row-level locking (`SELECT ... FOR UPDATE`) prevents double spending
- Idempotency keys stop retried requests from paying twice
- Indexed transaction history
- JWT authentication and role-based access control (user / admin)

## Run locally
    python -m venv venv
    source venv/bin/activate        # Windows: venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env            # then set SECRET_KEY
    docker compose up -d            # or use your own PostgreSQL
    uvicorn app.main:app --reload

API docs: http://127.0.0.1:8000/docs

**Live demo:** https://apexwallet-svn7.onrender.com/docs

Make an admin: `python make_admin.py admin@example.com`

## Testing
`python -m pytest` (writes test data to the configured database).
For manual testing, import `postman/ApexWallet.postman_collection.json` into Postman.

## Endpoints
| Method | Path | Access |
|---|---|---|
| POST | /auth/register, /auth/login | Public |
| GET | /wallet, /transactions | User |
| POST | /transfers | User |
| POST | /admin/deposit | Admin |
| GET | /admin/transactions | Admin |

## Limitations
A learning project: no database migrations, rate limiting or double-entry accounting.
