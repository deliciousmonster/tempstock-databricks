---
name: outline-volumes
description: 'Index of databricks-docs, volumes: 2 pages (Use the Files API with Unity Catalog volumes; Work with files in Unity Catalog volumes), each with its sections, linked to the original; read to find where the source covers a topic'
metadata:
  type: reference
generated: knowledge outline
sources:
  - {source: "databricks-docs", path: "volumes/files-api.md"}
  - {source: "databricks-docs", path: "volumes/volume-files.md"}
---

# databricks-docs: volumes

Written by `knowledge outline` from every page of this folder; never edit it. Each entry links to the original, and each section to its place on the page. The notes beside this one carry the detail on key points.

- [Use the Files API with Unity Catalog volumes](https://docs.databricks.com/aws/en/volumes/files-api)
  - [Send requests to the regional hostname](https://docs.databricks.com/aws/en/volumes/files-api#send-requests-to-the-regional-hostname)
  - [Configure network connectivity](https://docs.databricks.com/aws/en/volumes/files-api#configure-network-connectivity)
    - [From your network to Databricks](https://docs.databricks.com/aws/en/volumes/files-api#from-your-network-to-databricks)
    - [From Databricks to your storage](https://docs.databricks.com/aws/en/volumes/files-api#from-databricks-to-your-storage)
  - [Upload large files with multipart upload](https://docs.databricks.com/aws/en/volumes/files-api#upload-large-files-with-multipart-upload)
    - [Multipart upload example](https://docs.databricks.com/aws/en/volumes/files-api#multipart-upload-example)
  - [Download large files with range requests](https://docs.databricks.com/aws/en/volumes/files-api#download-large-files-with-range-requests)
    - [Request a range](https://docs.databricks.com/aws/en/volumes/files-api#request-a-range)
    - [Resume an interrupted download](https://docs.databricks.com/aws/en/volumes/files-api#resume-an-interrupted-download)
  - [Use conditional requests](https://docs.databricks.com/aws/en/volumes/files-api#use-conditional-requests)
    - [Validators: ETag and Last-Modified](https://docs.databricks.com/aws/en/volumes/files-api#validators-etag-and-last-modified)
    - [Conditional reads](https://docs.databricks.com/aws/en/volumes/files-api#conditional-reads)
    - [Conditional writes](https://docs.databricks.com/aws/en/volumes/files-api#conditional-writes)
    - [Conditional deletes](https://docs.databricks.com/aws/en/volumes/files-api#conditional-deletes)
  - [Files API versions](https://docs.databricks.com/aws/en/volumes/files-api#files-api-versions)
- [Work with files in Unity Catalog volumes](https://docs.databricks.com/aws/en/volumes/volume-files)
  - [Methods for managing files in volumes](https://docs.databricks.com/aws/en/volumes/volume-files#methods-for-managing-files-in-volumes)
  - [Use Catalog Explorer](https://docs.databricks.com/aws/en/volumes/volume-files#use-catalog-explorer)
    - [Upload files to a volume](https://docs.databricks.com/aws/en/volumes/volume-files#upload-files-to-a-volume)
    - [Edit files in a volume](https://docs.databricks.com/aws/en/volumes/volume-files#edit-files-in-a-volume)
    - [Download files from a volume](https://docs.databricks.com/aws/en/volumes/volume-files#download-files-from-a-volume)
    - [Delete files from a volume](https://docs.databricks.com/aws/en/volumes/volume-files#delete-files-from-a-volume)
    - [Create a blank directory](https://docs.databricks.com/aws/en/volumes/volume-files#create-a-blank-directory)
    - [Download a directory](https://docs.databricks.com/aws/en/volumes/volume-files#download-a-directory)
    - [Delete directories from a volume](https://docs.databricks.com/aws/en/volumes/volume-files#delete-directories-from-a-volume)
    - [UI file management tasks for volumes](https://docs.databricks.com/aws/en/volumes/volume-files#ui-file-management-tasks-for-volumes)
    - [Create a table from data in a volume](https://docs.databricks.com/aws/en/volumes/volume-files#create-a-table-from-data-in-a-volume)
  - [Programmatically work with files in volumes](https://docs.databricks.com/aws/en/volumes/volume-files#programmatically-work-with-files-in-volumes)
    - [Read and write data in volumes](https://docs.databricks.com/aws/en/volumes/volume-files#read-and-write-data-in-volumes)
    - [Utility commands for files in volumes](https://docs.databricks.com/aws/en/volumes/volume-files#utility-commands-for-files-in-volumes)
    - [DataFrame checkpoints in volumes](https://docs.databricks.com/aws/en/volumes/volume-files#dataframe-checkpoints-in-volumes)
  - [List and query files in volumes with SQL](https://docs.databricks.com/aws/en/volumes/volume-files#list-and-query-files-in-volumes-with-sql)
    - [List all files in a volume](https://docs.databricks.com/aws/en/volumes/volume-files#list-all-files-in-a-volume)
    - [Filter files by type and size](https://docs.databricks.com/aws/en/volumes/volume-files#filter-files-by-type-and-size)
    - [Filter files by modification time](https://docs.databricks.com/aws/en/volumes/volume-files#filter-files-by-modification-time)
    - [Process images with AI functions](https://docs.databricks.com/aws/en/volumes/volume-files#process-images-with-ai-functions)
    - [Parse documents with AI functions](https://docs.databricks.com/aws/en/volumes/volume-files#parse-documents-with-ai-functions)
  - [Manage files in volumes from external tools](https://docs.databricks.com/aws/en/volumes/volume-files#manage-files-in-volumes-from-external-tools)
    - [SQL commands for files in volumes](https://docs.databricks.com/aws/en/volumes/volume-files#sql-commands-for-files-in-volumes)
    - [Manage files in volumes with the Databricks CLI](https://docs.databricks.com/aws/en/volumes/volume-files#manage-files-in-volumes-with-the-databricks-cli)
