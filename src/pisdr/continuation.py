"""Finite inventory rollout. A history entry contains forecast values only."""
import numpy as np
from .capacity import FEES, solve

SHAPE = (7, 25)
CLOSES = (0, 360, 720, 1080, 1440)


def frontier(scores, terminal=None):
    """Value at every (remaining slots, remaining funds), with action traceback."""
    table = np.zeros(SHAPE) if terminal is None else np.array(terminal, float, copy=True)
    if table.shape != SHAPE or not np.isfinite(table).all():
        raise ValueError("Invalid continuation")
    trace = np.full((len(scores), *SHAPE), -1, dtype=np.int8)
    for i, pair in enumerate(scores):
        before = table.copy()
        for j, fee in enumerate(FEES):
            if pair[j] <= 0:
                continue
            offer = before[:-1, :-fee] + pair[j]
            current = table[1:, fee:]
            trace[i, 1:, fee:][offer > current] = j
            np.maximum(current, offer, out=current)
    return table, trace


def forecasts(tick, scores):
    return {t: frontier(scores[tick > t])[0] for t in CLOSES}


def decide(scores, slots, funds, future):
    if not (0 <= slots <= 6 and 0 <= funds <= 24):
        raise ValueError("Outside benchmark limits")
    _, trace = frontier(scores, future)
    pick = np.full(len(scores), -1)
    for i in reversed(range(len(scores))):
        j = trace[i, slots, funds]
        if j >= 0:
            pick[i] = j
            slots -= 1
            funds -= FEES[j]
    return pick


def rollout(tick, scores, history, method):
    if method not in {"static","adaptive","shadow","robust_future","thin","dense","margin"}:
        raise ValueError("Unknown rollout")
    if (scores.shape != (len(tick), 2) or not np.isfinite(scores).all()
            or not np.isin(tick, CLOSES).all() or (np.diff(tick) < 0).any()):
        raise ValueError("Invalid forecast batch")
    slots, funds = 6, 24
    result = np.full(len(scores), -1)
    displaced = 0.
    for t in np.unique(tick):
        if not slots or funds < 2:
            break
        ids = np.flatnonzero(tick == t)
        current = scores[ids]
        scenarios = [day[t] for day in history]
        future = np.mean(scenarios, axis=0) if scenarios else np.zeros(SHAPE)
        if method == "static":
            reserve = int(t <= 720)
            a = solve(current, slots-3*reserve, funds-12*reserve)
        elif method == "margin":
            a = solve(np.where(current >= 2, current, 0), slots, funds)
        elif method == "shadow":
            price = [future[slots, funds]-future[slots-1, max(0, funds-f)] for f in FEES]
            a = solve(current-price, slots, funds)
        else:
            if method == "robust_future" and scenarios:
                future = np.min(scenarios, axis=0)
            a = decide(current, slots, funds, future)
        result[ids] = a
        held = future[slots, funds]
        slots -= int((a >= 0).sum())
        funds -= sum(FEES[j] for j in a if j >= 0)
        displaced += held - future[slots, funds]
    return result, displaced
