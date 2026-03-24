# Declan

**Your team's AI-powered command center for Data Science & AI workflows.**

Declan centralizes JIRA management, presentation creation, requirements gathering, and executive communication — all accessible through simple slash commands and tailored personas.

## Quick Start

### Option 1: PowerShell Launcher (Recommended)
```powershell
.\declan.ps1
```
This will:
1. Check for your `.env` file
2. Prompt for your Atlassian email & API token if not configured
3. Load your credentials
4. Launch Claude Code with everything wired up

### Option 2: Manual
1. Copy `.env.example` to `.env` and fill in your credentials
2. Launch Claude Code from the `declan/` directory
3. Type `/declan` to see all available skills and personas

### First-Time Setup
When you (or anyone on the team) runs Declan for the first time, you'll be asked for:
- **Atlassian email** — your `@chubb.com` email
- **API token** — create one at Atlassian Account > Security > API Tokens

Credentials are saved locally in `.env` (gitignored, never shared).

## Available Skills (Slash Commands)

| Command | Description |
|---------|-------------|
| `/declan` | Main menu — shows all personas & available skills |
| `/jira` | Create, update, search, and manage JIRA tickets |
| `/deck` | Generate branded PowerPoint presentations from markdown |
| `/pdf` | Generate PDF documents from markdown via SlideGod |
| `/exec-summary` | Transform technical work into executive-ready bullet points |
| `/requirements` | Structured requirements gathering wizard |
| `/status-report` | Generate team/project status updates |
| `/access` | Look up OIM groups for system/data access (Jenkins, Snowflake, Azure, Ignite, etc.) |
| `/history` | Browse, search, and revisit past work by any team member |
| `/log` | Save a work entry to the team's shared work log |

## Personas

Personas tailor Declan's behavior to your role. Activate one by telling Claude:
> "Use the **data-scientist** persona" or "I'm a **product-manager**"

| Persona | Best For | Key Focus |
|---------|----------|-----------|
| `data-scientist` | Data Scientists, AI/ML Engineers | Model documentation, experiment tracking, technical JIRA stories |
| `data-engineer` | Data Engineers | Pipeline specs, infra tickets, data quality, ETL documentation |
| `product-manager` | Product Managers, Business Analysts | User stories, acceptance criteria, requirements, roadmaps |
| `executive` | Heads of Analytics, D&A Leadership | Polished summaries, strategic decks, KPI dashboards, board-ready content |

Persona definitions live in `personas/` — read them for full details on what each persona provides.

## Work Log (Team Memory)

Declan maintains a **shared work log** in `work-log/` so any team member can find and revisit past work.

- **`/history`** — Browse, search, and filter past entries by author, persona, skill, tags, or date
- **`/log`** — Manually save a work entry (also suggested automatically after using other skills)

Each entry records: **who** created it, **what persona** they used, **which skill** produced it, **when**, and the **full output** (JIRA details, deck content, exec summaries, requirements, etc.).

**Examples:**
- "Show me all decks the data science team created this quarter"
- "Find the requirements doc Jane wrote for the scoring pipeline"
- "What JIRA tickets did we create for the Q1 initiative?"
- "Pull up the exec summary from last sprint review"

## Tools

### JIRA & Confluence (MCP Servers)
Three MCP servers are configured in `.mcp.json`, all sharing credentials from `.env`:

| Server | Package | What It Provides |
|--------|---------|-----------------|
| `atlassian` | `@modelcontextprotocol/server-atlassian` | Official JIRA access — issues, projects, search |
| `confluence` | `@modelcontextprotocol/server-confluence` | Confluence wiki — pages, spaces, search |
| `jira-advanced` | `tools/jira-mcp-node/` | 39 advanced tools — sprints, transitions, attachments, Synapse tests, markdown-to-ADF |

- **Auth:** Per-user via `.env` file (`ATLASSIAN_SITE_URL`, `ATLASSIAN_USER_EMAIL`, `ATLASSIAN_API_TOKEN`)
- **Setup:** Run `declan.ps1` — it prompts for credentials on first use

### SlideGod (Deck & PDF Generator)
- **Location:** `tools/slidegod/SG/`
- **Type:** Python CLI — Markdown to branded PPTX/PDF
- **Capabilities:** Content slides, tables, flowcharts, card layouts, 63 Chubb template layouts
- **Usage:** Write markdown, run `python -m slide_god` from the SG directory
- **Input/Output:** Place `.md` files in `tools/slidegod/SG/input/`, outputs go to `tools/slidegod/SG/output/`

## Templates

Pre-built templates for common tasks:
- `templates/jira/` — JIRA ticket templates (stories, bugs, spikes, epics)
- `templates/decks/` — Presentation markdown templates (status updates, proposals, reviews)
- `templates/reports/` — Report templates (exec summaries, status reports)

## Project Structure

```
declan/
├── CLAUDE.md                    # This file — main entry point
├── declan.ps1                 # PowerShell launcher (loads .env, prompts credentials, launches Claude)
├── .env.example                 # Template — copy to .env and fill in your credentials
├── .env                         # YOUR credentials (gitignored, never committed)
├── .mcp.json                    # MCP server config (Atlassian, Confluence, JIRA Advanced)
├── .claude/
│   ├── settings.json            # Permissions config
│   └── commands/                # Slash command (skill) definitions
│       ├── declan.md          # /declan — main menu
│       ├── jira.md              # /jira — JIRA operations
│       ├── deck.md              # /deck — presentation generation
│       ├── pdf.md               # /pdf — PDF generation
│       ├── exec-summary.md      # /exec-summary — executive summaries
│       ├── requirements.md      # /requirements — requirements gathering
│       ├── status-report.md     # /status-report — status reports
│       ├── history.md           # /history — browse & search past work
│       └── log.md               # /log — save work to the team log
├── work-log/                    # Team work log (entries saved by /log, browsed by /history)
├── personas/                    # Role-based persona definitions
│   ├── data-scientist.md
│   ├── data-engineer.md
│   ├── product-manager.md
│   └── executive.md
├── templates/                   # Reusable templates
│   ├── jira/                    # JIRA ticket templates
│   ├── decks/                   # Presentation markdown templates
│   └── reports/                 # Report templates
├── tools/                       # External tools
│   ├── jira-mcp-node/           # JIRA MCP server (Node.js)
│   └── slidegod/SG/             # SlideGod presentation generator (Python)
└── docs/
    └── setup.md                 # Onboarding & setup guide
```

## Credentials & Environment (Per-User)

Each team member has their own `.env` file (created by `declan.ps1` on first run, or manually from `.env.example`):

| Variable | Description |
|----------|-------------|
| `ATLASSIAN_SITE_URL` | JIRA/Confluence URL (default: `https://chubb-global.atlassian.net`) |
| `ATLASSIAN_USER_EMAIL` | Your `@chubb.com` email |
| `ATLASSIAN_API_TOKEN` | Your personal API token (see `docs/setup.md`) |

These are loaded by `declan.ps1` and consumed by `.mcp.json` which configures three MCP servers:
- **atlassian** — Official Atlassian MCP (JIRA access)
- **confluence** — Official Confluence MCP (wiki/docs access)
- **jira-advanced** — Custom jira-mcp-node (39 tools: sprints, transitions, Synapse tests, markdown-to-ADF)

**Never commit `.env` to version control.** It's gitignored. Each person's credentials stay local.

## Important Notes

- **Launch with `.\declan.ps1`** — it loads your `.env` credentials and starts Claude Code
- When using `/jira` advanced features, the JIRA MCP server must be built first: `cd tools/jira-mcp-node && npm install && npm run build`
- When using `/deck` or `/pdf`, SlideGod must be set up first: `cd tools/slidegod/SG && pip install -r requirements.txt`
- All credentials are personal — stored in `.env` (gitignored), never shared or committed
- Presentation markdown files should be placed in `tools/slidegod/SG/input/`
- Generated presentations appear in `tools/slidegod/SG/output/`
- When a user's `.env` is missing or incomplete, **ask them for their Atlassian email and API token** before proceeding with JIRA/Confluence operations
