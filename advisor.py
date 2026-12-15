from pydantic import BaseModel, Field
from fastapi import APIRouter
router=APIRouter()
class Plan(BaseModel):
    salary:float=Field(ge=0,le=1e10)
    expenses:float=Field(ge=0,le=1e10)
    emi:float=Field(0,ge=0,le=1e10)
    card_due:float=Field(0,ge=0,le=1e10)
    savings:float=Field(0,ge=0,le=1e10)
    bank:float=Field(0,ge=0,le=1e10)
    reserve:float=Field(0,ge=0,le=1e10)
    card_limit:float=Field(0,ge=0,le=1e10)
    outstanding:float=Field(0,ge=0,le=1e10)
    cost:float=Field(ge=0,le=1e10)
    down:float=Field(0,ge=0,le=1e10)
    apr:float=Field(18,ge=0,le=100)
    months:int=Field(12,ge=1,le=120)
    fees:float=Field(0,ge=0,le=1e10)
@router.post('/api/advisor/plan')
def plan(p:Plan):
    from math import ceil
    from fastapi import HTTPException
    if p.down>p.cost: raise HTTPException(422,'Down payment exceeds cost')
    free=p.salary-p.expenses-p.emi-p.card_due-p.savings
    cash=max(0,p.bank-p.reserve); credit=max(0,p.card_limit-p.outstanding)
    principal=p.cost-p.down; rate=p.apr/1200
    payment=principal*rate/(1-(1+rate)**(-p.months)) if rate else principal/p.months
    return dict(monthly_surplus=free,monthly_after_purchase=free-p.cost,unreserved_bank_balance=cash,bank_after_cash_purchase=p.bank-p.cost,available_credit=credit,credit_after_purchase=credit-p.cost,card_utilization_after_percent=(p.outstanding+p.cost)/p.card_limit*100 if p.card_limit else None,emi=payment,total_financed_cost=p.down+payment*p.months+p.fees,financing_interest=payment*p.months-principal,monthly_after_emi=free-payment,upfront_cash_needed=p.down+p.fees,months_to_save=ceil(p.cost/free) if free>0 else None,within_monthly_budget=p.cost<=free,within_unreserved_cash=p.cost<=cash,within_credit_limit=p.cost<=credit,emi_within_budget=payment<=free and p.down+p.fees<=cash,assumptions='INR; monthly expenses exclude separately entered debt payments; bank balance and monthly income are separate snapshots. Credit is debt, not income. EMI assumes fixed monthly rate and upfront fees; taxes and card rewards excluded unless included in fees. Check payment dates and emergency reserves before spending.')
