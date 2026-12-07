---
name: outline-delta
description: 'Index of databricks-docs, delta: 5 pages (Best practices: Delta Lake; Read Delta Lake tables with Iceberg clients; Upsert into a Delta Lake table using merge; Selectively overwrite data with Delta Lake, and more), each with its sections, linked to the original; read to find where the source covers a topic'
metadata:
  type: reference
generated: knowledge outline
sources:
  - {source: "databricks-docs", path: "delta/best-practices.md"}
  - {source: "databricks-docs", path: "delta/iceberg-reads.md"}
  - {source: "databricks-docs", path: "delta/merge.md"}
  - {source: "databricks-docs", path: "delta/selective-overwrite.md"}
  - {source: "databricks-docs", path: "delta/tutorial.md"}
---

# databricks-docs: delta

Written by `knowledge outline` from every page of this folder; never edit it. Each entry links to the original, and each section to its place on the page. The notes beside this one carry the detail on key points.

- [Best practices: Delta Lake](https://docs.databricks.com/aws/en/delta/best-practices)
  - [Best practices overview](https://docs.databricks.com/aws/en/delta/best-practices#best-practices-overview)
  - [Remove legacy Delta configurations](https://docs.databricks.com/aws/en/delta/best-practices#remove-legacy-delta-configurations)
  - [Compact files](https://docs.databricks.com/aws/en/delta/best-practices#compact-files)
  - [Do not use Spark caching with Delta Lake](https://docs.databricks.com/aws/en/delta/best-practices#do-not-use-spark-caching-with-delta-lake)
  - [Differences between Delta Lake and Parquet on Apache Spark](https://docs.databricks.com/aws/en/delta/best-practices#differences-between-delta-lake-and-parquet-on-apache-spark)
  - [Improve performance for Delta Lake merge](https://docs.databricks.com/aws/en/delta/best-practices#improve-performance-for-delta-lake-merge)
- [Read Delta Lake tables with Iceberg clients](https://docs.databricks.com/aws/en/delta/iceberg-reads)
  - [How Iceberg reads work](https://docs.databricks.com/aws/en/delta/iceberg-reads#how-iceberg-reads-work)
  - [Requirements](https://docs.databricks.com/aws/en/delta/iceberg-reads#requirements)
  - [Enable Iceberg reads](https://docs.databricks.com/aws/en/delta/iceberg-reads#enable-iceberg-reads)
    - [During table creation](https://docs.databricks.com/aws/en/delta/iceberg-reads#during-table-creation)
    - [On an existing table](https://docs.databricks.com/aws/en/delta/iceberg-reads#on-an-existing-table)
    - [Enable or upgrade Iceberg read support using `REORG`](https://docs.databricks.com/aws/en/delta/iceberg-reads#enable-or-upgrade-iceberg-read-support-using-reorg)
    - [Verify that Iceberg reads are enabled](https://docs.databricks.com/aws/en/delta/iceberg-reads#verify-that-iceberg-reads-are-enabled)
  - [Turn off Iceberg reads](https://docs.databricks.com/aws/en/delta/iceberg-reads#turn-off-iceberg-reads)
  - [Iceberg metadata generation](https://docs.databricks.com/aws/en/delta/iceberg-reads#iceberg-metadata-generation)
  - [Delta and Iceberg table versions](https://docs.databricks.com/aws/en/delta/iceberg-reads#delta-and-iceberg-table-versions)
  - [Check Iceberg metadata generation status](https://docs.databricks.com/aws/en/delta/iceberg-reads#check-iceberg-metadata-generation-status)
  - [Manually trigger Iceberg metadata conversion](https://docs.databricks.com/aws/en/delta/iceberg-reads#manually-trigger-iceberg-metadata-conversion)
  - [Read Iceberg using a metadata JSON path](https://docs.databricks.com/aws/en/delta/iceberg-reads#read-iceberg-using-a-metadata-json-path)
  - [VACUUM and Iceberg metadata cleanup](https://docs.databricks.com/aws/en/delta/iceberg-reads#vacuum-and-iceberg-metadata-cleanup)
  - [Limitations](https://docs.databricks.com/aws/en/delta/iceberg-reads#limitations)
- [Upsert into a Delta Lake table using merge](https://docs.databricks.com/aws/en/delta/merge)
  - [Modify all unmatched rows using merge](https://docs.databricks.com/aws/en/delta/merge#modify-all-unmatched-rows-using-merge)
  - [Merge operation semantics](https://docs.databricks.com/aws/en/delta/merge#merge-operation-semantics)
  - [Data deduplication when writing into Delta Lake tables](https://docs.databricks.com/aws/en/delta/merge#data-deduplication-when-writing-into-delta-lake-tables)
  - [Slowly changing data (SCD) and change data capture (CDC) with Delta Lake](https://docs.databricks.com/aws/en/delta/merge#slowly-changing-data-scd-and-change-data-capture-cdc-with-delta-lake)
  - [Incrementally sync Delta Lake table with source](https://docs.databricks.com/aws/en/delta/merge#incrementally-sync-delta-lake-table-with-source)
- [Selectively overwrite data with Delta Lake](https://docs.databricks.com/aws/en/delta/selective-overwrite)
  - [`REPLACE WHERE`](https://docs.databricks.com/aws/en/delta/selective-overwrite#replace-where)
  - [Dynamic data overwrites](https://docs.databricks.com/aws/en/delta/selective-overwrite#dynamic-data-overwrites)
    - [`REPLACE USING`](https://docs.databricks.com/aws/en/delta/selective-overwrite#replace-using)
    - [`REPLACE ON`](https://docs.databricks.com/aws/en/delta/selective-overwrite#replace-on)
  - [Dynamic partition overwrites with `partitionOverwriteMode` (legacy)](https://docs.databricks.com/aws/en/delta/selective-overwrite#dynamic-partition-overwrites-with-partitionoverwritemode-legacy)
- [Tutorial: Create and manage Delta Lake tables](https://docs.databricks.com/aws/en/delta/tutorial)
  - [Prerequisites](https://docs.databricks.com/aws/en/delta/tutorial#prerequisites)
  - [Create a table](https://docs.databricks.com/aws/en/delta/tutorial#create-a-table)
  - [Upsert to a table](https://docs.databricks.com/aws/en/delta/tutorial#upsert-to-a-table)
  - [Read a table](https://docs.databricks.com/aws/en/delta/tutorial#read-a-table)
  - [Write to a table](https://docs.databricks.com/aws/en/delta/tutorial#write-to-a-table)
  - [Update a table](https://docs.databricks.com/aws/en/delta/tutorial#update-a-table)
  - [Delete from a table](https://docs.databricks.com/aws/en/delta/tutorial#delete-from-a-table)
  - [Display table history](https://docs.databricks.com/aws/en/delta/tutorial#display-table-history)
  - [Query an earlier version of the table using time travel](https://docs.databricks.com/aws/en/delta/tutorial#query-an-earlier-version-of-the-table-using-time-travel)
  - [Optimize a table](https://docs.databricks.com/aws/en/delta/tutorial#optimize-a-table)
  - [Use liquid clustering](https://docs.databricks.com/aws/en/delta/tutorial#use-liquid-clustering)
  - [Clean up snapshots with the vacuum operation](https://docs.databricks.com/aws/en/delta/tutorial#clean-up-snapshots-with-the-vacuum-operation)
  - [Additional resources](https://docs.databricks.com/aws/en/delta/tutorial#-additional-resources)
