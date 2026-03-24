<#
.SYNOPSIS
    Declan Launcher - starts Claude Code with your environment loaded.

.DESCRIPTION
    This script:
    1. Checks for a .env file (creates one from .env.example if missing)
    2. Prompts for required Atlassian credentials if not configured
    3. Optionally prompts for GitHub and Outlook credentials if not configured
    4. Loads environment variables from .env
    5. Launches Claude Code in the declan directory

.USAGE
    .\declan.ps1              # Interactive launch (prompts for missing credentials)
    .\declan.ps1 -SkipPrompt  # Launch without credential prompts (assumes .env exists)
#>

param(
    [switch]$SkipPrompt
)

$ErrorActionPreference = "Stop"
$DeclanRoot = $PSScriptRoot

# --- Helpers ---

function Write-Banner {
    Write-Host ""
    Write-Host "=============================================" -ForegroundColor Cyan
    Write-Host "   DECLAN - AI Command Center" -ForegroundColor Cyan
    Write-Host "   Data Science and AI Team Hub" -ForegroundColor DarkCyan
    Write-Host "=============================================" -ForegroundColor Cyan
    Write-Host ""
}

function Load-EnvFile {
    param([string]$Path)
    if (Test-Path $Path) {
        Get-Content $Path | ForEach-Object {
            $line = $_.Trim()
            if ($line -and -not $line.StartsWith("#")) {
                $parts = $line -split "=", 2
                if ($parts.Count -eq 2) {
                    $key = $parts[0].Trim()
                    $val = $parts[1].Trim()
                    [Environment]::SetEnvironmentVariable($key, $val, "Process")
                }
            }
        }
        return $true
    }
    return $false
}

function Append-EnvFile {
    param([string]$Path, [string[]]$Lines)
    Add-Content -Path $Path -Value "" -Encoding UTF8
    $Lines | Add-Content -Path $Path -Encoding UTF8
}

function Get-EnvValue {
    param([string]$Key)
    return [Environment]::GetEnvironmentVariable($Key, "Process")
}

function Test-IsPlaceholder {
    param([string]$Value, [string[]]$Placeholders)
    if (-not $Value) { return $true }
    foreach ($p in $Placeholders) {
        if ($Value -eq $p) { return $true }
    }
    return $false
}

# --- Credential testers ---

function Test-AtlassianCredentials {
    $url   = Get-EnvValue "ATLASSIAN_SITE_URL"
    $email = Get-EnvValue "ATLASSIAN_USER_EMAIL"
    $token = Get-EnvValue "ATLASSIAN_API_TOKEN"
    $placeholders = @("your-site-url-here", "your.name@chubb.com", "your-api-token-here", "")
    return (-not (Test-IsPlaceholder $url $placeholders) -and
            -not (Test-IsPlaceholder $email $placeholders) -and
            -not (Test-IsPlaceholder $token $placeholders))
}

function Test-GitHubCredentials {
    $token = Get-EnvValue "GITHUB_PERSONAL_ACCESS_TOKEN"
    return (-not (Test-IsPlaceholder $token @("your-github-token-here", "")))
}

function Test-OutlookCredentials {
    $clientId = Get-EnvValue "OUTLOOK_CLIENT_ID"
    $secret   = Get-EnvValue "OUTLOOK_CLIENT_SECRET"
    $tenant   = Get-EnvValue "OUTLOOK_TENANT_ID"
    $placeholders = @("your-azure-app-client-id", "your-azure-app-client-secret", "your-azure-tenant-id", "")
    return (-not (Test-IsPlaceholder $clientId $placeholders) -and
            -not (Test-IsPlaceholder $secret $placeholders) -and
            -not (Test-IsPlaceholder $tenant $placeholders))
}

# --- Credential prompters ---

function Prompt-AtlassianCredentials {
    param([string]$EnvPath)
    Write-Host "JIRA / Atlassian Setup" -ForegroundColor Yellow
    Write-Host "These credentials are yours alone — saved to .env, never committed." -ForegroundColor DarkYellow
    Write-Host ""

    $defaultUrl = "https://chubb-global.atlassian.net"
    $siteUrl = Read-Host "Atlassian Site URL [default: $defaultUrl]"
    if (-not $siteUrl) { $siteUrl = $defaultUrl }

    $email = Read-Host "Your Atlassian email (e.g. name@chubb.com)"
    while (-not $email) {
        Write-Host "  Email is required." -ForegroundColor Red
        $email = Read-Host "Your Atlassian email"
    }

    Write-Host ""
    Write-Host "Need a JIRA API token?" -ForegroundColor DarkYellow
    Write-Host "  Go to: https://id.atlassian.com/manage-profile/security/api-tokens" -ForegroundColor DarkGray
    Write-Host "  Click 'Create API token', name it 'claude-code', copy the value." -ForegroundColor DarkGray
    Write-Host ""

    $tokenSecure = Read-Host "Your Atlassian API token" -AsSecureString
    $token = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
        [Runtime.InteropServices.Marshal]::SecureStringToBSTR($tokenSecure)
    )
    while (-not $token) {
        Write-Host "  API token is required." -ForegroundColor Red
        $tokenSecure = Read-Host "Your Atlassian API token" -AsSecureString
        $token = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
            [Runtime.InteropServices.Marshal]::SecureStringToBSTR($tokenSecure)
        )
    }

    $genDate = Get-Date -Format "yyyy-MM-dd HH:mm"
    $lines = @(
        "# Declan Environment Configuration"
        "# Generated on $genDate — NEVER commit this file"
        ""
        "# Atlassian / JIRA / Confluence (required)"
        "ATLASSIAN_SITE_URL=$siteUrl"
        "ATLASSIAN_USER_EMAIL=$email"
        "ATLASSIAN_API_TOKEN=$token"
    )
    $lines | Set-Content -Path $EnvPath -Encoding UTF8
    Write-Host ""
    Write-Host "Atlassian credentials saved." -ForegroundColor Green
    Write-Host ""

    Load-EnvFile $EnvPath | Out-Null
}

function Prompt-GitHubCredentials {
    param([string]$EnvPath)
    Write-Host ""
    Write-Host "GitHub Integration Setup" -ForegroundColor Yellow
    Write-Host "Enables: repo search, PR management, issue tracking from Declan." -ForegroundColor DarkYellow
    Write-Host ""
    Write-Host "Create a token at: GitHub -> Settings -> Developer settings -> Personal access tokens" -ForegroundColor DarkGray
    Write-Host "Recommended scopes: repo, read:org, read:user" -ForegroundColor DarkGray
    Write-Host ""

    $tokenSecure = Read-Host "Your GitHub Personal Access Token" -AsSecureString
    $token = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
        [Runtime.InteropServices.Marshal]::SecureStringToBSTR($tokenSecure)
    )

    if ($token) {
        Append-EnvFile $EnvPath @(
            "# GitHub (Personal Access Token)"
            "GITHUB_PERSONAL_ACCESS_TOKEN=$token"
        )
        [Environment]::SetEnvironmentVariable("GITHUB_PERSONAL_ACCESS_TOKEN", $token, "Process")
        Write-Host "GitHub credentials saved." -ForegroundColor Green
    } else {
        Write-Host "Skipped — you can add GITHUB_PERSONAL_ACCESS_TOKEN to .env later." -ForegroundColor DarkGray
    }
}

function Prompt-OutlookCredentials {
    param([string]$EnvPath)
    Write-Host ""
    Write-Host "Outlook / Microsoft 365 Integration Setup" -ForegroundColor Yellow
    Write-Host "Enables: read/send emails, calendar access, contacts from Declan." -ForegroundColor DarkYellow
    Write-Host ""
    Write-Host "Requires an Azure App Registration:" -ForegroundColor DarkGray
    Write-Host "  1. Azure Portal -> App registrations -> New registration" -ForegroundColor DarkGray
    Write-Host "  2. Add API permissions: Mail.Read, Mail.Send, Calendars.Read, Contacts.Read" -ForegroundColor DarkGray
    Write-Host "  3. Create a client secret under Certificates & secrets" -ForegroundColor DarkGray
    Write-Host ""

    $clientId = Read-Host "Azure App Client ID (or press Enter to skip)"
    if (-not $clientId) {
        Write-Host "Skipped — add OUTLOOK_CLIENT_ID/SECRET/TENANT_ID to .env later." -ForegroundColor DarkGray
        return
    }

    $secretSecure = Read-Host "Azure App Client Secret" -AsSecureString
    $secret = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
        [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secretSecure)
    )

    $tenantId = Read-Host "Azure Tenant ID"

    if ($clientId -and $secret -and $tenantId) {
        Append-EnvFile $EnvPath @(
            "# Outlook / Microsoft 365 (Azure App Registration)"
            "OUTLOOK_CLIENT_ID=$clientId"
            "OUTLOOK_CLIENT_SECRET=$secret"
            "OUTLOOK_TENANT_ID=$tenantId"
        )
        [Environment]::SetEnvironmentVariable("OUTLOOK_CLIENT_ID", $clientId, "Process")
        [Environment]::SetEnvironmentVariable("OUTLOOK_CLIENT_SECRET", $secret, "Process")
        [Environment]::SetEnvironmentVariable("OUTLOOK_TENANT_ID", $tenantId, "Process")
        Write-Host "Outlook credentials saved." -ForegroundColor Green
    } else {
        Write-Host "Incomplete — skipping. Add credentials to .env manually when ready." -ForegroundColor DarkGray
    }
}

# --- Main ---

Write-Banner

$envPath = Join-Path $DeclanRoot ".env"
$envLoaded = Load-EnvFile $envPath

if (-not $SkipPrompt) {

    # --- Required: Atlassian ---
    if (-not $envLoaded -or -not (Test-AtlassianCredentials)) {
        if (-not $envLoaded) {
            Write-Host "No .env file found. Let's set up your credentials." -ForegroundColor Yellow
        } else {
            Write-Host ".env found but Atlassian credentials are missing or incomplete." -ForegroundColor Yellow
        }
        Write-Host ""
        Prompt-AtlassianCredentials $envPath
    }

    # --- Optional: GitHub ---
    if (-not (Test-GitHubCredentials)) {
        Write-Host ""
        $ans = Read-Host "Set up GitHub integration? [y/N]"
        if ($ans -match "^[yY]") {
            Prompt-GitHubCredentials $envPath
        } else {
            Write-Host "Skipped. Run .\declan.ps1 again or add GITHUB_PERSONAL_ACCESS_TOKEN to .env to enable later." -ForegroundColor DarkGray
        }
    }

    # --- Optional: Outlook ---
    if (-not (Test-OutlookCredentials)) {
        Write-Host ""
        $ans = Read-Host "Set up Outlook / Microsoft 365 integration? [y/N]"
        if ($ans -match "^[yY]") {
            Prompt-OutlookCredentials $envPath
        } else {
            Write-Host "Skipped. Run .\declan.ps1 again or add Outlook credentials to .env to enable later." -ForegroundColor DarkGray
        }
    }
}

# --- Integration status summary ---
Write-Host ""
Write-Host "Active integrations:" -ForegroundColor White

$email = Get-EnvValue "ATLASSIAN_USER_EMAIL"
if (Test-AtlassianCredentials) {
    Write-Host "  [x] JIRA / Confluence   ($email)" -ForegroundColor Green
} else {
    Write-Host "  [ ] JIRA / Confluence   (not configured)" -ForegroundColor DarkGray
}

if (Test-GitHubCredentials) {
    Write-Host "  [x] GitHub              (token loaded)" -ForegroundColor Green
} else {
    Write-Host "  [ ] GitHub              (run .\declan.ps1 to configure)" -ForegroundColor DarkGray
}

if (Test-OutlookCredentials) {
    Write-Host "  [x] Outlook / M365      (credentials loaded)" -ForegroundColor Green
} else {
    Write-Host "  [ ] Outlook / M365      (run .\declan.ps1 to configure)" -ForegroundColor DarkGray
}

# --- Available skills ---
Write-Host ""
Write-Host "Available skills:" -ForegroundColor White
Write-Host "  /declan        Main menu & persona selector" -ForegroundColor DarkGray
Write-Host "  /jira            JIRA operations (39 tools)" -ForegroundColor DarkGray
Write-Host "  /deck            Generate branded presentations" -ForegroundColor DarkGray
Write-Host "  /pdf             Generate PDFs" -ForegroundColor DarkGray
Write-Host "  /exec-summary    Executive summaries" -ForegroundColor DarkGray
Write-Host "  /requirements    Requirements gathering" -ForegroundColor DarkGray
Write-Host "  /status-report   Status reports" -ForegroundColor DarkGray
Write-Host "  /history         Browse past work" -ForegroundColor DarkGray
Write-Host "  /log             Save work to team log" -ForegroundColor DarkGray
Write-Host ""
Write-Host "Tip: Say 'use the data-scientist persona' to activate a role" -ForegroundColor DarkGray
Write-Host ""

# --- Launch ---
Write-Host "Launching Claude Code..." -ForegroundColor Cyan
Write-Host ""

Set-Location $DeclanRoot
claude
