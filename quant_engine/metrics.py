"""Forecast-quality metrics for probabilities and binary outcomes."""
import math

def _validate(probabilities,outcomes):
    if len(probabilities)!=len(outcomes) or not probabilities: raise ValueError("non-empty equal-length arrays required")
    for p,y in zip(probabilities,outcomes):
        if not math.isfinite(p) or not 0<=p<=1 or y not in (0,1,False,True): raise ValueError("probabilities must be [0,1], outcomes binary")

def brier_score(probabilities,outcomes):
    _validate(probabilities,outcomes)
    return math.fsum((p-int(y))**2 for p,y in zip(probabilities,outcomes))/len(outcomes)

def log_loss(probabilities,outcomes,epsilon=1e-15):
    _validate(probabilities,outcomes)
    if not 0<epsilon<0.5: raise ValueError("epsilon must be between 0 and 0.5")
    terms=[]
    for p,y in zip(probabilities,outcomes):
        p=min(1-epsilon,max(epsilon,p)); y=int(y)
        terms.append(-(y*math.log(p)+(1-y)*math.log1p(-p)))
    return math.fsum(terms)/len(terms)

def calibration_bins(probabilities,outcomes,bins=10):
    _validate(probabilities,outcomes)
    if not isinstance(bins,int) or not 2<=bins<=50: raise ValueError("bins must be 2..50")
    result=[]
    for i in range(bins):
        members=[(p,int(y)) for p,y in zip(probabilities,outcomes) if i/bins<=p<(i+1)/bins or (i==bins-1 and p==1)]
        if members:
            result.append({"lower":i/bins,"upper":(i+1)/bins,"count":len(members),"mean_forecast":math.fsum(p for p,_ in members)/len(members),"observed_frequency":math.fsum(y for _,y in members)/len(members)})
    return result
