import os, bcrypt, jwt, datetime
from typing import Optional

JWT_SECRET = os.getenv("JWT_SECRET", "dev_secret_change_me")
JWT_EXPIRE_HOURS = int(os.getenv("JWT_EXPIRE_HOURS", "72"))

def hash_pw(pw: str) -> bytes:
    return bcrypt.hashpw(pw.encode('utf-8'), bcrypt.gensalt())

def verify_pw(pw: str, hashed: bytes) -> bool:
    try:
        return bcrypt.checkpw(pw.encode('utf-8'), hashed)
    except Exception:
        return False

def make_token(user_id: int, username: str) -> str:
    payload = {
        "uid": user_id,
        "uname": username,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=JWT_EXPIRE_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

def parse_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except Exception:
        return None
