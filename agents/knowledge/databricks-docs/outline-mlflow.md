---
name: outline-mlflow
description: 'Index of databricks-docs, mlflow: 8 pages (MLflow 3 deployment jobs; Tutorial: End-to-end classic ML models on Databricks; Track and compare models using MLflow Logged Models; Get started with MLflow 3 for models, and more), each with its sections, linked to the original; read to find where the source covers a topic'
metadata:
  type: reference
generated: knowledge outline
sources:
  - {source: "databricks-docs", path: "mlflow/deployment-job.md"}
  - {source: "databricks-docs", path: "mlflow/end-to-end-example.md"}
  - {source: "databricks-docs", path: "mlflow/logged-model.md"}
  - {source: "databricks-docs", path: "mlflow/mlflow-3-install.md"}
  - {source: "databricks-docs", path: "mlflow/mlflow3-dl-workflow.md"}
  - {source: "databricks-docs", path: "mlflow/model-registry-3.md"}
  - {source: "databricks-docs", path: "mlflow/models.md"}
  - {source: "databricks-docs", path: "mlflow/tracking.md"}
---

# databricks-docs: mlflow

Written by `knowledge outline` from every page of this folder; never edit it. Each entry links to the original, and each section to its place on the page. The notes beside this one carry the detail on key points.

- [MLflow 3 deployment jobs](https://docs.databricks.com/aws/en/mlflow/deployment-job)
  - [What are deployment jobs?](https://docs.databricks.com/aws/en/mlflow/deployment-job#what-are-deployment-jobs)
    - [Integration with MLflow 3 Model Tracking](https://docs.databricks.com/aws/en/mlflow/deployment-job#integration-with-mlflow-3-model-tracking)
    - [Integration with Unity Catalog CREATE MODEL VERSION ACL](https://docs.databricks.com/aws/en/mlflow/deployment-job#integration-with-unity-catalog-create-model-version-acl)
    - [Deployment jobs examples](https://docs.databricks.com/aws/en/mlflow/deployment-job#deployment-jobs-examples)
  - [Create a deployment job](https://docs.databricks.com/aws/en/mlflow/deployment-job#create-a-deployment-job)
    - [Create a deployment job programmatically using a notebook (recommended)](https://docs.databricks.com/aws/en/mlflow/deployment-job#create-a-deployment-job-programmatically-using-a-notebook-recommended)
    - [Create a deployment job using the Jobs UI](https://docs.databricks.com/aws/en/mlflow/deployment-job#create-a-deployment-job-using-the-jobs-ui)
  - [Connect the deployment job to a model](https://docs.databricks.com/aws/en/mlflow/deployment-job#connect-the-deployment-job-to-a-model)
    - [Connect the deployment job to a model using the UI](https://docs.databricks.com/aws/en/mlflow/deployment-job#connect-the-deployment-job-to-a-model-using-the-ui)
    - [Connect the deployment job to a model using the MLflow Client](https://docs.databricks.com/aws/en/mlflow/deployment-job#connect-the-deployment-job-to-a-model-using-the-mlflow-client)
    - [Required permissions](https://docs.databricks.com/aws/en/mlflow/deployment-job#required-permissions)
  - [Trigger the deployment job](https://docs.databricks.com/aws/en/mlflow/deployment-job#trigger-the-deployment-job)
    - [Required permissions](https://docs.databricks.com/aws/en/mlflow/deployment-job#required-permissions-1)
  - [Approve the deployment job (experimental)](https://docs.databricks.com/aws/en/mlflow/deployment-job#approve-the-deployment-job-experimental)
    - [Required permissions](https://docs.databricks.com/aws/en/mlflow/deployment-job#required-permissions-2)
    - [Governed tags for advanced approvals](https://docs.databricks.com/aws/en/mlflow/deployment-job#governed-tags-for-advanced-approvals)
  - [View the deployment job status and activity log](https://docs.databricks.com/aws/en/mlflow/deployment-job#view-the-deployment-job-status-and-activity-log)
    - [Required permissions](https://docs.databricks.com/aws/en/mlflow/deployment-job#required-permissions-3)
  - [Example deployment jobs template notebooks](https://docs.databricks.com/aws/en/mlflow/deployment-job#example-deployment-jobs-template-notebooks)
    - [Evaluation notebook for AI](https://docs.databricks.com/aws/en/mlflow/deployment-job#evaluation-notebook-for-ai)
    - [Evaluation notebook for classic ML](https://docs.databricks.com/aws/en/mlflow/deployment-job#evaluation-notebook-for-classic-ml)
    - [Approval notebook](https://docs.databricks.com/aws/en/mlflow/deployment-job#approval-notebook)
    - [Deployment notebook](https://docs.databricks.com/aws/en/mlflow/deployment-job#deployment-notebook)
    - [Create deployment job notebook](https://docs.databricks.com/aws/en/mlflow/deployment-job#create-deployment-job-notebook)
- [Tutorial: End-to-end classic ML models on Databricks](https://docs.databricks.com/aws/en/mlflow/end-to-end-example)
  - [Notebook](https://docs.databricks.com/aws/en/mlflow/end-to-end-example#notebook)
- [Track and compare models using MLflow Logged Models](https://docs.databricks.com/aws/en/mlflow/logged-model)
  - [Improved tracking for AI and deep learning models](https://docs.databricks.com/aws/en/mlflow/logged-model#improved-tracking-for-ai-and-deep-learning-models)
  - [Create a Logged Model](https://docs.databricks.com/aws/en/mlflow/logged-model#create-a-logged-model)
  - [Example notebooks](https://docs.databricks.com/aws/en/mlflow/logged-model#example-notebooks)
  - [View models and track progress](https://docs.databricks.com/aws/en/mlflow/logged-model#view-models-and-track-progress)
  - [Search and filter Logged Models](https://docs.databricks.com/aws/en/mlflow/logged-model#search-and-filter-logged-models)
    - [Search Logged Models programmatically](https://docs.databricks.com/aws/en/mlflow/logged-model#search-logged-models-programmatically)
    - [Search runs by model inputs and outputs](https://docs.databricks.com/aws/en/mlflow/logged-model#search-runs-by-model-inputs-and-outputs)
  - [Additional resources](https://docs.databricks.com/aws/en/mlflow/logged-model#-additional-resources)
- [Get started with MLflow 3 for models](https://docs.databricks.com/aws/en/mlflow/mlflow-3-install)
  - [What is MLflow 3 for models?](https://docs.databricks.com/aws/en/mlflow/mlflow-3-install#what-is-mlflow-3-for-models)
  - [What is MLflow 3 for GenAI?](https://docs.databricks.com/aws/en/mlflow/mlflow-3-install#what-is-mlflow-3-for-genai)
  - [How is MLflow 3 for models different from MLflow 2](https://docs.databricks.com/aws/en/mlflow/mlflow-3-install#how-is-mlflow-3-for-models-different-from-mlflow-2)
    - [Logged Models](https://docs.databricks.com/aws/en/mlflow/mlflow-3-install#logged-models)
    - [Deployment jobs](https://docs.databricks.com/aws/en/mlflow/mlflow-3-install#deployment-jobs)
  - [Migrating from MLflow 2.x](https://docs.databricks.com/aws/en/mlflow/mlflow-3-install#migrating-from-mlflow-2x)
    - [Logging Models](https://docs.databricks.com/aws/en/mlflow/mlflow-3-install#logging-models)
    - [Model artifacts](https://docs.databricks.com/aws/en/mlflow/mlflow-3-install#model-artifacts)
    - [Model registry](https://docs.databricks.com/aws/en/mlflow/mlflow-3-install#model-registry)
    - [Other important changes](https://docs.databricks.com/aws/en/mlflow/mlflow-3-install#other-important-changes)
  - [Install MLflow 3](https://docs.databricks.com/aws/en/mlflow/mlflow-3-install#install-mlflow-3)
  - [Example notebooks](https://docs.databricks.com/aws/en/mlflow/mlflow-3-install#example-notebooks)
  - [Limitation](https://docs.databricks.com/aws/en/mlflow/mlflow-3-install#limitation)
  - [Additional resources](https://docs.databricks.com/aws/en/mlflow/mlflow-3-install#-additional-resources)
- [MLflow 3 deep learning workflow](https://docs.databricks.com/aws/en/mlflow/mlflow3-dl-workflow)
  - [Example notebook](https://docs.databricks.com/aws/en/mlflow/mlflow3-dl-workflow#example-notebook)
  - [Use the UI to explore model performance and register a model](https://docs.databricks.com/aws/en/mlflow/mlflow3-dl-workflow#use-the-ui-to-explore-model-performance-and-register-a-model)
  - [Use the API to rank checkpoint models](https://docs.databricks.com/aws/en/mlflow/mlflow3-dl-workflow#use-the-api-to-rank-checkpoint-models)
  - [What's the difference between the **Models** tab on the MLflow experiment page and the model version page in Catalog Explorer?](https://docs.databricks.com/aws/en/mlflow/mlflow3-dl-workflow#whats-the-difference-between-the-models-tab-on-the-mlflow-experiment-page-and-the-model-version-page-in-catalog-explorer)
  - [Additional resources](https://docs.databricks.com/aws/en/mlflow/mlflow3-dl-workflow#-additional-resources)
- [Model Registry improvements with MLflow 3](https://docs.databricks.com/aws/en/mlflow/model-registry-3)
  - [Additional resources](https://docs.databricks.com/aws/en/mlflow/model-registry-3#-additional-resources)
- [Log, load, and register MLflow models](https://docs.databricks.com/aws/en/mlflow/models)
  - [Log and load models](https://docs.databricks.com/aws/en/mlflow/models#log-and-load-models)
    - [API commands](https://docs.databricks.com/aws/en/mlflow/models#api-commands)
    - [Log model dependencies](https://docs.databricks.com/aws/en/mlflow/models#log-model-dependencies)
    - [Automatically generated code snippets in the MLflow UI](https://docs.databricks.com/aws/en/mlflow/models#-automatically-generated-code-snippets-in-the-mlflow-ui)
    - [Examples](https://docs.databricks.com/aws/en/mlflow/models#examples)
  - [Register models in the Model Registry](https://docs.databricks.com/aws/en/mlflow/models#register-models-in-the-model-registry)
  - [Save models to Unity Catalog volumes](https://docs.databricks.com/aws/en/mlflow/models#save-models-to-unity-catalog-volumes)
  - [Download model artifacts](https://docs.databricks.com/aws/en/mlflow/models#download-model-artifacts)
  - [Deploy models for online serving](https://docs.databricks.com/aws/en/mlflow/models#deploy-models-for-online-serving)
- [Track model development using MLflow](https://docs.databricks.com/aws/en/mlflow/tracking)
  - [MLflow tracking with experiments, runs, and models](https://docs.databricks.com/aws/en/mlflow/tracking#mlflow-tracking-with-experiments-runs-and-models)
  - [MLflow tracking API](https://docs.databricks.com/aws/en/mlflow/tracking#mlflow-tracking-api)
  - [Where MLflow runs are logged](https://docs.databricks.com/aws/en/mlflow/tracking#where-mlflow-runs-are-logged)
  - [Log runs and models to an experiment](https://docs.databricks.com/aws/en/mlflow/tracking#log-runs-and-models-to-an-experiment)
    - [Use autologging to track model development](https://docs.databricks.com/aws/en/mlflow/tracking#use-autologging-to-track-model-development)
    - [Use the logging API to track model development](https://docs.databricks.com/aws/en/mlflow/tracking#use-the-logging-api-to-track-model-development)
    - [Log runs to a workspace experiment](https://docs.databricks.com/aws/en/mlflow/tracking#log-runs-to-a-workspace-experiment)
  - [Analyze MLflow runs programmatically](https://docs.databricks.com/aws/en/mlflow/tracking#analyze-mlflow-runs-programmatically)
  - [Why model training metrics and outputs may vary](https://docs.databricks.com/aws/en/mlflow/tracking#why-model-training-metrics-and-outputs-may-vary)
  - [MLflow tracking examples](https://docs.databricks.com/aws/en/mlflow/tracking#mlflow-tracking-examples)
