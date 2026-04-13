"""
FastAPI Backend for RepoScope
Clean API for all scanning operations
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import sys
from pathlib import Path
import uuid
from datetime import datetime

# Add reposcope package to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from reposcope.scanner.repo_finder import RepoFinder
from reposcope.scanner.language_detector import LanguageDetector
from reposcope.scanner.dependency_parser import DependencyParser
from reposcope.scanner.tech_stack_analyzer import TechStackAnalyzer
from reposcope.scanner.metrics_calculator import MetricsCalculator
from reposcope.scanner.license_detector import LicenseDetector
from reposcope.scanner.vulnerability_scanner import VulnerabilityScanner
from reposcope.scanner.lockfile_parser import LockfileParser
from reposcope.persistence.workspace_manager import WorkspaceManager
from reposcope.github_client.api_client import GitHubClient
from reposcope.github_client.remote_scanner import RemoteRepoScanner
from backend.scan_manager import scan_manager

app = FastAPI(
    title="RepoScope API",
    description="Software Catalog & Compliance Platform",
    version="1.0.0"
)

# CORS middleware for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Frontend proxies via Next.js rewrites
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize workspace manager
workspace_manager = WorkspaceManager()

# Pydantic models
class ScanLocalRequest(BaseModel):
    path: str
    max_depth: int = 5
    enable_security: bool = False

class ScanGitHubRequest(BaseModel):
    scan_type: str  # "user", "org", or "repo"
    target: str
    github_token: Optional[str] = None

class ScanResponse(BaseModel):
    scan_id: str
    status: str
    message: str
    total_repos: int = 0

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "service": "RepoScope API",
        "version": "1.0.0",
        "status": "running"
    }

@app.post("/api/scan/local", response_model=ScanResponse)
async def scan_local_repositories(request: ScanLocalRequest, background_tasks: BackgroundTasks):
    """
    Scan local repositories - returns immediately with scan ID.
    Repo discovery and scanning happen in background.
    """
    try:
        # Validate path exists
        scan_path = Path(request.path)
        if not scan_path.exists():
            raise HTTPException(status_code=400, detail=f"Path does not exist: {request.path}")
        if not scan_path.is_dir():
            raise HTTPException(status_code=400, detail=f"Path is not a directory: {request.path}")
        
        # Generate unique scan ID
        scan_id = str(uuid.uuid4())
        
        # Initialize scan with 0 repos (will be updated after discovery)
        scan_manager.create_scan(scan_id, 0)
        
        # Start background task (discovery + scanning)
        background_tasks.add_task(
            _scan_local_repos_background,
            scan_id, request.path, request.max_depth, request.enable_security
        )
        
        return ScanResponse(
            scan_id=scan_id,
            status="started",
            message="Discovering repositories...",
            total_repos=0
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def _scan_local_repos_background(scan_id: str, path: str, max_depth: int, enable_security: bool):
    """Background task for discovering and scanning local repositories"""
    try:
        # Phase 1: Discover repositories
        scan_manager.update_progress(scan_id, 0, '', 'Discovering repositories...')
        
        def discovery_callback(current_path: str, repos_found: int):
            """Report incremental discovery count back to the client"""
            scan_manager.update_progress(
                scan_id, 0, '',
                f'Discovering repositories... ({repos_found} found)'
            )
            scan_manager.set_total(scan_id, repos_found)
        
        finder = RepoFinder(path, max_depth)
        repos = finder.find_repositories(progress_callback=discovery_callback)
        
        if not repos:
            scan_manager.fail_scan(scan_id, 'No repositories found in the specified path')
            return
        
        # Update total now that we know how many repos
        scan_manager.set_total(scan_id, len(repos))
        scan_manager.update_progress(scan_id, 0, '', f'Found {len(repos)} repositories. Starting scan...')
        
        # Phase 2: Scan each repository
        catalog_data = {
            'catalog_metadata': {
                'scan_type': 'local',
                'local_path': path,
                'scan_date': datetime.now().isoformat(),
                'tool_version': '1.0.0',
                'total_repos': len(repos)
            },
            'repositories': []
        }
        
        # Scan each repository
        for idx, repo_info in enumerate(repos):
            # Check if should continue
            if not scan_manager.update_progress(
                scan_id, idx, repo_info['name'], 
                f"Scanning {repo_info['name']}..."
            ):
                return  # Cancelled
            
            # Wait if paused
            if not scan_manager.wait_if_paused(scan_id):
                return  # Cancelled during pause
            
            repo_path = repo_info['path']
            
            # Language detection
            lang_detector = LanguageDetector(repo_path)
            languages = lang_detector.detect_languages()
            primary_language = lang_detector.get_primary_language()
            
            # Dependencies
            dep_parser = DependencyParser(repo_path)
            dependencies = dep_parser.parse_dependencies()
            
            # Tech stack
            tech_analyzer = TechStackAnalyzer(repo_path, dependencies)
            tech_stack = tech_analyzer.analyze_tech_stack()
            
            # Metrics
            metrics_calc = MetricsCalculator(repo_path)
            metrics = metrics_calc.calculate_metrics()
            
            repo_data = {
                'name': repo_info['name'],
                'path': repo_path,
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
            
            # Optional security scanning
            if enable_security:
                license_detector = LicenseDetector(repo_path)
                repo_license = license_detector.detect_repo_license()
                dep_licenses = license_detector.get_dependency_licenses(dependencies)
                license_summary = license_detector.get_license_summary(repo_license, dep_licenses)
                
                vuln_scanner = VulnerabilityScanner()
                vulnerabilities = vuln_scanner.scan_dependencies(dependencies)
                security_report = vuln_scanner.generate_security_report(vulnerabilities)
                
                repo_data['security'] = {
                    'license': license_summary,
                    'vulnerabilities': vulnerabilities,
                    'security_report': security_report
                }
            
            catalog_data['repositories'].append(repo_data)
        
        # Save to workspace
        db_scan_id = workspace_manager.save_scan(catalog_data)
        
        # Mark complete
        scan_manager.complete_scan(scan_id, {'db_scan_id': db_scan_id, 'data': catalog_data})
        
    except Exception as e:
        scan_manager.fail_scan(scan_id, str(e))

@app.post("/api/scan/github", response_model=ScanResponse)
async def scan_github_repositories(request: ScanGitHubRequest, background_tasks: BackgroundTasks):
    """
    Scan GitHub repositories - returns immediately with scan ID.
    Scanning happens in background with progress tracking.
    """
    try:
        # Normalize target: strip GitHub URL prefixes and query params
        target = request.target.strip().rstrip('/')
        if target.startswith('https://github.com/'):
            target = target[len('https://github.com/'):]
        elif target.startswith('http://github.com/'):
            target = target[len('http://github.com/'):]
        if '?' in target:
            target = target.split('?')[0]
        target = target.strip('/')

        if not target:
            raise HTTPException(status_code=400, detail="Target cannot be empty")

        if request.scan_type not in ("repo", "user", "org"):
            raise HTTPException(status_code=400, detail="Invalid scan_type. Must be 'repo', 'user', or 'org'")

        # Validate GitHub connectivity early
        try:
            github_client = GitHubClient(request.github_token)
            rate = github_client.github.get_rate_limit().rate
            if rate.remaining < 5:
                msg = (f"GitHub API rate limit nearly exhausted ({rate.remaining}/{rate.limit} remaining). "
                       "Provide a Personal Access Token for 5,000 requests/hour." if not request.github_token
                       else f"GitHub API rate limit nearly exhausted ({rate.remaining}/{rate.limit} remaining). Resets at {rate.reset}.")
                raise HTTPException(status_code=429, detail=msg)
        except HTTPException:
            raise
        except Exception as e:
            err = str(e)
            if '401' in err or 'Bad credentials' in err:
                raise HTTPException(status_code=401, detail="Invalid GitHub token. Check that your Personal Access Token is correct and not expired.")
            raise HTTPException(status_code=502, detail=f"Failed to connect to GitHub API: {str(e)}")

        # Generate unique scan ID
        scan_id = str(uuid.uuid4())
        total_estimate = 1 if request.scan_type == "repo" else 0
        scan_manager.create_scan(scan_id, total_estimate)

        # Start background task
        background_tasks.add_task(
            _scan_github_repos_background,
            scan_id, target, request.scan_type, request.github_token
        )

        return ScanResponse(
            scan_id=scan_id,
            status="started",
            message=f"GitHub {request.scan_type} scan started for '{target}'",
            total_repos=total_estimate,
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def _scan_github_repos_background(scan_id: str, target: str, scan_type: str, github_token: str | None):
    """Background task: scan GitHub repositories with progress tracking."""
    try:
        github_client = GitHubClient(github_token)
        scanner = RemoteRepoScanner(github_client)

        # Phase 1: Discover repositories
        scan_manager.update_progress(scan_id, 0, "", f"Discovering {scan_type} repositories for '{target}'...")

        token_hint = (" Check that your token has 'repo' scope for private repository access."
                      if github_token else " Provide a GitHub Personal Access Token to access private repositories.")

        if scan_type == "repo":
            try:
                repo_obj = github_client.get_repo_by_name(target)
            except Exception as e:
                error_msg = str(e)
                if '404' in error_msg or 'Not Found' in error_msg:
                    scan_manager.fail_scan(scan_id, f"Repository '{target}' not found.{token_hint}")
                elif '401' in error_msg or 'Bad credentials' in error_msg:
                    scan_manager.fail_scan(scan_id, f"Authentication failed. Check that your GitHub token is valid and not expired.")
                elif '403' in error_msg:
                    scan_manager.fail_scan(scan_id, f"Access denied for '{target}'.{token_hint}")
                else:
                    scan_manager.fail_scan(scan_id, f"Error accessing '{target}': {error_msg}")
                return
            repo_list = [repo_obj]
        elif scan_type == "user":
            repo_list = github_client.get_user_repos(target)
            if not repo_list:
                scan_manager.fail_scan(scan_id, f"No repositories found for user '{target}'.{token_hint}")
                return
        elif scan_type == "org":
            repo_list = github_client.get_organization_repos(target)
            if not repo_list:
                scan_manager.fail_scan(scan_id, f"No repositories found for organization '{target}'.{token_hint}")
                return
        else:
            scan_manager.fail_scan(scan_id, f"Invalid scan_type: {scan_type}")
            return

        total = len(repo_list)
        scan_manager.set_total(scan_id, total)
        scan_manager.update_progress(scan_id, 0, "", f"Found {total} repositories. Starting scan...")

        # Phase 2: Scan each repository
        repositories = []
        for idx, repo_obj in enumerate(repo_list):
            # Check for pause/cancel
            scan_manager.wait_if_paused(scan_id)
            status = scan_manager.get_scan_status(scan_id)
            if status and status.get('status') == 'cancelled':
                return

            repo_name = repo_obj.full_name if hasattr(repo_obj, 'full_name') else str(repo_obj)
            scan_manager.update_progress(scan_id, idx, repo_name, f"Scanning {repo_name} ({idx + 1}/{total})")

            try:
                repo_data = scanner.scan_repository(repo_obj)
                repositories.append(repo_data)
            except Exception as e:
                error_msg = str(e)
                if 'rate limit' in error_msg.lower() or 'RateLimitExceeded' in error_msg:
                    scan_manager.fail_scan(
                        scan_id,
                        f"GitHub API rate limit exceeded after scanning {len(repositories)}/{total} repos. "
                        + ("Provide a Personal Access Token for 5,000 requests/hour." if not github_token
                           else "Wait for rate limit to reset and try again.")
                    )
                    # Save partial results before returning
                    if repositories:
                        _save_github_partial(target, scan_type, repositories)
                    return
                print(f"  Skipping {repo_name}: {e}")

        if not repositories:
            scan_manager.fail_scan(scan_id, "No repositories could be scanned successfully.")
            return

        catalog_data = {
            'scan_type': f'github_{scan_type}',
            'target': target,
            'repositories': repositories,
        }

        # Save to workspace
        db_scan_id = workspace_manager.save_scan(catalog_data)

        scan_manager.complete_scan(scan_id, {
            'db_scan_id': db_scan_id,
            'data': catalog_data,
            'message': f"Scanned {len(repositories)} GitHub repositories",
        })

    except Exception as e:
        error_msg = str(e)
        if 'rate limit' in error_msg.lower():
            error_msg = ("GitHub API rate limit exceeded. "
                         + ("Provide a Personal Access Token for 5,000 requests/hour." if not github_token
                            else "Wait for rate limit to reset and try again."))
        scan_manager.fail_scan(scan_id, error_msg)


def _save_github_partial(target: str, scan_type: str, repositories: list):
    """Save partial GitHub scan results."""
    try:
        catalog_data = {
            'scan_type': f'github_{scan_type}_partial',
            'target': target,
            'repositories': repositories,
        }
        workspace_manager.save_scan(catalog_data)
    except Exception:
        pass

@app.get("/api/scan/{scan_id}/progress")
async def get_scan_progress(scan_id: str):
    """Get real-time scan progress"""
    status = scan_manager.get_scan_status(scan_id)
    if not status:
        raise HTTPException(status_code=404, detail="Scan not found")
    return status

@app.post("/api/scan/{scan_id}/pause")
async def pause_scan(scan_id: str):
    """Pause a running scan"""
    if scan_manager.pause_scan(scan_id):
        return {"status": "paused", "message": "Scan paused successfully"}
    raise HTTPException(status_code=400, detail="Cannot pause scan - not running or not found")

@app.post("/api/scan/{scan_id}/resume")
async def resume_scan(scan_id: str):
    """Resume a paused scan"""
    if scan_manager.resume_scan(scan_id):
        return {"status": "resumed", "message": "Scan resumed successfully"}
    raise HTTPException(status_code=400, detail="Cannot resume scan - not paused or not found")

@app.post("/api/scan/{scan_id}/cancel")
async def cancel_scan(scan_id: str):
    """Cancel a running or paused scan"""
    if scan_manager.cancel_scan(scan_id):
        return {"status": "cancelled", "message": "Scan cancelled successfully"}
    raise HTTPException(status_code=400, detail="Cannot cancel scan - not active or not found")

@app.get("/api/scans")
async def list_scans(limit: int = 50):
    """List all scans"""
    try:
        scans = workspace_manager.list_scans(limit=limit)
        return {"scans": scans}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/scans/latest")
async def get_latest_scan():
    """Get the most recent scan"""
    try:
        scan = workspace_manager.get_latest_scan()
        if not scan:
            raise HTTPException(status_code=404, detail="No scans found")
        return scan
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/scans/{scan_id}")
async def get_scan(scan_id: int):
    """Get specific scan details"""
    try:
        scan = workspace_manager.get_scan(scan_id)
        if not scan:
            raise HTTPException(status_code=404, detail="Scan not found")
        return scan
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/scans/{scan_id}")
async def delete_scan(scan_id: int):
    """Delete a scan"""
    try:
        success = workspace_manager.delete_scan(scan_id)
        if not success:
            raise HTTPException(status_code=404, detail="Scan not found")
        return {"status": "deleted", "scan_id": scan_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/stats")
async def get_stats():
    """Get database statistics"""
    try:
        stats = workspace_manager.get_stats()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class BrowseRequest(BaseModel):
    path: Optional[str] = None

@app.post("/api/browse")
async def browse_directories(request: BrowseRequest):
    """List directories for folder browser. Only returns folders, not files."""
    import platform
    import string
    
    target_path = request.path
    
    # If no path provided, return drives (Windows) or root dirs
    if not target_path:
        if platform.system() == 'Windows':
            drives = []
            for letter in string.ascii_uppercase:
                drive = f"{letter}:\\"
                if Path(drive).exists():
                    drives.append({'name': drive, 'path': drive, 'has_children': True})
            return {'current': '', 'parent': None, 'directories': drives}
        else:
            target_path = '/'
    
    resolved = Path(target_path).resolve()
    if not resolved.exists() or not resolved.is_dir():
        raise HTTPException(status_code=400, detail=f"Directory not found: {target_path}")
    
    parent = str(resolved.parent) if str(resolved) != str(resolved.parent) else None
    
    directories = []
    try:
        for entry in sorted(resolved.iterdir()):
            if entry.is_dir() and not entry.name.startswith('.'):
                try:
                    has_children = any(c.is_dir() for c in entry.iterdir())
                except PermissionError:
                    has_children = False
                directories.append({
                    'name': entry.name,
                    'path': str(entry),
                    'has_children': has_children
                })
    except PermissionError:
        raise HTTPException(status_code=403, detail="Permission denied")
    
    return {
        'current': str(resolved),
        'parent': parent,
        'directories': directories
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
