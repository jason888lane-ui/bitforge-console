# BITFORGE Ω QUANT — Research Engine

This package adds a research-only BTC binary-outcome probability engine. It is separate from mining worker balances, Bitcoin RPC, share validation, and pool payouts.

## Included
- Recombining CRR-style binomial terminal-price distribution.
- GBM Monte Carlo simulation with reproducible seeds and Wilson 95% confidence interval.
- Binary-contract expected value after fees, slippage, and uncertainty haircut.
- Fractional Kelly sizing with a hard allocation cap.
- Brier score, log loss, calibration table, and standard-library unit tests.

## Mathematics
For n steps and dt=T/n: u=exp(sigma*sqrt(dt)), d=exp(-sigma*sqrt(dt)). The physical up-step probability is p=(exp(mu*dt)-d)/(u-d). It is not the risk-neutral probability used for derivative pricing. Inputs that imply p outside [0,1] are rejected, not clipped.

Terminal prices are S(T,k)=S0*u^k*d^(n-k). The strict settlement event S(T,k)>K is summed using binomial log-PMF terms to reduce numerical underflow.

Monte Carlo uses geometric Brownian motion: S_T=S_0*exp((mu-sigma^2/2)T+sigma*sqrt(T)*Z), Z~N(0,1).

For a $1 binary payout purchased at cost c, gross expected value is q-c. The helper subtracts fees, slippage, and a probability uncertainty haircut. Fractional Kelly uses f=max(0,(q-c)/(1-c)), then applies a fraction and hard cap. Outputs are research ceilings, not order instructions.

## Run tests

    python -m unittest discover -s quant_engine/tests -v

## Example

    from quant_engine import binomial_forecast, monte_carlo_forecast, binary_contract_edge
    b = binomial_forecast(spot=95000, threshold=95100, horizon_years=5/(365*24*60), drift=0.0, volatility=0.65, steps=120)
    m = monte_carlo_forecast(spot=95000, threshold=95100, horizon_years=5/(365*24*60), drift=0.0, volatility=0.65, paths=50000, seed=42)
    edge = binary_contract_edge(m.probability_above, ask_price=0.48, fee_per_contract=0.01, slippage_per_contract=0.005, uncertainty_buffer=0.03)

## Safety and production boundary
- No exchange connector, wallet, private key, signing, order placement, or live trading loop is included.
- A positive modeled edge is not guaranteed profit. Validate market rules, settlement oracle, liquidity, fees, queue position, latency, and data quality.
- Calibrate with historical data, then use out-of-sample and walk-forward tests. Record forecasts before settlement to prevent hindsight bias.
- Compare calibration and realized net performance across market regimes. Stop signals when data quality or calibration gates fail.
- Mining customer balances and pool reserves must remain isolated from future trading capital and ledger.

No third-party income claim or daily return target is assumed.
