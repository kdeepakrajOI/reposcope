# RepoScope 🔍

A software catalog generator that analyzes Git repositories (local and remote) to provide visibility into your software portfolio.

## Features

- 📊 **Multi-Repository Scanning** - Scan entire directories of repositories
- 🔍 **Language Detection** - Automatically detect programming languages and calculate LOC
- 📦 **Dependency Analysis** - Parse package managers (npm, pip, maven, gradle, nuget, cargo, go)
- 🛠️ **Tech Stack Detection** - Identify frameworks, databases, and tools used
- 📈 **Code Metrics** - Line counts, file counts, and repository statistics
- 📄 **Multiple Export Formats** - JSON, CSV/Excel, and interactive HTML dashboard

## Installation

```bash
cd reposcope
pip install -r requirements.txt
```

## Usage

### Scan Local Repositories

```bash
# Scan a directory containing multiple repos
python -m reposcope scan /path/to/repos --output catalog.json

# Generate HTML dashboard
python -m reposcope scan /path/to/repos --format html --output dashboard.html

# Generate multiple formats
python -m reposcope scan /path/to/repos --format json,csv,html
```

### Examples

```bash
# Scan your GitHub Explore folder
python -m reposcope scan "C:\Users\DKarunak\OneDrive - Quest\Microsoft Teams Chat Files\Documents\GitHub\Explore"

# Scan and create all formats
python -m reposcope scan . --format all
```

## Output Formats

- **JSON** - Structured data for programmatic access
- **CSV/Excel** - Spreadsheet format for analysis
- **HTML Dashboard** - Interactive web-based visualization with charts

## Catalog Data Structure

Each repository in the catalog includes:
- Basic information (name, path, description)
- Programming languages (with percentage breakdown)
- Dependencies (from package managers)
- Tech stack (frameworks, databases, tools)
- Code metrics (file counts, line counts)
- Git information (branch, last commit)
- Documentation files

## Phase 2: GitHub API Integration (Coming Soon)

- Scan GitHub organizations without cloning
- Fetch repository metadata and statistics
- Analyze remote repositories via GitHub API

## License

MIT
