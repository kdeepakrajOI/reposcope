# 🌐 RepoScope Web UI - User Guide

## 🚀 Quick Start (Anyone Can Use!)

### Option 1: Double-Click Launch (Easiest!)

1. **Navigate to** the `reposcope` folder
2. **Double-click** `launch.bat` (Windows) or `launch.ps1` (PowerShell)
3. **Wait** for your browser to open automatically
4. **Start scanning!** No command line needed!

### Option 2: Manual Launch

```powershell
# Navigate to reposcope folder
cd "C:\Users\DKarunak\OneDrive - Quest\Microsoft Teams Chat Files\Documents\GitHub\Explore\reposcope"

# Install web UI dependencies (first time only)
pip install streamlit plotly

# Launch the web app
streamlit run app.py
```

The app will automatically open in your browser at `http://localhost:8501`

## 📱 Using the Web Interface

### Home Page
The home page gives you two options:
- **💻 Local Repositories** - Scan repos on your computer
- **🐙 GitHub Repositories** - Scan repos from GitHub

### Local Repository Scanning

1. Click **"💻 Local Repositories"** in the sidebar
2. Enter the folder path (or use the default)
3. Set maximum search depth (default: 5)
4. Choose export formats (JSON, CSV, Excel, HTML)
5. Click **"🚀 Start Scanning"**
6. Wait for analysis to complete
7. Download results using the buttons

**Example paths:**
- `C:\Users\YourName\GitHub`
- `C:\Projects`
- `.` (current directory)

### GitHub Repository Scanning

1. Click **"🐙 GitHub Repositories"** in the sidebar
2. **(Optional)** Enter your GitHub token for better rate limits
3. Choose what to scan:
   - **Organization**: Enter org name (e.g., `facebook`, `microsoft`)
   - **User**: Enter username (e.g., `octocat`)
   - **Single Repository**: Enter `owner/repo` (e.g., `facebook/react`)
4. Choose export formats
5. Click **"🚀 Start Scanning"**
6. Download results when complete

### Viewing Results

1. Click **"📊 View Results"** in the sidebar
2. Explore different tabs:
   - **📋 Repository List** - Searchable table of all repos
   - **📊 Languages** - Pie and bar charts of language distribution
   - **🛠️ Tech Stack** - Bar chart of technologies used
   - **📈 Metrics** - Code metrics visualization

## 🎯 Key Features

### Interactive Visualizations
- **Pie charts** for language distribution
- **Bar charts** for tech stack analysis
- **Interactive tables** with search
- **Live metrics** updated in real-time

### Export Options
- **JSON** - For programmatic access
- **CSV** - For Excel and data analysis
- **Excel** - Formatted spreadsheets with styling
- **HTML** - Standalone dashboard

### User-Friendly
- ✅ No command line needed
- ✅ Point-and-click interface
- ✅ Visual progress indicators
- ✅ Helpful tooltips and guidance
- ✅ Automatic error handling

## 🔐 GitHub Token Setup (Optional)

For scanning GitHub repositories:

1. Go to https://github.com/settings/tokens
2. Click **"Generate new token (classic)"**
3. Give it a name (e.g., "RepoScope")
4. Select scopes:
   - **Public repos**: No scopes needed
   - **Private repos**: Check `repo`
5. Click **"Generate token"**
6. **Copy the token** (starts with `ghp_`)
7. **Paste it** in the RepoScope web UI

**Benefits of using a token:**
- Access private repositories
- Higher rate limits (5,000 vs 60 requests/hour)
- Faster scanning

## 📊 Understanding the Results

### Summary Statistics
- **Repositories**: Total number scanned
- **Languages**: Unique programming languages found
- **Lines of Code**: Total lines across all repos
- **Technologies**: Frameworks, databases, tools detected
- **Total Size**: Combined size of all repositories

### Language Distribution
Shows which programming languages are most used in your codebase:
- Pie chart for visual proportion
- Bar chart for exact counts

### Tech Stack
Identifies frameworks and tools:
- React, Angular, Vue (Frontend)
- Express, Django, Flask (Backend)
- PostgreSQL, MongoDB, Redis (Databases)
- Docker, Kubernetes (DevOps)
- And 80+ more!

### Code Metrics
- Lines of code per repository
- File counts
- Repository sizes

## 💡 Tips & Tricks

### Fast Scanning
- Use GitHub scanning for quick overviews
- Use local scanning for detailed analysis

### Large Organizations
- GitHub scanning is much faster for large orgs
- No need to clone hundreds of repositories!

### Filtering Results
- Use the search box in the repository table
- Filter by name, language, or tech stack

### Sharing Results
- Export to Excel for management reports
- Export to HTML for interactive dashboards
- Export to JSON for further processing

## 🐛 Troubleshooting

### "No Streamlit module found"
Run in the reposcope folder:
```powershell
pip install streamlit plotly
```

### "No repositories found"
- Check the path is correct
- Ensure the folder contains Git repositories (.git folder)
- Try increasing the search depth

### "GitHub rate limit exceeded"
- Add a GitHub token for higher limits
- Wait for rate limit to reset (shown in error message)
- Use authenticated requests (5,000/hour vs 60/hour)

### App won't start
1. Make sure Python is installed
2. Install dependencies: `pip install -r requirements.txt`
3. Try running manually: `streamlit run app.py`

### Browser doesn't open automatically
Manually go to: http://localhost:8501

## 🎨 Interface Overview

```
┌─────────────────────────────────────────────────┐
│  🔍 RepoScope                                    │
│  Software Catalog Generator                      │
├─────────────────────────────────────────────────┤
│ Sidebar:                Main Area:               │
│  🏠 Home             ┌──────────────────────┐    │
│  💻 Local Repos      │                      │    │
│  🐙 GitHub Repos     │  Content changes     │    │
│  📊 View Results     │  based on selection  │    │
│                      │                      │    │
│                      └──────────────────────┘    │
└─────────────────────────────────────────────────┘
```

## 🚀 Sharing with Your Team

### Send the Launch Script
1. Share the `reposcope` folder with teammates
2. They just double-click `launch.bat` or `launch.ps1`
3. No technical knowledge needed!

### Host on Internal Server
```powershell
streamlit run app.py --server.port 8080 --server.address 0.0.0.0
```
Then share: `http://your-server:8080`

### Deploy to Cloud
- Streamlit Cloud (free hosting)
- AWS, Azure, or GCP
- Docker container

## 📦 System Requirements

- **Python**: 3.8 or higher
- **RAM**: 4GB minimum (8GB recommended for large scans)
- **Disk Space**: 100MB for application
- **Browser**: Chrome, Firefox, Edge, or Safari
- **Internet**: Required for GitHub scanning only

## 🎓 Training Users

Share these steps with non-technical users:

1. **Find the folder** containing `launch.bat`
2. **Double-click** the launch file
3. **Wait** for browser to open
4. **Choose** Local or GitHub scanning
5. **Enter** the path or organization name
6. **Click** "Start Scanning"
7. **Download** results when done

That's it! No coding required!

## 🆘 Getting Help

If you need assistance:
1. Check the tooltips (ℹ️ icons) in the app
2. Review this guide
3. Check error messages (they're helpful!)
4. Try verbose mode for detailed logs

## ✨ Advanced Features

### Keyboard Shortcuts
- `Ctrl + C` in terminal to stop the server
- `R` in browser to rerun/refresh

### Custom Port
```powershell
streamlit run app.py --server.port 9000
```

### Dark Mode
Click ⋮ menu → Settings → Theme: Dark

---

**RepoScope Web UI makes software catalog generation accessible to everyone!** 🎉

No command line experience needed - just point, click, and analyze!
