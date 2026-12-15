import asyncio, re, time
from datetime import datetime, timezone
import httpx, numpy as np
from fastapi import APIRouter, HTTPException
from statsmodels.tsa.holtwinters import Holt
from statsmodels.tsa.arima.model import ARIMA
router=APIRouter()
PERIODS={'1d':'1m','5d':'5m','1mo':'60m','3mo':'1d','6mo':'1d','1y':'1d','5y':'1wk','max':'1mo'}
MARKETS={'US':['^GSPC','^IXIC','^DJI','AAPL','MSFT','NVDA'],'India':['^NSEI','^BSESN','RELIANCE.NS','TCS.NS','INFY.NS'],'Europe':['^FTSE','^GDAXI','^FCHI','SAP.DE'],'Asia':['^N225','^HSI','7203.T','0700.HK'],'Other':['^GSPTSE','^AXJO','^BVSP','^STI']}
cache={}
async def bars(symbol,period):
    if not re.fullmatch(r'[A-Za-z0-9.^=\-]{1,25}',symbol) or period not in PERIODS: raise HTTPException(422,'Invalid symbol or period')
    key=(symbol.upper(),period); now=time.monotonic()
    if key in cache and now-cache[key][0]<45:return cache[key][1]
    async with httpx.AsyncClient(timeout=12,headers={'User-Agent':'Mozilla/5.0'}) as c:
        for host in ['query1','query2']:
            try:
                r=await c.get(f'https://{host}.finance.yahoo.com/v8/finance/chart/{key[0]}',params={'range':period,'interval':PERIODS[period]});r.raise_for_status();d=r.json()['chart']['result'][0];m=d['meta'];q=d['indicators']['quote'][0];rows=[]
                for i,t in enumerate(d['timestamp']):
                    vals=[q[k][i] for k in ['open','high','low','close','volume']]
                    if all(v is not None and np.isfinite(v) for v in vals[:4]):rows.append([t,*vals])
                if not rows:raise ValueError('No bars')
                out=dict(symbol=key[0],name=m.get('longName') or m.get('shortName') or key[0],currency=m.get('currency'),price=m.get('regularMarketPrice'),timestamp=m.get('regularMarketTime'),previous=m.get('chartPreviousClose'),rows=rows,interval=PERIODS[period],source='Yahoo Finance unofficial; delay unknown')
                if len(cache)>=128:cache.pop(next(iter(cache)))
                cache[key]=(now,out);return out
            except Exception:continue
    raise HTTPException(503,'Market provider unavailable; no fabricated data')
@router.get('/api/terminal/{symbol}')
async def terminal(symbol:str,period:str='1y'):return await bars(symbol,period)
@router.get('/api/market-board')
async def board(region:str='US'):
    if region not in MARKETS:raise HTTPException(422,'Unknown region')
    async def one(s):
        try:
            d=await bars(s,'1d');return {k:v for k,v in d.items() if k!='rows'}
        except Exception:return {'symbol':s,'error':'Unavailable'}
    return await asyncio.gather(*(one(s) for s in MARKETS[region]))
def predict(values,horizon,model):
    y=np.asarray(values,dtype=float)
    if len(y)<60 or np.any(y<=0) or not np.isfinite(y).all():raise ValueError('Need 60 positive observations')
    def fit(a,h):
        if model=='naive':return np.repeat(a[-1],h)
        if model=='holt':return np.exp(Holt(np.log(a),damped_trend=True).fit().forecast(h))
        if model=='arima':return np.exp(ARIMA(np.log(a[-500:]),order=(1,1,0)).fit().forecast(h))
        if model=='linear':
            x=np.arange(len(a));b,c=np.polyfit(x,np.log(a),1);return np.exp(c+b*np.arange(len(a),len(a)+h))
        raise ValueError('Unknown model')
    errors=[]; baseline=[]
    for i in range(max(40,len(y)-30),len(y)):
        errors.append(float(fit(y[:i],1)[0]-y[i]));baseline.append(float(y[i-1]-y[i]))
    f=fit(y,horizon);vol=np.std(np.diff(np.log(y)),ddof=1);steps=np.arange(1,horizon+1);spread=1.96*vol*np.sqrt(steps)
    return dict(forecast=f.tolist(),lower=(f*np.exp(-spread)).tolist(),upper=(f*np.exp(spread)).tolist(),mae=float(np.mean(np.abs(errors))),rmse=float(np.sqrt(np.mean(np.square(errors)))),baseline_mae=float(np.mean(np.abs(baseline))),validation_points=len(errors),note='Rolling one-step validation; approximate volatility bands, not calibrated prediction intervals')
@router.get('/api/predict/{symbol}')
async def forecast(symbol:str,horizon:int=7,model:str='holt',frequency:str='daily'):
    if not 1<=horizon<=252 or frequency not in ('daily','hourly'):raise HTTPException(422,'Invalid horizon/frequency')
    d=await bars(symbol,'1y' if frequency=='daily' else '1mo')
    try:r=await asyncio.to_thread(predict,[x[4] for x in d['rows']],horizon,model)
    except Exception as e:raise HTTPException(422,str(e))
    return dict(**r,history=d['rows'][-90:],currency=d['currency'],interval=d['interval'],model=model,source=d['source'])
