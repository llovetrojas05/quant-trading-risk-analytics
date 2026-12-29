"""
Transaction Performance & Risk Analytics
Synthetic portfolio case study. Rebuilds the descriptive metrics, segment inference,
and chronological execution-routing experiment.

Run from repository root:
    pip install -r requirements.txt
    python analysis.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import t as student_t

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "synthetic_trades_15000.csv"
OUTPUTS = ROOT / "outputs"
OUTPUTS.mkdir(exist_ok=True)
SEED = 20261229
N_BOOT = 5000

df = pd.read_csv(DATA, parse_dates=["timestamp"]).sort_values("timestamp").reset_index(drop=True)

# ---------------------------- Data quality ----------------------------
required = ["trade_id","timestamp","venue","strategy","market_condition","quantity",
            "entry_price","exit_price","risk_unit","gross_pnl","total_costs","net_pnl"]
missing = sorted(set(required) - set(df.columns))
if missing:
    raise ValueError(f"Dataset is missing required columns: {missing}")
if df.trade_id.duplicated().any():
    raise ValueError("Duplicate trade_id values found.")
if df.isna().any().any():
    raise ValueError("Missing values found.")
if not np.allclose(df.gross_pnl - df.total_costs, df.net_pnl, atol=0.011):
    raise ValueError("Gross P&L less costs does not reconcile to net P&L.")
if (df[["quantity","entry_price","exit_price","risk_unit"]] <= 0).any().any():
    raise ValueError("Non-positive quantity, price, or risk_unit found.")
price_pnl = np.where(df.side.eq("Long"),
                     (df.exit_price-df.entry_price)*df.quantity,
                     (df.entry_price-df.exit_price)*df.quantity)
if not np.allclose(price_pnl, df.gross_pnl, atol=0.02):
    raise ValueError("Price/quantity P&L reconciliation failed.")

# ---------------------------- Overall KPIs ----------------------------
r = df.net_return_R.to_numpy()
gross_profit = df.loc[df.net_pnl > 0, "net_pnl"].sum()
gross_loss = -df.loc[df.net_pnl < 0, "net_pnl"].sum()
equity = df.net_pnl.cumsum()
drawdown = equity - np.maximum.accumulate(np.r_[0.0, equity.to_numpy()])[1:]
q05, q01 = np.quantile(r, [0.05, 0.01])
overall = pd.DataFrame([
    ["Trade count",len(df)],
    ["Gross P&L",df.gross_pnl.sum()],
    ["Execution costs",df.total_costs.sum()],
    ["Net P&L",df.net_pnl.sum()],
    ["Win rate",(df.net_pnl>0).mean()],
    ["Mean net return (R)",r.mean()],
    ["Median net return (R)",np.median(r)],
    ["Profit Factor",gross_profit/gross_loss],
    ["Maximum trade-ledger drawdown",drawdown.min()],
    ["5% VaR (R loss)",-q05],
    ["5% CVaR (R loss)",-r[r<=q05].mean()],
    ["1% VaR (R loss)",-q01],
],columns=["metric","value"])
overall.to_csv(OUTPUTS/"overall_kpis.csv",index=False)

# ----------------------- Segment comparisons -------------------------
def segment_summary(g):
    return pd.Series({
        "trades":len(g),
        "net_pnl":g.net_pnl.sum(),
        "win_rate":(g.net_pnl>0).mean(),
        "mean_net_return_R":g.net_return_R.mean(),
        "total_costs":g.total_costs.sum()
    })
for factor in ["venue","strategy","market_condition","asset"]:
    df.groupby(factor).apply(segment_summary,include_groups=False).reset_index().to_csv(
        OUTPUTS/f"{factor}_summary.csv",index=False)

def welch_test(a,b):
    a=np.asarray(a); b=np.asarray(b)
    va,vb=np.var(a,ddof=1),np.var(b,ddof=1)
    se=np.sqrt(va/len(a)+vb/len(b))
    t=(a.mean()-b.mean())/se
    dof=(va/len(a)+vb/len(b))**2/((va/len(a))**2/(len(a)-1)+(vb/len(b))**2/(len(b)-1))
    return t,dof,2*student_t.sf(abs(t),dof)

test_rows=[]
for factor in ["venue","strategy","market_condition"]:
    levels=sorted(df[factor].unique())
    for i in range(len(levels)):
        for j in range(i+1,len(levels)):
            a=df.loc[df[factor]==levels[i],"net_return_R"].to_numpy()
            b=df.loc[df[factor]==levels[j],"net_return_R"].to_numpy()
            t,dof,p=welch_test(a,b)
            test_rows.append({"factor":factor,"group_1":levels[i],"group_2":levels[j],
                              "mean_difference_R":a.mean()-b.mean(),
                              "welch_t":t,"degrees_freedom":dof,"p_value":p})
tests=pd.DataFrame(test_rows)
order=np.argsort(tests.p_value.to_numpy())
p_sorted=tests.p_value.to_numpy()[order]
p_adjusted_sorted=np.maximum.accumulate(np.minimum(1,(len(p_sorted)-np.arange(len(p_sorted)))*p_sorted))
p_adjusted=np.empty(len(p_sorted)); p_adjusted[order]=p_adjusted_sorted
tests["p_value_holm"]=p_adjusted
tests["significant_holm_5pct"]=tests.p_value_holm<.05
tests.to_csv(OUTPUTS/"welch_tests_holm.csv",index=False)

# -------------------- Chronological routing policy -------------------
train_end=pd.Timestamp("2025-12-31 23:59:59")
validation_end=pd.Timestamp("2026-03-31 23:59:59")
df["period"]=np.where(df.timestamp<=train_end,"Train",
              np.where(df.timestamp<=validation_end,"Validation","Test"))
df["notional"]=df.quantity*df.entry_price
train=df.loc[df.period=="Train"].copy()

# Weighted all-in cost rate learned exclusively from TRAIN.
rates=(train.groupby(["market_condition","venue"])
       .agg(total_cost=("total_costs","sum"),
            total_notional=("notional","sum"),
            trades=("trade_id","size"))
       .reset_index())
rates["estimated_cost_rate"]=rates.total_cost/rates.total_notional
policy=(rates.sort_values(["market_condition","estimated_cost_rate"])
        .groupby("market_condition",as_index=False).first()
        .rename(columns={"venue":"selected_venue",
                         "estimated_cost_rate":"selected_cost_rate"}))

# Freeze policy and apply same rule to every later period.
df=df.merge(policy[["market_condition","selected_venue","selected_cost_rate"]],
            on="market_condition",how="left",validate="many_to_one")
df["routed_cost_estimate"]=df.notional*df.selected_cost_rate
df["routed_net_pnl"]=df.gross_pnl-df.routed_cost_estimate
df["cost_saving"]=df.total_costs-df.routed_cost_estimate
df["routed_net_return_R"]=df.routed_net_pnl/df.risk_unit

def summarize(block,pnl_col,return_col,costs_col):
    pnl=block[pnl_col].to_numpy()
    ret=block[return_col].to_numpy()
    gains=pnl[pnl>0].sum()
    losses=-pnl[pnl<0].sum()
    eq=np.cumsum(pnl)
    peak=np.maximum.accumulate(np.r_[0.0,eq])[1:]
    dd=eq-peak
    return {
        "trades":len(block),"net_pnl":pnl.sum(),"costs":block[costs_col].sum(),
        "win_rate":(pnl>0).mean(),"mean_R":ret.mean(),
        "profit_factor":gains/losses if losses>0 else np.nan,
        "max_trade_level_drawdown":dd.min()
    }

eval_rows=[]
for period in ["Train","Validation","Test"]:
    g=df.loc[df.period==period]
    base=summarize(g,"net_pnl","net_return_R","total_costs")
    routed=summarize(g,"routed_net_pnl","routed_net_return_R","routed_cost_estimate")
    eval_rows.append({
        "period":period,"trades":len(g),
        "baseline_net_pnl":base["net_pnl"],"routed_net_pnl":routed["net_pnl"],
        "baseline_costs":base["costs"],"routed_estimated_costs":routed["costs"],
        "cost_savings":g.cost_saving.sum(),
        "baseline_mean_R":base["mean_R"],"routed_mean_R":routed["mean_R"],
        "baseline_profit_factor":base["profit_factor"],"routed_profit_factor":routed["profit_factor"],
        "baseline_drawdown":base["max_trade_level_drawdown"],
        "routed_drawdown":routed["max_trade_level_drawdown"],
        "mean_saving_per_trade":g.cost_saving.mean()
    })
evaluation=pd.DataFrame(eval_rows)

# ------------------- Daily block bootstrap on TEST -------------------
test=df.loc[df.period=="Test"].copy()
test["trade_date"]=test.timestamp.dt.date
daily=test.groupby("trade_date").agg(
    daily_saving=("cost_saving","sum"),
    daily_trades=("trade_id","size")
).reset_index()
daily["saving_per_trade"]=daily.daily_saving/daily.daily_trades
rng=np.random.default_rng(SEED)
values=daily.saving_per_trade.to_numpy()
boot=np.array([rng.choice(values,len(values),replace=True).mean() for _ in range(N_BOOT)])
ci_low,ci_high=np.quantile(boot,[.025,.975])
bootstrap=pd.DataFrame([{
    "test_days":len(daily),"test_trades":len(test),
    "mean_saving_per_trade":test.cost_saving.mean(),
    "bootstrap_95_ci_low":ci_low,"bootstrap_95_ci_high":ci_high,
    "positive_saving_days_share":(daily.daily_saving>0).mean(),
    "bootstrap_replicates":N_BOOT
}])

# ----------------------------- Outputs --------------------------------
rates.to_csv(OUTPUTS/"venue_cost_rates_train.csv",index=False)
policy.to_csv(OUTPUTS/"routing_policy_learned_on_train.csv",index=False)
evaluation.to_csv(OUTPUTS/"oos_policy_evaluation.csv",index=False)
bootstrap.to_csv(OUTPUTS/"test_savings_block_bootstrap.csv",index=False)
daily.to_csv(OUTPUTS/"test_daily_cost_savings.csv",index=False)
df.to_csv(OUTPUTS/"trades_with_routing_evaluation.csv",index=False)

print("DATA QUALITY: passed")
print(f"Trades: {len(df):,}; unique IDs: {df.trade_id.nunique():,}; missing cells: {df.isna().sum().sum()}")
print("\nTRAIN-LEARNED ROUTING POLICY")
print(policy[["market_condition","selected_venue","selected_cost_rate"]].to_string(index=False))
print("\nCHRONOLOGICAL EVALUATION")
print(evaluation.round(4).to_string(index=False))
print("\nTEST DAILY-BLOCK BOOTSTRAP")
print(bootstrap.round(4).to_string(index=False))
