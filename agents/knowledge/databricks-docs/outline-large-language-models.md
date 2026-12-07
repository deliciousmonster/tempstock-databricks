---
name: outline-large-language-models
description: 'Index of databricks-docs, large-language-models: 7 pages (Analyze customer reviews using AI Functions; AI Functions Unity Catalog permissions; Transform unstructured data using AI Functions; Chat with LLMs and prototype AI apps using AI Playground, and more), each with its sections, linked to the original; read to find where the source covers a topic'
metadata:
  type: reference
generated: knowledge outline
sources:
  - {source: "databricks-docs", path: "large-language-models/ai-functions-example.md"}
  - {source: "databricks-docs", path: "large-language-models/ai-functions-uc-permissions.md"}
  - {source: "databricks-docs", path: "large-language-models/ai-functions.md"}
  - {source: "databricks-docs", path: "large-language-models/ai-playground.md"}
  - {source: "databricks-docs", path: "large-language-models/ai-query.md"}
  - {source: "databricks-docs", path: "large-language-models/batch-inference-pipelines.md"}
  - {source: "databricks-docs", path: "large-language-models/foundation-model-training.md"}
---

# databricks-docs: large-language-models

Written by `knowledge outline` from every page of this folder; never edit it. Each entry links to the original, and each section to its place on the page. The notes beside this one carry the detail on key points.

- [Analyze customer reviews using AI Functions](https://docs.databricks.com/aws/en/large-language-models/ai-functions-example)
  - [Requirements](https://docs.databricks.com/aws/en/large-language-models/ai-functions-example#requirements)
  - [Analyze sentiment of reviews](https://docs.databricks.com/aws/en/large-language-models/ai-functions-example#analyze-sentiment-of-reviews)
  - [Classify reviews](https://docs.databricks.com/aws/en/large-language-models/ai-functions-example#classify-reviews)
  - [Extract information from reviews](https://docs.databricks.com/aws/en/large-language-models/ai-functions-example#extract-information-from-reviews)
  - [Generate responses with recommendations](https://docs.databricks.com/aws/en/large-language-models/ai-functions-example#generate-responses-with-recommendations)
  - [Additional resources](https://docs.databricks.com/aws/en/large-language-models/ai-functions-example#additional-resources)
- [AI Functions Unity Catalog permissions](https://docs.databricks.com/aws/en/large-language-models/ai-functions-uc-permissions)
  - [How AI Functions Unity Catalog permissions work](https://docs.databricks.com/aws/en/large-language-models/ai-functions-uc-permissions#how-ai-functions-unity-catalog-permissions-work)
  - [Requirements](https://docs.databricks.com/aws/en/large-language-models/ai-functions-uc-permissions#requirements)
  - [Step 1: Remove EXECUTE permission from the schema](https://docs.databricks.com/aws/en/large-language-models/ai-functions-uc-permissions#step-1-remove-execute-permission-from-the-schema)
  - [Step 2: Grant `EXECUTE` on approved AI Functions](https://docs.databricks.com/aws/en/large-language-models/ai-functions-uc-permissions#step-2-grant-execute-on-approved-ai-functions)
  - [Limitations](https://docs.databricks.com/aws/en/large-language-models/ai-functions-uc-permissions#limitations)
  - [Additional resources](https://docs.databricks.com/aws/en/large-language-models/ai-functions-uc-permissions#additional-resources)
- [Transform unstructured data using AI Functions](https://docs.databricks.com/aws/en/large-language-models/ai-functions)
  - [Requirements](https://docs.databricks.com/aws/en/large-language-models/ai-functions#requirements)
  - [Task specific and general-purpose](https://docs.databricks.com/aws/en/large-language-models/ai-functions#task-specific-and-general-purpose)
  - [Task-specific AI functions](https://docs.databricks.com/aws/en/large-language-models/ai-functions#-task-specific-ai-functions)
  - [Use AI Functions in production workflows](https://docs.databricks.com/aws/en/large-language-models/ai-functions#use-ai-functions-in-production-workflows)
  - [Monitor AI Functions progress](https://docs.databricks.com/aws/en/large-language-models/ai-functions#monitor-ai-functions-progress)
  - [View costs for AI Function workloads](https://docs.databricks.com/aws/en/large-language-models/ai-functions#-view-costs-for-ai-function-workloads)
    - [View costs for batch inference workloads](https://docs.databricks.com/aws/en/large-language-models/ai-functions#-view-costs-for-batch-inference-workloads)
    - [View costs recorded under the `AI_FUNCTIONS` product](https://docs.databricks.com/aws/en/large-language-models/ai-functions#-view-costs-recorded-under-the-ai_functions-product)
    - [View total AI Function cost by user](https://docs.databricks.com/aws/en/large-language-models/ai-functions#-view-total-ai-function-cost-by-user)
- [Chat with LLMs and prototype AI apps using AI Playground](https://docs.databricks.com/aws/en/large-language-models/ai-playground)
  - [Requirements](https://docs.databricks.com/aws/en/large-language-models/ai-playground#requirements)
  - [Use AI Playground](https://docs.databricks.com/aws/en/large-language-models/ai-playground#use-ai-playground)
  - [Test tools and prototype agents in AI Playground](https://docs.databricks.com/aws/en/large-language-models/ai-playground#test-tools-and-prototype-agents-in-ai-playground)
    - [Prototype a tool-calling agent](https://docs.databricks.com/aws/en/large-language-models/ai-playground#prototype-a-tool-calling-agent)
    - [Prototype a RAG question-answering bot](https://docs.databricks.com/aws/en/large-language-models/ai-playground#prototype-a-rag-question-answering-bot)
    - [Export your agent (legacy)](https://docs.databricks.com/aws/en/large-language-models/ai-playground#export-your-agent-legacy)
- [Use ai_query](https://docs.databricks.com/aws/en/large-language-models/ai-query)
  - [Requirements](https://docs.databricks.com/aws/en/large-language-models/ai-query#requirements)
  - [When to use `ai_query`](https://docs.databricks.com/aws/en/large-language-models/ai-query#-when-to-use-ai_query)
  - [Best practices](https://docs.databricks.com/aws/en/large-language-models/ai-query#best-practices)
  - [Unity Gateway governance](https://docs.databricks.com/aws/en/large-language-models/ai-query#unity-gateway-governance)
  - [Supported models](https://docs.databricks.com/aws/en/large-language-models/ai-query#-supported-models)
  - [Use `ai_query` with foundation models](https://docs.databricks.com/aws/en/large-language-models/ai-query#-use-ai_query-with-foundation-models)
    - [Example notebook: Batch inference and structured data extraction](https://docs.databricks.com/aws/en/large-language-models/ai-query#example-notebook-batch-inference-and-structured-data-extraction)
  - [Use `ai_query` with traditional ML models](https://docs.databricks.com/aws/en/large-language-models/ai-query#-use-ai_query-with-traditional-ml-models)
    - [Example notebook: Batch inference using BERT for named entity recognition](https://docs.databricks.com/aws/en/large-language-models/ai-query#example-notebook-batch-inference-using-bert-for-named-entity-recognition)
- [Deploy batch inference pipelines](https://docs.databricks.com/aws/en/large-language-models/batch-inference-pipelines)
  - [Requirements](https://docs.databricks.com/aws/en/large-language-models/batch-inference-pipelines#-requirements)
  - [Perform incremental batch inference on Lakeflow pipelines](https://docs.databricks.com/aws/en/large-language-models/batch-inference-pipelines#perform-incremental-batch-inference-on-lakeflow-pipelines)
    - [Step 1: Ingest raw news data from a volume](https://docs.databricks.com/aws/en/large-language-models/batch-inference-pipelines#step-1-ingest-raw-news-data-from-a-volume)
    - [Step 2: Apply LLM inference to extract title and category](https://docs.databricks.com/aws/en/large-language-models/batch-inference-pipelines#step-2-apply-llm-inference-to-extract-title-and-category)
    - [Step 3: Validate the LLM inference output before summarization](https://docs.databricks.com/aws/en/large-language-models/batch-inference-pipelines#step-3-validate-the-llm-inference-output-before-summarization)
    - [Step 4: Summarize news articles from the validated data](https://docs.databricks.com/aws/en/large-language-models/batch-inference-pipelines#step-4-summarize-news-articles-from-the-validated-data)
  - [Automate batch inference jobs using Databricks workflows](https://docs.databricks.com/aws/en/large-language-models/batch-inference-pipelines#automate-batch-inference-jobs-using-databricks-workflows)
  - [AI Functions using Structured Streaming](https://docs.databricks.com/aws/en/large-language-models/batch-inference-pipelines#ai-functions-using-structured-streaming)
    - [Step 1. Read your static Delta table](https://docs.databricks.com/aws/en/large-language-models/batch-inference-pipelines#step-1-read-your-static-delta-table)
    - [Step 2. Apply `ai_query`](https://docs.databricks.com/aws/en/large-language-models/batch-inference-pipelines#step-2-apply-ai_query)
    - [Step 3: Write the summarized output](https://docs.databricks.com/aws/en/large-language-models/batch-inference-pipelines#step-3-write-the-summarized-output)
- [Foundation Model Fine-tuning (EoL)](https://docs.databricks.com/aws/en/large-language-models/foundation-model-training/)
  - [What is Foundation Model Fine-tuning?](https://docs.databricks.com/aws/en/large-language-models/foundation-model-training/#what-is-foundation-model-fine-tuning)
  - [Supported tasks](https://docs.databricks.com/aws/en/large-language-models/foundation-model-training/#supported-tasks)
  - [Requirements](https://docs.databricks.com/aws/en/large-language-models/foundation-model-training/#requirements)
  - [Recommended data size for model training](https://docs.databricks.com/aws/en/large-language-models/foundation-model-training/#recommended-data-size-for-model-training)
  - [Supported models](https://docs.databricks.com/aws/en/large-language-models/foundation-model-training/#supported-models)
    - [Model licenses](https://docs.databricks.com/aws/en/large-language-models/foundation-model-training/#model-licenses)
  - [Use Foundation Model Fine-tuning](https://docs.databricks.com/aws/en/large-language-models/foundation-model-training/#use-foundation-model-fine-tuning)
  - [Limitations](https://docs.databricks.com/aws/en/large-language-models/foundation-model-training/#limitations)
