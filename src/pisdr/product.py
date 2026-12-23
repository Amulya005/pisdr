"""Bounded, aggregate-safe product API. No historical outcomes enter plan()."""
import csv
import io
import json
import logging
from time import perf_counter
from uuid import uuid4

from typing import Literal

import numpy as np
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from . import api
from .capacity import solve
from .features import dataco_feature_frame
from .uncertainty import classify_sets

app = FastAPI(title="PISDR Decision Intelligence")
LIMIT = 65536


@app.middleware("http")
async def protect(request: Request, call_next):
    rid = uuid4().hex
    start = perf_counter()
    response = None
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if not size.isdigit() or len(size)>6 or int(size)>LIMIT:
            response = JSONResponse({"detail":"Request exceeds 64 KiB or lacks length."},413)
    if response is None:
        try:
            response = await call_next(request)
        except Exception:
            response = JSONResponse({"detail":"Service unavailable."},500)
    response.headers["X-Request-ID"] = rid
    # Avoid paths, exception text, query strings, request bodies and client headers.
    logging.getLogger("uvicorn.error").info(json.dumps({
        "event":"request","id":rid,"status":response.status_code,
        "ms":round(1000*(perf_counter()-start),2)}))
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse({"detail":"Check the input fields and permitted ranges."},422)


class Booking(api.ShipmentRequest):
    model_config = ConfigDict(extra="forbid",str_max_length=60,allow_inf_nan=False)
    hours: int = Field(ge=0,le=720)
    severity: float = Field(ge=1,le=6)
    minute: int = Field(ge=0,le=1439,default=0)


    @field_validator("type","shipping_mode","customer_segment","market","order_region","category_name","department_name")
    @classmethod
    def category(cls,v):
        if not v.strip() or not v[0].isalpha() or not v.isprintable() or "@" in v:
            raise ValueError("Invalid category")
        return v


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid",allow_inf_nan=False,strict=True)
    budget: int = Field(36,ge=0,le=200)
    slots: int = Field(9,ge=0,le=30)
    basic: int = Field(2,ge=1,le=20)
    premium: int = Field(5,ge=1,le=20)
    basic_success: int = Field(60,ge=0,le=100)
    premium_success: int = Field(80,ge=0,le=100)
    effectiveness: int = Field(100,ge=0,le=100)
    penalty: int = Field(1,ge=0,le=10)
    wait: int = Field(0,ge=0,le=72)
    interval: Literal[0,1,6,24] = 6
    outage: Literal["none","premium","basic","both"] = "none"
    objective: Literal["net","service","margin"] = "net"
    severe: bool = False
    adapt: bool = False


class Workload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    settings: Settings
    bookings: list[Booking] | None = Field(None,min_length=1,max_length=50)


class Action(BaseModel):
    ref: int
    probability: float
    uncertainty: str
    severity: float
    remaining: float
    eligible: str
    action: str
    reason: str
    priority: float
    savings: float


class Point(BaseModel):
    effectiveness: float
    savings: float
    days: float
    failed: float


class Close(BaseModel):
    minute: int
    attempts: int
    slots_left: int
    funds_left: int
    net: float


class Comparison(BaseModel):
    timeline: list[Close]
    objective: str
    savings: float
    days: float
    spend: int


class Result(BaseModel):
    tradeoffs: list[Comparison]
    days_per_attempt: float | None
    half_savings: float
    orders: int
    attempts: int
    spend: int
    utilization: float | None
    savings: float
    days: float
    failed: float
    threshold: float | None
    downside: float
    opportunity: float
    curve: list[Point]
    rows: list[Action]


def score(bookings, severe):
    if bookings is None:
        i = np.arange(36)
        risk = (31+(i*17)%67)/100
        durations = np.minimum(6,1+(i*7)%4+int(severe)*2)
        return risk, ["Assumed"]*len(i), durations, 10+(i*11)%63, i*40+15
    if len({b.order_date for b in bookings})!=1:
        raise HTTPException(422,"Use a single booking date per batch.")
    try:
        bundle,_ = api._load()
        records = [b.model_dump(by_alias=True,mode="json",exclude={"severity","hours","minute"})
                   for b in bookings]
        p = bundle["model"].predict_proba(dataco_feature_frame(records))[:,1]
        flags = classify_sets(p,bundle["conformal_q"])
    except HTTPException:
        raise HTTPException(503,"Prediction artifact unavailable. Try a synthetic scenario.")
    except (ValueError,OverflowError):
        raise HTTPException(422,"Invalid booking date or feature values.")
    return (p,flags,*[np.array([getattr(b,key) for b in bookings])
                      for key in ("severity","hours","minute")])


def allocate(utility,ok,closing,c,fees):
    pick = np.full(len(ok),-1)
    slots,budget = c.slots,c.budget
    for time in np.unique(closing):
        idx = np.flatnonzero(closing==time)
        choice = solve(utility[idx]*ok[idx],slots,budget,fees=fees)
        pick[idx] = choice
        slots -= int((choice>=0).sum())
        budget -= int(np.array(fees)[choice[choice>=0]].sum())
    return pick


def plan(work: Workload) -> Result:
    c = work.settings
    p,flags,duration,hours,minute = score(work.bookings,c.severe)
    period = c.interval*60
    closing = np.ceil(minute/period)*period if period else minute
    remaining = hours-(closing-minute)/60-c.wait
    ok = remaining[:,None]>=[0,24]
    fees = (c.basic,c.premium)
    nominal = np.array([c.basic_success,c.premium_success])/100
    available = np.array([c.outage not in ("basic","both"),c.outage not in ("premium","both")])
    success = nominal*available
    m = c.effectiveness/100
    days = np.minimum(duration[:,None],[1,3])
    base = p[:,None]*(success*m if c.adapt else nominal)
    gain = base*(5*days+c.penalty)-fees-c.penalty
    tradeoffs = []
    for objective, utility in (("net",gain),("service",base*days),
                               ("margin",np.where(gain>=2,gain,0))):
        actions = allocate(utility,ok,closing,c,fees)
        active = np.flatnonzero(actions>=0)
        take = active,actions[active]
        paid = int(np.array(fees)[actions[active]].sum())
        chance = (p[:,None]*success*m)[take]
        saved = float(chance@days[take])
        timeline = []
        slots, left = c.slots, c.budget
        for end in np.unique(closing):
            batch = active[closing[active]==end]
            pair = batch, actions[batch]
            fee = int(np.array(fees)[actions[batch]].sum())
            slots -= len(batch)
            left -= fee
            benefit = (p[:,None]*success*m*(5*days+c.penalty))[pair].sum()
            timeline.append(Close(minute=int(end),attempts=len(batch),slots_left=slots,
                                  funds_left=left,net=benefit-fee-c.penalty*len(batch)))
        tradeoffs.append(Comparison(timeline=timeline,objective=objective,spend=paid,days=saved,
                         savings=5*saved-paid-c.penalty*(len(active)-chance.sum())))
        if objective==c.objective:
            pick = actions
    utility = base*days if c.objective=="service" else gain
    if c.objective=="margin":
        utility = np.where(gain>=2,gain,0)
    idx = np.flatnonzero(pick>=0)
    selected = idx,pick[idx]
    spend = int(np.array(fees)[pick[idx]].sum())
    prob = p[:,None]*success
    recovered = (prob*days)[selected].sum()
    count = prob[selected].sum()
    gross = 5*recovered+c.penalty*count
    cost = spend+c.penalty*len(idx)

    def point(x):
        return Point(effectiveness=x,savings=x*gross-cost,days=x*recovered,
                     failed=len(idx)-x*count)

    current = point(m)
    rows = []
    for i,j in enumerate(pick):
        status = "Both" if ok[i,1] else "Basic" if ok[i,0] else "Expired"
        priority = float((utility[i]*ok[i]).max().clip(min=0))
        reason = ("Selected by objective" if j>=0 else "Window closed" if not ok[i,0]
                  else "Below objective threshold" if priority<=0 else "Capacity or budget")
        rows.append(Action(ref=i+1,probability=p[i],uncertainty=flags[i],severity=duration[i],
                           remaining=remaining[i],eligible=status,action=["Basic","Premium","Hold"][j],
                           reason=reason,priority=priority,
                           savings=prob[i,j]*m*(5*days[i,j]+c.penalty)-fees[j]-c.penalty if j>=0 else 0))
    alternative = tradeoffs[0].savings
    return Result(tradeoffs=tradeoffs,orders=len(p),attempts=len(idx),
                  days_per_attempt=current.days/len(idx) if len(idx) else None,
                  half_savings=point(m/2).savings,spend=spend,
                  utilization=spend/c.budget if c.budget else None,
                  savings=current.savings,days=current.days,failed=current.failed,
                  threshold=cost/gross if gross>0 else None,downside=cost,
                  opportunity=alternative-current.savings if c.objective=="margin" else 0,
                  curve=[point(x/20) for x in range(21)],
                  rows=sorted(rows,key=lambda r:-r.priority))


@app.get("/ready")
def ready():
    return {"ready":True,"prediction":api.health()["model_present"]}


@app.post("/simulate",response_model=Result)
def simulate(work: Workload):
    return plan(work)


@app.post("/batch",response_model=list[Booking],response_model_by_alias=False)
async def batch(request: Request):
    try:
        reader = csv.reader(io.StringIO((await request.body()).decode("utf-8-sig")),strict=True)
        header = next(reader)
        if len(header)!=len(set(header)) or set(header)!=set(Booking.model_fields):
            raise ValueError
        rows = []
        for line in reader:
            if len(rows)>=50 or len(line)!=len(header):
                raise ValueError
            rows.append(Booking.model_validate(dict(zip(header,line))))
        if len({r.order_date for r in rows})!=1:
            raise ValueError
        return rows
    except (ValueError,ValidationError,StopIteration,csv.Error,UnicodeError):
        raise HTTPException(422,"Use the CSV template with 1-50 valid rows for one date.")


app.mount("/",api.app)
