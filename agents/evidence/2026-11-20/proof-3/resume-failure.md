# proof-3 resume failure

Resume of bootstrap on main 37f9cb1 (log: bootstrap-resume.log, exit 1).
Phases: preflight, principals, bundle (done, no redeploy), secret done; seed stopped.

seed: a raw file in dev_raw holds 89735 bytes where the archive holds 89734, so nothing was overwritten.
File: /Volumes/workspace/dev_raw/raw/open-meteo-era5/1986/01/01/00/23c139454dd5c880bdbd049687d57e0ce821a4f73fff7af137c8941a9a715596.json.gz
The tool says: remove it with databricks fs rm, then rerun. Not done; no fetch made in this resume.

bundle: done means bundle plan saw no change, so the deployed ingest wheel was not redeployed (read from the log, not confirmed against the job).
