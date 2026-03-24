# Jira MCP Server

Comprehensive Jira integration for Claude Code with native Markdown-to-ADF conversion, file uploads, and Synapse test management.

## Features

- **Markdown to ADF**: Native conversion of Markdown to Atlassian Document Format (headings, bold, italic, code, tables, links, lists, blockquotes, panels)
- **File Upload**: Upload attachments to Jira issues
- **Retry Logic**: Exponential backoff with configurable retries, respects `Retry-After` headers
- **Configurable Regions**: Region field mappings via `JIRA_REGION_MAP` env var (no hardcoded values)
- **Synapse Test Management**: Full test plan, cycle, run, and case management
- **Agile/Sprint**: Board, sprint listing, and issue movement
- **Issue Linking & Watchers**: Link issues and manage watchers

## Installation

### Prerequisites

- **Node.js** >= 18.0.0 (check with `node --version`)
- **npm** (comes with Node.js)

### Steps

```bash
# 1. Extract the zip and navigate to the folder
cd jira-mcp-node

# 2. Install dependencies
npm install

# 3. Build the project
npm run build

# 4. Verify the build (dist/index.js should exist)
ls dist/
```

**Expected output after build:**
```
dist/
  index.js       # Main server file
  index.d.ts     # TypeScript declarations
```

## Configuration

### Claude Code MCP Config

Add to your project's `.mcp.json` (replace the path with your actual install location):

**Windows:**
```json
{
  "mcpServers": {
    "jira": {
      "command": "node",
      "args": ["C:/path/to/jira-mcp-node/dist/index.js"],
      "env": {
        "JIRA_BASE_URL": "https://your-jira-instance.atlassian.net",
        "JIRA_EMAIL": "your.email@company.com",
        "JIRA_API_TOKEN": "your-api-token",
        "JIRA_API_VERSION": "3"
      }
    }
  }
}
```

**Linux/macOS:**
```json
{
  "mcpServers": {
    "jira": {
      "command": "node",
      "args": ["/home/username/jira-mcp-node/dist/index.js"],
      "env": {
        "JIRA_BASE_URL": "https://your-jira-instance.atlassian.net",
        "JIRA_EMAIL": "your.email@company.com",
        "JIRA_API_TOKEN": "your-api-token",
        "JIRA_API_VERSION": "3"
      }
    }
  }
}
```

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `JIRA_BASE_URL` | Yes | - | Jira instance URL (e.g. `https://company.atlassian.net`) |
| `JIRA_EMAIL` | One of email+token or bearer | - | Email for Basic auth (Jira Cloud) |
| `JIRA_API_TOKEN` | One of email+token or bearer | - | API token for Basic auth (Jira Cloud) |
| `JIRA_BEARER_TOKEN` | One of email+token or bearer | - | Bearer token (Server/DC) |
| `JIRA_API_VERSION` | No | `2` | API version (`2` or `3`) |
| `JIRA_TIMEOUT` | No | `30000` | Request timeout in ms |
| `JIRA_MAX_RETRIES` | No | `3` | Max retry attempts |
| `JIRA_REGION_MAP` | No | `{}` | JSON for region field mappings |

### Authentication

**Jira Cloud** (recommended): Use `JIRA_EMAIL` + `JIRA_API_TOKEN` with `JIRA_API_VERSION=3`

**Jira Server/Data Center**: Use `JIRA_BEARER_TOKEN` with `JIRA_API_VERSION=2`

### Region Map Example

```json
{
  "WVENH": {
    "field": "customfield_26837",
    "values": {
      "APAC": "49515",
      "EMEA": "49516",
      "GLOBAL": "49517",
      "KOREA": "73765",
      "LATAM": "49518"
    }
  }
}
```

## Verification

After installation, restart Claude Code and test with:

```
List all available Jira projects
```

Claude should use the `get_projects` tool and return results.

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `Cannot find module` | Run `npm install` and `npm run build` again |
| `JIRA_BEARER_TOKEN required` | Add auth env vars to `.mcp.json` |
| `401 Unauthorized` | Regenerate your API token |
| `404 Not Found` | Check `JIRA_BASE_URL` (no trailing slash) |
| `ENOTFOUND` / `ECONNREFUSED` | Check network/VPN connection |
| Build errors | Ensure Node.js >= 18: `node --version` |

## Tools (39)

### Issue Management (15)
- `search_issues` - JQL search
- `get_issue` - Get issue details
- `create_issue` - Create issue (supports markdown description)
- `update_issue` - Update issue fields
- `update_description` - Update description from Markdown (converts to ADF)
- `add_comment` - Add comment (optional markdown formatting)
- `transition_issue` - Change issue status
- `get_transitions` - List available transitions
- `upload_attachment` - Upload file to issue
- `upload_multiple_attachments` - Bulk upload files
- `download_attachments` - Download all attachments
- `link_issues` - Link two issues
- `get_issue_links` - Get issue links
- `delete_issue` - Delete an issue

### Project & Meta (2)
- `get_projects` - List projects
- `get_create_meta` - Get creation metadata

### Watchers (2)
- `add_watcher` - Add watcher
- `get_watchers` - Get watchers

### Agile/Sprint (3)
- `get_boards` - List boards
- `get_sprints` - List sprints
- `move_issues_to_sprint` - Move issues to sprint

### Synapse Test Management (17)
- `get_test_plan_details` - Comprehensive test plan info
- `get_test_cases_in_test_plan` - List test cases in plan
- `get_test_cycles_in_test_plan` - List test cycles
- `get_test_run_details` - Get test run details
- `get_test_run_details_in_test_plan` - Get run details from plan
- `get_test_runs_in_test_cycle` - Get runs in cycle
- `get_test_case_steps` - Get test steps
- `add_test_step` - Add test step (auto-resolves IDs)
- `update_test_step` - Update test step
- `delete_test_step` - Delete test step
- `get_linked_test_cases` - Get linked test cases
- `create_test_case` - Create test case with steps
- `add_test_cases_to_test_plan` - Add cases to plan
- `remove_test_cases_from_test_plan` - Remove cases from plan
- `update_test_run_status` - Update run status
- `update_test_run_result_in_cycle` - Update run result in cycle
- `create_test_cycle` - Create test cycle
- `add_test_cases_to_test_cycle` - Add cases to cycle
