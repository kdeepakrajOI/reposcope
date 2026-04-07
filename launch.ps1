# Launch RepoScope Web UI
Write-Host "🔍 Starting RepoScope Web UI..." -ForegroundColor Cyan
Write-Host ""

# Check if Streamlit is installed
try {
    python -c "import streamlit" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "⚠️  Streamlit not found. Installing..." -ForegroundColor Yellow
        pip install streamlit plotly
    }
} catch {
    Write-Host "⚠️  Installing Streamlit..." -ForegroundColor Yellow
    pip install streamlit plotly
}

Write-Host ""
Write-Host "✨ Launching RepoScope..." -ForegroundColor Green
Write-Host ""
Write-Host "📝 The app will open in your browser automatically" -ForegroundColor Cyan
Write-Host "🛑 Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host ""

# Launch Streamlit
streamlit run app.py

# Keep window open if there's an error
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "❌ Error starting RepoScope" -ForegroundColor Red
    Write-Host "Press any key to exit..."
    $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
}
