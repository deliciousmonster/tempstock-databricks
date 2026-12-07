---
name: outline-dev-tools-more
description: 'Index of databricks-docs, dev-tools-more: 6 pages (CI/CD workflows on Databricks; GitHub Actions; CI/CD with Jenkins on Databricks; Automate Unity Catalog setup using Terraform, and more), each with its sections, linked to the original; read to find where the source covers a topic'
metadata:
  type: reference
generated: knowledge outline
sources:
  - {source: "databricks-docs", path: "dev-tools/ci-cd/flows.md"}
  - {source: "databricks-docs", path: "dev-tools/ci-cd/github.md"}
  - {source: "databricks-docs", path: "dev-tools/ci-cd/jenkins.md"}
  - {source: "databricks-docs", path: "dev-tools/terraform/automate-uc.md"}
  - {source: "databricks-docs", path: "dev-tools/terraform/cluster-notebook-job.md"}
  - {source: "databricks-docs", path: "dev-tools/terraform/workspace-management.md"}
---

# databricks-docs: dev-tools-more

Written by `knowledge outline` from every page of this folder; never edit it. Each entry links to the original, and each section to its place on the page. The notes beside this one carry the detail on key points.

- [CI/CD workflows on Databricks](https://docs.databricks.com/aws/en/dev-tools/ci-cd/flows)
  - [Core principles of CI/CD](https://docs.databricks.com/aws/en/dev-tools/ci-cd/flows#core-principles-of-cicd)
  - [Declarative Automation Bundles for CI/CD](https://docs.databricks.com/aws/en/dev-tools/ci-cd/flows#declarative-automation-bundles-for-cicd)
    - [Source control](https://docs.databricks.com/aws/en/dev-tools/ci-cd/flows#source-control)
    - [CI/CD workflow with bundles](https://docs.databricks.com/aws/en/dev-tools/ci-cd/flows#cicd-workflow-with-bundles)
  - [CI/CD for machine learning](https://docs.databricks.com/aws/en/dev-tools/ci-cd/flows#cicd-for-machine-learning)
    - [MLOps Stacks for ML CI/CD](https://docs.databricks.com/aws/en/dev-tools/ci-cd/flows#mlops-stacks-for-ml-cicd)
  - [CI/CD for SQL developers](https://docs.databricks.com/aws/en/dev-tools/ci-cd/flows#cicd-for-sql-developers)
  - [CI/CD for dashboard developers](https://docs.databricks.com/aws/en/dev-tools/ci-cd/flows#cicd-for-dashboard-developers)
- [GitHub Actions](https://docs.databricks.com/aws/en/dev-tools/ci-cd/github)
  - [Databricks GitHub Actions](https://docs.databricks.com/aws/en/dev-tools/ci-cd/github#databricks-github-actions)
  - [Run a CI/CD workflow that updates a Git folder](https://docs.databricks.com/aws/en/dev-tools/ci-cd/github#run-a-cicd-workflow-that-updates-a-git-folder)
    - [Requirements](https://docs.databricks.com/aws/en/dev-tools/ci-cd/github#requirements)
    - [Create the Action](https://docs.databricks.com/aws/en/dev-tools/ci-cd/github#create-the-action)
  - [Run a CI/CD workflow with a bundle that runs a pipeline update](https://docs.databricks.com/aws/en/dev-tools/ci-cd/github#run-a-cicd-workflow-with-a-bundle-that-runs-a-pipeline-update)
    - [Requirements](https://docs.databricks.com/aws/en/dev-tools/ci-cd/github#requirements-1)
    - [Create the Action](https://docs.databricks.com/aws/en/dev-tools/ci-cd/github#create-the-action-1)
  - [Run a CI/CD workflow that builds a JAR and deploys a bundle](https://docs.databricks.com/aws/en/dev-tools/ci-cd/github#run-a-cicd-workflow-that-builds-a-jar-and-deploys-a-bundle)
    - [Requirements](https://docs.databricks.com/aws/en/dev-tools/ci-cd/github#requirements-2)
    - [Create the Action](https://docs.databricks.com/aws/en/dev-tools/ci-cd/github#create-the-action-2)
  - [Additional resources](https://docs.databricks.com/aws/en/dev-tools/ci-cd/github#additional-resources)
- [CI/CD with Jenkins on Databricks](https://docs.databricks.com/aws/en/dev-tools/ci-cd/jenkins)
  - [Local development machine setup](https://docs.databricks.com/aws/en/dev-tools/ci-cd/jenkins#local-development-machine-setup)
    - [Step 1: Install required tools](https://docs.databricks.com/aws/en/dev-tools/ci-cd/jenkins#step-1-install-required-tools)
    - [Step 2: Create a Jenkins Pipeline](https://docs.databricks.com/aws/en/dev-tools/ci-cd/jenkins#step-2-create-a-jenkins-pipeline)
    - [Step 3: Add global environment variables to Jenkins](https://docs.databricks.com/aws/en/dev-tools/ci-cd/jenkins#step-3-add-global-environment-variables-to-jenkins)
  - [Design the Jenkins Pipeline](https://docs.databricks.com/aws/en/dev-tools/ci-cd/jenkins#design-the-jenkins-pipeline)
  - [Pull the latest artifacts from the third-party repository](https://docs.databricks.com/aws/en/dev-tools/ci-cd/jenkins#pull-the-latest-artifacts-from-the-third-party-repository)
  - [Validate the Databricks Asset Bundle](https://docs.databricks.com/aws/en/dev-tools/ci-cd/jenkins#validate-the-databricks-asset-bundle)
  - [Deploy the bundle to your workspace](https://docs.databricks.com/aws/en/dev-tools/ci-cd/jenkins#deploy-the-bundle-to-your-workspace)
  - [Test the Python wheel's component logic](https://docs.databricks.com/aws/en/dev-tools/ci-cd/jenkins#test-the-python-wheels-component-logic)
  - [Use the built Python wheel](https://docs.databricks.com/aws/en/dev-tools/ci-cd/jenkins#use-the-built-python-wheel)
  - [Evaluate notebook job run results](https://docs.databricks.com/aws/en/dev-tools/ci-cd/jenkins#evaluate-notebook-job-run-results)
  - [Import and report test results](https://docs.databricks.com/aws/en/dev-tools/ci-cd/jenkins#import-and-report-test-results)
  - [Push all code changes to your third-party repository](https://docs.databricks.com/aws/en/dev-tools/ci-cd/jenkins#push-all-code-changes-to-your-third-party-repository)
  - [Run your Jenkins Pipeline](https://docs.databricks.com/aws/en/dev-tools/ci-cd/jenkins#run-your-jenkins-pipeline)
- [Automate Unity Catalog setup using Terraform](https://docs.databricks.com/aws/en/dev-tools/terraform/automate-uc)
  - [Requirements](https://docs.databricks.com/aws/en/dev-tools/terraform/automate-uc#requirements)
  - [Terraform provider Unity Catalog deployment guide and resource reference documentation](https://docs.databricks.com/aws/en/dev-tools/terraform/automate-uc#terraform-provider-unity-catalog-deployment-guide-and-resource-reference-documentation)
  - [Validate, plan, deploy, or destroy the resources](https://docs.databricks.com/aws/en/dev-tools/terraform/automate-uc#validate-plan-deploy-or-destroy-the-resources)
- [Create clusters, notebooks, and jobs with Terraform](https://docs.databricks.com/aws/en/dev-tools/terraform/cluster-notebook-job)
  - [Step 1: Create and configure the Terraform project](https://docs.databricks.com/aws/en/dev-tools/terraform/cluster-notebook-job#step-1-create-and-configure-the-terraform-project)
  - [Step 2: Run the configurations](https://docs.databricks.com/aws/en/dev-tools/terraform/cluster-notebook-job#step-2-run-the-configurations)
  - [Step 3: Explore the results](https://docs.databricks.com/aws/en/dev-tools/terraform/cluster-notebook-job#step-3-explore-the-results)
  - [Step 4: Clean up](https://docs.databricks.com/aws/en/dev-tools/terraform/cluster-notebook-job#step-4-clean-up)
- [Manage Databricks workspaces using Terraform](https://docs.databricks.com/aws/en/dev-tools/terraform/workspace-management)
  - [Standard functionality](https://docs.databricks.com/aws/en/dev-tools/terraform/workspace-management#standard-functionality)
  - [Workspace security](https://docs.databricks.com/aws/en/dev-tools/terraform/workspace-management#workspace-security)
  - [Storage](https://docs.databricks.com/aws/en/dev-tools/terraform/workspace-management#storage)
  - [Advanced configuration](https://docs.databricks.com/aws/en/dev-tools/terraform/workspace-management#advanced-configuration)
