# Declan Setup Guide

Complete setup walkthrough for new team members. Total time: ~10–15 minutes.

---

## Prerequisites

Before you start, make sure you have:

- **[Claude Code](https://docs.anthropic.com/en/docs/claude-code)** — installed and authenticated (`claude --version` should work)
- **Node.js v18+** — for the JIRA MCP server (`node --version`)
- **Python 3.10+** — for SlideGod deck generation (`python --version`)
- **An Atlassian API token** — [create one here](https://id.atlassian.com/manage-profile/security/api-tokens) (takes 2 minutes)
- **Git** — to clone the repo

---

## Security & Data Boundaries

> **Read this first.** Understanding what Declan can and cannot access will prevent confusion.

Declan gives Claude Code access to certain external systems via API tokens. Here is exactly what is in and out of scope:

### What Claude CAN access

| System | How | What For |
|--------|-----|----------|
| JIRA Cloud | Your personal API token (HTTPS) | Create, update, search, transition tickets |
| Confluence | Same API token | Read and search wiki pages |
| GitHub | Your Personal Access Token (optional) | Repos, PRs, issues, code search |
| Local files | Direct file system | Templates, work log, markdown you write |

### What Claude CANNOT access

- **Production databases** — no connection to Snowflake, Redshift, SQL Server, or any data warehouse
- **Production credentials or secrets** — Claude reads only your personal `.env` file, which contains only API tokens you created
- **Internal network resources** — no VPN, no intranet, no internal APIs outside of what you configure in `.mcp.json`
- **Production application environments** — no SSH, no server access, no deployment pipelines
- **Other people's `.env` files** — credentials are personal; each team member has their own

### How credentials work

Your `.env` file is loaded by `declan.ps1` before Claude Code launches. It contains only:
- Your personal Atlassian API token (scoped to JIRA/Confluence REST API)
- Optionally, a GitHub Personal Access Token and/or Azure App credentials

The `.env` file is **gitignored** — it stays on your machine and is never committed or shared. The `.mcp.json` config uses `${VARIABLE_NAME}` placeholders, so no credentials are ever hardcoded in the repo.

---

## Step 1: Get the Code

### Clone from GitHub

```bash
git clone <your-repo-url> declan
cd declan
```

Replace `<your-repo-url>` with the repo URL your team admin provides.

### Verify the structure

You should see:
```
declan/
├── declan.ps1
├── .env.example
├── .mcp.json
├── CLAUDE.md
├── README.md
├── personas/
├── templates/
├── tools/
│   ├── jira-mcp-node/
│   └── slidegod/SG/
└── docs/
```

---

## Step 2: Create Your API Token

1. Go to [Atlassian API Tokens](https://id.atlassian.com/manage-profile/security/api-tokens)
2. Click **Create API token**
3. Name it `claude-code` (or anything descriptive)
4. Set expiry up to 1 year
5. **Copy the token immediately** — you cannot view it again after closing the dialog

---

## Step 3: Run the Launcher

```powershell
.\declan.ps1
```

On first run, the launcher will:
1. Detect no `.env` file exists
2. Prompt for your **Atlassian Site URL** (default: your org's JIRA URL)
3. Prompt for your **Atlassian email**
4. Prompt for your **API token** (input is masked)
5. Save everything to `.env` (local only)
6. Optionally configure GitHub and Outlook integrations
7. Launch Claude Code

If you already have a `.env` and want to skip prompts:
```powershell
.\declan.ps1 -SkipPrompt
```

---

## Step 4: Build the JIRA Server

The custom JIRA MCP server must be compiled before first use:

```bash
cd tools/jira-mcp-node
npm install
npm run build
```

Verify success — you should see `dist/index.js` created. Then go back to the Declan root:

```bash
cd ../..
```

You only need to do this once, or after pulling updates that changed `tools/jira-mcp-node/src/`.

---

## Step 5: Set Up SlideGod (for Deck & PDF Generation)

```bash
cd tools/slidegod/SG

# Create a virtual environment
python -m venv .venv

# Activate it (Windows)
.venv\Scripts\activate

# Activate it (macOS/Linux)
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

To verify:
```bash
python -m slide_god
```

You should see the interactive CLI. Press `Ctrl+C` to exit. Then return to root:

```bash
cd ../../..
```

**PDF export** requires either Microsoft PowerPoint (Windows) or LibreOffice installed and on PATH.

---

## Step 6: Verify Everything Works

Launch Declan:
```powershell
.\declan.ps1
```

In Claude Code, run these checks:

| Check | Command | Expected Result |
|-------|---------|----------------|
| Declan loads | `/declan` | Persona menu appears |
| JIRA works | `/jira search for recent issues` | Returns JIRA results |
| Deck help | `/deck` | Asks what you'd like to present |

---

## Using Declan

### Launch every session

Always start from the `declan/` directory using the launcher:
```powershell
.\declan.ps1
```

This loads your `.env` credentials before Claude Code starts. If you launch Claude Code directly without the script, the MCP servers won't have credentials and JIRA/Confluence won't work.

### Activate a persona

At the start of each session, tell Declan your role:
```
use the data-scientist persona
```
Or pick from the `/declan` menu. Personas adjust tone, JIRA templates, and deck style to your role.

### Available commands

```
/declan        Main menu and persona selector
/jira            JIRA operations (39 tools: create, update, search, transition...)
/deck            Generate branded PowerPoint from markdown
/pdf             Generate PDF
/exec-summary    Transform technical content for executives
/requirements    Structured requirements gathering
/status-report   Sprint and project status updates
/history         Browse and search the team work log
/log             Save your work to the team log
```

---

## Team Onboarding Checklist

- [ ] Cloned the repo
- [ ] Created an Atlassian API token
- [ ] Ran `.\declan.ps1` and completed credential setup
- [ ] Built the JIRA MCP server (`npm install && npm run build`)
- [ ] Set up SlideGod Python environment
- [ ] Verified `/declan` shows the main menu
- [ ] Verified `/jira` can return results
- [ ] Chosen a default persona

---

## Troubleshooting

| Issue | Solution |
|-------|---------|
| `claude: command not found` | Install Claude Code: [docs.anthropic.com/en/docs/claude-code](https://docs.anthropic.com/en/docs/claude-code) |
| Skills not showing (no slash commands) | Make sure you launched from the `declan/` directory |
| JIRA returns 401 Unauthorized | Your API token may have expired — create a new one and re-run `.\declan.ps1` |
| "Cannot find module dist/index.js" | Run `npm install && npm run build` in `tools/jira-mcp-node/` |
| SlideGod import errors | Activate the venv (`.venv\Scripts\activate`) then `pip install -r requirements.txt` |
| PDF export fails | Install Microsoft PowerPoint or LibreOffice |
| MCP servers not connecting | Restart Claude Code after updating `.env` — env vars are loaded at startup |
| "environment variable required" errors | Run `.\declan.ps1` instead of launching `claude` directly |

---

## Updating Declan

When the team ships updates:

```bash
git pull
```

Then rebuild if `tools/jira-mcp-node/src/` changed:
```bash
cd tools/jira-mcp-node && npm install && npm run build && cd ../..
```

And update SlideGod dependencies if `requirements.txt` changed:
```bash
cd tools/slidegod/SG && pip install -r requirements.txt && cd ../../..
```

Your `.env` file is not affected by `git pull` — it's gitignored and stays as-is.
