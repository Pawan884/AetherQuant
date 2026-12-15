from database import connect, backend
from mailer import configured, send
import os, sqlite3, secrets, hashlib, hmac, time, smtplib, ssl, re
from email.message import EmailMessage
from pathlib import Path
from fastapi import APIRouter, Request, Response, HTTPException
from pydantic import BaseModel, Field
from advisor import Plan
from contextlib import closing
import json
router=APIRouter(); DB=Path(__file__).parent/'accounts.sqlite3'
def db():
 if backend() == "PostgreSQL":
  return connect(DB)
 c=sqlite3.connect(DB); c.executescript('CREATE TABLE IF NOT EXISTS otp(email TEXT PRIMARY KEY, digest TEXT, salt TEXT, expires REAL, attempts INTEGER, sent REAL); CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,email TEXT,expires REAL); CREATE TABLE IF NOT EXISTS profiles(email TEXT PRIMARY KEY,data TEXT); CREATE TABLE IF NOT EXISTS user_holdings(owner TEXT,symbol TEXT,quantity REAL,cost REAL,PRIMARY KEY(owner,symbol));'); return c
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def owner(request):
 token=request.cookies.get('aether_session','');
 with closing(db()) as c: row=c.execute('SELECT email FROM sessions WHERE token=? AND expires>?',(digest(token),time.time())).fetchone()
 return row[0] if row else None
def require(request):
 email=owner(request)
 if not email: raise HTTPException(401,'Sign in required')
 return email
class Email(BaseModel): email:str=Field(max_length=254)
class Verify(Email): code:str=Field(pattern=r'^\d{6}$')
def address(s):
 s=s.strip().lower()
 if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',s): raise HTTPException(422,'Invalid email')
 return s
@router.post('/api/account/otp')
def otp(q:Email):
 email=address(q.email); user=os.getenv('SMTP_USER'); password=os.getenv('SMTP_PASSWORD'); now=time.time()
 if not configured(): raise HTTPException(503,'SMTP credentials not configured')
 code=f'{secrets.randbelow(1000000):06d}'; salt=secrets.token_hex(24)
 with closing(db()) as c, c:
  c.execute('BEGIN IMMEDIATE'); row=c.execute('SELECT sent FROM otp WHERE email=?',(email,)).fetchone()
  if row and now-row[0]<60: raise HTTPException(429,'Wait 60 seconds')
  c.execute('INSERT OR REPLACE INTO otp VALUES(?,?,?,?,?,?)',(email,digest(salt+code),salt,now+300,0,now))
 try: send(email,'AetherQuant verification','Your verification code is '+code+'. Expires in five minutes.')
 except Exception: raise HTTPException(503,'Email delivery failed; check SMTP configuration')
 return {'status':'sent'}
@router.post('/api/account/verify')
def verify(q:Verify,response:Response):
 email=address(q.email); token=secrets.token_urlsafe(32); valid=False
 with closing(db()) as c,c:
  c.execute('BEGIN IMMEDIATE'); row=c.execute('SELECT digest,salt,expires,attempts FROM otp WHERE email=?',(email,)).fetchone()
  if row and row[2]>time.time() and row[3]<5:
   valid=hmac.compare_digest(row[0],digest(row[1]+q.code)); c.execute('UPDATE otp SET attempts=attempts+1 WHERE email=?',(email,))
   if valid:
    c.execute('DELETE FROM otp WHERE email=?',(email,)); c.execute('INSERT INTO sessions VALUES(?,?,?)',(digest(token),email,time.time()+86400))
 if not valid: raise HTTPException(400,'Invalid or expired code')
 response.set_cookie('aether_session',token,httponly=True,samesite='strict',secure=os.getenv('COOKIE_SECURE')=='1',max_age=86400); return {'email':email}
@router.get('/api/account/me')
def me(request:Request): return {'email':owner(request)}
@router.post('/api/account/logout')
def logout(request:Request,response:Response):
 with closing(db()) as c,c: c.execute('DELETE FROM sessions WHERE token=?',(digest(request.cookies.get('aether_session','')),))
 response.delete_cookie('aether_session'); return {'status':'ok'}
@router.get('/api/account/profile')
def profile(request:Request):
 email=require(request)
 with closing(db()) as c: row=c.execute('SELECT data FROM profiles WHERE email=?',(email,)).fetchone()
 return json.loads(row[0]) if row else None
@router.post('/api/account/profile')
def save_profile(p:Plan,request:Request):
 email=require(request)
 with closing(db()) as c,c: c.execute('INSERT OR REPLACE INTO profiles VALUES(?,?)',(email,p.model_dump_json()))
 return {'status':'saved'}
