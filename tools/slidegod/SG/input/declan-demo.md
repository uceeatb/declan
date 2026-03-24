---
title: Declan
subtitle: You, but with no overhead.
author: EMEA Analytics
date: 2026-03-24
layout: TITLE PLAIN 01
---

<!-- layout: LARGE STATEMENT -->
# The Problem

Every sprint, hours go into the **packaging** — writing JIRA tickets, formatting status reports, building decks, tracking down who wrote what. *The thinking is yours. The overhead shouldn't be.*

---

<!-- layout: DIVIDER 01 -->
## How Declan Works

One prompt. The right tool. Output delivered.

---

# From Prompt to Output

:::flow
lightbulb | You Type a Command
  - Natural language or slash command
  - Any skill: /jira, /deck, /exec-summary
->
gears | Declan Interprets
  - Reads your active persona
  - Selects the right tool or MCP server
->
rocket | Executes
  - Creates JIRA tickets, generates decks
  - Writes summaries, gathers requirements
->
document | Output Delivered
  - Ticket created with ADF formatting
  - Branded PPTX, exec summary, report
:::

---

# Nine Skills. Every Repetitive Task Handled.

| Command | What It Does |
|---------|-------------|
| `/jira` | Create, update, search, transition tickets (39 tools) |
| `/deck` | Write markdown → branded PowerPoint in seconds |
| `/pdf` | Generate PDF documents |
| `/exec-summary` | Technical work → executive-ready language |
| `/requirements` | Structured requirements gathering wizard |
| `/status-report` | Sprint and project status reports |
| `/access` | Look up OIM groups for any system or data source |
| `/history` | Search team work log by author, skill, or date |
| `/log` | Save any output to the shared team log |

---

<!-- layout: DIVIDER 01 -->
## Personas

Declan adapts to who you are.

---

# Four Roles. One Tool.

:::cards
data-analytics | Data Scientist {#6526D9}
- Model docs & experiment tracking
- Technical JIRA stories with AUC targets
- Metric-heavy decks for stakeholders
---
gears | Data Engineer {#08ACC4}
- Pipeline specs & infra tickets
- ETL documentation & data quality
- Snowflake, Azure, dbt patterns
---
checklist | Product Manager {#33C69C}
- User stories with acceptance criteria
- Requirements docs & roadmaps
- Stakeholder presentations
---
insights | Executive {#F03C28}
- Polished summaries, no jargon
- Board-ready decks & KPI dashboards
- Strategic content for leadership
:::

---

<!-- layout: DIVIDER 01 -->
## Integrations

JIRA, Confluence, GitHub, and a local deck engine — all wired in.

---

# How the Integration Stack Works

:::flow
shield | JIRA & Confluence
  - Your personal API token (HTTPS only)
  - 39 tools: create, update, search, transition
  - Markdown auto-converts to ADF
->
globe | GitHub
  - Personal Access Token (optional)
  - Repos, PRs, issues, CI status
->
gears | SlideGod
  - Runs locally — no cloud upload
  - Markdown to branded Chubb PPTX
  - 63 template layouts
->
laptop | Your Machine Only
  - No shared backend
  - No production access ever
:::

---

<!-- layout: LARGE STATEMENT -->
# Security Boundary

Claude only touches what **you explicitly authorise.** No production databases. No internal network. No server access. Your API tokens live in `.env` on your machine — gitignored, never shared, never committed.

---

<!-- layout: DIVIDER 01 -->
## Team Memory

Work done. Context kept.

---

# The Work Log

:::flow
rocket | You Produce Output
  - JIRA ticket, deck, exec summary
  - Requirements doc, status report
->
history | Save with /log
  - Author, persona, skill, date
  - Full output stored in work-log/
->
search | Find with /history
  - Filter by author, skill, tags, date
  - Full-text search across all entries
->
people-group | Team Benefits
  - New joiner? Full project history instant
  - New sprint? Last summary in one command
:::

---

<!-- layout: DIVIDER 01 -->
## Get Started

Four steps. Ten minutes. Done.

---

# Setup

:::flow
download | 1. Clone
  - git clone your-repo declan
  - cd declan
->
rocket | 2. Launch
  - .\\declan.ps1
  - Enter Atlassian email + token
->
gears | 3. Build JIRA Server
  - cd tools/jira-mcp-node
  - npm install && npm run build
->
document | 4. Go
  - Type /declan in Claude Code
  - Pick your persona and start
:::

---

<!-- layout: END SLIDE 01 -->
# Declan

You, but with no overhead.
