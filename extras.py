import os,re,httpx
from fastapi import APIRouter,HTTPException
router=APIRouter()
@router.get('/api/fundamentals/{symbol}')
async def fundamentals(symbol:str):
    if not re.fullmatch(r'[A-Za-z0-9.^=\-]{1,25}',symbol):raise HTTPException(422,'Invalid symbol')
    key=os.getenv('FINNHUB_API_KEY')
    if not key:raise HTTPException(503,'Configure FINNHUB_API_KEY; coverage varies by exchange')
    async with httpx.AsyncClient(timeout=15) as c:
        try:
            r=await c.get('https://finnhub.io/api/v1/stock/metric',params={'symbol':symbol.upper(),'metric':'all','token':key});r.raise_for_status();m=r.json().get('metric') or {}
            if not m:raise ValueError()
            return {'symbol':symbol.upper(),'source':'Finnhub','metrics':{k:m[k] for k in ['marketCapitalization','peTTM','epsTTM','roeTTM','revenueGrowthTTMYoy','52WeekHigh','52WeekLow','beta','dividendYieldIndicatedAnnual'] if k in m},'note':'Provider metrics; units and coverage vary. Not a live quote.'}
        except Exception:raise HTTPException(503,'Fundamentals unavailable')
@router.get('/api/provider-quote/{symbol}')
async def quote(symbol:str):
    if not re.fullmatch(r'[A-Za-z0-9.^=\-]{1,25}',symbol):raise HTTPException(422,'Invalid symbol')
    key=os.getenv('FINNHUB_API_KEY')
    if not key:raise HTTPException(503,'Configure FINNHUB_API_KEY')
    async with httpx.AsyncClient(timeout=10) as c:
        try:
            r=await c.get('https://finnhub.io/api/v1/quote',params={'symbol':symbol.upper(),'token':key});r.raise_for_status();d=r.json()
            if not d.get('t') or not d.get('c'):raise ValueError()
            return {'symbol':symbol.upper(),'price':d['c'],'timestamp':d['t'],'change_percent':d.get('dp'),'source':'Finnhub','freshness':'Provider quote; exchange entitlement and delay not verified'}
        except Exception:raise HTTPException(503,'Quote unavailable')
