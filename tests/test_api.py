"""Needs a PostgreSQL database that you can safely write test data to."""
import uuid
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from app.database import SessionLocal
from app.main import app
from app.models import User


def new_user(client):
    email = f"{uuid.uuid4().hex}@example.com"
    wallet = client.post("/auth/register", json={"email": email, "password": "password123"}).json()
    token = client.post("/auth/login", data={"username": email, "password": "password123"}).json()
    return wallet["id"], {"Authorization": f"Bearer {token['access_token']}"}, email


def test_ledger_rules_and_concurrency():
    with TestClient(app) as client:
        a_id, a, _ = new_user(client)
        b_id, b, _ = new_user(client)
        _, admin, admin_email = new_user(client)
        with SessionLocal() as db:
            db.query(User).filter_by(email=admin_email).update({"role": "admin"})
            db.commit()

        dep = {"wallet_id": a_id, "amount": "100.00", "idempotency_key": uuid.uuid4().hex}
        assert client.post("/admin/deposit", json=dep, headers=a).status_code == 403
        assert client.post("/admin/deposit", json=dep, headers=admin).status_code == 200
        assert client.get("/wallet").status_code == 401

        # 10 simultaneous transfers of 30 from a balance of 100: only 3 can succeed
        def send(_):
            body = {"receiver_wallet_id": b_id, "amount": "30.00", "idempotency_key": uuid.uuid4().hex}
            return client.post("/transfers", json=body, headers=a).status_code

        with ThreadPoolExecutor(10) as pool:
            codes = list(pool.map(send, range(10)))
        assert codes.count(200) == 3 and codes.count(400) == 7
        assert client.get("/wallet", headers=a).json()["balance"] == "10.00"
        assert client.get("/wallet", headers=b).json()["balance"] == "90.00"

        # Same key twice moves money once
        body = {"receiver_wallet_id": b_id, "amount": "5.00", "idempotency_key": uuid.uuid4().hex}
        first = client.post("/transfers", json=body, headers=a).json()
        assert client.post("/transfers", json=body, headers=a).json()["id"] == first["id"]
        assert client.get("/wallet", headers=a).json()["balance"] == "5.00"
