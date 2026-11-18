# Databricks notebook source

# COMMAND ----------

# MAGIC %md
# MAGIC # Does US temperature lead WMT? Every number here comes from `weather_signal.analysis`.

# COMMAND ----------

from weather_signal.analysis import stats
from weather_signal.config import BENCHMARKS, PRIMARY

gold, silver = "workspace.gold", "workspace.silver"
idx = spark.table(f"{gold}.temp_index_daily").toPandas().set_index("date")["index_c"]
px = spark.table(f"{silver}.prices_daily").toPandas()
closes = px.pivot(index="trade_date", columns="ticker", values="close").sort_index()

# COMMAND ----------

# MAGIC %md
# MAGIC WMT returns, residualized on SPY and XLP over prior data only, against the anomaly. Both
# MAGIC benchmarks trade from 1998-12-22 (XLP's first session), so the residual starts there.

# COMMAND ----------

rets = closes[[PRIMARY, *BENCHMARKS]].apply(stats.returns).dropna()
resid = stats.residualize(rets[PRIMARY], rets[list(BENCHMARKS)])
anomaly = idx.reindex(resid.index)
print(stats.lagged_xcorr(anomaly, resid))
print("granger significant after Bonferroni:", stats.granger_significant(anomaly, resid))

# COMMAND ----------

# MAGIC %md
# MAGIC The walk-forward backtest (`analysis.backtest`) runs in stage 4, once the backfill lands.
