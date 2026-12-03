"""Local accounts, opaque sessions and one-time recovery codes."""
import hashlib
import hmac
import secrets
import time
from typing import Annotated
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, EmailStr, Field
from .storage import engine, lock, one, query

router = APIRouter(prefix="/api")
DEMO_ROLES = ("citizen", "centre", "talathi", "tehsildar", "admin")
DEMO_PASSWORD = "CertiSeva-Demo!138"

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()

def hashed(value, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + ":" + hashlib.scrypt(value.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()

def add_user(db, email, password, role):
    recovery = secrets.token_urlsafe(24)
    query(db, "INSERT INTO users(email,password,role,recovery) VALUES(?,?,?,?)",
          email.lower(), hashed(password), role, digest(recovery))
    return recovery

def seed():
    with engine.begin() as db:
        lock(db)
        for role in DEMO_ROLES:
            email = role + "@certiseva.example"
            if not one(db, "SELECT id FROM users WHERE email=?", email):
                add_user(db, email, DEMO_PASSWORD, role)

class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)

class Recovery(Login):
    code: str = Field(min_length=20, max_length=128)

@router.post("/register", status_code=201)
def register(data: Login):
    with engine.begin() as db:
        lock(db)
        if one(db, "SELECT id FROM users WHERE email=?", data.email.lower()):
            raise HTTPException(409, "Account already exists")
        return {"recovery": add_user(db, data.email, data.password, "citizen")}

@router.post("/login")
def login(data: Login):
    with engine.begin() as db:
        user = one(db, "SELECT * FROM users WHERE email=?", data.email.lower())
        stored = user["password"] if user else "0" * 32 + ":" + "0" * 128
        if not hmac.compare_digest(hashed(data.password, stored.split(":")[0]), stored) or not user or not user["active"]:
            raise HTTPException(401, "Invalid credentials")
        token = secrets.token_urlsafe(32)
        query(db, "DELETE FROM sessions WHERE expiry<=?", int(time.time()))
        query(db, "INSERT INTO sessions VALUES(?,?,?)", digest(token), user["id"], int(time.time()) + 28800)
        return {"token": token, "role": user["role"], "email": user["email"]}

@router.post("/recover")
def recover(data: Recovery):
    with engine.begin() as db:
        lock(db)
        user = one(db, "SELECT * FROM users WHERE email=?", data.email.lower())
        if not user or not user["active"] or not hmac.compare_digest(user["recovery"], digest(data.code)):
            raise HTTPException(400, "Recovery details are invalid")
        recovery = secrets.token_urlsafe(24)
        query(db, "UPDATE users SET password=?,recovery=? WHERE id=?",
              hashed(data.password), digest(recovery), user["id"])
        query(db, "DELETE FROM sessions WHERE user_id=?", user["id"])
        return {"recovery": recovery}

def actor(authorization: Annotated[str | None, Header()] = None):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Sign in required")
    with engine.connect() as db:
        user = one(db, """SELECT u.id,u.email,u.role,s.digest FROM users u JOIN sessions s ON s.user_id=u.id
                           WHERE s.digest=? AND s.expiry>? AND u.active=1""",
                   digest(authorization[7:]), int(time.time()))
    if not user:
        raise HTTPException(401, "Sign in required")
    return user

from fastapi import Depends
Actor = Annotated[dict, Depends(actor)]

@router.post("/logout")
def logout(user: Actor):
    with engine.begin() as db:
        query(db, "DELETE FROM sessions WHERE digest=?", user["digest"])
    return {"ok": True}

