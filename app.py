"""Streamlit Web UI for RepoScope - User-friendly interface for software catalog generation"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import json
import os
from datetime import datetime
import tempfile

# Import RepoScope modules
from reposcope.scanner.repo_finder import RepoFinder
from reposcope.scanner.language_detector import LanguageDetector
from reposcope.scanner.dependency_parser import DependencyParser
from reposcope.scanner.tech_stack_analyzer import TechStackAnalyzer
from reposcope.scanner.metrics_calculator import MetricsCalculator
from reposcope.scanner.license_detector import LicenseDetector
from reposcope.scanner.vulnerability_scanner import VulnerabilityScanner
from reposcope.scanner.lockfile_parser import LockfileParser
from reposcope.github_client.api_client import GitHubClient
from reposcope.github_client.remote_scanner import RemoteRepoScanner
from reposcope.exporters.json_exporter import JSONExporter
from reposcope.exporters.csv_exporter import CSVExporter
from reposcope.exporters.html_exporter import HTMLExporter
from reposcope.exporters.sbom_exporter import SBOMExporter
from reposcope.persistence.workspace_manager import WorkspaceManager


# Page configuration
st.set_page_config(
    page_title="RepoScope - One Identity Software Catalog",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS - Apple-Inspired Minimalist Design
st.markdown("""
    <style>
    /* Import SF Pro-like font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    /* Global Styles */
    * {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    }
    
    /* One Identity Color Palette */
    :root {
        --oi-dark-blue: #1b3a5c;
        --oi-medium-blue: #29629a;
        --oi-sky-blue: #3498db;
        --oi-light-blue: #5dade2;
        --oi-pale-blue: #aed6f1;
        --oi-success: #27ae60;
        --oi-warning: #f39c12;
        --oi-danger: #e74c3c;
        --oi-gray-light: #f8f9fa;
        --oi-gray: #e9ecef;
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Main container */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1400px;
    }
    
    /* Sidebar - Clean navigation WITHOUT ugly radio buttons */
    [data-testid="stSidebar"] {
        background: #2c3e50 !important;
    }
    [data-testid="stSidebar"] * {
        color: #ffffff !important;
    }
    
    /* HIDE the pathetic radio button circles */
    [data-testid="stSidebar"] input[type="radio"] {
        display: none !important;
    }
    [data-testid="stSidebar"] [data-baseweb="radio"] > div:first-child {
        display: none !important;
        width: 0 !important;
        height: 0 !important;
        margin: 0 !important;
    }
    
    /* Clean navigation items */
    [data-testid="stSidebar"] .stRadio label {
        color: rgba(255, 255, 255, 0.85) !important;
        font-weight: 400 !important;
        font-size: 15px !important;
        padding: 0.9rem 1.5rem !important;
        padding-left: 1.5rem !important;
        border-radius: 8px !important;
        transition: all 0.2s ease !important;
        cursor: pointer !important;
        display: block !important;
        margin: 0.25rem 0.5rem !important;
    }
    [data-testid="stSidebar"] .stRadio label:hover {
        background: rgba(255, 255, 255, 0.12) !important;
        color: #ffffff !important;
    }
    [data-testid="stSidebar"] .stRadio label span {
        color: inherit !important;
    }
    [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
        color: rgba(255, 255, 255, 0.5) !important;
        font-size: 11px !important;
        font-weight: 600 !important;
        padding: 1.5rem 1.5rem 0.5rem 1.5rem !important;
        letter-spacing: 0.1em !important;
        text-transform: uppercase !important;
    }
    
    /* Cards and containers */
    .feature-card {
        background: white;
        border-radius: 12px;
        padding: 1.5rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        border: 1px solid var(--oi-gray);
        transition: all 0.3s ease;
    }
    .feature-card:hover {
        box-shadow: 0 8px 24px rgba(27, 58, 92, 0.15);
        transform: translateY(-4px);
    }
    
    /* Metric cards */
    [data-testid="stMetricValue"] {
        font-size: 2rem !important;
        font-weight: 700 !important;
        color: var(--oi-dark-blue) !important;
    }
    [data-testid="stMetricLabel"] {
        color: #666 !important;
        font-weight: 600 !important;
        font-size: 0.9rem !important;
    }
    
    /* Custom stat cards */
    .stat-card {
        background: linear-gradient(135deg, var(--oi-dark-blue) 0%, var(--oi-medium-blue) 100%);
        color: white;
        padding: 2rem;
        border-radius: 12px;
        text-align: center;
        box-shadow: 0 4px 16px rgba(27, 58, 92, 0.2);
        transition: all 0.3s ease;
    }
    .stat-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 8px 24px rgba(27, 58, 92, 0.3);
    }
    .stat-value {
        font-size: 2.5rem;
        font-weight: 700;
        margin-bottom: 0.5rem;
    }
    .stat-label {
        font-size: 1rem;
        opacity: 0.95;
        font-weight: 500;
    }
    
    /* Buttons */
    .stButton>button {
        border-radius: 8px !important;
        font-weight: 500 !important;
        font-size: 16px !important;
        padding: 0.75rem 2rem !important;
        transition: all 0.2s ease !important;
        border: none !important;
        width: 100% !important;
    }
    .stButton>button[kind="primary"] {
        background: #29629a !important;
        color: white !important;
    }
    .stButton>button[kind="primary"]:hover {
        background: #1b3a5c !important;
        box-shadow: 0 4px 12px rgba(41, 98, 154, 0.3) !important;
    }
    .stButton>button[kind="secondary"] {
        background: white;
        color: var(--oi-medium-blue);
        border: 2px solid var(--oi-medium-blue);
    }
    .stButton>button[kind="secondary"]:hover {
        background: var(--oi-pale-blue);
    }
    
    /* Input fields */
    .stTextInput>div>div>input, .stNumberInput>div>div>input {
        border-radius: 8px;
        border: 2px solid var(--oi-gray);
        padding: 0.6rem;
        transition: all 0.3s ease;
    }
    .stTextInput>div>div>input:focus, .stNumberInput>div>div>input:focus {
        border-color: var(--oi-medium-blue);
        box-shadow: 0 0 0 3px rgba(41, 98, 154, 0.1);
    }
    
    /* Checkboxes */
    .stCheckbox {
        background: var(--oi-gray-light);
        padding: 0.8rem;
        border-radius: 8px;
    }
    
    /* Expanders */
    .streamlit-expanderHeader {
        background: var(--oi-pale-blue) !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        color: var(--oi-dark-blue) !important;
    }
    
    /* Tables */
    [data-testid="stDataFrame"] {
        border-radius: 8px;
        overflow: hidden;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    }
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px 8px 0 0;
        padding: 0.8rem 1.5rem;
        font-weight: 600;
        background: var(--oi-gray-light);
    }
    .stTabs [aria-selected="true"] {
        background: var(--oi-medium-blue);
        color: white;
    }
    
    /* Alerts */
    .stAlert {
        border-radius: 8px;
        border-left: 4px solid;
    }
    
    /* Progress bars */
    .stProgress > div > div {
        background: linear-gradient(90deg, var(--oi-sky-blue), var(--oi-light-blue));
        border-radius: 10px;
    }
    
    /* Download buttons */
    .stDownloadButton>button {
        background: var(--oi-success);
        color: white;
        border-radius: 8px;
    }
    .stDownloadButton>button:hover {
        background: #229954;
    }
    
    /* File uploader */
    [data-testid="stFileUploader"] {
        border-radius: 8px;
        border: 2px dashed var(--oi-medium-blue);
        background: var(--oi-gray-light);
        padding: 1rem;
    }
    
    /* Multiselect */
    .stMultiSelect [data-baseweb="tag"] {
        background: var(--oi-medium-blue);
        border-radius: 6px;
    }
    
    /* Section dividers */
    hr {
        margin: 2rem 0;
        border: none;
        height: 2px;
        background: linear-gradient(90deg, transparent, var(--oi-pale-blue), transparent);
    }
    
    /* Animations */
    @keyframes slideIn {
        from {
            opacity: 0;
            transform: translateY(20px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    .main > div {
        animation: slideIn 0.5s ease-out;
    }
    </style>
""", unsafe_allow_html=True)


def main():
    """Main application entry point."""
    
    # Clean centered header
    col1, col2, col3 = st.columns([1.5, 1, 1.5])
    with col2:
        logo_path = Path(__file__).parent / "assets" / "oneidentity-logo.png"
        if logo_path.exists():
            st.image(str(logo_path), width=250)
        st.markdown('<div style="text-align: center; color: #86868b; font-size: 1rem; margin-top: 0.5rem; font-weight: 400; letter-spacing: 0.02em;">Software Catalog & Compliance Platform</div>', unsafe_allow_html=True)
    
    st.markdown("<div style='margin-bottom: 2rem;'></div>", unsafe_allow_html=True)
    
    # Sidebar navigation
    st.sidebar.markdown("<div style='margin-bottom: 1.5rem;'></div>", unsafe_allow_html=True)
    
    # Initialize session state
    if 'catalog_data' not in st.session_state:
        st.session_state.catalog_data = None
    if 'scan_complete' not in st.session_state:
        st.session_state.scan_complete = False
    if 'current_page' not in st.session_state:
        st.session_state.current_page = " Home"
    if 'scanning_in_progress' not in st.session_state:
        st.session_state.scanning_in_progress = False
    if 'cancel_scan' not in st.session_state:
        st.session_state.cancel_scan = False
    if 'scan_paused' not in st.session_state:
        st.session_state.scan_paused = False
    
    # Initialize workspace manager
    if 'workspace_manager' not in st.session_state:
        st.session_state.workspace_manager = WorkspaceManager()
        
        # Auto-load latest scan on startup
        if st.session_state.catalog_data is None:
            latest_scan = st.session_state.workspace_manager.get_latest_scan()
            if latest_scan:
                st.session_state.catalog_data = latest_scan
                st.session_state.scan_complete = True
    
    # Check if we need to navigate from button click
    if 'navigate_to' in st.session_state and st.session_state.navigate_to:
        st.session_state.current_page = st.session_state.navigate_to
        st.session_state.navigate_to = None
    
    # Radio button reflects current page
    pages = ["Home", "Local Repositories", "GitHub Repositories", "View Results", "Dependencies", "Security Insights", "Scan History"]
    page = st.sidebar.radio(
        "",
        pages,
        index=pages.index(st.session_state.current_page) if st.session_state.current_page in pages else 0
    )
    
    # Update current page if radio changed
    if page != st.session_state.current_page:
        st.session_state.current_page = page
    
    # Page routing
    if page == "Home":
        show_home_page()
    elif page == "Local Repositories":
        show_local_scan_page()
    elif page == "GitHub Repositories":
        show_github_scan_page()
    elif page == "View Results":
        show_results_page()
    elif page == "Dependencies":
        show_dependencies_page()
    elif page == "Security Insights":
        show_security_page()
    elif page == "Scan History":
        show_history_page()


def show_home_page():
    """Display the home page."""
    
    st.markdown("<div style='margin-top: 2rem;'></div>", unsafe_allow_html=True)
    
    # Scan options - Clean, minimal
    col1, col2 = st.columns(2, gap="large")
    
    with col1:
        st.markdown("""
            <div style="background: white; padding: 2.5rem; border-radius: 18px; 
                        border: 1px solid #d2d2d7; transition: all 0.3s ease;">
                <h3 style="color: #1d1d1f; font-size: 1.7rem; margin-bottom: 1rem; 
                           font-weight: 600; letter-spacing: -0.02em;">Local Repositories</h3>
                <p style="color: #86868b; font-size: 1.1rem; line-height: 1.5; margin-bottom: 1.5rem; font-weight: 400;">
                    Deep analysis of code on your machine. Complete offline access with precise metrics.
                </p>
                <div style="color: #6e6e73; font-size: 0.95rem; line-height: 1.8;">
                    <div>Deep code analysis</div>
                    <div>Exact line counts</div>
                    <div>All file types</div>
                    <div>Works offline</div>
                </div>
            </div>
        """, unsafe_allow_html=True)
        if st.button("Scan Local", key="home_local", type="primary", use_container_width=True):
            st.session_state.navigate_to = "Local Repositories"
            st.rerun()
    
    with col2:
        st.markdown("""
            <div style="background: white; padding: 2.5rem; border-radius: 18px; 
                        border: 1px solid #d2d2d7; transition: all 0.3s ease;">
                <h3 style="color: #1d1d1f; font-size: 1.7rem; margin-bottom: 1rem; 
                           font-weight: 600; letter-spacing: -0.02em;">GitHub Connect</h3>
                <p style="color: #86868b; font-size: 1.1rem; line-height: 1.5; margin-bottom: 1.5rem; font-weight: 400;">
                    Fast remote analysis without cloning. Analyze organizations instantly.
                </p>
                <div style="color: #6e6e73; font-size: 0.95rem; line-height: 1.8;">
                    <div>No cloning needed</div>
                    <div>Lightning fast</div>
                    <div>Organization support</div>
                    <div>Public & private repos</div>
                </div>
            </div>
        """, unsafe_allow_html=True)
        if st.button("Connect GitHub", key="home_github", type="primary", use_container_width=True):
            st.session_state.navigate_to = "GitHub Repositories"
            st.rerun()
    
    # Features - Minimal text list
    st.markdown("""
        <div style="text-align: center; margin: 5rem 0 3rem 0; padding: 3rem 0; 
                    border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7;">
            <div style="max-width: 900px; margin: 0 auto;">
                <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 3rem; 
                            color: #1d1d1f; font-size: 1rem; font-weight: 500;">
                    <div>
                        <div style="font-weight: 600; margin-bottom: 0.5rem;">Languages</div>
                        <div style="color: #86868b; font-weight: 400;">25+</div>
                    </div>
                    <div>
                        <div style="font-weight: 600; margin-bottom: 0.5rem;">Package Managers</div>
                        <div style="color: #86868b; font-weight: 400;">9</div>
                    </div>
                    <div>
                        <div style="font-weight: 600; margin-bottom: 0.5rem;">Security</div>
                        <div style="color: #86868b; font-weight: 400;">CVE & Licenses</div>
                    </div>
                    <div>
                        <div style="font-weight: 600; margin-bottom: 0.5rem;">Analytics</div>
                        <div style="color: #86868b; font-weight: 400;">Real-time</div>
                    </div>
                </div>
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    # Quick stats if data exists
    if st.session_state.catalog_data:
        st.markdown("###  Recent Scan Results")
        show_quick_stats(st.session_state.catalog_data)


def show_local_scan_page():
    """Display the local repository scanning page."""
    
    st.markdown("## Local Repository Scanning")
    st.markdown("Scan Git repositories on your local machine for detailed analysis.")
    
    # Input section
    st.markdown("### Select Directory")
    
    # Default to Explore folder
    default_path = r"C:\Users\DKarunak\OneDrive - Quest\Microsoft Teams Chat Files\Documents\GitHub\Explore"
    
    # Initialize session state for path
    if 'scan_path' not in st.session_state:
        st.session_state.scan_path = default_path
    
    col_input, col_btn = st.columns([4, 1])
    
    with col_input:
        scan_path = st.text_input(
            "Path to scan:",
            value=st.session_state.scan_path,
            help="Select a folder or enter path manually"
        )
        st.session_state.scan_path = scan_path
    
    with col_btn:
        st.markdown("<div style='margin-top: 1.8rem;'></div>", unsafe_allow_html=True)
        if st.button("Browse...", key="browse_folder"):
            try:
                from tkinter import Tk, filedialog
                root = Tk()
                root.withdraw()
                root.wm_attributes('-topmost', 1)
                folder_path = filedialog.askdirectory(initialdir=st.session_state.scan_path)
                root.destroy()
                if folder_path:
                    st.session_state.scan_path = folder_path
                    st.rerun()
            except Exception as e:
                st.error(f"Could not open folder browser: {e}")
    
    col1, col2 = st.columns(2)
    with col1:
        max_depth = st.number_input("Maximum search depth:", min_value=1, max_value=10, value=5)
    with col2:
        export_format = st.multiselect(
            "Export formats:",
            ["JSON", "CSV", "Excel", "HTML"],
            default=["JSON", "HTML"]
        )
    
    # Security scanning option
    st.markdown("###  Security Analysis (Optional)")
    enable_security_scan = st.checkbox(
        "Enable security & license scanning",
        value=False,
        help="Includes license detection, vulnerability scanning (OSV.dev), and SBOM generation.  This is SLOW (adds 5-10 min for many repos)"
    )
    
    if enable_security_scan:
        st.info("ℹ Security scanning will query external APIs (OSV.dev, npm registry, PyPI) - expect longer scan times.")
    
    # Scan button
    scan_button_disabled = st.session_state.get('scanning_in_progress', False)
    
    col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 3])
    
    with col_btn1:
        if st.button(" Start Scanning", type="primary", key="start_local_scan", disabled=scan_button_disabled):
            if not scan_path or not Path(scan_path).exists():
                st.error(" Please enter a valid directory path!")
                return
            
            # Set scanning flag
            st.session_state.scanning_in_progress = True
            st.session_state.cancel_scan = False
            st.session_state.scan_paused = False
            st.session_state.enable_security = enable_security_scan
            st.rerun()
    
    with col_btn2:
        if st.session_state.get('scanning_in_progress', False):
            if st.session_state.get('scan_paused', False):
                if st.button(" Resume", type="secondary", key="resume_local_scan"):
                    st.session_state.scan_paused = False
                    st.info(" Resuming scan...")
                    st.rerun()
            else:
                if st.button("⏸ Pause", type="secondary", key="pause_local_scan"):
                    st.session_state.scan_paused = True
                    st.warning("⏸ Scan paused")
                    st.rerun()
    
    with col_btn3:
        if st.session_state.get('scanning_in_progress', False):
            if st.button(" Cancel", type="secondary", key="cancel_local_scan"):
                st.session_state.cancel_scan = True
                st.session_state.scanning_in_progress = False
                st.session_state.scan_paused = False
                st.warning(" Scan cancelled by user")
                st.rerun()
    
    # Perform scan if flag is set
    if st.session_state.get('scanning_in_progress', False):
        try:
            st.info(" Scanning in progress... Please wait.")
            enable_security = st.session_state.get('enable_security', False)
            catalog_data = scan_local_repositories(scan_path, max_depth, enable_security)
            
            # Check if cancelled
            if st.session_state.get('cancel_scan', False):
                st.session_state.scanning_in_progress = False
                st.session_state.cancel_scan = False
                st.warning(" Scan cancelled")
                return
            
            st.session_state.catalog_data = catalog_data
            st.session_state.scan_complete = True
            st.session_state.scanning_in_progress = False
            
            # Auto-save to workspace database
            if hasattr(st.session_state, 'workspace_manager'):
                scan_id = st.session_state.workspace_manager.save_scan(catalog_data)
                st.success(f" Scan complete! Found {len(catalog_data['repositories'])} repositories. (Auto-saved #{ scan_id})")
            else:
                st.success(f" Scan complete! Found {len(catalog_data['repositories'])} repositories.")
            
            # Export files
            export_results(catalog_data, export_format, "local")
            
        except InterruptedError as e:
            st.session_state.scanning_in_progress = False
            st.session_state.cancel_scan = False
            st.warning(f" {str(e)}")
        except Exception as e:
            st.session_state.scanning_in_progress = False
            st.session_state.cancel_scan = False
            st.error(f" Error during scanning: {e}")
            import traceback
            st.code(traceback.format_exc())


def show_github_scan_page():
    """Display the GitHub repository scanning page."""
    
    st.markdown("##  GitHub Repository Scanning")
    st.markdown("Scan GitHub repositories without cloning them.")
    
    # Authentication
    st.markdown("###  Authentication (Optional)")
    
    col1, col2 = st.columns([3, 1])
    with col1:
        github_token = st.text_input(
            "GitHub Personal Access Token:",
            type="password",
            help="Optional for public repos. Required for private repos. Get one at github.com/settings/tokens",
            placeholder="ghp_..."
        )
    with col2:
        st.markdown("")
        st.markdown("")
        if st.button("ℹ How to get token"):
            st.info("""
            1. Go to github.com/settings/tokens
            2. Click "Generate new token (classic)"
            3. Select scopes:
               - Public repos: No scopes needed
               - Private repos: Check 'repo'
            4. Copy the token (starts with 'ghp_')
            """)
    
    # Scan options
    st.markdown("###  What to Scan")
    
    scan_type = st.radio(
        "Choose scan type:",
        ["Organization", "User", "Single Repository"],
        horizontal=True
    )
    
    if scan_type == "Organization":
        target = st.text_input("Organization name:", placeholder="e.g., facebook, microsoft, quest")
    elif scan_type == "User":
        target = st.text_input("GitHub username:", placeholder="e.g., torvalds, octocat")
    else:
        target = st.text_input("Repository (owner/repo):", placeholder="e.g., facebook/react, torvalds/linux")
    
    col1, col2 = st.columns(2)
    with col1:
        export_format = st.multiselect(
            "Export formats:",
            ["JSON", "CSV", "Excel", "HTML"],
            default=["JSON", "HTML"]
        )
    with col2:
        verbose = st.checkbox("Verbose output", value=False)
    
    # Scan button
    scan_button_disabled = st.session_state.get('scanning_in_progress', False)
    
    col_btn1, col_btn2 = st.columns([1, 4])
    
    with col_btn1:
        if st.button(" Start Scanning", type="primary", key="start_github_scan", disabled=scan_button_disabled):
            if not target:
                st.error(" Please enter a target to scan!")
                return
            
            # Set scanning flag
            st.session_state.scanning_in_progress = True
            st.session_state.cancel_scan = False
            st.session_state.github_scan_params = {
                'scan_type': scan_type.lower(),
                'target': target,
                'github_token': github_token if github_token else None,
                'verbose': verbose,
                'export_format': export_format
            }
            st.rerun()
    
    with col_btn2:
        if st.session_state.get('scanning_in_progress', False):
            if st.button(" Cancel Scan", type="secondary", key="cancel_github_scan"):
                st.session_state.cancel_scan = True
                st.session_state.scanning_in_progress = False
                if 'github_scan_params' in st.session_state:
                    del st.session_state.github_scan_params
                st.warning(" Scan cancelled by user")
                st.rerun()
    
    # Perform scan if flag is set
    if st.session_state.get('scanning_in_progress', False) and 'github_scan_params' in st.session_state:
        params = st.session_state.github_scan_params
        
        try:
            st.info(" Scanning GitHub repositories... Please wait.")
            catalog_data = scan_github_repositories(
                params['scan_type'],
                params['target'],
                params['github_token'],
                params['verbose']
            )
            
            # Check if cancelled
            if st.session_state.get('cancel_scan', False):
                st.session_state.scanning_in_progress = False
                st.session_state.cancel_scan = False
                if 'github_scan_params' in st.session_state:
                    del st.session_state.github_scan_params
                st.warning(" Scan cancelled")
                return
            
            st.session_state.catalog_data = catalog_data
            st.session_state.scan_complete = True
            st.session_state.scanning_in_progress = False
            del st.session_state.github_scan_params
            
            # Auto-save to workspace database
            if hasattr(st.session_state, 'workspace_manager'):
                scan_id = st.session_state.workspace_manager.save_scan(catalog_data)
                st.success(f" Scan complete! Found {len(catalog_data['repositories'])} repositories. (Auto-saved #{scan_id})")
            else:
                st.success(f" Scan complete! Found {len(catalog_data['repositories'])} repositories.")
            
            # Export files
            export_results(catalog_data, params['export_format'], "github")
            
        except InterruptedError as e:
            st.session_state.scanning_in_progress = False
            st.session_state.cancel_scan = False
            if 'github_scan_params' in st.session_state:
                del st.session_state.github_scan_params
            st.warning(f" {str(e)}")
        except Exception as e:
            st.session_state.scanning_in_progress = False
            st.session_state.cancel_scan = False
            if 'github_scan_params' in st.session_state:
                del st.session_state.github_scan_params
            st.error(f" Error during scanning: {e}")
            if params.get('verbose', False):
                import traceback
                st.code(traceback.format_exc())


def show_results_page():
    """Display the results page."""
    
    st.markdown("##  Analysis Results")
    
    if not st.session_state.catalog_data:
        st.info("ℹ No scan results available. Please scan repositories first.")
        return
    
    catalog = st.session_state.catalog_data
    repos = catalog.get('repositories', [])
    
    if not repos:
        st.warning(" No repositories found in the scan results.")
        return
    
    # Summary stats
    show_summary_stats(catalog)
    
    st.markdown("---")
    
    # Visualization tabs
    tab1, tab2, tab3, tab4 = st.tabs([" Repository List", " Languages", " Tech Stack", " Metrics"])
    
    with tab1:
        show_repository_table(repos)
    
    with tab2:
        show_language_charts(repos)
    
    with tab3:
        show_tech_stack_charts(repos)
    
    with tab4:
        show_metrics_charts(repos)


def scan_local_repositories(path: str, max_depth: int, enable_security: bool = False):
    """Scan local repositories.
    
    Args:
        path: Path to scan
        max_depth: Maximum directory depth
        enable_security: Whether to run security/license scanning
    """
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    # Find repositories with progress updates
    status_text.text(" Finding repositories...")
    finder = RepoFinder(path, max_depth)
    
    def update_finding_progress(current_path, repos_found):
        """Update UI during repository finding."""
        shortened_path = str(Path(current_path).name)
        status_text.text(f" Searching: {shortened_path}... (Found: {repos_found} repos)")
    
    repos = finder.find_repositories(progress_callback=update_finding_progress)
    
    if not repos:
        raise ValueError("No Git repositories found in the specified path")
    
    status_text.text(f" Found {len(repos)} repositories. Starting scan...")
    
    # Initialize security scanners only if needed
    if enable_security:
        vuln_scanner = VulnerabilityScanner()
    else:
        vuln_scanner = None
    
    # Scan each repository
    catalog_data = {
        'catalog_metadata': {
            'generated_at': datetime.now().isoformat(),
            'scanned_path': str(Path(path).resolve()),
            'total_repos': len(repos),
            'source': 'local'
        },
        'repositories': []
    }
    
    for i, repo_info in enumerate(repos):
        # Check for cancellation
        if st.session_state.get('cancel_scan', False):
            progress_bar.empty()
            status_text.empty()
            raise InterruptedError("Scan cancelled by user")
        
        # Wait while paused
        while st.session_state.get('scan_paused', False):
            status_text.text(f"⏸ Paused at: {repo_info['name']} ({i+1}/{len(repos)})")
            import time
            time.sleep(0.5)
            # Check if cancelled during pause
            if st.session_state.get('cancel_scan', False):
                progress_bar.empty()
                status_text.empty()
                raise InterruptedError("Scan cancelled by user")
        
        progress = (i + 1) / len(repos)
        progress_bar.progress(progress)
        status_text.text(f"Scanning: {repo_info['name']} ({i+1}/{len(repos)})")
        
        repo_path = repo_info['path']
        
        # Analyze repository
        lang_detector = LanguageDetector(repo_path)
        languages = lang_detector.get_language_percentages()
        primary_language = lang_detector.get_primary_language()
        
        dep_parser = DependencyParser(repo_path)
        dependencies = dep_parser.parse_dependencies()
        
        tech_analyzer = TechStackAnalyzer(repo_path, dependencies)
        tech_stack = tech_analyzer.analyze_tech_stack()
        
        metrics_calc = MetricsCalculator(repo_path)
        metrics = metrics_calc.calculate_metrics()
        
        # Security Analysis (Optional)
        if enable_security:
            status_text.text(f"Security scan: {repo_info['name']} ({i+1}/{len(repos)})")
            
            # License detection
            license_detector = LicenseDetector(repo_path)
            repo_license = license_detector.detect_repo_license()
            dep_licenses = license_detector.get_dependency_licenses(dependencies)
            license_summary = license_detector.get_license_summary(repo_license, dep_licenses)
            
            # Vulnerability scanning
            vulnerabilities = vuln_scanner.scan_dependencies(dependencies)
            security_report = vuln_scanner.generate_security_report(vulnerabilities)
            
            # Transitive dependencies from lockfiles
            lockfile_parser = LockfileParser(repo_path)
            lockfile_deps = lockfile_parser.parse_all_lockfiles()
            dep_stats = lockfile_parser.get_dependency_stats(lockfile_deps)
            
            security_data = {
                'license': license_summary,
                'vulnerabilities': vulnerabilities,
                'security_report': security_report,
                'lockfile_dependencies': lockfile_deps,
                'dependency_stats': dep_stats
            }
        else:
            security_data = None
        
        repo_data = {
            'name': repo_info['name'],
            'path': repo_path,
            'description': '',
            'languages': languages,
            'primary_language': primary_language,
            'dependencies': dependencies,
            'tech_stack': tech_stack,
            'metrics': metrics,
            'git_info': {
                'has_git': repo_info.get('has_git', False),
                'current_branch': repo_info.get('current_branch', ''),
                'last_commit_date': repo_info.get('last_commit_date', ''),
            }
        }
        
        # Add security data only if enabled
        if security_data:
            repo_data['security'] = security_data
        
        catalog_data['repositories'].append(repo_data)
    
    progress_bar.empty()
    status_text.empty()
    
    return catalog_data


def scan_github_repositories(scan_type: str, target: str, token: str, verbose: bool):
    """Scan GitHub repositories."""
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    # Create GitHub client
    status_text.text("Connecting to GitHub...")
    github_client = GitHubClient(token)
    
    # Get repositories
    status_text.text("Fetching repositories...")
    if scan_type == "organization":
        repos = github_client.get_organization_repos(target)
    elif scan_type == "user":
        repos = github_client.get_user_repos(target)
    else:  # single repository
        single_repo = github_client.get_repo_by_name(target)
        repos = [single_repo] if single_repo else []
    
    if not repos:
        raise ValueError(f"No repositories found for {scan_type}: {target}")
    
    # Scan repositories
    scanner = RemoteRepoScanner(github_client)
    catalog_data = {
        'catalog_metadata': {
            'generated_at': datetime.now().isoformat(),
            'source': 'github_api',
            'total_repos': len(repos),
            scan_type: target
        },
        'repositories': []
    }
    
    for i, repo in enumerate(repos):
        progress = (i + 1) / len(repos)
        progress_bar.progress(progress)
        status_text.text(f"Scanning: {repo.full_name} ({i+1}/{len(repos)})")
        
        try:
            repo_data = scanner.scan_repository(repo)
            catalog_data['repositories'].append(repo_data)
        except Exception as e:
            if verbose:
                st.warning(f" Error scanning {repo.full_name}: {e}")
    
    progress_bar.empty()
    status_text.empty()
    
    return catalog_data


def export_results(catalog_data, formats, source_type):
    """Export results in selected formats."""
    st.markdown("###  Export Results")
    
    export_dir = Path(tempfile.gettempdir()) / "reposcope_exports"
    export_dir.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    for fmt in formats:
        fmt_lower = fmt.lower()
        
        if fmt_lower == "json":
            output_path = export_dir / f"catalog_{source_type}_{timestamp}.json"
            exporter = JSONExporter(catalog_data)
            exporter.export(str(output_path))
            
            with open(output_path, "rb") as f:
                st.download_button(
                    label=f" Download JSON",
                    data=f,
                    file_name=f"catalog_{source_type}_{timestamp}.json",
                    mime="application/json",
                    key=f"download_json_{timestamp}"
                )
        
        elif fmt_lower == "csv":
            output_path = export_dir / f"catalog_{source_type}_{timestamp}.csv"
            exporter = CSVExporter(catalog_data)
            exporter.export(str(output_path), format='csv')
            
            with open(output_path, "rb") as f:
                st.download_button(
                    label=f" Download CSV",
                    data=f,
                    file_name=f"catalog_{source_type}_{timestamp}.csv",
                    mime="text/csv",
                    key=f"download_csv_{timestamp}"
                )
        
        elif fmt_lower == "excel":
            output_path = export_dir / f"catalog_{source_type}_{timestamp}.xlsx"
            exporter = CSVExporter(catalog_data)
            exporter.export(str(output_path), format='excel')
            
            with open(output_path, "rb") as f:
                st.download_button(
                    label=f" Download Excel",
                    data=f,
                    file_name=f"catalog_{source_type}_{timestamp}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key=f"download_excel_{timestamp}"
                )
        
        elif fmt_lower == "html":
            output_path = export_dir / f"catalog_{source_type}_{timestamp}.html"
            exporter = HTMLExporter(catalog_data)
            exporter.export(str(output_path))
            
            with open(output_path, "rb") as f:
                st.download_button(
                    label=f" Download HTML Dashboard",
                    data=f,
                    file_name=f"catalog_{source_type}_{timestamp}.html",
                    mime="text/html",
                    key=f"download_html_{timestamp}"
                )


def show_quick_stats(catalog_data):
    """Show quick statistics."""
    repos = catalog_data.get('repositories', [])
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Repositories", len(repos))
    
    with col2:
        all_languages = set()
        for repo in repos:
            all_languages.update(repo.get('languages', {}).keys())
        st.metric("Languages", len(all_languages))
    
    with col3:
        total_lines = sum(repo.get('metrics', {}).get('total_lines', 0) for repo in repos)
        st.metric("Lines of Code", f"{total_lines:,}")
    
    with col4:
        all_tech = set()
        for repo in repos:
            all_tech.update(repo.get('tech_stack', []))
        st.metric("Technologies", len(all_tech))


def show_summary_stats(catalog_data):
    """Show detailed summary statistics."""
    repos = catalog_data.get('repositories', [])
    metadata = catalog_data.get('catalog_metadata', {})
    
    st.markdown("###  Summary Statistics")
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.markdown('<div class="stat-card"><div class="stat-value">' + str(len(repos)) + '</div><div class="stat-label">Repositories</div></div>', unsafe_allow_html=True)
    
    with col2:
        all_languages = set()
        for repo in repos:
            all_languages.update(repo.get('languages', {}).keys())
        st.markdown('<div class="stat-card"><div class="stat-value">' + str(len(all_languages)) + '</div><div class="stat-label">Languages</div></div>', unsafe_allow_html=True)
    
    with col3:
        total_lines = sum(repo.get('metrics', {}).get('total_lines', 0) for repo in repos)
        st.markdown('<div class="stat-card"><div class="stat-value">' + f"{total_lines:,}" + '</div><div class="stat-label">Lines of Code</div></div>', unsafe_allow_html=True)
    
    with col4:
        all_tech = set()
        for repo in repos:
            all_tech.update(repo.get('tech_stack', []))
        st.markdown('<div class="stat-card"><div class="stat-value">' + str(len(all_tech)) + '</div><div class="stat-label">Technologies</div></div>', unsafe_allow_html=True)
    
    with col5:
        total_size = sum(repo.get('metrics', {}).get('total_size_mb', 0) for repo in repos)
        st.markdown('<div class="stat-card"><div class="stat-value">' + f"{total_size:.1f} MB" + '</div><div class="stat-label">Total Size</div></div>', unsafe_allow_html=True)


def show_repository_table(repos):
    """Show repository table with expandable details."""
    st.markdown("###  Repository List")
    
    # Search box
    search = st.text_input(" Search repositories:", placeholder="Type to filter...")
    
    # Filter repos
    filtered_repos = repos
    if search:
        filtered_repos = [r for r in repos if search.lower() in r.get('name', r.get('full_name', '')).lower()]
    
    st.markdown(f"**Showing {len(filtered_repos)} of {len(repos)} repositories**")
    
    # Display each repository with expandable details
    for repo in filtered_repos:
        metrics = repo.get('metrics', {})
        repo_name = repo.get('name', repo.get('full_name', 'Unknown'))
        primary_lang = repo.get('primary_language', 'Unknown')
        lines = metrics.get('total_lines', metrics.get('estimated_lines', 0))
        
        # Repository header
        with st.expander(f"** {repo_name}** | {primary_lang} | {lines:,} lines"):
            # Three columns for details
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.markdown("####   Metrics")
                st.markdown(f"**Lines of Code:** {lines:,}")
                st.markdown(f"**Files:** {metrics.get('total_files', 0):,}")
                st.markdown(f"**Size:** {metrics.get('total_size_mb', metrics.get('size_mb', 0)):.2f} MB")
            
            with col2:
                st.markdown("####  Languages")
                languages = repo.get('languages', {})
                if languages:
                    for lang, pct in sorted(languages.items(), key=lambda x: x[1], reverse=True)[:5]:
                        st.markdown(f"**{lang}:** {pct:.1f}%")
                else:
                    st.markdown("_No language data_")
            
            with col3:
                st.markdown("####  Tech Stack")
                tech_stack = repo.get('tech_stack', [])
                if tech_stack:
                    for tech in tech_stack[:8]:
                        st.markdown(f"- {tech}")
                    if len(tech_stack) > 8:
                        st.markdown(f"_...and {len(tech_stack) - 8} more_")
                else:
                    st.markdown("_No tech stack detected_")
            
            # Dependencies section
            dependencies = repo.get('dependencies', {})
            if dependencies:
                st.markdown("---")
                st.markdown("####  Dependencies")
                
                dep_tabs = st.tabs(list(dependencies.keys())[:4])  # Show first 4 package managers
                
                for tab, (pm, deps_data) in zip(dep_tabs, list(dependencies.items())[:4]):
                    with tab:
                        if isinstance(deps_data, dict):
                            deps_dict = deps_data.get('dependencies', deps_data) if 'dependencies' in deps_data else deps_data
                            
                            if deps_dict:
                                # Display as table
                                dep_list = []
                                for pkg, ver in list(deps_dict.items())[:20]:  # Limit to 20
                                    dep_list.append({'Package': pkg, 'Version': str(ver)})
                                
                                if dep_list:
                                    st.dataframe(pd.DataFrame(dep_list), use_container_width=True, height=300)
                                    if len(deps_dict) > 20:
                                        st.caption(f"_Showing 20 of {len(deps_dict)} packages_")
                            else:
                                st.info("No dependencies found")
            
            # Security info if available
            security = repo.get('security', {})
            if security:
                st.markdown("---")
                st.markdown("####  Security & Compliance")
                
                col_sec1, col_sec2 = st.columns(2)
                
                with col_sec1:
                    license_info = security.get('license', {})
                    repo_license = license_info.get('repository_license', 'Unknown')
                    st.markdown(f"**License:** {repo_license}")
                    
                    risks = license_info.get('compliance_risks', [])
                    if risks:
                        st.warning(f" {len(risks)} compliance risks detected")
                
                with col_sec2:
                    sec_report = security.get('security_report', {})
                    total_vulns = sec_report.get('total_vulnerabilities', 0)
                    
                    if total_vulns > 0:
                        st.error(f" {total_vulns} vulnerabilities")
                        severity = sec_report.get('severity_breakdown', {})
                        if severity.get('CRITICAL', 0) > 0:
                            st.markdown(f"**Critical:** {severity['CRITICAL']}")
                        if severity.get('HIGH', 0) > 0:
                            st.markdown(f"**High:** {severity['HIGH']}")
                    else:
                        st.success(" No vulnerabilities")
            
            # Git info
            git_info = repo.get('git_info', {})
            if git_info.get('has_git'):
                st.markdown("---")
                st.markdown("####  Git Information")
                col_git1, col_git2 = st.columns(2)
                
                with col_git1:
                    st.markdown(f"**Branch:** {git_info.get('current_branch', 'N/A')}")
                
                with col_git2:
                    st.markdown(f"**Last Commit:** {git_info.get('last_commit_date', 'N/A')}")


def show_language_charts(repos):
    """Show language distribution charts."""
    st.markdown("###  Language Distribution")
    
    # Aggregate languages
    all_languages = {}
    for repo in repos:
        for lang, percentage in repo.get('languages', {}).items():
            lines = repo.get('metrics', {}).get('total_lines', 0) * (percentage / 100)
            all_languages[lang] = all_languages.get(lang, 0) + lines
    
    if all_languages:
        # Sort and get top languages
        sorted_langs = sorted(all_languages.items(), key=lambda x: x[1], reverse=True)[:10]
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Pie chart with OneIdentity colors
            oi_blues = ['#1b3a5c', '#29629a', '#3498db', '#5dade2', '#aed6f1', '#74b9ff', '#0984e3', '#2d3436', '#636e72', '#b2bec3']
            fig = px.pie(
                values=[v for k, v in sorted_langs],
                names=[k for k, v in sorted_langs],
                title="Top 10 Languages by Lines of Code",
                color_discrete_sequence=oi_blues
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Bar chart with OneIdentity gradient
            fig = px.bar(
                x=[k for k, v in sorted_langs],
                y=[v for k, v in sorted_langs],
                title="Lines of Code by Language",
                labels={'x': 'Language', 'y': 'Lines of Code'},
                color=[v for k, v in sorted_langs],
                color_continuous_scale=[[0, '#aed6f1'], [0.5, '#3498db'], [1, '#1b3a5c']]
            )
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No language data available.")


def show_tech_stack_charts(repos):
    """Show tech stack charts."""
    st.markdown("###  Technology Stack")
    
    # Aggregate tech stacks
    tech_counts = {}
    for repo in repos:
        for tech in repo.get('tech_stack', []):
            tech_counts[tech] = tech_counts.get(tech, 0) + 1
    
    if tech_counts:
        sorted_tech = sorted(tech_counts.items(), key=lambda x: x[1], reverse=True)[:15]
        
        # Horizontal bar chart with OneIdentity colors
        fig = px.bar(
            y=[k for k, v in sorted_tech],
            x=[v for k, v in sorted_tech],
            orientation='h',
            title="Top 15 Technologies by Repository Count",
            labels={'x': 'Number of Repositories', 'y': 'Technology'},
            color=[v for k, v in sorted_tech],
            color_continuous_scale=[[0, '#aed6f1'], [0.5, '#29629a'], [1, '#1b3a5c']]
        )
        fig.update_layout(height=600, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No technology stack data available.")


def show_metrics_charts(repos):
    """Show metrics charts."""
    st.markdown("###  Code Metrics")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Repository sizes with OneIdentity colors
        repo_names = [repo.get('name', repo.get('full_name', 'Unknown'))[:20] for repo in repos[:15]]
        repo_lines = [repo.get('metrics', {}).get('total_lines', repo.get('metrics', {}).get('estimated_lines', 0)) for repo in repos[:15]]
        
        fig = px.bar(
            x=repo_names,
            y=repo_lines,
            title="Top 15 Repositories by Lines of Code",
            labels={'x': 'Repository', 'y': 'Lines of Code'},
            color=repo_lines,
            color_continuous_scale=[[0, '#aed6f1'], [0.5, '#3498db'], [1, '#29629a']]
        )
        fig.update_xaxes(tickangle=45)
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # File counts with OneIdentity colors
        repo_files = [repo.get('metrics', {}).get('total_files', 0) for repo in repos[:15]]
        
        fig = px.bar(
            x=repo_names,
            y=repo_files,
            title="Top 15 Repositories by File Count",
            labels={'x': 'Repository', 'y': 'Number of Files'},
            color=repo_files,
            color_continuous_scale=[[0, '#aed6f1'], [0.5, '#5dade2'], [1, '#1b3a5c']]
        )
        fig.update_xaxes(tickangle=45)
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)


def show_security_page():
    """Display security insights from scanned repositories."""
    
    st.markdown("##  Security & Compliance Insights")
    
    if not st.session_state.catalog_data:
        st.warning(" No scan data available. Please run a scan first.")
        return
    
    repos = st.session_state.catalog_data.get('repositories', [])
    
    # Filter repos with security data
    repos_with_security = [r for r in repos if 'security' in r]
    
    if not repos_with_security:
        st.info("ℹ No security data available. Security scanning is only available for local scans.")
        return
    
    # Summary metrics
    st.markdown("###  Security Overview")
    
    col1, col2, col3, col4 = st.columns(4)
    
    # Calculate aggregate metrics
    total_vulns = 0
    critical_vulns = 0
    high_vulns = 0
    repos_with_vulns = 0
    
    for repo in repos_with_security:
        security = repo.get('security', {})
        sec_report = security.get('security_report', {})
        total_vulns += sec_report.get('total_vulnerabilities', 0)
        severity = sec_report.get('severity_breakdown', {})
        critical_vulns += severity.get('CRITICAL', 0)
        high_vulns += severity.get('HIGH', 0)
        if sec_report.get('total_vulnerabilities', 0) > 0:
            repos_with_vulns += 1
    
    with col1:
        st.metric("Total Vulnerabilities", total_vulns, 
                 delta=f"{repos_with_vulns} repos affected" if repos_with_vulns > 0 else "All clear",
                 delta_color="inverse")
    
    with col2:
        st.metric("Critical", critical_vulns, 
                 delta="Immediate action required" if critical_vulns > 0 else "None",
                 delta_color="inverse")
    
    with col3:
        st.metric("High Severity", high_vulns,
                 delta="Update soon" if high_vulns > 0 else "None",
                 delta_color="inverse")
    
    with col4:
        avg_risk = sum(r.get('security', {}).get('security_report', {}).get('risk_score', 0) 
                      for r in repos_with_security) / len(repos_with_security) if repos_with_security else 0
        risk_level = " HIGH" if avg_risk > 20 else "🟡 MEDIUM" if avg_risk > 5 else "🟢 LOW"
        st.metric("Average Risk Score", f"{avg_risk:.1f}", risk_level)
    
    st.markdown("---")
    
    # Tabs for different security aspects
    tab1, tab2, tab3, tab4 = st.tabs([" Vulnerabilities", " License Compliance", " Dependencies", " SBOM Export"])
    
    with tab1:
        st.markdown("###  Vulnerability Details")
        
        # Vulnerability breakdown by severity
        severity_data = {'CRITICAL': critical_vulns, 'HIGH': high_vulns}
        for repo in repos_with_security:
            sec_report = repo.get('security', {}).get('security_report', {})
            severity = sec_report.get('severity_breakdown', {})
            severity_data['MEDIUM'] = severity_data.get('MEDIUM', 0) + severity.get('MEDIUM', 0)
            severity_data['LOW'] = severity_data.get('LOW', 0) + severity.get('LOW', 0)
        
        if sum(severity_data.values()) > 0:
            fig = px.pie(
                values=list(severity_data.values()),
                names=list(severity_data.keys()),
                title="Vulnerabilities by Severity",
                color=list(severity_data.keys()),
                color_discrete_map={'CRITICAL': '#e74c3c', 'HIGH': '#f39c12', 'MEDIUM': '#f1c40f', 'LOW': '#3498db'}
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Top vulnerable repos
            st.markdown("####  Most Vulnerable Repositories")
            vuln_repos = []
            for repo in repos_with_security:
                sec_report = repo.get('security', {}).get('security_report', {})
                if sec_report.get('total_vulnerabilities', 0) > 0:
                    vuln_repos.append({
                        'Repository': repo.get('name', 'Unknown'),
                        'Total Vulns': sec_report.get('total_vulnerabilities', 0),
                        'Critical': sec_report.get('severity_breakdown', {}).get('CRITICAL', 0),
                        'High': sec_report.get('severity_breakdown', {}).get('HIGH', 0),
                        'Risk Score': sec_report.get('risk_score', 0),
                        'Risk Level': sec_report.get('risk_level', 'UNKNOWN')
                    })
            
            if vuln_repos:
                df = pd.DataFrame(vuln_repos).sort_values('Risk Score', ascending=False)
                st.dataframe(df, use_container_width=True)
                
                # Show recommendations for top repo
                top_repo = max(repos_with_security, 
                             key=lambda r: r.get('security', {}).get('security_report', {}).get('risk_score', 0))
                recommendations = top_repo.get('security', {}).get('security_report', {}).get('recommendations', [])
                if recommendations:
                    st.markdown("####  Recommendations")
                    for rec in recommendations:
                        st.info(rec)
        else:
            st.success(" No vulnerabilities detected! Your dependencies are secure.")
    
    with tab2:
        st.markdown("###  License Compliance")
        
        # License breakdown
        license_counts = {}
        category_counts = {}
        compliance_risks = []
        
        for repo in repos_with_security:
            license_info = repo.get('security', {}).get('license', {})
            
            # Repo license
            repo_lic = license_info.get('repository_license', {}).get('license', 'Unknown')
            license_counts[repo_lic] = license_counts.get(repo_lic, 0) + 1
            
            # Dependency licenses
            for pm, licenses in license_info.get('license_breakdown', {}).items():
                category_counts[pm] = category_counts.get(pm, 0) + licenses
            
            # Collect risks
            risks = license_info.get('compliance_risks', [])
            if risks:
                compliance_risks.extend([{**risk, 'repo': repo.get('name', 'Unknown')} for risk in risks])
        
        col1, col2 = st.columns(2)
        
        with col1:
            if license_counts:
                fig = px.pie(
                    values=list(license_counts.values()),
                    names=list(license_counts.keys()),
                    title="Repository Licenses"
                )
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            if category_counts:
                fig = px.bar(
                    x=list(category_counts.keys()),
                    y=list(category_counts.values()),
                    title="Dependency License Usage",
                    labels={'x': 'License Type', 'y': 'Count'}
                )
                st.plotly_chart(fig, use_container_width=True)
        
        # Compliance risks
        if compliance_risks:
            st.markdown("####  Compliance Risks")
            for risk in compliance_risks[:10]:  # Show top 10
                severity = risk.get('severity', 'medium')
                icon = "" if severity == 'high' else "🟡"
                st.warning(f"{icon} **{risk.get('repo')}**: {risk.get('risk')}")
                if 'recommendation' in risk:
                    st.caption(f"→ {risk.get('recommendation')}")
        else:
            st.success(" No compliance risks detected!")
    
    with tab3:
        st.markdown("###  Dependency Analysis")
        
        # Dependency stats
        total_deps = 0
        total_lockfile_deps = 0
        by_pm = {}
        
        for repo in repos_with_security:
            dep_stats = repo.get('security', {}).get('dependency_stats', {})
            total_deps += len(repo.get('dependencies', {}))
            total_lockfile_deps += dep_stats.get('total_dependencies', 0)
            
            for pm, count in dep_stats.get('by_package_manager', {}).items():
                by_pm[pm] = by_pm.get(pm, 0) + count
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Direct Dependencies", total_deps)
        
        with col2:
            st.metric("Total Dependencies (incl. transitive)", total_lockfile_deps)
        
        with col3:
            transitive = total_lockfile_deps - total_deps if total_lockfile_deps > total_deps else 0
            st.metric("Transitive Dependencies", transitive)
        
        # Dependencies by package manager
        if by_pm:
            fig = px.bar(
                x=list(by_pm.keys()),
                y=list(by_pm.values()),
                title="Dependencies by Package Manager",
                labels={'x': 'Package Manager', 'y': 'Total Dependencies'},
                color=list(by_pm.values()),
                color_continuous_scale='Blues'
            )
            st.plotly_chart(fig, use_container_width=True)
    
    with tab4:
        st.markdown("###  SBOM Export")
        st.markdown("Generate Software Bill of Materials (SBOM) in standard formats.")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("#### CycloneDX Format")
            st.markdown("Industry-standard SBOM format supported by OWASP")
            if st.button("Generate CycloneDX SBOM", key="gen_cyclonedx"):
                try:
                    sbom_exporter = SBOMExporter()
                    output_dir = Path(tempfile.gettempdir()) / "reposcope_sboms"
                    output_dir.mkdir(exist_ok=True)
                    
                    for repo in repos_with_security[:1]:  # Demo: first repo only
                        output_path = output_dir / f"{repo.get('name', 'unknown')}_sbom_cyclonedx.json"
                        sbom_path = sbom_exporter.export_cyclonedx(
                            repo,
                            repo.get('dependencies', {}),
                            repo.get('security', {}).get('license', {}),
                            repo.get('security', {}).get('vulnerabilities', {}),
                            str(output_path)
                        )
                        
                        st.success(f" CycloneDX SBOM generated!")
                        
                        # Download button
                        with open(sbom_path, 'r') as f:
                            st.download_button(
                                label=" Download CycloneDX SBOM",
                                data=f.read(),
                                file_name=f"{repo.get('name', 'unknown')}_sbom.json",
                                mime="application/json"
                            )
                except Exception as e:
                    st.error(f"Error generating SBOM: {e}")
        
        with col2:
            st.markdown("#### SPDX Format")
            st.markdown("Linux Foundation standard for software supply chain")
            if st.button("Generate SPDX SBOM", key="gen_spdx"):
                try:
                    sbom_exporter = SBOMExporter()
                    output_dir = Path(tempfile.gettempdir()) / "reposcope_sboms"
                    output_dir.mkdir(exist_ok=True)
                    
                    for repo in repos_with_security[:1]:  # Demo: first repo only
                        output_path = output_dir / f"{repo.get('name', 'unknown')}_sbom_spdx.json"
                        sbom_path = sbom_exporter.export_spdx(
                            repo,
                            repo.get('dependencies', {}),
                            repo.get('security', {}).get('license', {}),
                            str(output_path)
                        )
                        
                        st.success(f" SPDX SBOM generated!")
                        
                        # Download button
                        with open(sbom_path, 'r') as f:
                            st.download_button(
                                label=" Download SPDX SBOM",
                                data=f.read(),
                                file_name=f"{repo.get('name', 'unknown')}_sbom_spdx.json",
                                mime="application/json"
                            )
                except Exception as e:
                    st.error(f"Error generating SBOM: {e}")


def show_dependencies_page():
    """Display dependencies across all repositories with version information."""
    
    st.markdown("##  Dependencies Catalog")
    
    if not st.session_state.catalog_data:
        st.warning(" No scan data available. Please run a scan first.")
        return
    
    repos = st.session_state.catalog_data.get('repositories', [])
    
    if not repos:
        st.warning(" No repositories found.")
        return
    
    # Aggregate all dependencies
    all_deps = {}  # {package_name: {manager: str, versions: set, repos: set}}
    
    for repo in repos:
        repo_name = repo.get('name', repo.get('full_name', 'Unknown'))
        dependencies = repo.get('dependencies', {})
        
        for manager, deps_data in dependencies.items():
            if isinstance(deps_data, dict):
                deps_dict = deps_data.get('dependencies', deps_data) if 'dependencies' in deps_data else deps_data
                
                for pkg_name, version in deps_dict.items():
                    if pkg_name not in all_deps:
                        all_deps[pkg_name] = {
                            'manager': manager,
                            'versions': set(),
                            'repos': set()
                        }
                    
                    all_deps[pkg_name]['versions'].add(str(version))
                    all_deps[pkg_name]['repos'].add(repo_name)
    
    # Summary stats
    st.markdown("###  Dependency Overview")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Packages", len(all_deps))
    
    with col2:
        total_usages = sum(len(d['repos']) for d in all_deps.values())
        st.metric("Total Usages", total_usages)
    
    with col3:
        avg_repos = total_usages / len(all_deps) if all_deps else 0
        st.metric("Avg Repos/Package", f"{avg_repos:.1f}")
    
    with col4:
        multi_version = sum(1 for d in all_deps.values() if len(d['versions']) > 1)
        st.metric("Multi-Version Packages", multi_version, 
                 delta=" Version conflicts" if multi_version > 0 else "Clean")
    
    st.markdown("---")
    
    # Tabs for different views
    tab1, tab2, tab3 = st.tabs([" All Dependencies", " Version Conflicts", " Popular Packages"])
    
    with tab1:
        st.markdown("###  Complete Dependencies List")
        
        # Search box
        search = st.text_input(" Search packages:", placeholder="Type to filter...", key="dep_search")
        
        # Prepare table data
        table_data = []
        for pkg_name, info in sorted(all_deps.items()):
            if search and search.lower() not in pkg_name.lower():
                continue
            
            versions_str = ", ".join(sorted(info['versions']))
            repos_count = len(info['repos'])
            repos_str = ", ".join(sorted(list(info['repos']))[:5])
            if repos_count > 5:
                repos_str += f" (+{repos_count - 5} more)"
            
            table_data.append({
                'Package': pkg_name,
                'Manager': info['manager'],
                'Versions': versions_str,
                'Used In': repos_str,
                'Repo Count': repos_count
            })
        
        if table_data:
            df = pd.DataFrame(table_data)
            st.dataframe(df, use_container_width=True, height=600)
            
            # Export option
            csv = df.to_csv(index=False)
            st.download_button(
                label=" Download as CSV",
                data=csv,
                file_name="dependencies_catalog.csv",
                mime="text/csv"
            )
        else:
            st.info("No dependencies found matching your search.")
    
    with tab2:
        st.markdown("###  Version Conflicts")
        st.markdown("Packages used with different versions across repositories")
        
        conflicts = [(name, info) for name, info in all_deps.items() if len(info['versions']) > 1]
        
        if conflicts:
            for pkg_name, info in sorted(conflicts, key=lambda x: len(x[1]['versions']), reverse=True):
                with st.expander(f" {pkg_name} ({info['manager']}) - {len(info['versions'])} versions"):
                    st.markdown(f"**Versions detected:** {', '.join(sorted(info['versions']))}")
                    st.markdown(f"**Used in {len(info['repos'])} repositories:**")
                    for repo in sorted(info['repos']):
                        st.markdown(f"- {repo}")
                    st.warning(" **Recommendation:** Standardize on a single version to ensure consistency.")
        else:
            st.success(" No version conflicts detected! All packages use consistent versions.")
    
    with tab3:
        st.markdown("###  Most Popular Packages")
        
        # Sort by repo count
        popular = sorted(all_deps.items(), key=lambda x: len(x[1]['repos']), reverse=True)[:20]
        
        if popular:
            pkg_names = [name for name, _ in popular]
            repo_counts = [len(info['repos']) for _, info in popular]
            
            # OneIdentity branded chart
            fig = px.bar(
                y=pkg_names,
                x=repo_counts,
                orientation='h',
                title="Top 20 Most Used Packages",
                labels={'x': 'Number of Repositories', 'y': 'Package'},
                color=repo_counts,
                color_continuous_scale=[[0, '#aed6f1'], [0.5, '#3498db'], [1, '#1b3a5c']]  # OneIdentity blues
            )
            fig.update_layout(height=700, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
            
            # Table
            popular_df = pd.DataFrame([
                {
                    'Rank': i+1,
                    'Package': name,
                    'Manager': info['manager'],
                    'Repos': len(info['repos']),
                    'Versions': ', '.join(sorted(info['versions']))
                }
                for i, (name, info) in enumerate(popular)
            ])
            st.dataframe(popular_df, use_container_width=True)


def show_history_page():
    """Display scan history from workspace database."""
    
    st.markdown("##  Scan History")
    st.markdown("View, load, and manage your previous scans")
    
    if 'workspace_manager' not in st.session_state:
        st.error(" Workspace manager not initialized.")
        return
    
    wm = st.session_state.workspace_manager
    
    # Stats
    stats = wm.get_stats()
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Scans", stats['total_scans'])
    
    with col2:
        st.metric("Unique Targets", stats['unique_targets'])
    
    with col3:
        st.metric("Database Size", f"{stats['database_size_mb']:.2f} MB")
    
    with col4:
        if st.button(" Clear History", help="Delete all scans except the latest"):
            deleted = wm.clear_history(keep_latest=True)
            st.success(f" Deleted {deleted} old scans")
            st.rerun()
    
    st.markdown("---")
    
    # List scans
    scans = wm.list_scans()
    
    if not scans:
        st.info("ℹ No scans found. Run a scan to build your history.")
        return
    
    st.markdown("###  Scan History")
    
    for scan in scans:
        badge = "🟢 Latest" if scan['is_latest'] else ""
        
        with st.expander(f"{' ' if scan['is_latest'] else ''}**{scan['name']}** {badge}", expanded=scan['is_latest']):
            col_info, col_actions = st.columns([3, 1])
            
            with col_info:
                st.markdown(f"**Type:** {scan['scan_type'].title()}")
                st.markdown(f"**Target:** `{scan['target']}`")
                st.markdown(f"**Created:** {scan['created_at']}")
                st.markdown(f"**Repositories:** {scan['total_repos']}")
                st.markdown(f"**Scan ID:** #{scan['id']}")
            
            with col_actions:
                if st.button(" Load", key=f"load_{scan['id']}"):
                    catalog = wm.get_scan(scan['id'])
                    if catalog:
                        st.session_state.catalog_data = catalog
                        st.session_state.scan_complete = True
                        st.session_state.current_page = " View Results"
                        st.success(f" Loaded scan #{scan['id']}")
                        st.rerun()
                
                if st.button(" Export", key=f"export_{scan['id']}"):
                    output_path = Path(tempfile.gettempdir()) / f"scan_{scan['id']}_export.json"
                    if wm.export_scan(scan['id'], str(output_path)):
                        with open(output_path, 'r') as f:
                            st.download_button(
                                label="Download JSON",
                                data=f.read(),
                                file_name=f"scan_{scan['id']}.json",
                                mime="application/json",
                                key=f"download_{scan['id']}"
                            )
                
                if not scan['is_latest']:
                    if st.button(" Delete", key=f"delete_{scan['id']}"):
                        if wm.delete_scan(scan['id']):
                            st.success(f" Deleted scan #{scan['id']}")
                            st.rerun()
    
    # Import scan
    st.markdown("---")
    st.markdown("###  Import Scan")
    
    uploaded_file = st.file_uploader("Upload a scan JSON file", type=['json'])
    if uploaded_file:
        try:
            catalog_data = json.load(uploaded_file)
            scan_id = wm.save_scan(catalog_data, name=f"Imported: {uploaded_file.name}")
            st.success(f" Scan imported successfully! (ID: {scan_id})")
            st.rerun()
        except Exception as e:
            st.error(f" Error importing scan: {e}")


if __name__ == "__main__":
    main()
