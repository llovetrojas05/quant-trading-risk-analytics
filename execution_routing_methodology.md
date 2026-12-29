# Execution-routing experiment: method and assumptions

## Objective
Test whether historical execution-cost differences across venues can support a cost-aware routing policy that generalises to later periods.

## Chronological design
- **Training:** 1 January–31 December 2025.
- **Validation:** 1 January–31 March 2026.
- **Test:** 1 April–30 June 2026.

The route policy is estimated once from the training set and frozen before validation and test evaluation.

## Policy estimation
For each market regime and execution venue, estimate the weighted all-in execution-cost rate:

`cost_rate(venue, regime) = sum(total_costs) / sum(quantity * entry_price)`

For each market regime, select the venue with the lowest training-period cost rate. The same choice is applied to every subsequent trade in that regime. The routed counterfactual cost is:

`estimated_routed_cost = trade_notional * selected_training_cost_rate`

`routed_net_pnl = observed_gross_pnl - estimated_routed_cost`

The rule uses only a pre-trade descriptor (`market_condition`) and venue cost estimates learned from the training period. It does not use future trade outcomes to select a venue.

## Test-period uncertainty
The average cost saving per trade is bootstrapped by resampling daily average savings with replacement (5,000 replicates). This preserves the day as the resampling unit and is preferable to treating every trade as fully independent, although it does not address longer-range time dependence.

## Result
The training-period policy selects Venue_A for Calm, Normal and Volatile conditions. In the April–June 2026 test period, estimated savings total 667.57 synthetic currency units (16.71% of observed test-period costs). Mean savings are 0.2576 per trade, with a 95% daily-block bootstrap interval of approximately [0.2332, 0.2845].

## Interpretation limits
- All trades and cost observations are synthetic.
- The counterfactual assumes every venue is available for every trade.
- It assumes no venue capacity limits, queue position, latency, market impact, rejection risk, fill-probability differences or routing fees.
- The cost-rate estimate is a historical average, not an executable quote.
- Gross trade P&L is held constant under counterfactual routing; only execution costs change.
- The policy reduces execution friction but does not make the simulated trading system profitable.
