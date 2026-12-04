"""Binomial and Monte Carlo forecasts for binary BTC settlement events."""
from __future__ import annotations
from dataclasses import asdict, dataclass
import math, random

@dataclass(frozen=True)
class BinomialForecast:
    spot: float
    threshold: float
    steps: int
    horizon_years: float
    drift: float
    volatility: float
    up_factor: float
    down_factor: float
    up_probability: float
    probability_above: float
    expected_terminal_price: float
    median_terminal_price: float
    def to_dict(self): return asdict(self)

@dataclass(frozen=True)
class MonteCarloForecast:
    spot: float
    threshold: float
    paths: int
    horizon_years: float
    drift: float
    volatility: float
    probability_above: float
    standard_error: float
    ci95_low: float
    ci95_high: float
    mean_terminal_price: float
    median_terminal_price: float
    def to_dict(self): return asdict(self)

def _validate(spot, threshold, horizon_years, drift, volatility, steps):
    if not all(math.isfinite(x) for x in (spot,threshold,horizon_years,drift,volatility)):
        raise ValueError("All numeric inputs must be finite")
    if spot <= 0 or threshold <= 0 or horizon_years <= 0 or volatility <= 0:
        raise ValueError("spot, threshold, horizon and volatility must be positive")
    if not isinstance(steps,int) or not 1 <= steps <= 2000:
        raise ValueError("steps must be an integer from 1 to 2000")

def _binomial_tail_probability(n,p,min_k):
    if min_k <= 0: return 1.0
    if min_k > n or p <= 0: return 0.0
    if p >= 1: return 1.0
    logs=[]
    for k in range(min_k,n+1):
        lp=(math.lgamma(n+1)-math.lgamma(k+1)-math.lgamma(n-k+1)
            + k*math.log(p)+(n-k)*math.log1p(-p))
        logs.append(lp)
    peak=max(logs)
    return min(1.0, math.exp(peak)*math.fsum(math.exp(x-peak) for x in logs))

def binomial_forecast(*,spot,threshold,horizon_years,drift,volatility,steps=100):
    """Physical-probability CRR tree; not risk-neutral derivative pricing."""
    _validate(spot,threshold,horizon_years,drift,volatility,steps)
    dt=horizon_years/steps
    u=math.exp(volatility*math.sqrt(dt)); d=1/u
    p=(math.exp(drift*dt)-d)/(u-d)
    if not 0 <= p <= 1:
        raise ValueError("drift/volatility inputs imply an invalid binomial probability")
    boundary=(math.log(threshold/spot)-steps*math.log(d))/(math.log(u)-math.log(d))
    min_k=math.floor(boundary)+1
    # Correct for floating-point boundary error and enforce strict S(T)>K.
    def terminal(k): return spot*(u**k)*(d**(steps-k))
    while min_k <= steps and terminal(min_k) <= threshold:
        min_k += 1
    while min_k > 0 and terminal(min_k-1) > threshold:
        min_k -= 1
    probability=_binomial_tail_probability(steps,p,min_k)
    expected=spot*math.exp(drift*horizon_years)
    median_k=min(steps,max(0,math.floor((steps+1)*p)))
    median=terminal(median_k)
    return BinomialForecast(spot,threshold,steps,horizon_years,drift,volatility,u,d,p,probability,expected,median)

def monte_carlo_forecast(*,spot,threshold,horizon_years,drift,volatility,paths=50000,seed=20261203):
    """GBM terminal-price simulation with reproducible seed and Wilson 95% interval."""
    if not isinstance(paths,int) or not 100 <= paths <= 2_000_000:
        raise ValueError("paths must be an integer from 100 to 2,000,000")
    if not all(math.isfinite(x) for x in (spot,threshold,horizon_years,drift,volatility)):
        raise ValueError("All numeric inputs must be finite")
    if spot <= 0 or threshold <= 0 or horizon_years <= 0 or volatility <= 0:
        raise ValueError("spot, threshold, horizon and volatility must be positive")
    rng=random.Random(seed)
    mean_log=(drift-0.5*volatility**2)*horizon_years
    sd_log=volatility*math.sqrt(horizon_years)
    terminal=[spot*math.exp(mean_log+sd_log*rng.gauss(0,1)) for _ in range(paths)]
    wins=sum(x>threshold for x in terminal); q=wins/paths
    se=math.sqrt(q*(1-q)/paths); z=1.959963984540054
    denom=1+z*z/paths
    center=(q+z*z/(2*paths))/denom
    half=z*math.sqrt(q*(1-q)/paths+z*z/(4*paths*paths))/denom
    ordered=sorted(terminal)
    median=(ordered[(paths-1)//2]+ordered[paths//2])/2
    return MonteCarloForecast(spot,threshold,paths,horizon_years,drift,volatility,q,se,max(0,center-half),min(1,center+half),math.fsum(terminal)/paths,median)
