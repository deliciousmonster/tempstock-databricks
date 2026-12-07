---
name: outline-reference
description: 'Index of databricks-docs, reference: 7 pages (Databricks reference documentation; Jobs API 2.0; Updating from Jobs API 2.0 to 2.1; Updating from Jobs API 2.1 to 2.2, and more), each with its sections, linked to the original; read to find where the source covers a topic'
metadata:
  type: reference
generated: knowledge outline
sources:
  - {source: "databricks-docs", path: "reference/api.md"}
  - {source: "databricks-docs", path: "reference/jobs-2.0-api.md"}
  - {source: "databricks-docs", path: "reference/jobs-api-2-1-updates.md"}
  - {source: "databricks-docs", path: "reference/jobs-api-2-2-updates.md"}
  - {source: "databricks-docs", path: "reference/mlflow-api.md"}
  - {source: "databricks-docs", path: "reference/scim-2-1.md"}
  - {source: "databricks-docs", path: "reference/spark.md"}
---

# databricks-docs: reference

Written by `knowledge outline` from every page of this folder; never edit it. Each entry links to the original, and each section to its place on the page. The notes beside this one carry the detail on key points.

- [Databricks reference documentation](https://docs.databricks.com/aws/en/reference/api)
  - [REST API reference](https://docs.databricks.com/aws/en/reference/api#rest-api-reference)
  - [Python reference](https://docs.databricks.com/aws/en/reference/api#python-reference)
    - [AI and ML Python APIs](https://docs.databricks.com/aws/en/reference/api#ai-and-ml-python-apis)
  - [Scala reference](https://docs.databricks.com/aws/en/reference/api#scala-reference)
  - [SQL reference](https://docs.databricks.com/aws/en/reference/api#sql-reference)
  - [Developer tools reference](https://docs.databricks.com/aws/en/reference/api#developer-tools-reference)
  - [Error reference](https://docs.databricks.com/aws/en/reference/api#error-reference)
  - [Additional resources](https://docs.databricks.com/aws/en/reference/api#additional-resources)
- [Jobs API 2.0](https://docs.databricks.com/aws/en/reference/jobs-2.0-api)
  - [Create](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#create)
    - [Example](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#example)
    - [Request structure](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#request-structure)
    - [Response structure](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#response-structure)
  - [List](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#list)
    - [Example](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#example-1)
    - [Response structure](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#response-structure-1)
  - [Delete](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#delete)
    - [Example](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#example-2)
    - [Request structure](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#request-structure-1)
  - [Get](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#get)
    - [Example](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#example-3)
    - [Request structure](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#request-structure-2)
    - [Response structure](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#response-structure-2)
  - [Reset](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#reset)
    - [Example](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#example-4)
    - [Request structure](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#request-structure-3)
  - [Update](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#update)
    - [Example](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#example-5)
    - [Request structure](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#request-structure-4)
  - [Run now](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#run-now)
    - [Example](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#example-6)
    - [Request structure](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#request-structure-5)
    - [Response structure](https://docs.databricks.com/aws/en/reference/jobs-2.0-api#response-structure-3)
- [Updating from Jobs API 2.0 to 2.1](https://docs.databricks.com/aws/en/reference/jobs-api-2-1-updates)
  - [API changes](https://docs.databricks.com/aws/en/reference/jobs-api-2-1-updates#api-changes)
  - [API client guide](https://docs.databricks.com/aws/en/reference/jobs-api-2-1-updates#api-client-guide)
    - [Create](https://docs.databricks.com/aws/en/reference/jobs-api-2-1-updates#create)
    - [Runs submit](https://docs.databricks.com/aws/en/reference/jobs-api-2-1-updates#runs-submit)
    - [Update](https://docs.databricks.com/aws/en/reference/jobs-api-2-1-updates#update)
    - [Reset](https://docs.databricks.com/aws/en/reference/jobs-api-2-1-updates#reset)
    - [List](https://docs.databricks.com/aws/en/reference/jobs-api-2-1-updates#list)
    - [Get](https://docs.databricks.com/aws/en/reference/jobs-api-2-1-updates#get)
    - [Runs get](https://docs.databricks.com/aws/en/reference/jobs-api-2-1-updates#runs-get)
    - [Runs get output](https://docs.databricks.com/aws/en/reference/jobs-api-2-1-updates#runs-get-output)
    - [Runs list](https://docs.databricks.com/aws/en/reference/jobs-api-2-1-updates#runs-list)
- [Updating from Jobs API 2.1 to 2.2](https://docs.databricks.com/aws/en/reference/jobs-api-2-2-updates)
  - [Jobs are queued by default](https://docs.databricks.com/aws/en/reference/jobs-api-2-2-updates#jobs-are-queued-by-default)
  - [Support for paging long task and task run lists](https://docs.databricks.com/aws/en/reference/jobs-api-2-2-updates#support-for-paging-long-task-and-task-run-lists)
  - [Changes to the `List jobs` and `List job runs` requests](https://docs.databricks.com/aws/en/reference/jobs-api-2-2-updates#changes-to-the-list-jobs-and-list-job-runs-requests)
  - [Get a single job](https://docs.databricks.com/aws/en/reference/jobs-api-2-2-updates#get-a-single-job)
  - [Get a single run](https://docs.databricks.com/aws/en/reference/jobs-api-2-2-updates#get-a-single-run)
- [MLflow API reference](https://docs.databricks.com/aws/en/reference/mlflow-api)
- [Account SCIM v2.1 API reference](https://docs.databricks.com/aws/en/reference/scim-2-1)
  - [Limits](https://docs.databricks.com/aws/en/reference/scim-2-1#limits)
- [Reference for Apache Spark APIs](https://docs.databricks.com/aws/en/reference/spark)
