from mailer import configured, send
import os, time, asyncio, smtplib, ssl
from email.message import EmailMessage
from contextlib import closing
from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel, Field
import httpx
from accounts import db, require
router=APIRouter()
cache=(0,[])
@router.get('/api/fund-search')
async def fund_search(q:str):
 global cache
 if len(q.strip())<3: raise HTTPException(422,'Enter at least three characters')
 if time.time()-cache[0]>3600:
  try:
   async with httpx.AsyncClient(timeout=20) as c:
    r=await c.get('https://api.mfapi.in/mf');r.raise_for_status();cache=(time.time(),r.json())
  except Exception: raise HTTPException(503,'Fund catalog unavailable')
 return [x for x in cache[1] if q.lower() in x.get('schemeName','').lower()][:30]
def alerts_db():
 c=db();c.execute('CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY,email TEXT,symbol TEXT,target REAL,direction TEXT,active INTEGER DEFAULT 1)');return c
class Alert(BaseModel):
 symbol:str=Field(pattern=r'^[A-Za-z0-9.^=\-]{1,25}$');target:float=Field(gt=0,lt=1e12);direction:str=Field(pattern='^(above|below)$')
@router.get('/api/alerts')
def alerts(request:Request):
 email=require(request)
 with closing(alerts_db()) as c:return [dict(zip(('id','symbol','target','direction','active'),r)) for r in c.execute('SELECT id,symbol,target,direction,active FROM alerts WHERE email=?',(email,))]
@router.post('/api/alerts')
def add_alert(q:Alert,request:Request):
 email=require(request)
 with closing(alerts_db()) as c,c:
  if c.execute('SELECT count(*) FROM alerts WHERE email=? AND active=1',(email,)).fetchone()[0]>=20:raise HTTPException(429,'Maximum 20 active alerts')
  c.execute('INSERT INTO alerts(email,symbol,target,direction) VALUES(?,?,?,?)',(email,q.symbol.upper(),q.target,q.direction))
 return {'status':'saved'}
@router.delete('/api/alerts/{id}')
def delete_alert(id:int,request:Request):
 with closing(alerts_db()) as c,c:c.execute('DELETE FROM alerts WHERE id=? AND email=?',(id,require(request)))
 return {'status':'deleted'}
async def alert_loop(quote):
 while True:
  await asyncio.sleep(120)
  if not configured():continue
  with closing(alerts_db()) as c: rows=c.execute('SELECT id,email,symbol,target,direction FROM alerts WHERE active=1 LIMIT 200').fetchall()
  quotes={}
  for id,email,symbol,target,direction in rows:
   try:
    if symbol not in quotes:quotes[symbol]=await quote(symbol)
    d=quotes[symbol];p=d['price']
    if p is not None and ((direction=='above' and p>=target) or (direction=='below' and p<=target)):
     await asyncio.to_thread(send,email,'AetherQuant price alert',f'{symbol}: {p} {d.get("currency")} crossed {target}. Quote timestamp: {d.get("timestamp")}. Provider quote may be delayed.')
     with closing(alerts_db()) as c,c:c.execute('UPDATE alerts SET active=0 WHERE id=?',(id,))
   except Exception:continue
@router.get('/api/admin/summary')
def admin(request:Request):
 email=require(request)
 if email!=os.getenv('AETHER_ADMIN_EMAIL','').strip().lower():raise HTTPException(403,'Administrator required')
 with closing(alerts_db()) as c:return {'profiles':c.execute('SELECT count(*) FROM profiles').fetchone()[0],'active_sessions':c.execute('SELECT count(*) FROM sessions WHERE expires>?',(time.time(),)).fetchone()[0],'active_alerts':c.execute('SELECT count(*) FROM alerts WHERE active=1').fetchone()[0]}
