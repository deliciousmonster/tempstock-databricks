# Workspace removals, 2026-12-01

The owner's approved removals from `inventory.md` (survey 2026-12-01: "Remove the orphans",
"Also prod root and probes", "Empty the trash now"), profile `weather-signal`, CLI only. Each row
was re-checked immediately before its delete. Times are MST. `<owner>` is the owner's user name.

| Time (MST) | Object | Check before delete | Result |
|---|---|---|---|
| 08:42:44 | `/Users/5b739af8-6d4f-4c71-a120-a9835a3b77e2` (orphan SP home) | SCIM: 4 SPs, no match True; 2 dirs, 0 files | deleted; get-status 404: True |
| 08:42:50 | `/Users/e86f9ef2-a917-4038-abb8-b89581302919` (orphan SP home) | SCIM: 4 SPs, no match True; 2 dirs, 0 files | deleted; get-status 404: True |
| 08:42:56 | `/Users/007b3745-2fe9-4dcd-b42d-6b8e70223728` (orphan SP home) | SCIM: 4 SPs, no match True; 2 dirs, 0 files | deleted; get-status 404: True |
| 08:43:28 | `/Users/863aceed-de7a-47ea-8290-6d7c6ed248db` (orphan SP home) | SCIM: 4 SPs, no match True; 2 dirs, 0 files | SKIPPED: `Error: Folder 863aceed-de7a-47ea-8290-6d7c6ed248db is protected` |
| 08:43:34 | `/Users/dd13dc73-8de1-419a-974d-7a9ed1ac3cc9` (orphan SP home) | SCIM: 4 SPs, no match True; 2 dirs, 0 files | deleted; get-status 404: True |
| 08:43:42 | `/Users/752ed42d-c584-4e10-aa62-66fb0a0d340d` (orphan SP home) | SCIM: 4 SPs, no match True; 2 dirs, 0 files | SKIPPED: `Error: Folder 752ed42d-c584-4e10-aa62-66fb0a0d340d is protected` |
| 08:43:48 | `/Users/52bf5232-3cdf-4e4b-aeac-fe88c5480ee3` (orphan SP home) | SCIM: 4 SPs, no match True; 2 dirs, 0 files | deleted; get-status 404: True |
| 08:43:55 | `/Users/3d1e2e09-7d55-4b77-a326-0c291784c3a0` (orphan SP home) | SCIM: 4 SPs, no match True; 2 dirs, 0 files | deleted; get-status 404: True |
| 08:44:02 | `/Users/bb92a97f-ecad-49b7-9ad7-9194003afcd2` (orphan SP home) | SCIM: 4 SPs, no match True; 2 dirs, 0 files | deleted; get-status 404: True |
| 08:44:11 | `/Users/8005c215-65a7-4488-90f8-715f06bd68eb` (orphan SP home) | SCIM: 4 SPs, no match True; 2 dirs, 0 files | deleted; get-status 404: True |
| 08:45:01 | `/Users/<owner>/.bundle/weather-signal/dev/artifacts/5d5d82e927f1` (old wheel) | 6 jobs+pipeline reference ['2676b76d5490'] | deleted |
| 08:45:09 | `/Users/<owner>/.bundle/weather-signal/dev/artifacts/f923e8bdf6ed` (old wheel) | 6 jobs+pipeline reference ['2676b76d5490'] | deleted |
| 08:45:20 | `/Users/<owner>/.bundle/weather-signal/dev/artifacts/6e6718ca0c0e` (old wheel) | 6 jobs+pipeline reference ['2676b76d5490'] | deleted |
| 08:45:27 | `/Users/<owner>/.bundle/weather-signal/dev/artifacts/manual` (old wheel) | 6 jobs+pipeline reference ['2676b76d5490'] | deleted |
| 08:45:54 | `/Users/<owner>/.bundle/weather-signal/accept` | 1 dirs below, 0 files | deleted |
| 08:45:56 | `/Users/<owner>/.bundle/weather-signal/scratch-t9_` | 1 dirs below, 0 files | deleted |
| 08:45:58 | `/Users/<owner>/.bundle/weather-signal/scratch-zr2_` | 1 dirs below, 0 files | deleted |
| 08:46:01 | `/Users/<owner>/.bundle/weather-signal-ui-app` | 2 dirs below, 0 files | deleted |
| 08:46:04 | `/Users/<owner>/.bundle/weather-signal/prod` | 1 dirs below, 0 files | deleted |
| 08:46:12 | Genie space `Bakehouse Sales Starter Space` 01f1e2aa10121bfc82183842d865c6ce | get-space: title matches, `samples` sample on warehouse 5614ef5d | `genie trash-space` rc 0; gone from list-spaces. The API trashes, so it sits in Trash until the platform purges it |
| 08:46:32 | `/Users/<owner>/weather-signal/probes` (incl. `egress_probe.py`) | 1 dir, 1 file (`egress_probe.py`); content exported first to `egress_probe.py` beside this file, 18 lines, no secret | deleted rc 0 |
| 08:46:36 | `/Users/<owner>/weather-signal` | listed empty after the probes delete | deleted rc 0 (non-recursive) |
| 08:47:15 | dashboard 01f1e3b0d49b1bd6a36965886e425287 | `dev_weather-signal-2026-11-19 05:17:49`, TRASHED, in Trash: True, not TempStock: True | purged (workspace delete rc 0); lakeview get now fails: True |
| 08:47:17 | dashboard 01f1e3d8e22a16dab1b95ef3f153e292 | `dev_weather-signal-2026-11-19 05:44:55`, TRASHED, in Trash: True, not TempStock: True | purged (workspace delete rc 0); lakeview get now fails: True |
| 08:47:20 | dashboard 01f1e3dcb1081cde93700e0fa4f03133 | `dev_weather-signal-2026-11-19 21:04:28`, TRASHED, in Trash: True, not TempStock: True | purged (workspace delete rc 0); lakeview get now fails: True |
| 08:47:22 | dashboard 01f1e45d45ef1ff89cfbe735746ea770 | `dev_weather-signal-2026-11-21 00:34:13`, TRASHED, in Trash: True, not TempStock: True | purged (workspace delete rc 0); lakeview get now fails: True |
| 08:47:24 | dashboard 01f1e54454fb11d99685d4887de956df | `dev_weather-signal-2026-11-22 01:44:56`, TRASHED, in Trash: True, not TempStock: True | purged (workspace delete rc 0); lakeview get now fails: True |
| 08:47:27 | dashboard 01f1e6168ce11298856e3d3281be7072 | `dev_weather-signal-2026-11-24 19:51:50`, TRASHED, in Trash: True, not TempStock: True | purged (workspace delete rc 0); lakeview get now fails: True |
| 08:47:29 | dashboard 01f1e2e5e8231d0a98b37cb72afd4fd8 | `dev_weather-signal`, TRASHED, in Trash: True, not TempStock: True | purged (workspace delete rc 0); lakeview get now fails: True |
| 08:47:32 | dashboard 01f1e2d75b8b11c8bd602bf93935de25 | `review-ui-r2-dash`, TRASHED, in Trash: True, not TempStock: True | purged (workspace delete rc 0); lakeview get now fails: True |
| 08:47:34 | dashboard 01f1e2d151511ddba97bd6570ae8938c | `review_ui_dash_probe`, TRASHED, in Trash: True, not TempStock: True | purged (workspace delete rc 0); lakeview get now fails: True |

## Skipped

- `/Users/863aceed-...` and `/Users/752ed42d-...`: `workspace delete` answered "Folder ... is protected".
  Their object ids (4387983826489327, ...332) sit beside the owner's home (...338) and `/Users/Groups`
  (...320), so they were made with the workspace, not by a scratch proof. Likely platform principals
  SCIM doesn't list (read from the ids, not measured). Left in place; nothing was forced.

## Purge method

No Lakeview call purges by id (`lakeview trash` only moves to Trash). Databricks' dashboard API tutorial
gives `workspace delete` on the dashboard's `.lvdash.json` path as the hard delete; that is what ran,
on each path under `/Users/<owner>/Trash/`. The first `lakeview list --show-trashed` after it still
showed `review-ui-r2-dash`; a second list a minute later showed only TempStock.

## Post-checks, 08:48 MST

- App `dev-weather-signal-ui`: app RUNNING, compute ACTIVE.
- All 5 jobs and the pipeline name `artifacts/2676b76d5490`; its `.internal/weather_signal-0.1.0-py3-none-any.whl` exists.
- TempStock 01f1e840c7aa14e1a8d8c07e663e8abc: ACTIVE, published, `embed_credentials` true.
- `lakeview list --show-trashed`: TempStock only.
- `/Users`: owner, `Groups`, the two protected folders, and the live homes 4288ae66 (App) and 1d4f74a4 (agent).
- `/Users/<owner>/.bundle`: `weather-signal/dev` only. Owner home: Git folder, `.bundle` and platform folders.
