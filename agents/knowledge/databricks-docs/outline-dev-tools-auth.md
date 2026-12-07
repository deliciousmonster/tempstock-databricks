---
name: outline-dev-tools-auth
description: 'Index of databricks-docs, dev-tools-auth: 8 pages (Databricks configuration profiles; Authorize headless access with the OAuth device code flow; Enable workload identity federation in CI/CD; Authorize Databricks service principal access to Databricks with OAuth, and more), each with its sections, linked to the original; read to find where the source covers a topic'
metadata:
  type: reference
generated: knowledge outline
sources:
  - {source: "databricks-docs", path: "dev-tools/auth/config-profiles.md"}
  - {source: "databricks-docs", path: "dev-tools/auth/oauth-device-code.md"}
  - {source: "databricks-docs", path: "dev-tools/auth/oauth-federation-provider.md"}
  - {source: "databricks-docs", path: "dev-tools/auth/oauth-m2m.md"}
  - {source: "databricks-docs", path: "dev-tools/auth/oauth-u2m.md"}
  - {source: "databricks-docs", path: "dev-tools/auth/pat.md"}
  - {source: "databricks-docs", path: "dev-tools/auth/scope-modifiers.md"}
  - {source: "databricks-docs", path: "dev-tools/auth/unified-auth.md"}
---

# databricks-docs: dev-tools-auth

Written by `knowledge outline` from every page of this folder; never edit it. Each entry links to the original, and each section to its place on the page. The notes beside this one carry the detail on key points.

- [Databricks configuration profiles](https://docs.databricks.com/aws/en/dev-tools/auth/config-profiles)
  - [What is a configuration profile?](https://docs.databricks.com/aws/en/dev-tools/auth/config-profiles#what-is-a-configuration-profile)
  - [Create a configuration profile](https://docs.databricks.com/aws/en/dev-tools/auth/config-profiles#create-a-configuration-profile)
    - [Create a profile with the CLI](https://docs.databricks.com/aws/en/dev-tools/auth/config-profiles#create-a-profile-with-the-cli)
    - [Create a profile manually](https://docs.databricks.com/aws/en/dev-tools/auth/config-profiles#create-a-profile-manually)
  - [Create multiple profiles](https://docs.databricks.com/aws/en/dev-tools/auth/config-profiles#create-multiple-profiles)
  - [Combine authentication types](https://docs.databricks.com/aws/en/dev-tools/auth/config-profiles#combine-authentication-types)
  - [Use a configuration profile](https://docs.databricks.com/aws/en/dev-tools/auth/config-profiles#use-a-configuration-profile)
  - [Best practices](https://docs.databricks.com/aws/en/dev-tools/auth/config-profiles#best-practices)
  - [Troubleshooting](https://docs.databricks.com/aws/en/dev-tools/auth/config-profiles#troubleshooting)
  - [Additional resources](https://docs.databricks.com/aws/en/dev-tools/auth/config-profiles#-additional-resources)
- [Authorize headless access with the OAuth device code flow](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-device-code)
  - [Choose a workspace or account level](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-device-code#choose-a-workspace-or-account-level)
  - [Requirements](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-device-code#requirements)
  - [Log in with the Databricks CLI](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-device-code#log-in-with-the-databricks-cli)
    - [Log in from an AI agent](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-device-code#log-in-from-an-ai-agent)
  - [Get an access token with a device code](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-device-code#get-an-access-token-with-a-device-code)
    - [Step 1: Request a device code and user code](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-device-code#step-1-request-a-device-code-and-user-code)
    - [Step 2: Approve the sign-in in a browser](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-device-code#step-2-approve-the-sign-in-in-a-browser)
    - [Step 3: Exchange the codes for an access token](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-device-code#step-3-exchange-the-codes-for-an-access-token)
    - [Step 4: Call a Databricks REST API](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-device-code#step-4-call-a-databricks-rest-api)
  - [Refresh tokens and session lifetime](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-device-code#refresh-tokens-and-session-lifetime)
  - [Troubleshoot errors](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-device-code#troubleshoot-errors)
  - [Security recommendations](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-device-code#security-recommendations)
- [Enable workload identity federation in CI/CD](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-federation-provider)
- [Authorize Databricks service principal access to Databricks with OAuth](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m)
  - [Ways to authorize a service principal](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m#ways-to-authorize-a-service-principal)
  - [Prerequisites](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m#prerequisites)
  - [Authenticate as a service principal using OAuth OBO](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m#authenticate-as-a-service-principal-using-oauth-obo)
    - [Requirements](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m#requirements)
    - [Authenticate as the service principal](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m#authenticate-as-the-service-principal)
  - [Authorize with OAuth M2M using a client ID and secret](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m#authorize-with-oauth-m2m-using-a-client-id-and-secret)
    - [Step 1: Create an OAuth secret](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m#-step-1-create-an-oauth-secret)
    - [Step 2: Use OAuth authorization](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m#step-2-use-oauth-authorization)
    - [Manually generate OAuth M2M access tokens](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m#manually-generate-oauth-m2m-access-tokens)
  - [Troubleshoot OAuth M2M authentication](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m#troubleshoot-oauth-m2m-authentication)
    - [Quick checks](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m#quick-checks)
    - [401 Unauthorized](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m#401-unauthorized)
    - [403 Forbidden](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m#403-forbidden)
    - [Configuration problems](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m#configuration-problems)
    - [Connectivity](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m#connectivity)
  - [Additional resources](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m#additional-resources)
- [Authorize user access to Databricks with OAuth](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-u2m)
  - [Ways to authorize access to Databricks resources](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-u2m#ways-to-authorize-access-to-databricks-resources)
  - [Automatic authorization with unified authentication](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-u2m#automatic-authorization-with-unified-authentication)
  - [Manually generate OAuth U2M access tokens](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-u2m#manually-generate-oauth-u2m-access-tokens)
    - [Step 1: Generate a code verifier and challenge](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-u2m#step-1-generate-a-code-verifier-and-challenge)
    - [Step 2: Generate an authorization code](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-u2m#step-2-generate-an-authorization-code)
    - [Step 3: Exchange the authorization code for an access token](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-u2m#step-3-exchange-the-authorization-code-for-an-access-token)
    - [Step 4: Call a Databricks REST API](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-u2m#step-4-call-a-databricks-rest-api)
  - [Manage your OAuth consent](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-u2m#manage-your-oauth-consent)
- [Authenticate with Databricks personal access tokens (legacy)](https://docs.databricks.com/aws/en/dev-tools/auth/pat)
  - [Create personal access tokens for workspace users](https://docs.databricks.com/aws/en/dev-tools/auth/pat#create-personal-access-tokens-for-workspace-users)
    - [Scoped personal access tokens](https://docs.databricks.com/aws/en/dev-tools/auth/pat#scoped-personal-access-tokens)
    - [Scope modifiers](https://docs.databricks.com/aws/en/dev-tools/auth/pat#scope-modifiers)
    - [Auto-scoping for personal access tokens](https://docs.databricks.com/aws/en/dev-tools/auth/pat#auto-scoping-for-personal-access-tokens)
    - [Auto-scoping controls](https://docs.databricks.com/aws/en/dev-tools/auth/pat#auto-scoping-controls)
    - [Opt out of auto-scoping](https://docs.databricks.com/aws/en/dev-tools/auth/pat#opt-out-of-auto-scoping)
  - [Create personal access tokens for service principals](https://docs.databricks.com/aws/en/dev-tools/auth/pat#create-personal-access-tokens-for-service-principals)
    - [Step 1: Create a PAT for your service principal](https://docs.databricks.com/aws/en/dev-tools/auth/pat#step-1-create-a-pat-for-your-service-principal)
    - [Step 2: Create additional PATs for your service principal](https://docs.databricks.com/aws/en/dev-tools/auth/pat#step-2-create-additional-pats-for-your-service-principal)
  - [Perform personal access token authentication](https://docs.databricks.com/aws/en/dev-tools/auth/pat#perform-personal-access-token-authentication)
  - [Use the Databricks REST API to issue personal access tokens](https://docs.databricks.com/aws/en/dev-tools/auth/pat#use-the-databricks-rest-api-to-issue-personal-access-tokens)
    - [Update the scopes of a personal access token](https://docs.databricks.com/aws/en/dev-tools/auth/pat#update-the-scopes-of-a-personal-access-token)
- [Narrow API scopes with scope modifiers](https://docs.databricks.com/aws/en/dev-tools/auth/scope-modifiers)
  - [Available modifiers](https://docs.databricks.com/aws/en/dev-tools/auth/scope-modifiers#available-modifiers)
  - [Select an access level in the UI](https://docs.databricks.com/aws/en/dev-tools/auth/scope-modifiers#select-an-access-level-in-the-ui)
  - [Use modifiers with personal access tokens](https://docs.databricks.com/aws/en/dev-tools/auth/scope-modifiers#use-modifiers-with-personal-access-tokens)
  - [Use modifiers with OAuth](https://docs.databricks.com/aws/en/dev-tools/auth/scope-modifiers#use-modifiers-with-oauth)
  - [Additional resources](https://docs.databricks.com/aws/en/dev-tools/auth/scope-modifiers#additional-resources)
- [Databricks unified authentication](https://docs.databricks.com/aws/en/dev-tools/auth/unified-auth)
  - [Participating tools and SDKs](https://docs.databricks.com/aws/en/dev-tools/auth/unified-auth#participating-tools-and-sdks)
  - [Authentication method priority](https://docs.databricks.com/aws/en/dev-tools/auth/unified-auth#authentication-method-priority)
    - [Default authentication order](https://docs.databricks.com/aws/en/dev-tools/auth/unified-auth#default-authentication-order)
    - [Credential lookup order](https://docs.databricks.com/aws/en/dev-tools/auth/unified-auth#credential-lookup-order)
    - [Best practices](https://docs.databricks.com/aws/en/dev-tools/auth/unified-auth#best-practices)
