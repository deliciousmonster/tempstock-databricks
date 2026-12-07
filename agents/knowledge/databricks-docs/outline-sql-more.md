---
name: outline-sql-more
description: 'Index of databricks-docs, sql-more: 5 pages (Databricks SQL concepts; Data warehousing architecture; Requirements for standalone pipelines; Use standalone streaming tables, and more), each with its sections, linked to the original; read to find where the source covers a topic'
metadata:
  type: reference
generated: knowledge outline
sources:
  - {source: "databricks-docs", path: "sql/get-started/concepts.md"}
  - {source: "databricks-docs", path: "sql/get-started/data-warehousing-concepts.md"}
  - {source: "databricks-docs", path: "sql/mv-st/compute.md"}
  - {source: "databricks-docs", path: "sql/mv-st/streaming.md"}
  - {source: "databricks-docs", path: "sql/mv-st/using-python.md"}
---

# databricks-docs: sql-more

Written by `knowledge outline` from every page of this folder; never edit it. Each entry links to the original, and each section to its place on the page. The notes beside this one carry the detail on key points.

- [Databricks SQL concepts](https://docs.databricks.com/aws/en/sql/get-started/concepts)
  - [Interfaces and tools](https://docs.databricks.com/aws/en/sql/get-started/concepts#interfaces-and-tools)
  - [Queries and computation](https://docs.databricks.com/aws/en/sql/get-started/concepts#queries-and-computation)
  - [Data management](https://docs.databricks.com/aws/en/sql/get-started/concepts#data-management)
  - [Authentication and authorization](https://docs.databricks.com/aws/en/sql/get-started/concepts#authentication-and-authorization)
- [Data warehousing architecture](https://docs.databricks.com/aws/en/sql/get-started/data-warehousing-concepts)
  - [Data warehousing in your lakehouse](https://docs.databricks.com/aws/en/sql/get-started/data-warehousing-concepts#data-warehousing-in-your-lakehouse)
  - [What is Databricks SQL?](https://docs.databricks.com/aws/en/sql/get-started/data-warehousing-concepts#what-is-databricks-sql)
  - [Data modeling on Databricks](https://docs.databricks.com/aws/en/sql/get-started/data-warehousing-concepts#data-modeling-on-databricks)
    - [Medallion architecture](https://docs.databricks.com/aws/en/sql/get-started/data-warehousing-concepts#medallion-architecture)
    - [Bronze layer](https://docs.databricks.com/aws/en/sql/get-started/data-warehousing-concepts#bronze-layer)
    - [Silver layer](https://docs.databricks.com/aws/en/sql/get-started/data-warehousing-concepts#silver-layer)
    - [Gold layer](https://docs.databricks.com/aws/en/sql/get-started/data-warehousing-concepts#gold-layer)
  - [Next steps](https://docs.databricks.com/aws/en/sql/get-started/data-warehousing-concepts#next-steps)
- [Requirements for standalone pipelines](https://docs.databricks.com/aws/en/sql/mv-st/compute)
  - [Requirements](https://docs.databricks.com/aws/en/sql/mv-st/compute#requirements)
    - [Permissions to create or refresh](https://docs.databricks.com/aws/en/sql/mv-st/compute#permissions-to-create-or-refresh)
  - [Source table requirements](https://docs.databricks.com/aws/en/sql/mv-st/compute#source-table-requirements)
  - [SQL warehouses](https://docs.databricks.com/aws/en/sql/mv-st/compute#sql-warehouses)
  - [Notebooks](https://docs.databricks.com/aws/en/sql/mv-st/compute#notebooks)
    - [Serverless general compute](https://docs.databricks.com/aws/en/sql/mv-st/compute#serverless-general-compute)
    - [Serverless general compute requirements](https://docs.databricks.com/aws/en/sql/mv-st/compute#serverless-general-compute-requirements)
    - [Limitations](https://docs.databricks.com/aws/en/sql/mv-st/compute#limitations)
  - [Query requirements](https://docs.databricks.com/aws/en/sql/mv-st/compute#query-requirements)
  - [Regional availability](https://docs.databricks.com/aws/en/sql/mv-st/compute#regional-availability)
- [Use standalone streaming tables](https://docs.databricks.com/aws/en/sql/mv-st/streaming)
  - [Requirements](https://docs.databricks.com/aws/en/sql/mv-st/streaming#requirements)
  - [Create streaming tables](https://docs.databricks.com/aws/en/sql/mv-st/streaming#create-streaming-tables)
    - [Compute used for refresh](https://docs.databricks.com/aws/en/sql/mv-st/streaming#compute-used-for-refresh)
    - [Load files with Auto Loader](https://docs.databricks.com/aws/en/sql/mv-st/streaming#load-files-with-auto-loader)
    - [Streaming ingestion from other sources](https://docs.databricks.com/aws/en/sql/mv-st/streaming#streaming-ingestion-from-other-sources)
    - [Apply change data capture (CDC) with Auto CDC flows](https://docs.databricks.com/aws/en/sql/mv-st/streaming#apply-change-data-capture-cdc-with-auto-cdc-flows)
    - [Apply selective batch replacement with REPLACE WHERE flows](https://docs.databricks.com/aws/en/sql/mv-st/streaming#apply-selective-batch-replacement-with-replace-where-flows)
    - [Apply partial snapshot replacement with REPLACE USING flows](https://docs.databricks.com/aws/en/sql/mv-st/streaming#apply-partial-snapshot-replacement-with-replace-using-flows)
    - [Ingest new data only](https://docs.databricks.com/aws/en/sql/mv-st/streaming#ingest-new-data-only)
    - [Runtime version](https://docs.databricks.com/aws/en/sql/mv-st/streaming#runtime-version)
    - [Hide sensitive data](https://docs.databricks.com/aws/en/sql/mv-st/streaming#hide-sensitive-data)
  - [Refresh a streaming table](https://docs.databricks.com/aws/en/sql/mv-st/streaming#refresh-a-streaming-table)
    - [How refresh works](https://docs.databricks.com/aws/en/sql/mv-st/streaming#how-refresh-works)
    - [Fully refresh a streaming table](https://docs.databricks.com/aws/en/sql/mv-st/streaming#fully-refresh-a-streaming-table)
    - [Schedule and monitor refreshes](https://docs.databricks.com/aws/en/sql/mv-st/streaming#schedule-and-monitor-refreshes)
  - [Control access to streaming tables](https://docs.databricks.com/aws/en/sql/mv-st/streaming#control-access-to-streaming-tables)
    - [Grant privileges to a streaming table](https://docs.databricks.com/aws/en/sql/mv-st/streaming#grant-privileges-to-a-streaming-table)
    - [Revoke privileges from a streaming table](https://docs.databricks.com/aws/en/sql/mv-st/streaming#revoke-privileges-from-a-streaming-table)
    - [Change the owner of a streaming table](https://docs.databricks.com/aws/en/sql/mv-st/streaming#change-the-owner-of-a-streaming-table)
    - [When the owner loses privileges to source tables](https://docs.databricks.com/aws/en/sql/mv-st/streaming#when-the-owner-loses-privileges-to-source-tables)
  - [Permanently delete records from a streaming table](https://docs.databricks.com/aws/en/sql/mv-st/streaming#permanently-delete-records-from-a-streaming-table)
  - [Monitor runs using query history](https://docs.databricks.com/aws/en/sql/mv-st/streaming#monitor-runs-using-query-history)
  - [Access streaming tables from external clients](https://docs.databricks.com/aws/en/sql/mv-st/streaming#access-streaming-tables-from-external-clients)
  - [Additional resources](https://docs.databricks.com/aws/en/sql/mv-st/streaming#additional-resources)
- [Use Python with standalone pipelines](https://docs.databricks.com/aws/en/sql/mv-st/using-python)
  - [Requirements](https://docs.databricks.com/aws/en/sql/mv-st/using-python#requirements)
  - [Define tables with the pipelines decorators](https://docs.databricks.com/aws/en/sql/mv-st/using-python#define-tables-with-the-pipelines-decorators)
    - [Define a materialized view](https://docs.databricks.com/aws/en/sql/mv-st/using-python#define-a-materialized-view)
    - [Define a streaming table](https://docs.databricks.com/aws/en/sql/mv-st/using-python#define-a-streaming-table)
    - [Refresh a table](https://docs.databricks.com/aws/en/sql/mv-st/using-python#refresh-a-table)
    - [Configure the table](https://docs.databricks.com/aws/en/sql/mv-st/using-python#configure-the-table)
    - [Unsupported APIs](https://docs.databricks.com/aws/en/sql/mv-st/using-python#unsupported-apis)
  - [Submit SQL statements with `spark.sql()`](https://docs.databricks.com/aws/en/sql/mv-st/using-python#submit-sql-statements-with-sparksql)
    - [Create a materialized view](https://docs.databricks.com/aws/en/sql/mv-st/using-python#create-a-materialized-view)
    - [Create a streaming table](https://docs.databricks.com/aws/en/sql/mv-st/using-python#create-a-streaming-table)
    - [Refresh a materialized view or streaming table](https://docs.databricks.com/aws/en/sql/mv-st/using-python#refresh-a-materialized-view-or-streaming-table)
    - [Parameterize statements](https://docs.databricks.com/aws/en/sql/mv-st/using-python#parameterize-statements)
    - [Run other statements](https://docs.databricks.com/aws/en/sql/mv-st/using-python#run-other-statements)
  - [Limitations](https://docs.databricks.com/aws/en/sql/mv-st/using-python#limitations)
  - [Additional resources](https://docs.databricks.com/aws/en/sql/mv-st/using-python#additional-resources)
