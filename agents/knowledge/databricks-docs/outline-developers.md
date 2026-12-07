---
name: outline-developers
description: 'Index of databricks-docs, developers: 1 page (Developer best practices on Databricks), each with its sections, linked to the original; read to find where the source covers a topic'
metadata:
  type: reference
generated: knowledge outline
sources:
  - {source: "databricks-docs", path: "developers/best-practices.md"}
---

# databricks-docs: developers

Written by `knowledge outline` from every page of this folder; never edit it. Each entry links to the original, and each section to its place on the page. The notes beside this one carry the detail on key points.

- [Developer best practices on Databricks](https://docs.databricks.com/aws/en/developers/best-practices)
  - [Source control](https://docs.databricks.com/aws/en/developers/best-practices#source-control)
    - [Version control all files](https://docs.databricks.com/aws/en/developers/best-practices#version-control-all-files)
    - [Single repository](https://docs.databricks.com/aws/en/developers/best-practices#single-repository)
    - [Trunk-based branching strategy](https://docs.databricks.com/aws/en/developers/best-practices#trunk-based-branching-strategy)
  - [Workspace configuration](https://docs.databricks.com/aws/en/developers/best-practices#workspace-configuration)
    - [Isolate workspace environments](https://docs.databricks.com/aws/en/developers/best-practices#isolate-workspace-environments)
    - [Isolate data storage](https://docs.databricks.com/aws/en/developers/best-practices#isolate-data-storage)
    - [Treat table and column metadata as code](https://docs.databricks.com/aws/en/developers/best-practices#treat-table-and-column-metadata-as-code)
    - [Configure personal schemas](https://docs.databricks.com/aws/en/developers/best-practices#configure-personal-schemas)
    - [Use serverless compute](https://docs.databricks.com/aws/en/developers/best-practices#use-serverless-compute)
  - [CI/CD recommendations](https://docs.databricks.com/aws/en/developers/best-practices#cicd-recommendations)
    - [Declarative Automation Bundles for CI/CD](https://docs.databricks.com/aws/en/developers/best-practices#declarative-automation-bundles-for-cicd)
    - [Use Terraform only for external resources](https://docs.databricks.com/aws/en/developers/best-practices#use-terraform-only-for-external-resources)
  - [Bundle management](https://docs.databricks.com/aws/en/developers/best-practices#bundle-management)
    - [Create small bundles](https://docs.databricks.com/aws/en/developers/best-practices#create-small-bundles)
    - [Use sync.paths to synchronize shared folders](https://docs.databricks.com/aws/en/developers/best-practices#use-syncpaths-to-synchronize-shared-folders)
    - [Deploy bundles to a dedicated location](https://docs.databricks.com/aws/en/developers/best-practices#deploy-bundles-to-a-dedicated-location)
    - [Model inter-bundle dependencies in CI/CD](https://docs.databricks.com/aws/en/developers/best-practices#model-inter-bundle-dependencies-in-cicd)
    - [Custom bundle templates](https://docs.databricks.com/aws/en/developers/best-practices#custom-bundle-templates)
    - [Plan for rollbacks and hotfixes](https://docs.databricks.com/aws/en/developers/best-practices#plan-for-rollbacks-and-hotfixes)
  - [General development](https://docs.databricks.com/aws/en/developers/best-practices#general-development)
    - [Use service principals or OIDC](https://docs.databricks.com/aws/en/developers/best-practices#use-service-principals-or-oidc)
    - [Use Databricks developer tools](https://docs.databricks.com/aws/en/developers/best-practices#use-databricks-developer-tools)
    - [Minimize business logic in notebooks](https://docs.databricks.com/aws/en/developers/best-practices#minimize-business-logic-in-notebooks)
