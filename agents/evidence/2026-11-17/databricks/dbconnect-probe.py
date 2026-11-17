import time
from databricks.connect import DatabricksSession
t=time.time()
spark = DatabricksSession.builder.profile("weather-signal").serverless().getOrCreate()
df = spark.sql("select current_user() as u, current_catalog() as c, version() as v")
print(df.collect()[0].asDict(), f"{time.time()-t:.1f}s to first result")
t=time.time(); print(spark.range(1_000_000).selectExpr("sum(id) s").collect()[0].s, f"{time.time()-t:.1f}s")
