"""Conservative binary-contract edge and fractional Kelly sizing helpers."""
import math

def binary_contract_edge(probability,ask_price,fee_per_contract=0.0,slippage_per_contract=0.0,uncertainty_buffer=0.0):
    vals=(probability,ask_price,fee_per_contract,slippage_per_contract,uncertainty_buffer)
    if not all(math.isfinite(x) for x in vals): raise ValueError("Inputs must be finite")
    if not 0 <= probability <= 1 or not 0 < ask_price < 1: raise ValueError("invalid probability or ask price")
    if min(fee_per_contract,slippage_per_contract,uncertainty_buffer)<0: raise ValueError("costs and buffer cannot be negative")
    conservative=max(0.0,probability-uncertainty_buffer)
    total=ask_price+fee_per_contract+slippage_per_contract
    edge=conservative-total
    return {"raw_probability":probability,"conservative_probability":conservative,"total_cost":total,"expected_net_value_per_contract":edge,"eligible_for_paper_review":edge>0,"note":"Modeled edge is not guaranteed profit or executable liquidity."}

def fractional_kelly(probability,contract_cost,bankroll,fraction=0.25,max_bankroll_fraction=0.01):
    vals=(probability,contract_cost,bankroll,fraction,max_bankroll_fraction)
    if not all(math.isfinite(x) for x in vals): raise ValueError("Inputs must be finite")
    if not 0 <= probability <= 1 or not 0 < contract_cost < 1: raise ValueError("invalid probability or contract cost")
    if bankroll<0 or not 0<fraction<=1 or not 0<max_bankroll_fraction<=1: raise ValueError("invalid bankroll or sizing limits")
    full=max(0.0,(probability-contract_cost)/(1-contract_cost))
    applied=min(full*fraction,max_bankroll_fraction)
    return {"full_kelly_fraction":full,"fractional_kelly_multiplier":fraction,"bankroll_fraction_cap":max_bankroll_fraction,"recommended_research_allocation":bankroll*applied,"allocation_fraction":applied,"execution_enabled":False}
