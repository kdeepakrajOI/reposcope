# RepoScope - Quick Start Guide

## Installation

1. Navigate to the reposcope directory:
```powershell
cd "C:\Users\DKarunak\OneDrive - Quest\Microsoft Teams Chat Files\Documents\GitHub\Explore\reposcope"
```

2. Install dependencies:
```powershell
pip install -r requirements.txt
```

## Usage Examples

### Scan your Explore folder
```powershell
python -m reposcope scan "C:\Users\DKarunak\OneDrive - Quest\Microsoft Teams Chat Files\Documents\GitHub\Explore"
```

### Generate HTML dashboard
```powershell
python -m reposcope scan "C:\Users\DKarunak\OneDrive - Quest\Microsoft Teams Chat Files\Documents\GitHub\Explore" --format html
```

### Generate all formats
```powershell
python -m reposcope scan "C:\Users\DKarunak\OneDrive - Quest\Microsoft Teams Chat Files\Documents\GitHub\Explore" --format all
```

### Scan current directory
```powershell
python -m reposcope scan . --format json,html
```

### Scan with custom output
```powershell
python -m reposcope scan ~/projects --format excel --output my-catalog.xlsx
```

### Verbose mode
```powershell
python -m reposcope scan . --verbose
```

## Output Files

- **catalog.json** - Structured JSON data
- **catalog.csv** / **catalog.xlsx** - Spreadsheet format
- **catalog_dashboard.html** - Interactive web dashboard (open in browser)

## What Gets Analyzed?

For each repository found:
- ✅ Programming languages used (with percentages)
- ✅ Dependencies from package managers (npm, pip, maven, etc.)
- ✅ Tech stack (frameworks, databases, tools)
- ✅ Code metrics (lines, files, size)
- ✅ Git information (branch, last commit)
- ✅ Documentation files (README, ARCHITECTURE, etc.)

## Supported Package Managers

- npm (package.json)
- pip (requirements.txt, setup.py, Pipfile)
- Maven (pom.xml)
- Gradle (build.gradle)
- Cargo (Cargo.toml)
- Go modules (go.mod)
- Composer (composer.json)
- Bundler (Gemfile)
- NuGet (.csproj)

## Next Steps (Phase 2)

- GitHub API integration to scan remote repositories
- Web server for interactive catalog browsing
- License detection
- Security vulnerability scanning
- Dependency tree visualization
