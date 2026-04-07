# RepoScope 🔍

A software catalog generator that analyzes Git repositories (local and remote) to provide visibility into your software portfolio.

## 🌟 **NEW: Web UI Available!**

**No command line needed!** RepoScope now has a user-friendly web interface:

```powershell
# Just double-click launch.bat (Windows) or launch.ps1 (PowerShell)
# Or run:
streamlit run app.py
```

The web UI provides:
- 🖱️ **Point-and-click interface** - No coding required!
- 📊 **Interactive charts** - Beautiful visualizations
- 🔍 **Search & filter** - Find repos instantly
- 💾 **One-click exports** - Download results easily
- 👥 **Shareable** - Anyone can use it!

See [WEB_UI_GUIDE.md](WEB_UI_GUIDE.md) for details.

---

## Features

### Phase 1: Local Repository Scanning
- 📊 **Multi-Repository Scanning** - Scan entire directories of repositories
- 🔍 **Language Detection** - Automatically detect programming languages and calculate LOC
- 📦 **Dependency Analysis** - Parse package managers (npm, pip, maven, gradle, nuget, cargo, go)
- 🛠️ **Tech Stack Detection** - Identify frameworks, databases, and tools used
- 📈 **Code Metrics** - Line counts, file counts, and repository statistics
- 📄 **Multiple Export Formats** - JSON, CSV/Excel, and interactive HTML dashboard

### Phase 2: GitHub API Integration
- 🐙 **Remote Scanning** - Scan GitHub repositories without cloning
- 🏢 **Organization Scanning** - Analyze entire GitHub organizations  
- 👤 **User Repository Scanning** - Scan all repos for a user
- 🔐 **Authenticated Access** - Support for private repositories via tokens
- ⚡ **Rate Limiting** - Smart handling of GitHub API rate limits
- 🌐 **GitHub Metadata** - Stars, forks, watchers, issues, and more

### Phase 3: Web UI ⭐ NEW!
- 🌐 **Browser-based interface** - Works on any device
- 🎨 **Interactive visualizations** - Charts powered by Plotly
- 📊 **Real-time analysis** - See results as they're generated
- 💾 **Download exports** - One-click file downloads
- 👥 **No technical skills needed** - Perfect for everyone!

### Phase 4: Security & Compliance 🔒 LATEST!
- ⚖️ **License Detection** - Identify repository and dependency licenses (SPDX standard)
- 🔍 **Vulnerability Scanning** - Check dependencies against OSV database (powered by OSV.dev)
- 🚨 **CVE Tracking** - Detect known security vulnerabilities (CRITICAL, HIGH, MEDIUM, LOW)
- 📦 **Transitive Dependencies** - Parse lockfiles for complete dependency trees
- 📊 **Compliance Risks** - Flag license/security conflicts
- 📄 **SBOM Generation** - Export CycloneDX and SPDX Software Bill of Materials
- 🎯 **Risk Scoring** - Calculate security risk scores per repository
- 💡 **Actionable Recommendations** - Get security fix suggestions

## Installation

```bash
cd reposcope
pip install -r requirements.txt
pip install -e .
```

## Usage

### 🌐 Web UI (Recommended for Everyone!)

**Easiest way - just double-click:**
```
launch.bat    (Windows Command Prompt)
launch.ps1    (PowerShell)
```

**Or run manually:**
```powershell
streamlit run app.py
```

Then use the browser interface - no commands needed!

### 💻 Command Line Interface

#### Local Repository Scanning (Phase 1)

```bash
# Scan a directory containing multiple repos
reposcope scan /path/to/repos --output catalog.json

# Generate HTML dashboard
reposcope scan /path/to/repos --format html --output dashboard.html

# Generate multiple formats
reposcope scan /path/to/repos --format json,csv,html
```

#### GitHub Remote Scanning (Phase 2)

```bash
# Scan a GitHub organization
reposcope scan-github --org OneLogin --token YOUR_GITHUB_TOKEN

# Scan a user's repositories
reposcope scan-github --user octocat --token YOUR_TOKEN

# Scan a single repository
reposcope scan-github --repo owner/repo-name --token YOUR_TOKEN

# Generate HTML dashboard
reposcope scan-github --org YourOrg --format html --token YOUR_TOKEN

# Generate all formats
reposcope scan-github --org YourOrg --format all --token YOUR_TOKEN
```

### GitHub Token Setup

For authenticated access (required for private repos and higher rate limits):

```powershell
# Set environment variable (PowerShell)
$env:GITHUB_TOKEN = "your_github_token_here"

# Or pass directly
reposcope scan-github --org YourOrg --token your_token_here
```

**Create a GitHub token**: Go to GitHub Settings → Developer settings → Personal access tokens → Generate new token
- For public repos: No special permissions needed
- For private repos: Check `repo` scope

### Examples

```bash
# Scan your local GitHub Explore folder
reposcope scan "C:\Users\YourName\GitHub\Explore" --format html

# Scan the OneLogin organization on GitHub
reposcope scan-github --org OneLogin --format all

# Compare local vs remote
reposcope scan ./my-repo --format json --output local-catalog.json
reposcope scan-github --repo owner/my-repo --format json --output remote-catalog.json
```

## Output Formats

- **JSON** - Structured data for programmatic access
- **CSV/Excel** - Spreadsheet format for analysis  
- **HTML Dashboard** - Interactive web-based visualization with charts

## Catalog Data Structure

Each repository in the catalog includes:
- Basic information (name, path/URL, description)
- Programming languages (with percentage breakdown)
- Dependencies (from package managers)
- Tech stack (frameworks, databases, tools)
- Code metrics (file counts, line counts, size)
- Git/GitHub information (branch, commits, stars, forks)
- Documentation files

## Remote vs Local Scanning

| Feature | Local Scan | GitHub Scan |
|---------|-----------|-------------|
| Speed | Medium | Fast |
| Requires Git Clone | Yes | No |
| Private Repos | Yes (if cloned) | Yes (with token) |
| GitHub Metadata | No | Yes (stars, forks, etc.) |
| Exact LOC | Yes | Estimated |
| File Analysis | Deep | Surface |

## Supported Languages & Package Managers

### Languages (25+)
Python, JavaScript, TypeScript, Java, C, C++, C#, Go, Rust, PHP, Ruby, Swift, Kotlin, Scala, R, Shell, PowerShell, HTML, CSS, SQL, Markdown, YAML, JSON, XML, TOML

### Package Managers (9)
- **npm** (package.json) - Node.js/JavaScript
- **pip** (requirements.txt, setup.py, Pipfile) - Python
- **Maven** (pom.xml) - Java
- **Gradle** (build.gradle) - Java/Kotlin
- **Cargo** (Cargo.toml) - Rust
- **Go** (go.mod) - Go
- **Composer** (composer.json) - PHP
- **Bundler** (Gemfile) - Ruby
- **NuGet** (.csproj) - .NET

## License

MIT
