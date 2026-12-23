"""Promote a registered user to admin:  python make_admin.py you@example.com"""
import sys
from sqlalchemy import select
from app.database import SessionLocal
from app.models import User

with SessionLocal() as db:
    user = db.scalar(select(User).where(User.email == sys.argv[1].lower()))
    if not user:
        sys.exit("No such user. Register first.")
    user.role = "admin"
    db.commit()
    print(f"{user.email} is now an admin")
