---
status: complete
brief_hash: f93e1bb39ac0
---
# Interview

The Databricks session's questions to the owner and his answers, in order. Workato's questions are in
Workato's own `interview.md`; a ruling relayed from the Workato session is in `requirements.md` with
its source, not here.

Q-001 to Q-027 are the planning surveys of 2026-11-17, times in MST. The option lists weren't kept;
"(Recommended)" marks the option the crew put first, and the owner picked it 21 times out of 27.
Q-028 to Q-036 are the messages the owner typed beyond the surveys that day. Q-037 on are the later
surveys and messages, from `state/decisions.md`, in its order. Answers are the owner's words, quoted
as written. A question whose wording the record doesn't keep is marked "reconstructed from the
ruling". Operating rulings (account, commits, merges, crewkit releases, the other workspaces) stay in
`state/decisions.md`.

### Q-001 Workspace start
- Asked: 2026-11-17 9:31 am by Lead
- Question: The folder is empty with no agent records. How should the workspace start?
- Answer: "Start fresh (Recommended)"
- Answered: 2026-11-17
- State: answered
- Feeds: none

### Q-002 Acting account
- Asked: 2026-11-17 9:31 am by Lead
- Question: Act as GitHub login and git author deliciousmonster?
- Answer: "Yes (Recommended)"
- Answered: 2026-11-17
- State: answered
- Feeds: none

### Q-003 Version control
- Asked: 2026-11-17 9:31 am by Lead
- Question: The folder isn't under version control. How should the crew keep its changes?
- Answer: "git init, commit locally"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-025

### Q-004 What to work on
- Asked: 2026-11-17 9:31 am by Lead
- Question: With no repository named, what should the crew work on?
- Answer: "A goal in plain words"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-001

### Q-005 Databricks workspace
- Asked: 2026-11-17 10:05 am by Lead
- Question: Which Databricks workspace should stage 1 target?
- Answer: "Paid trial on a cloud (Recommended)"; replaced at 10:13 am by Q-009
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-029

### Q-006 Price source
- Asked: 2026-11-17 10:05 am by Lead
- Question: Yahoo's chart endpoint works but is undocumented and its terms restrict automation. Which
  price source?
- Answer: "Yahoo, behind an adapter (Recommended)"; replaced later by Q-024 and Q-025
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-024

### Q-007 How the harness ships
- Asked: 2026-11-17 10:05 am by Lead
- Question: crewkit is private, so a reviewer cloning the demo couldn't install it. How should the
  harness ship?
- Answer: "Make crewkit public" (waited on the owner naming the act; see Q-076)
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-037

### Q-008 Open-Meteo terms and LangGraph
- Asked: 2026-11-17 10:05 am by Lead
- Question: Open-Meteo counts promotion as commercial; the posting names LangGraph. Which apply?
- Answer: "Free Open-Meteo tier, credited (Recommended)"; "Write the agent on LangGraph" (the
  framework later replaced by Q-018)
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-026

### Q-009 AWS CLI profile
- Asked: 2026-11-17 10:13 am by Lead
- Question: A name for the new AWS CLI profile?
- Answer: "no aws- use databricks cloud directly"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-029

### Q-010 Claude model for the hourly agent
- Asked: 2026-11-17 10:13 am by Lead
- Question: Which Claude model runs the hourly agent?
- Answer: "Haiku 5.5 hourly, Sonnet on demand (Recommended)"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-031

### Q-011 Claude with no workspace endpoint
- Asked: 2026-11-17 10:17 am by Lead
- Question: The workspace serves no Claude endpoint. How should the agent get Claude?
- Answer: "Open-weight model for now"; replaced at 10:50 am by Q-018
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-030

### Q-012 crewkit for LangChain and LangGraph
- Asked: 2026-11-17 10:26 am by Lead
- Question: Extend crewkit so LangChain/LangGraph run on the subscription; what starts now?
- Answer: "Both, in parallel (Recommended)"
- Answered: 2026-11-17
- State: answered
- Feeds: none

### Q-013 Agent shape
- Asked: 2026-11-17 10:34 am by Lead
- Question: Should the hourly agent call tools, or run a fixed sequence?
- Answer: "Tools (Recommended)"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-004

### Q-014 crewkit releases
- Asked: 2026-11-17 10:34 am by Lead
- Question: One crewkit release or two?
- Answer: "One release (Recommended)"
- Answered: 2026-11-17
- State: answered
- Feeds: none

### Q-015 Outlook length
- Asked: 2026-11-17 10:40 am by Lead
- Question: Past forecasts are archived only 0 to 6 days ahead. How long should the outlook be?
- Answer: "7 days (Recommended)"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-003

### Q-016 CREATE CATALOG on Free Edition
- Asked: 2026-11-17 10:40 am by Lead
- Question: May stage 3 try CREATE CATALOG once on Free Edition?
- Answer: "Try once, fall back (Recommended)"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-034

### Q-017 Commercial-use terms
- Asked: 2026-11-17 10:40 am by Lead
- Question: Free Edition and Open-Meteo's free tier bar commercial use. Is a job-application demo
  acceptable?
- Answer: "Yes, personal demo (Recommended)"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-026

### Q-018 How the agent reaches Claude
- Asked: 2026-11-17 10:50 am by Lead
- Question: `claude -p` was measured at 2.8 to 5.7 s a call. How should the agent reach Claude on the
  subscription?
- Answer: "Claude Agent SDK (Recommended)"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-030

### Q-019 Agent authentication
- Asked: 2026-11-17 10:59 am by Lead
- Question: Anthropic's SDK page says third parties may not offer claude.ai login. How should the
  agent authenticate?
- Answer: "Both, subscription here (Recommended)"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-030

### Q-020 Alpha Vantage calls
- Asked: 2026-11-17 11:04 am by Lead
- Question: How should the 24 free Alpha Vantage calls a day be spent?
- Answer: "CDW every hour"; replaced at 11:56 am by Q-025
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-024

### Q-021 Temperature normal
- Asked: 2026-11-17 11:04 am by Lead
- Question: Which 30-year temperature normal?
- Answer: "1991-2020 (Recommended)"; replaced on 2026-11-18 by Q-048
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-008

### Q-022 Production job identity
- Asked: 2026-11-17 11:04 am by Lead
- Question: Who should the production job run as?
- Answer: "Try a service principal (Recommended)"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-032

### Q-023 Subscription mode in public crewkit
- Asked: 2026-11-17 11:34 am by Lead
- Question: What should public crewkit ship of the subscription mode?
- Answer: "Ship it, opt-in, with the note (Recommended)"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-037

### Q-024 SPY and XLK source
- Asked: 2026-11-17 11:48 am by Lead
- Question: Yahoo refused 7 of 7 tries. Where should SPY and XLK come from?
- Answer: "Stooq daily CSV, Yahoo fallback (Recommended)"; replaced at 11:56 am by Q-025
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-024

### Q-025 Market and sector prices
- Asked: 2026-11-17 11:56 am by Lead
- Question: Stooq served a proof-of-work page. Where should the market and sector prices come from?
- Answer: "Alpha Vantage, 22 CDW + 2 (Recommended)"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-024

### Q-026 Probe Unity Gateway
- Asked: 2026-11-17 11:59 am by Lead
- Question: Probe Databricks Unity Gateway for Claude on Free Edition?
- Answer: "Probe it, then decide (Recommended)"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-030

### Q-027 The agent's route to Claude
- Asked: 2026-11-17 12:21 pm by Lead
- Question: The gateway works and logs the call. How should the hourly agent reach Claude?
- Answer: "Gateway first, direct fallback (Recommended)"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-030

### Q-028 Cost (owner's message)
- Asked: 2026-11-17 by owner (he pasted an AWS Agent Toolkit prompt and asked for the cost in the
  plan; the crew priced it at about $150 a month)
- Question: none asked; the owner's own message.
- Answer: "I've chosen the free forever databricks.com plan, so there should be no cost beyond my
  local claude subscription."
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-029

### Q-029 Where the agent runs (owner's message)
- Asked: 2026-11-17 by owner
- Question: none asked; the owner's own message.
- Answer: "can we run databricks connect, and use claude locally while using databricks remotely?"
  and "crew-kit is desinged to let you use the local claude subscription instead of the claude API.
  and this laptop doesn't ever shut down or sleep."
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-030

### Q-030 Other agent frameworks (owner's message)
- Asked: 2026-11-17 by owner
- Question: none asked; the owner's own message.
- Answer: "can we extend crewkit to accommodate CrewAI OR Lang* framwworks?" Designed and reviewed
  twice, then shelved when the Agent SDK won (Q-018).
- Answered: 2026-11-17
- State: answered
- Feeds: none

### Q-031 `claude -p` latency (owner's message)
- Asked: 2026-11-17 by owner
- Question: none asked; the owner's own message.
- Answer: "I thought claude -p was much slower, and we worked around that... look at the yeti and
  resume crews"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-030

### Q-032 Alpha Vantage key and cadence (owner's message)
- Asked: 2026-11-17 by owner, in answer to Q-006's Yahoo question
- Question: none asked; the owner's own message.
- Answer: "alphavantage api key is here: /Users/jrepp/.config/alphavantage/API_KEY" and
  "alphavantage should call every hour- that's why they allow 25 calls/day"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-024, REQ-027

### Q-033 Key or subscription (owner's message)
- Asked: 2026-11-17 by owner
- Question: none asked; the owner's own message.
- Answer: "crewkit should manage the key or subscription choice/config"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-030

### Q-034 The usage line (owner's message)
- Asked: 2026-11-17 by owner
- Question: none asked; the owner's own message.
- Answer: "Why isn't the token count/cost changing?" and "Make that part of the crewkit harness"
- Answered: 2026-11-17
- State: answered
- Feeds: none

### Q-035 Plan login terms (owner's message)
- Asked: 2026-11-17 by owner
- Question: none asked; the owner's own message.
- Answer: "This is not commercial software; is it really subject to Anthropic's limitations as to
  what it "offers" in terms of plan login?"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-030

### Q-036 Unity Gateway (owner's message)
- Asked: 2026-11-17 by owner, with the Databricks doc link
- Question: none asked; the owner's own message.
- Answer: "are you using Unity Gateway?"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-030

### Q-037 Gateway fallback
- Asked: 2026-11-17 by Lead
- Question: When should the agent fall back from the gateway to the direct route? (reconstructed from
  the ruling)
- Answer: "Fall back only before the prompt"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-030

### Q-038 crewkit gateway setting
- Asked: 2026-11-17 by Lead
- Question: How should crewkit select the gateway route? (reconstructed from the ruling)
- Answer: "Separate route setting"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-030

### Q-039 Agent identity
- Asked: 2026-11-17 by Lead
- Question: Should the agent run as its own principal? (reconstructed from the ruling)
- Answer: "Try a second principal, fall back to one"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-032

### Q-040 UI and history
- Asked: 2026-11-17 by Lead
- Question: Start the UI design and load the history? (reconstructed from the ruling)
- Answer: "yes, start the UI design and load the history"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-005

### Q-041 On-demand Claude
- Asked: 2026-11-17 by Lead
- Question: How should Sonnet answer on demand? (reconstructed from the ruling)
- Answer: "Claude Code + MCP on the Mac"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-033

### Q-042 The read-only principal
- Asked: 2026-11-17 by Lead
- Question: How should Claude Code's dbsql route be bounded? (reconstructed from the ruling)
- Answer: "Create the read-only principal"
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-032

### Q-043 Weather backfill range (owner's message)
- Asked: 2026-11-17 4:43 pm by owner
- Question: none asked; the owner's own message.
- Answer: "only fetch weather from the time of the stock"; superseded on 2026-11-18 by Q-048
- Answered: 2026-11-17
- State: answered
- Feeds: REQ-008

### Q-044 Chart axes (owner's message)
- Asked: 2026-11-18 by owner
- Question: none asked; the owner's own message.
- Answer: "the ui charts have no labels on the axis."
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-006

### Q-045 The two charts (owner's message)
- Asked: 2026-11-18 by owner
- Question: none asked; the owner's own message.
- Answer: "the top chart should have the historical stock price AND the historical temperature
  anomoly, with trigger points as dots. the bottom chart should have the 7 day forecast with
  recommended trigger points as dots. for both charts, date is the x-axis, temperature is the left y
  axis, and stock price is the right y axis"
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-006

### Q-046 The backtest
- Asked: 2026-11-18 by Lead
- Question: How much history should the backtest score? (reconstructed from the ruling)
- Answer: "Backtest, full range (Recommended)"
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-007

### Q-047 Mechanical recreation (owner's message)
- Asked: 2026-11-18 by owner
- Question: none asked; the owner's own message.
- Answer: "Once complete and verified, will the local folder have everything it needs to fully,
  mechanically (no agent reasoning) recreate the databricks project from scratch? If not, add that to
  the brief, and determine how we can update the project structure to support that goal."
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-015

### Q-048 Switch to Walmart (owner's message and survey)
- Asked: 2026-11-18 by owner, then a Lead survey on the range and the benchmark
- Question: What range for WMT, and which benchmark replaces XLK? (reconstructed from the ruling)
- Answer: "switch to walmart. notify the workato session to do the same"; range "1991-01-01";
  benchmark "XLP, consumer staples (Recommended)"
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-002, REQ-008

### Q-049 Where bootstrap's acceptance runs
- Asked: 2026-11-18 by Lead
- Question: Where should bootstrap iterate and where should its final acceptance run? (reconstructed
  from the ruling)
- Answer: "Prefixes now, 2nd later (Recommended)"
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-015

### Q-050 The model in bootstrap
- Asked: 2026-11-18 by Lead
- Question: Should bootstrap fit and register the model? (reconstructed from the ruling)
- Answer: "Train and register it (Recommended)"
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-015

### Q-051 The metro study (owner's message)
- Asked: 2026-11-18 by owner
- Question: none asked; the owner's own message.
- Answer: "examine stock price for any patterns against each of the 50 locations- we've been using all
  50 at once. there is likely a combination of locations- new york, miami, and arkansas (for example)
  that would result in a meaningful pattern match"
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-014

### Q-052 A local archive (owner's message)
- Asked: 2026-11-18 by owner
- Question: none asked; the owner's own message.
- Answer: "archive the bronze volume locally once tonight's batch lands. but I'd like it to be saved in
  ~/Developer/tempstock/data, in a format that can be pushed into either databricks OR workato."
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-018

### Q-053 Moving the workspace (owner's message)
- Asked: 2026-11-18 by owner
- Question: none asked; the owner's own message.
- Answer: "once you come to a stopping place, move the current working directory ~/Developer/databricks
  into ~/Developer/tempstock/(databricks)"
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-025

### Q-054 Path columns in the digest
- Asked: 2026-11-18 by Lead (bootstrap round 5, the round limit)
- Question: Path columns embed the raw volume prefix; how should the digest handle them?
  (reconstructed from the ruling)
- Answer: "Normalize, one confirm (Recommended)"
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-015

### Q-055 The ticker stamp
- Asked: 2026-11-18 by Lead (survey O1)
- Question: How should the WMT switch migrate the CDW rows? (reconstructed from the ruling)
- Answer: "I don't understand. we have raw data, we should just re-import it and start fresh with the
  cleanest structure"
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-015

### Q-056 Bootstrap and the fresh set
- Asked: 2026-11-18 by Lead
- Question: How should WMT and bootstrap land? (reconstructed from the ruling)
- Answer: "Build bootstrap, land fresh (Recommended)" with "make sure the naming makes sense: gold
  silver bronze doesn't make sense to me"
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-015, REQ-034

### Q-057 Schema names
- Asked: 2026-11-18 by Lead
- Question: What should the schemas be called? (reconstructed from the ruling)
- Answer: "raw / daily / signals / app (Recommended)"
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-034

### Q-058 The GitHub repository (owner's message)
- Asked: 2026-11-18 by owner
- Question: none asked; the owner's own message.
- Answer: "push this to github as tempstock-databricks, private, deliciousmonster"
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-025

### Q-059 The old tables (owner's message)
- Asked: 2026-11-18 by owner
- Question: none asked; the owner's own message, on the fresh set's prefix.
- Answer: "kill all the old tables. basically, empty the workspace and recreate it cleanly"
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-015

### Q-060 One repository (owner's message and survey)
- Asked: 2026-11-18 by owner, then a Lead survey on where the code sits
- Question: Where should the code sit in the one repository? (reconstructed from the ruling)
- Answer: "I want a single project repo for databricks, containing all bootstrap, mechanical
  provisioning, and structure and pushing to github deliciousmonster/tempstock-databricks"; "Code at
  the root (Recommended)"
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-025

### Q-061 The archive's off-machine copy (owner's message)
- Asked: 2026-11-18 by Lead (S7), answered by the owner in two messages
- Question: Where should the archive's off-machine copy live? (reconstructed from the ruling)
- Answer: "set up a symlink folder for data to google drive/business/tempstock", then "just write it
  to the tempstock/data folder. no symlink... stop making it so complicated. its a poc"
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-018

### Q-062 The retire tool (owner's message)
- Asked: 2026-11-18 by owner
- Question: none asked; the owner's own message.
- Answer: "just drop the retire tool and delete the old tables"
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-015

### Q-063 Provisioning without the data (owner's message)
- Asked: 2026-11-18 4:47 pm by owner
- Question: none asked; the owner's own message.
- Answer: "just because you don't have the data doesn't mean you can't tear down and reprovision the
  databricks application, load whatever data we have, and start it. pattern analysis can always just
  use half of the available history, leaving the other for evaluation."
- Answered: 2026-11-18
- State: answered
- Feeds: REQ-016

### Q-064 The fetch infrastructure (owner's messages)
- Asked: 2026-11-18 5:05 pm by owner, then corrected on 2026-11-19
- Question: none asked; the owner's own messages.
- Answer: "move the fetch infrastructure into the data folder, and restart it where it left off", then,
  correcting the Lead's reading: "the code moves into the data folder, so that this repo is solely
  about the project itself. this project includes jobs that fetch price and weather data- those stay.
  we are just moving the raw fetch proces that's filling data/raw"
- Answered: 2026-11-19
- State: answered
- Feeds: REQ-019

### Q-065 The provisioning order (owner's message)
- Asked: 2026-11-19 by owner
- Question: none asked; the owner's own message.
- Answer: "the provisioning process will deploy the app to databricks, and then push up the historical
  data. the app still needs to fetch historical data from the last archive record to current, so that
  job needs to stay- it just needs to execute after the data load"
- Answered: 2026-11-19
- State: answered
- Feeds: REQ-017

### Q-066 Making the app complete and deployable
- Asked: 2026-11-19 by Lead
- Question: Proceed with the list to make the app complete, proven and mechanically deployable?
  (reconstructed from the ruling)
- Answer: "Proceed"
- Answered: 2026-11-19
- State: answered
- Feeds: REQ-015

### Q-067 Where the final proof runs (owner's message)
- Asked: 2026-11-19 by owner
- Question: none asked; the owner's own message.
- Answer: "You should run the final teardown/reprovision from main, which should be the only branch."
- Answered: 2026-11-19
- State: answered
- Feeds: REQ-015, REQ-025

### Q-068 The fetcher stays outside (owner's message)
- Asked: 2026-11-20 by owner
- Question: none asked; the owner's own message.
- Answer: "do not move the fetcher... it's plumbing that we'd not have to use with a real customer-
  their data would already be accessible."
- Answered: 2026-11-20
- State: answered
- Feeds: REQ-019

### Q-069 The layout audit
- Asked: 2026-11-20 by Lead
- Question: Which of the layout audit's changes go ahead? (reconstructed from the ruling)
- Answer: curate the crew record; delete `notebooks/02_thesis.py`; move `run_as` per job so prod
  validates with the App; make crewkit public so CI runs the agent layers. The record keeps the picks,
  not their labels.
- Answered: 2026-11-20
- State: answered
- Feeds: REQ-037

### Q-070 Medallion tiers
- Asked: 2026-11-20 by Lead
- Question: Rename the schemas to the medallion tiers, or keep the names? (reconstructed from the
  ruling)
- Answer: "Keep names, map in docs"
- Answered: 2026-11-20
- State: answered
- Feeds: REQ-034

### Q-071 crewkit's next release
- Asked: 2026-11-20 by Lead
- Question: Which crewkit release next, and public or private? (reconstructed from the ruling)
- Answer: "0.16.1 now, 0.17.0 next"
- Answered: 2026-11-20
- State: answered
- Feeds: REQ-037

### Q-072 The proof after the limit reset (owner's message)
- Asked: 2026-11-20 by owner
- Question: none asked; the owner's own message.
- Answer: "proceed with the proof"
- Answered: 2026-11-20
- State: answered
- Feeds: REQ-015

### Q-073 Repository access
- Asked: 2026-11-20 by Lead
- Question: Should the repository go public, and with what history? (reconstructed from the ruling)
- Answer: "Public, fresh history"
- Answered: 2026-11-20
- State: answered
- Feeds: REQ-036

### Q-074 The workspace Git folder
- Asked: 2026-11-20 by Lead
- Question: Open the repository as a workspace Git folder, and keep it on `main` from bootstrap?
  (reconstructed from the ruling)
- Answer: "Yes, both"
- Answered: 2026-11-20
- State: answered
- Feeds: REQ-035

### Q-075 The public tree
- Asked: 2026-11-20 by Lead
- Question: What goes in the public tree? (reconstructed from the ruling)
- Answer: "Code only, plus redacted deck"
- Answered: 2026-11-20
- State: answered
- Feeds: REQ-036, REQ-026

### Q-076 crewkit public
- Asked: 2026-11-20 by Lead
- Question: Should crewkit go public too? (reconstructed from the ruling)
- Answer: "Make crewkit public too", then a fresh single-commit history
- Answered: 2026-11-20
- State: answered
- Feeds: REQ-037

### Q-077 Parity with Workato
- Asked: 2026-11-20 by Lead
- Question: Which of Workato's parity items should Databricks build? (reconstructed from the ruling)
- Answer: "Champion fix", "Champion gate", "Estimated price", "Intraday bars", and, on the rows format:
  "coordinate any changes to the data fetch process (formatting, source). all of the calculations and
  modeling based on that data happens in each platform, so you have to build it for databricks. the
  shared row format needs to work for both, so make sure you align on the shape, and only one of you
  should build it; I don't care which, but only one subagent should own it."
- Answered: 2026-11-20
- State: answered
- Feeds: REQ-010, REQ-011, REQ-012, REQ-013, REQ-021, REQ-023

### Q-078 Intraday prices (owner's message)
- Asked: 2026-11-20 by owner
- Question: none asked; the owner's own message.
- Answer: "use some of our 22 calls/day to gather hourly prices during the trading hours, display them
  alongside our calls, and also display our estimated price (which triggered the call)"
- Answered: 2026-11-20
- State: answered
- Feeds: REQ-013

### Q-079 Yahoo's full history
- Asked: 2026-11-20 by Lead
- Question: After the ERA5 fetch ends, fetch the full Yahoo history once for WMT, SPY and XLP?
  (reconstructed from the ruling)
- Answer: "Yes, 3 calls once"
- Answered: 2026-11-20
- State: answered
- Feeds: REQ-022

### Q-080 The known issues (owner's message)
- Asked: 2026-11-20 by owner
- Question: none asked; the owner's own message.
- Answer: "address the known/open issues"
- Answered: 2026-11-20
- State: answered
- Feeds: REQ-009

### Q-081 The SDLC design
- Asked: 2026-11-20 by Lead
- Question: Approve the SDLC design (agents/evidence/2026-11-20/sdlc/design-proposal.md)?
- Answer: "Approve as recommended"
- Answered: 2026-11-20
- State: answered
- Feeds: none
