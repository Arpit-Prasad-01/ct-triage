import os, secrets, hashlib, sqlite3, hmac, re
from .config import get_settings
from contextvars import ContextVar
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import JSONResponse
from google.oauth2 import id_token
from google.auth.transport import requests
from itsdangerous import URLSafeTimedSerializer, BadSignature
from pydantic import BaseModel
router = APIRouter()
owner = ContextVar("case_owner", default=None)
client = os.environ.get("GOOGLE_CLIENT_ID", '347917185669-ukmqgfq94mehc2cm5fi3fi18b6370eq6.apps.googleusercontent.com')
signer = URLSafeTimedSerializer(os.environ.get("SESSION_SECRET") or secrets.token_hex(32), salt="ct-auth")
COOKIE = "ct_session"
class Credential(BaseModel):
    credential: str

def user(request):
    try:
        return signer.loads(request.cookies.get(COOKIE, ""), max_age=28800)
    except BadSignature:
        return None

@router.post("/auth/google")
def login(body: Credential):
    try:
        info = id_token.verify_oauth2_token(body.credential, requests.Request(), client)
        if not info.get("email_verified") or not info.get("sub"):
            raise ValueError("Unverified account")
    except Exception:
        raise HTTPException(401, "Google credential verification failed")
    profile = {"sub": info["sub"], "name": info.get("name", "Google user"), "picture": info.get("picture", "")}
    response = JSONResponse(profile)
    response.set_cookie(COOKIE, signer.dumps(profile), httponly=True, samesite="strict", secure=os.getenv("COOKIE_SECURE") == "1", max_age=28800)
    return response

class LocalCredentials(BaseModel):
    email: str
    password: str
    name: str = ""

def account_db():
    path = get_settings().data_dir
    path.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path / "local_accounts.sqlite3")
    conn.execute("CREATE TABLE IF NOT EXISTS accounts (email TEXT PRIMARY KEY, sub TEXT NOT NULL, name TEXT NOT NULL, salt TEXT NOT NULL, digest TEXT NOT NULL)")
    return conn

def password_digest(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()

def local_session(sub, name):
    profile = {"sub": sub, "name": name, "picture": ""}
    response = JSONResponse(profile)
    response.set_cookie(COOKIE, signer.dumps(profile), httponly=True, samesite="strict", secure=os.getenv("COOKIE_SECURE") == "1", max_age=28800)
    return response

@router.post("/auth/signup")
def signup_local(body: LocalCredentials):
    email, name = body.email.strip().lower(), body.name.strip()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or len(email)>254 or not 1<=len(name)<=100 or not 12<=len(body.password)<=128:
        raise HTTPException(400, "Valid name, email and password of 12-128 characters required")
    salt, sub = secrets.token_hex(16), "local:" + secrets.token_hex(24)
    conn = account_db()
    try:
        with conn:
            conn.execute("INSERT INTO accounts VALUES (?,?,?,?,?)", (email, sub, name, salt, password_digest(body.password,salt)))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Unable to create account")
    finally:
        conn.close()
    return local_session(sub,name)

@router.post("/auth/login")
def login_local(body: LocalCredentials):
    if len(body.email)>254 or not 12<=len(body.password)<=128:
        raise HTTPException(401, "Invalid credentials")
    conn=account_db()
    try:
        row=conn.execute("SELECT sub,name,salt,digest FROM accounts WHERE email=?",(body.email.strip().lower(),)).fetchone()
    finally:
        conn.close()
    digest=password_digest(body.password,row[2] if row else "00"*16)
    if not row or not hmac.compare_digest(digest,row[3]):
        raise HTTPException(401,"Invalid credentials")
    return local_session(row[0],row[1])

@router.get("/auth/me")
def me(request: Request):
    profile = user(request)
    if not profile: raise HTTPException(401, "Login required")
    return profile

@router.post("/auth/logout")
def logout():
    response = JSONResponse({"ok": True})
    response.delete_cookie(COOKIE, httponly=True, samesite="strict")
    return response

async def guard(request, call_next):
    path = request.url.path.removeprefix("/api/v1").rstrip("/")
    protected = path == "/analyze" or path == "/cases" or path.startswith("/cases/") or path.startswith("/demo/")
    if request.method == "OPTIONS": return await call_next(request)
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.headers.get("origin") not in (None, "http://localhost:5173", "https://ct-triage.vercel.app"):
        return JSONResponse({"detail": "Origin rejected"}, status_code=403)
    profile = user(request)
    if protected and not profile: return JSONResponse({"detail": "Login required"}, status_code=401)
    token = owner.set(hashlib.sha256(profile["sub"].encode()).hexdigest() if profile else None)
    try:
        response = await call_next(request)
        if protected: response.headers["Cache-Control"] = "no-store"
        return response
    finally: owner.reset(token)
