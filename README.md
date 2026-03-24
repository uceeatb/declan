# Declan — AI Command Center for Data Science & AI Teams

Declan is a [Claude Code](https://docs.anthropic.com/en/docs/claude-code)-powered command center that gives Data Science & AI teams a single interface for JIRA management, presentation generation, executive communication, requirements gathering, and team memory — all through simple slash commands.

---

## What Declan Does

| Skill | Command | Description |
|-------|---------|-------------|
| Main Menu | `/declan` | Persona selector + full skill list |
| JIRA Operations | `/jira` | Create, update, search, transition tickets (39 tools) |
| Generate Deck | `/deck` | Markdown → branded PowerPoint (SlideGod) |
| Generate PDF | `/pdf` | Markdown → PDF |
| Executive Summary | `/exec-summary` | Technical work → stakeholder-ready language |
| Requirements | `/requirements` | Structured requirements gathering wizard |
| Status Report | `/status-report` | Sprint and project status updates |
| OIM Access Groups | `/access` | Look up OIM groups for any system or data source |
| Work History | `/history` | Search past work by author, skill, date, or tag |
| Log Work | `/log` | Save any output to the team work log |

## Personas

Declan adapts its behavior to your role. Activate one at the start of any session:

| Persona | Best For |
|---------|----------|
| `data-scientist` | Model docs, experiment tracking, technical JIRA stories |
| `data-engineer` | Pipeline specs, infra tickets, ETL documentation |
| `product-manager` | User stories, acceptance criteria, roadmaps |
| `executive` | Polished summaries, strategic decks, board-ready content |

Say *"use the data-scientist persona"* or combine two: *"add the executive persona"*.

---

## Security & Data Boundaries

> **Important:** Declan operates within a strict security boundary. Claude only accesses systems you explicitly authorize via API tokens stored in your local `.env` file.

**Claude CAN access:**
- JIRA Cloud and Confluence — via your personal Atlassian API token (HTTPS only)
- GitHub — via your Personal Access Token (optional)
- Local files — templates, work log entries, markdown on your machine

**Claude CANNOT access:**
- Any production database, data warehouse, or internal network resource
- Production credentials, secrets, or server-side environment configs
- Any system not explicitly listed in `.mcp.json`
- Deployed or production environments of any kind

Credentials are stored in `.env` on your local machine — gitignored and never shared. Each team member uses their own personal API token. There is no shared credential store and no Declan backend service.

---

## Quick Start

### Prerequisites

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) installed
- Node.js 18+
- Python 3.10+
- An Atlassian API token ([create one here](https://id.atlassian.com/manage-profile/security/api-tokens))

### 1. Clone the repo

```bash
git clone <your-repo-url> declan
cd declan
```

### 2. Launch Declan

```powershell
.\declan.ps1
```

On first run, the launcher will:
1. Detect that `.env` is missing
2. Prompt for your Atlassian email and API token
3. Save credentials to `.env` (local only, gitignored)
4. Launch Claude Code in the `declan/` directory

### 3. Build the JIRA server (first time only)

```bash
cd tools/jira-mcp-node
npm install
npm run build
cd ../..
```

### 4. Set up SlideGod (first time only, for deck/PDF generation)

```bash
cd tools/slidegod/SG
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
cd ../../..
```

### 5. Verify

In Claude Code, type:
```
/declan
```

You should see the persona menu. Try `/jira search for recent issues` to verify JIRA is connected.

---

## Integrations

Three MCP servers are configured in `.mcp.json` and share credentials from your `.env`:

| Integration | Required? | What It Provides |
|-------------|-----------|-----------------|
| JIRA (jira-advanced) | Yes | 39 advanced tools — sprints, transitions, attachments, Synapse tests |
| Confluence | Yes (same token) | Wiki pages, spaces, search |
| GitHub | Optional | Repos, PRs, issues, code search |

All credentials are loaded from environment variables — `.mcp.json` uses `${VARIABLE_NAME}` placeholders that are never hardcoded.

---

## Project Structure

```
declan/
├── README.md                    # This file
├── CLAUDE.md                    # Claude Code instructions (project behavior)
├── declan.ps1                 # PowerShell launcher — loads .env, launches Claude Code
├── .env.example                 # Credential template — copy to .env
├── .env                         # YOUR credentials (gitignored, never committed)
├── .mcp.json                    # MCP server config (env var placeholders only)
├── .claude/
│   ├── settings.json            # Tool permissions
│   └── commands/                # Slash command definitions
├── personas/                    # Role-based persona files
├── templates/                   # JIRA, deck, and report templates
├── work-log/                    # Shared team work log (populated by /log)
├── tools/
│   ├── jira-mcp-node/           # JIRA MCP server (Node.js, build required)
│   └── slidegod/SG/             # SlideGod presentation generator (Python)
└── docs/
    └── setup.md                 # Full setup guide
```

---

## Environment Variables

Each team member creates their own `.env` from `.env.example`:

| Variable | Required | Description |
|----------|----------|-------------|
| `ATLASSIAN_SITE_URL` | Yes | Your JIRA/Confluence URL |
| `ATLASSIAN_USER_EMAIL` | Yes | Your Atlassian account email |
| `ATLASSIAN_API_TOKEN` | Yes | Your personal API token |
| `GITHUB_PERSONAL_ACCESS_TOKEN` | No | GitHub PAT (for GitHub integration) |
| `OUTLOOK_CLIENT_ID/SECRET/TENANT_ID` | No | Azure App credentials (for Outlook) |

**Never commit `.env`.** It's in `.gitignore`. Each person's credentials stay local.

---

## Troubleshooting

| Issue | Solution |
|-------|---------|
| Skills not showing in Claude Code | Ensure you launched from the `declan/` directory |
| JIRA returns 401 | Regenerate your API token at Atlassian Account > Security |
| "Cannot find module" for JIRA server | Run `npm install && npm run build` in `tools/jira-mcp-node/` |
| SlideGod import errors | Activate the venv: `.venv\Scripts\activate` then `pip install -r requirements.txt` |
| PDF export fails | Install Microsoft PowerPoint (Windows) or LibreOffice |
| `.env` not loading | Run `.\declan.ps1` — it loads `.env` before launching Claude Code |

For full setup instructions, see [`docs/setup.md`](docs/setup.md).

---

## For Teams

Declan maintains a shared work log in `work-log/`. After any significant output (JIRA tickets, decks, summaries), use `/log` to save it. Use `/history` to find past work by any team member.

The work log is committed to the repo so the whole team benefits — but **never put credentials, PII, or production data in work log entries.**
