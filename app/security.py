from datetime import datetime, timedelta, timezone
import bcrypt
import jwt

SECRET_KEY = "secret_key123123123"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE = 60

def hash_password(raw_password: str) -> str:
    hashed_bytes = bcrypt.hashpw(raw_password.encode("utf-8"), bcrypt.gensalt())
    return hashed_bytes.decode("utf-8")

def check_hashed_password(raw_password: str, hashed_password: str) -> bool:
    if not hashed_password or not hashed_password.startswith(("$2a$", "$2b$", "$2y$")):
        return False
    return bcrypt.checkpw(raw_password.encode("utf-8"), hashed_password.encode("utf-8"))

def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def decode_access_token(token: str) -> int | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            return None
        return int(user_id)
    except (jwt.PyJWTError, ValueError, TypeError):
        return None