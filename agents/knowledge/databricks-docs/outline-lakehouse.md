---
name: outline-lakehouse
description: 'Index of databricks-docs, lakehouse: 2 pages (What are ACID guarantees on Databricks?; What is the medallion lakehouse architecture?), each with its sections, linked to the original; read to find where the source covers a topic'
metadata:
  type: reference
generated: knowledge outline
sources:
  - {source: "databricks-docs", path: "lakehouse/acid.md"}
  - {source: "databricks-docs", path: "lakehouse/medallion.md"}
---

# databricks-docs: lakehouse

Written by `knowledge outline` from every page of this folder; never edit it. Each entry links to the original, and each section to its place on the page. The notes beside this one carry the detail on key points.

- [What are ACID guarantees on Databricks?](https://docs.databricks.com/aws/en/lakehouse/acid)
  - [How are transactions scoped on Databricks?](https://docs.databricks.com/aws/en/lakehouse/acid#how-are-transactions-scoped-on-databricks)
  - [How does Databricks implement atomicity?](https://docs.databricks.com/aws/en/lakehouse/acid#how-does-databricks-implement-atomicity)
  - [How does Databricks implement durability?](https://docs.databricks.com/aws/en/lakehouse/acid#how-does-databricks-implement-durability)
  - [How does Databricks implement consistency?](https://docs.databricks.com/aws/en/lakehouse/acid#how-does-databricks-implement-consistency)
  - [How does Databricks implement isolation?](https://docs.databricks.com/aws/en/lakehouse/acid#how-does-databricks-implement-isolation)
  - [Does Delta Lake support multi-table transactions?](https://docs.databricks.com/aws/en/lakehouse/acid#does-delta-lake-support-multi-table-transactions)
  - [What does it mean that Delta Lake supports multi-cluster writes?](https://docs.databricks.com/aws/en/lakehouse/acid#what-does-it-mean-that-delta-lake-supports-multi-cluster-writes)
- [What is the medallion lakehouse architecture?](https://docs.databricks.com/aws/en/lakehouse/medallion)
  - [Medallion architecture as a data design pattern](https://docs.databricks.com/aws/en/lakehouse/medallion#medallion-architecture-as-a-data-design-pattern)
  - [Example medallion architecture](https://docs.databricks.com/aws/en/lakehouse/medallion#example-medallion-architecture)
  - [Ingest raw data to the bronze layer](https://docs.databricks.com/aws/en/lakehouse/medallion#ingest-raw-data-to-the-bronze-layer)
    - [Limit data cleanup or validation](https://docs.databricks.com/aws/en/lakehouse/medallion#limit-data-cleanup-or-validation)
  - [Validate and deduplicate data in the silver layer](https://docs.databricks.com/aws/en/lakehouse/medallion#validate-and-deduplicate-data-in-the-silver-layer)
    - [Build silver tables from the bronze layer](https://docs.databricks.com/aws/en/lakehouse/medallion#build-silver-tables-from-the-bronze-layer)
    - [Enforce data quality](https://docs.databricks.com/aws/en/lakehouse/medallion#enforce-data-quality)
    - [Start modeling data](https://docs.databricks.com/aws/en/lakehouse/medallion#start-modeling-data)
  - [Power analytics with the gold layer](https://docs.databricks.com/aws/en/lakehouse/medallion#power-analytics-with-the-gold-layer)
    - [Align with business logic and requirements](https://docs.databricks.com/aws/en/lakehouse/medallion#align-with-business-logic-and-requirements)
    - [Create aggregates tailored for analytics and reporting](https://docs.databricks.com/aws/en/lakehouse/medallion#create-aggregates-tailored-for-analytics-and-reporting)
    - [Optimize for performance in queries and dashboards](https://docs.databricks.com/aws/en/lakehouse/medallion#optimize-for-performance-in-queries-and-dashboards)
    - [Control costs by adjusting the frequency of data ingestion](https://docs.databricks.com/aws/en/lakehouse/medallion#control-costs-by-adjusting-the-frequency-of-data-ingestion)
