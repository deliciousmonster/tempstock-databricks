---
name: outline-lakewatch
description: 'Index of databricks-docs, lakewatch: 6 pages (Set up Lakewatch for your workspace; Scheduled detection rules; Streaming detection rules; Cloud storage, and more), each with its sections, linked to the original; read to find where the source covers a topic'
metadata:
  type: reference
generated: knowledge outline
sources:
  - {source: "databricks-docs", path: "lakewatch/admin/set-up-workspace.md"}
  - {source: "databricks-docs", path: "lakewatch/detections/scheduled-detection-rules.md"}
  - {source: "databricks-docs", path: "lakewatch/detections/streaming-detection-rules.md"}
  - {source: "databricks-docs", path: "lakewatch/ingest-data/ingestion-methods/cloud-storage.md"}
  - {source: "databricks-docs", path: "lakewatch/introduction-to-lakewatch.md"}
  - {source: "databricks-docs", path: "lakewatch/investigations.md"}
---

# databricks-docs: lakewatch

Written by `knowledge outline` from every page of this folder; never edit it. Each entry links to the original, and each section to its place on the page. The notes beside this one carry the detail on key points.

- [Set up Lakewatch for your workspace](https://docs.databricks.com/aws/en/lakewatch/admin/set-up-workspace)
  - [Requirements](https://docs.databricks.com/aws/en/lakewatch/admin/set-up-workspace#requirements)
  - [When you see the setup page](https://docs.databricks.com/aws/en/lakewatch/admin/set-up-workspace#when-you-see-the-setup-page)
  - [Complete setup](https://docs.databricks.com/aws/en/lakewatch/admin/set-up-workspace#complete-setup)
    - [Recommended configuration](https://docs.databricks.com/aws/en/lakewatch/admin/set-up-workspace#recommended-configuration)
    - [Custom configuration](https://docs.databricks.com/aws/en/lakewatch/admin/set-up-workspace#custom-configuration)
    - [Set up Lakewatch without CREATE CATALOG](https://docs.databricks.com/aws/en/lakewatch/admin/set-up-workspace#set-up-lakewatch-without-create-catalog)
  - [Switch environments](https://docs.databricks.com/aws/en/lakewatch/admin/set-up-workspace#switch-environments)
  - [Manage the environment after setup](https://docs.databricks.com/aws/en/lakewatch/admin/set-up-workspace#manage-the-environment-after-setup)
    - [Add a folder](https://docs.databricks.com/aws/en/lakewatch/admin/set-up-workspace#add-a-folder)
    - [Delete a folder](https://docs.databricks.com/aws/en/lakewatch/admin/set-up-workspace#delete-a-folder)
  - [Additional resources](https://docs.databricks.com/aws/en/lakewatch/admin/set-up-workspace#additional-resources)
- [Scheduled detection rules](https://docs.databricks.com/aws/en/lakewatch/detections/scheduled-detection-rules)
  - [How scheduled rules run](https://docs.databricks.com/aws/en/lakewatch/detections/scheduled-detection-rules#how-scheduled-rules-run)
  - [Before you begin](https://docs.databricks.com/aws/en/lakewatch/detections/scheduled-detection-rules#before-you-begin)
  - [Create a scheduled rule](https://docs.databricks.com/aws/en/lakewatch/detections/scheduled-detection-rules#create-a-scheduled-rule)
  - [Set a schedule](https://docs.databricks.com/aws/en/lakewatch/detections/scheduled-detection-rules#set-a-schedule)
  - [Scope rules to a time range](https://docs.databricks.com/aws/en/lakewatch/detections/scheduled-detection-rules#scope-rules-to-a-time-range)
    - [Extend the window with `extend_lookback`](https://docs.databricks.com/aws/en/lakewatch/detections/scheduled-detection-rules#extend-the-window-with-extend_lookback)
    - [Select the right time column](https://docs.databricks.com/aws/en/lakewatch/detections/scheduled-detection-rules#select-the-right-time-column)
    - [Avoid anchoring to `NOW()` or `CURRENT_TIMESTAMP()`](https://docs.databricks.com/aws/en/lakewatch/detections/scheduled-detection-rules#avoid-anchoring-to-now-or-current_timestamp)
    - [Reference the run's window with `TIMERANGE_NOW()`](https://docs.databricks.com/aws/en/lakewatch/detections/scheduled-detection-rules#reference-the-runs-window-with-timerange_now)
  - [Configure deduplication](https://docs.databricks.com/aws/en/lakewatch/detections/scheduled-detection-rules#configure-deduplication)
  - [Edit a scheduled rule as YAML](https://docs.databricks.com/aws/en/lakewatch/detections/scheduled-detection-rules#edit-a-scheduled-rule-as-yaml)
  - [Additional resources](https://docs.databricks.com/aws/en/lakewatch/detections/scheduled-detection-rules#additional-resources)
- [Streaming detection rules](https://docs.databricks.com/aws/en/lakewatch/detections/streaming-detection-rules)
  - [How streaming rules run](https://docs.databricks.com/aws/en/lakewatch/detections/streaming-detection-rules#how-streaming-rules-run)
    - [Event time](https://docs.databricks.com/aws/en/lakewatch/detections/streaming-detection-rules#event-time)
  - [Write the SQL predicate](https://docs.databricks.com/aws/en/lakewatch/detections/streaming-detection-rules#write-the-sql-predicate)
    - [Supported operators and functions](https://docs.databricks.com/aws/en/lakewatch/detections/streaming-detection-rules#supported-operators-and-functions)
    - [Not supported](https://docs.databricks.com/aws/en/lakewatch/detections/streaming-detection-rules#not-supported)
    - [Avoid evaluation errors](https://docs.databricks.com/aws/en/lakewatch/detections/streaming-detection-rules#avoid-evaluation-errors)
  - [Before you begin](https://docs.databricks.com/aws/en/lakewatch/detections/streaming-detection-rules#before-you-begin)
  - [Share a run-as identity for the same source](https://docs.databricks.com/aws/en/lakewatch/detections/streaming-detection-rules#share-a-run-as-identity-for-the-same-source)
  - [Create a streaming rule](https://docs.databricks.com/aws/en/lakewatch/detections/streaming-detection-rules#create-a-streaming-rule)
    - [Signal output](https://docs.databricks.com/aws/en/lakewatch/detections/streaming-detection-rules#signal-output)
  - [Edit a streaming rule as YAML](https://docs.databricks.com/aws/en/lakewatch/detections/streaming-detection-rules#edit-a-streaming-rule-as-yaml)
  - [Monitor a streaming rule](https://docs.databricks.com/aws/en/lakewatch/detections/streaming-detection-rules#monitor-a-streaming-rule)
    - [System errors for streaming rules](https://docs.databricks.com/aws/en/lakewatch/detections/streaming-detection-rules#system-errors-for-streaming-rules)
  - [Additional resources](https://docs.databricks.com/aws/en/lakewatch/detections/streaming-detection-rules#additional-resources)
- [Cloud storage](https://docs.databricks.com/aws/en/lakewatch/ingest-data/ingestion-methods/cloud-storage)
  - [Prerequisites](https://docs.databricks.com/aws/en/lakewatch/ingest-data/ingestion-methods/cloud-storage#prerequisites)
  - [Prepare your data for ingestion](https://docs.databricks.com/aws/en/lakewatch/ingest-data/ingestion-methods/cloud-storage#prepare-your-data-for-ingestion)
  - [Create the datasource](https://docs.databricks.com/aws/en/lakewatch/ingest-data/ingestion-methods/cloud-storage#create-the-datasource)
    - [Set CSV format options](https://docs.databricks.com/aws/en/lakewatch/ingest-data/ingestion-methods/cloud-storage#set-csv-format-options)
    - [File discovery and credentials](https://docs.databricks.com/aws/en/lakewatch/ingest-data/ingestion-methods/cloud-storage#file-discovery-and-credentials)
    - [Preview the data](https://docs.databricks.com/aws/en/lakewatch/ingest-data/ingestion-methods/cloud-storage#preview-the-data)
    - [Time column handling](https://docs.databricks.com/aws/en/lakewatch/ingest-data/ingestion-methods/cloud-storage#time-column-handling)
  - [Attach parsers and create the datasource](https://docs.databricks.com/aws/en/lakewatch/ingest-data/ingestion-methods/cloud-storage#attach-parsers-and-create-the-datasource)
    - [Unwrap enveloped records](https://docs.databricks.com/aws/en/lakewatch/ingest-data/ingestion-methods/cloud-storage#unwrap-enveloped-records)
    - [Unwrap Cribl records](https://docs.databricks.com/aws/en/lakewatch/ingest-data/ingestion-methods/cloud-storage#unwrap-cribl-records)
- [Introduction to Lakewatch](https://docs.databricks.com/aws/en/lakewatch/introduction-to-lakewatch/)
  - [What does Lakewatch do?](https://docs.databricks.com/aws/en/lakewatch/introduction-to-lakewatch/#what-does-lakewatch-do)
  - [How it works](https://docs.databricks.com/aws/en/lakewatch/introduction-to-lakewatch/#how-it-works)
  - [The Overview page](https://docs.databricks.com/aws/en/lakewatch/introduction-to-lakewatch/#the-overview-page)
  - [Additional resources](https://docs.databricks.com/aws/en/lakewatch/introduction-to-lakewatch/#additional-resources)
- [Investigations](https://docs.databricks.com/aws/en/lakewatch/investigations/)
  - [How an investigation is organized](https://docs.databricks.com/aws/en/lakewatch/investigations/#how-an-investigation-is-organized)
  - [Prerequisites](https://docs.databricks.com/aws/en/lakewatch/investigations/#prerequisites)
  - [Create an investigation](https://docs.databricks.com/aws/en/lakewatch/investigations/#create-an-investigation)
  - [Find an investigation](https://docs.databricks.com/aws/en/lakewatch/investigations/#find-an-investigation)
  - [Review an investigation](https://docs.databricks.com/aws/en/lakewatch/investigations/#review-an-investigation)
    - [Edit an investigation](https://docs.databricks.com/aws/en/lakewatch/investigations/#edit-an-investigation)
  - [Work with Genie](https://docs.databricks.com/aws/en/lakewatch/investigations/#work-with-genie)
    - [When Genie stops](https://docs.databricks.com/aws/en/lakewatch/investigations/#when-genie-stops)
    - [Correct a finding](https://docs.databricks.com/aws/en/lakewatch/investigations/#correct-a-finding)
  - [Close an investigation](https://docs.databricks.com/aws/en/lakewatch/investigations/#close-an-investigation)
    - [Reopen an investigation](https://docs.databricks.com/aws/en/lakewatch/investigations/#reopen-an-investigation)
  - [Permissions](https://docs.databricks.com/aws/en/lakewatch/investigations/#permissions)
  - [Limitations](https://docs.databricks.com/aws/en/lakewatch/investigations/#limitations)
  - [Additional resources](https://docs.databricks.com/aws/en/lakewatch/investigations/#additional-resources)
