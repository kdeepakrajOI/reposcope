# RepoScope Phase 2 - GitHub Integration Guide

## 🎉 What's New in Phase 2

Phase 2 adds **GitHub API integration**, allowing you to scan repositories directly from GitHub without cloning them. This is perfect for:
- Quickly analyzing organizations with many repositories
- Auditing GitHub organizations you don't manage
- Generating catalogs without using local disk space
- Accessing GitHub-specific metadata (stars, forks, watchers, etc.)

## Quick Start

### 1. Get a GitHub Token

1. Go to GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. Click "Generate new token (classic)"
3. Give it a name (e.g., "RepoScope Scanner")
4. Select scopes:
   - For **public repos only**: No scopes needed
   - For **private repos**: Check `repo` (Full control of private repositories)
5. Click "Generate token" and **copy it immediately** (you won't see it again!)

### 2. Set Up Authentication

**Option A: Environment Variable (Recommended)**
```powershell
# PowerShell
$env:GITHUB_TOKEN = "ghp_YourTokenHere123456789..."

# Verify it's set
$env:GITHUB_TOKEN
```

**Option B: Pass Token Directly**
```bash
reposcope scan-github --org YourOrg --token ghp_YourTokenHere...
```

### 3. Scan GitHub Repositories

```bash
# Scan an organization
reposcope scan-github --org OneLogin

# Scan a user's repositories
reposcope scan-github --user octocat

# Scan a single repository
reposcope scan-github --repo octocat/Hello-World

# Generate HTML dashboard
reposcope scan-github --org YourOrg --format html
```

## Command Reference

### `reposcopescan-github`

Scan GitHub repositories without cloning them.

**Options:**
- `--org, -o`: GitHub organization name
- `--user, -u`: GitHub username
- `--repo, -r`: Single repository (format: owner/repo)
- `--token, -t`: GitHub personal access token
- `--format, -f`: Output format (json, csv, excel, html, or all)
- `--output`: Output file path
- `--verbose, -v`: Verbose output

**Examples:**

```bash
# Scan organization (all public repos)
reposcope scan-github --org kubernetes

# Scan organization with authentication
reposcope scan-github --org YourPrivateOrg --token YOUR_TOKEN

# Scan a user
reposcope scan-github --user torvalds

# Scan specific repo
reposcope scan-github --repo facebook/react

# Generate all formats
reposcope scan-github --org YourOrg --format all

# Custom output path
reposcope scan-github --org YourOrg --format html --output reports/github-catalog.html

# Verbose mode
reposcope scan-github --org YourOrg --verbose
```

## Rate Limiting

### Understanding GitHub Rate Limits

- **Unauthenticated**: 60 requests/hour
- **Authenticated**: 5,000 requests/hour

RepoScope automatically:
- Displays current rate limit status
- Warns when rate limit is low
- Handles rate limit exceeded errors by waiting

### Best Practices

1. **Always use authentication** for better rate limits
2. **Scan during off-peak hours** if scanning large organizations
3. **Use specific repo scanning** instead of full org scans when possible
4. **Check rate limit** before large scans:
   ```bash
   curl -H "Authorization: token YOUR_TOKEN" https://api.github.com/rate_limit
   ```

## What Gets Scanned

### From GitHub API
- ✅ Repository metadata (name, description, URL)
- ✅ Language distribution (percentages)
- ✅ Stars, forks, watchers, issues
- ✅ Creation, update, and push dates
- ✅ Default branch, fork status, archive status
- ✅ Owner information
- ✅ Topics/tags
- ✅ License information
- ✅ Repository size

### From File Content (via API)
- ✅ Dependencies (package.json, requirements.txt, pom.xml, etc.)
- ✅ Tech stack detection
- ✅ Documentation files (README, LICENSE, etc.)

### Limitations vs Local Scanning

| Feature | GitHub Scan | Local Scan |
|---------|-------------|------------|
| Exact LOC | ❌ Estimated | ✅ Exact |
| Deep file analysis | ❌ Limited | ✅ Full |
| Speed | ✅ Very Fast | ❌ Slower |
| Disk space | ✅ None | ❌ Required |
| GitHub metadata | ✅ Yes | ❌ No |
| Works offline | ❌ No | ✅ Yes |

## Real-World Examples

### Example 1: Audit Your Organization

```bash
# Scan your company's GitHub organization
reposcope scan-github --org YourCompany --format html

# Generate quarterly report
reposcope scan-github --org YourCompany --format excel --output "Q1-2026-Software-Inventory.xlsx"
```

### Example 2: Tech Stack Analysis

```bash
# Scan and analyze tech stacks
reposcope scan-github --org YourOrg --format json --output org-catalog.json

# Then use PowerShell to analyze
$catalog = Get-Content org-catalog.json | ConvertFrom-Json
$catalog.repositories | Group-Object {$_.tech_stack -join ','} | Sort-Object Count -Descending
```

### Example 3: Compare Organizations

```bash
# Scan multiple organizations
reposcope scan-github --org kubernetes --format json --output kubernetes.json
reposcope scan-github --org docker --format json --output docker.json
reposcope scan-github --org hashicorp --format json --output hashicorp.json

# Compare their tech stacks, languages, etc.
```

### Example 4: Monitor Open Source Projects

```bash
# Scan popular open source repos
reposcope scan-github --repo facebook/react --format json
reposcope scan-github --repo microsoft/vscode --format json
reposcope scan-github --repo vercel/next.js --format json

# Track their evolution over time
```

### Example 5: Onboarding New Team Members

```bash
# Generate dashboard of company repos
reposcope scan-github --org YourCompany --format html --output team-repos-dashboard.html

# Share with new hires to understand the tech landscape
```

## Combining Local and Remote Scans

You can use both scanning methods together:

```bash
# Scan local clones for detailed analysis
reposcope scan ./local-repos --format json --output local-detailed.json

# Scan GitHub for organization overview
reposcope scan-github --org YourOrg --format json --output github-overview.json

# Compare or merge the data
```

## GitHub Metadata Benefits

Remote scanning provides additional GitHub-specific insights:

```json
{
  "github_info": {
    "stars": 45230,
    "forks": 8942,
    "watchers": 1893,
    "open_issues": 234,
    "size_kb": 52841,
    "created_at": "2020-01-15T10:30:00Z",
    "updated_at": "2026-04-07T08:15:00Z",
    "is_fork": false,
    "is_archived": false,
    "is_private": false,
    "license": "MIT",
    "topics": ["authentication", "oauth2", "nodejs"]
  }
}
```

This data is useful for:
- **Popularity analysis** (stars, forks)
- **Activity tracking** (last update, push dates)
- **Project health** (open issues)
- **License compliance** (license field)
- **Topic-based filtering** (tags/topics)

## Troubleshooting

### "Bad credentials" Error
- Your token is invalid or expired
- Generate a new token from GitHub settings

### "Not Found" Error
- Check organization/user/repo name spelling
- Verify you have access (private repos need authentication)

### Rate Limit Exceeded
- Wait for rate limit reset (shown in error message)
- Use authentication for higher limits (5,000 vs 60 per hour)

### "No repositories found"
- Organization may have no repos
- You may not have access to private repos
- Check token scope includes `repo` for private repos

## Advanced Usage

### Filter Repositories

```bash
# Scan only (GitHub Search API could be added in future)
# For now, scan all and filter the JSON:

reposcope scan-github --org YourOrg --format json --output all.json

# Then filter with PowerShell
$catalog = Get-Content all.json | ConvertFrom-Json
$pythonRepos = $catalog.repositories | Where-Object { $_.primary_language -eq 'Python' }
```

### Scheduled Scanning

```powershell
# Create scheduled task to scan weekly
$script = @"
`$env:GITHUB_TOKEN = "your_token"
reposcope scan-github --org YourOrg --format html --output "C:\Reports\github-catalog-`$(Get-Date -Format 'yyyy-MM-dd').html"
"@

$script | Out-File C:\Scripts\weekly-github-scan.ps1

# Register scheduled task (run as admin)
$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-File C:\Scripts\weekly-github-scan.ps1"
$trigger = New-ScheduledTaskTrigger -Weekly -At 9am -DaysOfWeek Monday
Register-ScheduledTask -TaskName "GitHub Catalog Weekly" -Action $action -Trigger $trigger
```

## Security Best Practices

1. **Never commit tokens** to version control
2. **Use environment variables** for tokens
3. **Rotate tokens regularly** (every 90 days)
4. **Use minimum required scopes** (no scopes for public repos only)
5. **Revoke unused tokens** from GitHub settings
6. **Use organization tokens** for org-wide scanning (if available)

## Next Steps

- Try scanning your organization: `reposcope scan-github --org YourOrg`
- Generate a dashboard: `reposcope scan-github --org YourOrg --format html`
- Compare with local scans: `reposcope scan ./local-repos --format html`
- Set up automated scanning for compliance reporting

---

**Phase 2 Complete!** 🚀 You can now scan both local and remote repositories.

For more examples, see [EXAMPLES.md](EXAMPLES.md)
