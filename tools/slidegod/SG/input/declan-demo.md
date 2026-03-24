---
title: Declan
subtitle: You, but with no overhead.
author: EMEA Analytics
date: 2026-03-24
layout: TITLE PLAIN 01
---

---
layout: SECTION DIVIDER 01
---

# The Problem We Solved

---
layout: CONTENT 3 COLUMN 01
---

## Before Declan — Three Friction Points

### Scattered Context
Every sprint, the same questions: "Where's the JIRA ticket for that model?" "What were the acceptance criteria?" "Who wrote the last exec summary?" Context lived in Slack, emails, and memory.

### Repetitive Grunt Work
Writing JIRA stories, formatting status reports, building decks — the same structure every time, just different data. Hours spent on packaging, not thinking.

### No Team Memory
Work finished, context lost. A new team member, a new sprint, a returning stakeholder — and someone had to reconstruct what was done and why.

---
layout: CONTENT TITLE AND BODY 01
---

## What Declan Does

Declan is a Claude Code-powered command center that gives the Data Science & AI team a single interface for:

- **JIRA operations** — create, update, search, and transition tickets using 39 specialized tools
- **Presentation generation** — write markdown, get a branded PowerPoint in seconds
- **Executive communication** — transform technical work into stakeholder-ready summaries
- **Requirements gathering** — structured wizard that produces a complete requirements doc
- **Status reports** — generate team and project updates in minutes
- **Team memory** — a shared work log that any team member can search and revisit

All of it accessible through simple slash commands inside Claude Code.

---
layout: SECTION DIVIDER 01
---

# Skills & Personas

---
layout: CONTENT 2 COLUMN 01
---

## Slash Commands — Your Toolkit

### Core Skills
| Command | What It Does |
|---------|-------------|
| `/declan` | Main menu — personas, skill list, quick starts |
| `/jira` | Full JIRA operations (create, update, search, transition) |
| `/deck` | Generate branded PowerPoint from markdown |
| `/pdf` | Generate PDF documents |
| `/exec-summary` | Technical work → executive language |
| `/requirements` | Structured requirements gathering wizard |
| `/status-report` | Sprint and project status reports |
| `/access` | Look up OIM groups for any system or data source |
| `/history` | Search past work by author, skill, date, or tag |
| `/log` | Save any output to the team work log |

### How to Use
Type any command in the Claude Code prompt. Declan understands natural language — `"/jira create a story for the France Retention model handoff"` works just as well as `"/jira"` followed by a conversation.

---
layout: CARD LAYOUT 01
---

## Four Personas — One Tool

### Data Scientist
Model docs, experiment tracking, technical JIRA stories, AUC/metric-heavy decks, spike templates

### Data Engineer
Pipeline specs, infra tickets, data quality issues, ETL documentation, Snowflake/dbt patterns

### Product Manager
User stories with acceptance criteria, roadmaps, stakeholder presentations, requirements docs

### Executive
Polished summaries, board-ready content, KPI dashboards, strategic decks, no jargon

---
layout: CONTENT TITLE AND BODY 01
---

## Activating a Persona

Tell Declan which role you're working in:

- *"Use the data-scientist persona"*
- *"I'm a product-manager today"*
- *"Switch to executive mode"*
- *"Add the data-engineer persona"* (blend two together)

Declan reads the persona definition and adjusts its tone, JIRA templates, deck style, and communication approach for the rest of the session. You can switch or combine mid-session at any time.

---
layout: SECTION DIVIDER 01
---

# Integrations

---
layout: CONTENT 3 COLUMN 01
---

## What Declan Connects To

### JIRA & Confluence
Three MCP servers give Claude access to 39+ JIRA tools: create issues, update fields, run JQL searches, manage sprints, transition tickets, add comments, upload attachments, and write formatted ADF content. Confluence pages can be searched and read.

### GitHub
Optional integration via Personal Access Token. Search code, browse repos, view PRs and issues, check CI status — all from the Claude Code prompt.

### SlideGod (Local)
Python-based markdown-to-PowerPoint engine. Write your presentation in `.md`, run SlideGod, get a fully branded Chubb `.pptx` with custom layouts, flowcharts, card grids, and tables.

---
layout: CONTENT TITLE AND BODY 01
---

## Security & Data Boundaries

Declan is designed with a clear security boundary: **Claude only touches what you explicitly authorize.**

**What Claude CAN access:**
- JIRA Cloud and Confluence — via your personal API token over HTTPS
- GitHub — via your Personal Access Token (optional)
- Local files — markdown, templates, work log entries on your machine

**What Claude CANNOT do:**
- Access any production database, data warehouse, or internal network resource
- Read production credentials, secrets, or environment configs
- Connect to any system not configured in `.mcp.json`
- Execute code in any deployed or production environment

Your `.env` file stores credentials locally and is gitignored — it never leaves your machine. Each team member uses their own token. Declan has no shared credential store and no backend service.

---
layout: SECTION DIVIDER 01
---

# Team Memory & Work Log

---
layout: CONTENT 2 COLUMN 01
---

## The Work Log — Team Knowledge That Persists

### What Gets Saved
Every significant output — a JIRA ticket, a deck, an exec summary, a requirements doc — can be saved to the shared work log with `/log`. Entries record: who created it, what persona they used, which skill produced it, when, and the full output.

### How to Find Past Work
`/history` lets you search and filter by:
- **Author** — "show me everything Sarah created"
- **Skill** — "find all decks from this quarter"
- **Persona** — "what did the product-manager persona produce?"
- **Date range** — "work log from March sprint"
- **Tags** — "entries tagged QPM+ or UBA"

### Why It Matters
New team member? They can read the full history of a project. New sprint? Pull up last sprint's summary in seconds. Stakeholder question? Find the original requirements doc without digging through emails.

---
layout: SECTION DIVIDER 01
---

# Getting Started

---
layout: CONTENT TITLE AND BODY 01
---

## Setup in 4 Steps

**Prerequisites:** Node.js 18+, Python 3.10+, Claude Code installed

**Step 1 — Clone and open**
```
git clone <your-repo-url> declan
cd declan
```

**Step 2 — Run the launcher**
```
.\declan.ps1
```
The launcher checks for your `.env`, prompts for Atlassian email and API token on first run, and launches Claude Code with everything wired up.

**Step 3 — Build the JIRA server** (first time only)
```
cd tools/jira-mcp-node && npm install && npm run build
```

**Step 4 — Set up SlideGod** (first time only)
```
cd tools/slidegod/SG && python -m venv .venv && .venv\Scripts\activate && pip install -r requirements.txt
```

Then type `/declan` in Claude Code to start.

---
layout: CONTENT TITLE AND BODY 01
---

## Onboarding Checklist

Before your first Declan session, verify:

- [ ] Claude Code installed (`claude --version`)
- [ ] `.env` created with your Atlassian credentials (run `.\declan.ps1`)
- [ ] JIRA MCP server built (`tools/jira-mcp-node/dist/index.js` exists)
- [ ] SlideGod dependencies installed (`tools/slidegod/SG/.venv/` exists)
- [ ] Test: `/declan` shows the main menu
- [ ] Test: `/jira search for recent issues` returns results
- [ ] Test: `/deck test` helps you create a slide

Total setup time: ~10 minutes.

---
layout: CLOSING SLIDE 01
---

## Declan — Built for the DS&AI Team

Questions? See `docs/setup.md` for full setup instructions or ask in the team channel.
