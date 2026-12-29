# Transaction Performance & Risk Analytics

**Quantitative Analytics portfolio project · Synthetic trading data**

A reproducible audit of a simulated 15,000-trade ledger, covering data validation, net performance, execution costs, tail risk, segment comparisons and a train/validation/test execution-routing experiment.

> **Disclosure:** the full ledger is synthetic. Results are not evidence of live-market returns or a profitable trading strategy.

## Key result
A venue-routing rule was learned using training-period execution-cost rates (2025), frozen, then applied to validation (Q1 2026) and test (Q2 2026). On the test period, the counterfactual reduces estimated execution costs by 667.57 synthetic units (16.71% of the observed cost base). The mean saving is 0.2576 per trade, with a 95% daily-block bootstrap interval [0.2332, 0.2845]. Net P&L remains negative.

## Project structure
- `data/synthetic_trades_15000.csv` — synthetic transaction history
- `analysis.py` — reproduces route selection, OOS evaluation and bootstrap
- `execution_routing_methodology.md` — assumptions and method
- `outputs/` — policy, venue rates, OOS results, bootstrap data and tables
- `figures/` — research plots
- `report.qmd` — Quarto research report source
- `site/` — GitHub Pages-ready static portfolio site and interactive dashboard
- `_quarto.yml` — optional Quarto site configuration

## Reproduce the analysis
```bash
pip install -r requirements.txt
python analysis.py
```
Dependencies: pandas, numpy, scipy.

To render the Quarto report:
```bash
quarto render report.qmd
```
The source file reads `data/synthetic_trades_15000.csv`.

## Important modelling limitations
The counterfactual assumes all venues are accessible to every trade and that gross trade P&L is unchanged under alternative routing. It does not simulate latency, capacity, queue priority, market impact, rejected orders or differences in fill probability. The maximum drawdown is trade-ledger drawdown, not mark-to-market portfolio drawdown.
