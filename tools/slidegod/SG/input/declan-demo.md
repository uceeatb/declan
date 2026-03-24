---
title: Declan
subtitle: You, but with no overhead.
author: EMEA Analytics
date: 2026-03-24
layout: TITLE PLAIN 01
---

<!-- layout: LARGE STATEMENT -->
# The Problem

Every sprint, hours go into the *packaging* — writing JIRA tickets, formatting status reports, building decks, tracking down who wrote what and when. **The thinking is yours. The overhead shouldn't be.**

---

<!-- layout: DIVIDER 01 -->
## What Declan Does

One interface. Nine commands. Every repetitive task, handled.

---

# Skills at a Glance

| Command | What It Does |
|---------|-------------|
| `/jira` | Create, update, search, and transition JIRA tickets (39 tools) |
| `/deck` | Write markdown → get a branded PowerPoint in seconds |
| `/pdf` | Generate PDF documents from markdown |
| `/exec-summary` | Turn technical work into executive-ready language |
| `/requirements` | Structured requirements gathering wizard |
| `/status-report` | Sprint and project status reports |
| `/access` | Look up OIM groups for any system or data source |
| `/history` | Search the team work log by author, skill, or date |
| `/log` | Save any output to the shared team log |

---

# Four Personas. One Tool.

:::cards
data-analytics | Data Scientist {#6526D9}
- Model docs & experiment tracking
- Technical JIRA stories
- Metric-heavy decks
---
gears | Data Engineer {#08ACC4}
- Pipeline specs & infra tickets
- ETL documentation
- Data quality issues
---
checklist | Product Manager {#33C69C}
- User stories & acceptance criteria
- Roadmaps & stakeholder decks
- Requirements docs
---
chart-up | Executive {#F03C28}
- Polished summaries
- Board-ready content
- KPI dashboards
:::

---

<!-- layout: DIVIDER 01 -->
## Integrations

JIRA, Confluence, GitHub, and a local deck generator — all wired in.

---

# How Declan Connects

:::flow
gears | JIRA & Confluence
  - 39 tools: create, update, search, transition
  - Markdown auto-converts to ADF
->
globe | GitHub
  - Repos, PRs, issues, CI status
  - Optional — add token to .env
->
rocket | SlideGod (Local)
  - Markdown → branded PPTX
  - 63 Chubb template layouts
->
shield | Your Machine Only
  - No shared backend
  - No production access
:::

---

<!-- layout: LARGE STATEMENT -->
# Security Boundary

Claude only touches what **you explicitly authorize.** No production databases. No internal network. No server access. Just your personal API tokens, stored locally in `.env` — gitignored, never shared.

---

<!-- layout: DIVIDER 01 -->
## Team Memory

Work done. Context kept.

---

# The Work Log

Every output — JIRA ticket, deck, exec summary — saved with `/log`. Found with `/history`.

- **Who** created it, **what persona** they used, **which skill** produced it
- Search by author, skill, date, tags, or keyword
- New team member? Full project history in seconds
- New sprint? Last sprint's summary in one command

**The team's knowledge persists. Even when people move on.**

---

<!-- layout: DIVIDER 01 -->
## Get Started in 4 Steps

Total setup time: ~10 minutes.

---

# Setup

:::flow
data-transfer | Clone
  - git clone your-repo declan
  - cd declan
->
rocket | Launch
  - .\\declan.ps1
  - Enter Atlassian email + token
->
gears | Build JIRA Server
  - cd tools/jira-mcp-node
  - npm install && npm run build
->
document | Run
  - Type /declan
  - Pick your persona
  - Start working
:::

---

<!-- layout: END SLIDE 01 -->
# Declan

You, but with no overhead.
