# RepoScope - Real-World Usage Examples

## Example 1: Scan Your Entire Workspace

Scan all repositories in your GitHub\Explore folder and create a comprehensive catalog:

```powershell
# Navigate to your workspace
cd "C:\Users\DKarunak\OneDrive - Quest\Microsoft Teams Chat Files\Documents\GitHub\Explore"

# Scan and generate HTML dashboard
reposcope scan . --format html --output workspace-catalog.html
```

This will:
- Find all Git repositories in the Explore folder
- Analyze each repository's languages, dependencies, and tech stack
- Generate an interactive HTML dashboard
- Open `workspace-catalog.html` in your browser

## Example 2: Generate Excel Report for Management

Create an Excel spreadsheet to share with your team:

```powershell
reposcope scan . --format excel --output "OneLogin-Software-Inventory-$(Get-Date -Format 'yyyy-MM-dd').xlsx"
```

The Excel file will include:
- Repository names and paths
- Primary languages
- Tech stacks
- Dependency counts
- Code metrics

## Example 3: CI/CD Integration

Add to your Azure DevOps pipeline or GitHub Actions:

```yaml
# Azure DevOps
- task: PowerShell@2
  displayName: 'Generate Software Catalog'
  inputs:
    targetType: 'inline'
    script: |
      pip install reposcope
      reposcope scan $(Build.SourcesDirectory) --format json --output $(Build.ArtifactStagingDirectory)/catalog.json
```

```yaml
# GitHub Actions
- name: Generate Software Catalog
  run: |
    pip install reposcope
    reposcope scan . --format json --output catalog.json
    
- name: Upload Catalog
  uses: actions/upload-artifact@v3
  with:
    name: software-catalog
    path: catalog.json
```

## Example 4: Compare Two Scans

Track changes over time:

```powershell
# Initial scan
reposcope scan . --format json --output catalog-2026-04-01.json

# Later scan
reposcope scan . --format json --output catalog-2026-04-07.json

# Compare (manual or scripted)
# You can diff the JSON files to see what changed
```

## Example 5: Filter by Technology

After generating the catalog, use PowerShell to filter:

```powershell
# Scan first
reposcope scan . --format json --output catalog.json

# Load and filter in PowerShell
$catalog = Get-Content catalog.json | ConvertFrom-Json

# Find all React projects
$catalog.repositories | Where-Object { $_.tech_stack -contains 'React' } | 
    Select-Object name, path

# Find all Python projects
$catalog.repositories | Where-Object { $_.primary_language -eq 'Python' } |
    Select-Object name, @{N='Lines';E={$_.metrics.total_lines}}
```

## Example 6: Audit by Team

Scan different team directories:

```powershell
# Auth team repositories
reposcope scan ./auth-team --format excel --output auth-team-catalog.xlsx

# Frontend team repositories  
reposcope scan ./frontend-team --format excel --output frontend-team-catalog.xlsx

# Backend team repositories
reposcope scan ./backend-team --format excel --output backend-team-catalog.xlsx
```

## Example 7: Quarterly Software Inventory

Create a quarterly report for compliance:

```powershell
$quarter = "Q$(([Math]::Ceiling((Get-Date).Month / 3)))-$((Get-Date).Year)"
$outputDir = ".\reports\$quarter"

New-Item -ItemType Directory -Force -Path $outputDir

reposcope scan . --format all --output "$outputDir\software-inventory"

# This generates:
# - software-inventory.json
# - software-inventory.csv
# - software-inventory.xlsx
# - software-inventory_dashboard.html
```

## Example 8: Dependency Audit

Find all repositories using specific dependencies:

```powershell
# Generate catalog
reposcope scan . --format json --output catalog.json

# Load and search
$catalog = Get-Content catalog.json | ConvertFrom-Json

# Find repos using Express
$catalog.repositories | Where-Object { 
    $_.tech_stack -contains 'Express' 
} | Select-Object name, path, @{N='TechStack';E={$_.tech_stack -join ', '}}

# Find repos with Flask
$catalog.repositories | Where-Object { 
    $_.dependencies.pip.dependencies.Keys -contains 'flask'
} | Select-Object name, path
```

## Example 9: Language Statistics

Generate organization-wide language statistics:

```powershell
# Scan all repos
reposcope scan . --format json --output catalog.json

# Analyze with PowerShell
$catalog = Get-Content catalog.json | ConvertFrom-Json

# Count repos by primary language
$catalog.repositories | 
    Group-Object primary_language | 
    Sort-Object Count -Descending |
    Select-Object Name, Count

# Total lines by language
$languageStats = @{}
foreach ($repo in $catalog.repositories) {
    foreach ($lang in $repo.languages.PSObject.Properties) {
        $lines = $repo.metrics.total_lines * ($lang.Value / 100)
        $languageStats[$lang.Name] += [int]$lines
    }
}
$languageStats.GetEnumerator() | Sort-Object Value -Descending
```

## Example 10: Share Dashboard with Team

Generate a dashboard and share via email or Teams:

```powershell
# Generate dashboard
reposcope scan . --format html --output team-dashboard.html

# Open in browser
start team-dashboard.html

# The HTML file is self-contained and can be:
# - Emailed to team members
# - Posted to SharePoint
# - Shared via Teams
# - Hosted on an internal web server
```

## Example 11: Automated Weekly Reports

Create a scheduled task to generate weekly reports:

```powershell
# Create a PowerShell script: weekly-catalog.ps1
$date = Get-Date -Format 'yyyy-MM-dd'
$outputPath = "\\shared-drive\catalogs\catalog-$date.html"

reposcope scan "C:\repos" --format html --output $outputPath

# Send email notification (customize with your email settings)
Send-MailMessage -To "team@company.com" `
    -Subject "Weekly Software Catalog - $date" `
    -Body "New catalog available at: $outputPath" `
    -SmtpServer "smtp.company.com"
```

Then schedule it:
```powershell
# Register scheduled task (run as admin)
$action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-File C:\scripts\weekly-catalog.ps1"

$trigger = New-ScheduledTaskTrigger -Weekly -At 9am -DaysOfWeek Monday

Register-ScheduledTask -TaskName "Software Catalog Generator" `
    -Action $action -Trigger $trigger
```

## Example 12: Integration with FOSSA/Snyk

Export catalog data for other tools:

```powershell
# Generate JSON catalog
reposcope scan . --format json --output catalog.json

# Convert to FOSSA-compatible format (create a converter script)
# or use as input for custom integrations

# The JSON structure can be transformed to match other tools' formats
```

## Tips and Best Practices

### 1. Exclude Large Directories
Use `.gitignore` patterns - RepoScope automatically skips:
- `node_modules`
- `venv`
- `build`
- `dist`
- `.git`

### 2. Scan Regularly
Set up weekly or monthly scans to track your codebase evolution

### 3. Archive Results
Keep historical catalogs to compare changes over time

### 4. Share Dashboards
The HTML dashboard is self-contained - no server required!

### 5. Combine with Other Tools
Use the JSON output as input for custom analysis scripts

### 6. Customize Search Depth
For large monorepos:
```powershell
reposcope scan . --max-depth 3
```

### 7. Verbose Mode for Debugging
```powershell
reposcope scan . --verbose
```

## Export Format Comparison

| Format | Best For | Features |
|--------|----------|----------|
| JSON | Programmatic access, APIs | Complete data, easy to parse |
| CSV | Quick viewing, simple imports | Flat structure, Excel-compatible |
| Excel | Management reports, sharing | Formatted, styled, professional |
| HTML | Interactive visualization | Charts, search, responsive |

## Common Use Cases

1. **Portfolio Management** - Track all software assets
2. **Compliance Reporting** - Document technology stacks
3. **Onboarding** - Help new team members understand codebase
4. **Tech Debt Analysis** - Identify outdated dependencies
5. **Resource Planning** - Understand technology distribution
6. **M&A Due Diligence** - Catalog acquired company's software
7. **Open Source Audit** - Track all dependencies and licenses
8. **Security Scanning** - Identify vulnerable dependencies

## Getting Help

```powershell
# General help
reposcope --help

# Command-specific help
reposcope scan --help

# Version info
reposcope --version
```

## Troubleshooting

### No repositories found
- Ensure directories have `.git` folders
- Check `--max-depth` setting
- Use `--verbose` to see what's being scanned

### Missing dependencies
- Reinstall: `pip install -r requirements.txt`
- Check Python version: `python --version` (3.8+ required)

### Large scans timing out
- Reduce `--max-depth`
- Scan subdirectories separately
- Exclude large irrelevant folders

---

**Ready to scan your entire codebase?** Start with:

```powershell
reposcope scan . --format html
```

Then open the generated `catalog_dashboard.html` in your browser! 🚀
