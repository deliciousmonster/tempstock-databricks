# Databricks notebook source

# COMMAND ----------

# MAGIC %md
# MAGIC # Does US temperature lead CDW? Every number here comes from `weather_signal.analysis`.

# COMMAND ----------

from weather_signal.analysis import stats

gold, silver = "workspace.gold", "workspace.silver"
idx = spark.table(f"{gold}.temp_index_daily").toPandas().set_index("date")["index_c"]
px = spark.table(f"{silver}.prices_daily").toPandas()
closes = px.pivot(index="trade_date", columns="ticker", values="close").sort_index()

# COMMAND ----------

# MAGIC %md
# MAGIC CDW returns, residualized on SPY and XLK over prior data only, against the anomaly.

# COMMAND ----------

rets = closes.apply(stats.returns)
resid = stats.residualize(rets["CDW"], rets[["SPY", "XLK"]])
anomaly = idx.reindex(resid.index)
print(stats.lagged_xcorr(anomaly, resid))
print("granger significant after Bonferroni:", stats.granger_significant(anomaly, resid))

# COMMAND ----------

# MAGIC %md
# MAGIC The walk-forward backtest (`analysis.backtest`) runs in stage 4, once the backfill lands.
