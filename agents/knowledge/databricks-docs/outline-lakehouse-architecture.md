---
name: outline-lakehouse-architecture
description: 'Index of databricks-docs, lakehouse-architecture: 1 page (Best practices for reliability), each with its sections, linked to the original; read to find where the source covers a topic'
metadata:
  type: reference
generated: knowledge outline
sources:
  - {source: "databricks-docs", path: "lakehouse-architecture/reliability/best-practices.md"}
---

# databricks-docs: lakehouse-architecture

Written by `knowledge outline` from every page of this folder; never edit it. Each entry links to the original, and each section to its place on the page. The notes beside this one carry the detail on key points.

- [Best practices for reliability](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices)
  - [1. Design for failure](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#1-design-for-failure)
    - [Use a data format that supports ACID transactions](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#use-a-data-format-that-supports-acid-transactions)
    - [Use a resilient distributed data engine for all workloads](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#use-a-resilient-distributed-data-engine-for-all-workloads)
    - [Automatically rescue invalid or nonconforming data](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#automatically-rescue-invalid-or-nonconforming-data)
    - [Configure jobs for automatic retries and termination](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#configure-jobs-for-automatic-retries-and-termination)
    - [Use scalable and production-grade model serving infrastructure](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#use-scalable-and-production-grade-model-serving-infrastructure)
    - [Use managed services where possible](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#use-managed-services-where-possible)
  - [2. Manage data quality](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#2-manage-data-quality)
    - [Use a layered storage architecture](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#use-a-layered-storage-architecture)
    - [Improve data integrity by reducing data redundancy](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#improve-data-integrity-by-reducing-data-redundancy)
    - [Actively manage schemas](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#actively-manage-schemas)
    - [Use constraints and data expectations](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#use-constraints-and-data-expectations)
    - [Take a data-centric approach to machine learning](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#take-a-data-centric-approach-to-machine-learning)
  - [3. Design for autoscaling](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#3-design-for-autoscaling)
    - [Enable autoscaling for ETL workloads](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#enable-autoscaling-for-etl-workloads)
    - [Enable autoscaling for SQL warehouse](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#enable-autoscaling-for-sql-warehouse)
  - [4. Test recovery procedures](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#4-test-recovery-procedures)
    - [Recover from Structured Streaming query failures](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#recover-from-structured-streaming-query-failures)
    - [Recover ETL jobs using data time travel capabilities](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#recover-etl-jobs-using-data-time-travel-capabilities)
    - [Leverage a job automation framework with built-in recovery](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#leverage-a-job-automation-framework-with-built-in-recovery)
    - [Configure high availability and disaster recovery](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#configure-high-availability-and-disaster-recovery)
  - [5. Automate deployments and workloads](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#5-automate-deployments-and-workloads)
  - [6. Monitor systems and workloads](https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices#6-monitor-systems-and-workloads)
