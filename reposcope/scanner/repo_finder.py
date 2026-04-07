"""Repository Finder - Discovers Git repositories in a directory"""

import os
from pathlib import Path
from typing import List, Dict
import git
from git.exc import InvalidGitRepositoryError


class RepoFinder:
    """Finds all Git repositories in a given directory."""
    
    def __init__(self, root_path: str, max_depth: int = 5):
        """
        Initialize the repository finder.
        
        Args:
            root_path: Root directory to search for repositories
            max_depth: Maximum depth to search (prevents infinite recursion)
        """
        self.root_path = Path(root_path).resolve()
        self.max_depth = max_depth
    
    def find_repositories(self, progress_callback=None) -> List[Dict[str, str]]:
        """
        Find all Git repositories under the root path.
        
        Args:
            progress_callback: Optional callback function(current_path, repos_found)
        
        Returns:
            List of dictionaries containing repository information
        """
        repos = []
        self.dirs_scanned = 0
        
        # Check if root path itself is a repo
        if self._is_git_repo(self.root_path):
            repos.append(self._get_repo_info(self.root_path))
            if progress_callback:
                progress_callback(str(self.root_path), len(repos))
        else:
            # Recursively search for repos
            repos = self._search_directory(self.root_path, depth=0, progress_callback=progress_callback)
        
        return repos
    
    def _search_directory(self, directory: Path, depth: int, progress_callback=None) -> List[Dict[str, str]]:
        """
        Recursively search directory for Git repositories.
        
        Args:
            directory: Directory to search
            depth: Current recursion depth
            progress_callback: Optional callback function(current_path, repos_found)
            
        Returns:
            List of repository information dictionaries
        """
        repos = []
        
        if depth > self.max_depth:
            return repos
        
        try:
            for item in directory.iterdir():
                if not item.is_dir():
                    continue
                
                # Update progress
                self.dirs_scanned += 1
                if progress_callback and self.dirs_scanned % 10 == 0:  # Update every 10 dirs
                    progress_callback(str(item), len(repos))
                
                # Skip hidden directories except .git
                if item.name.startswith('.') and item.name != '.git':
                    continue
                
                # Skip common non-repo directories
                if item.name in ['node_modules', 'venv', '__pycache__', 'build', 'dist', 'target']:
                    continue
                
                # Check if this directory is a Git repo
                if self._is_git_repo(item):
                    repos.append(self._get_repo_info(item))
                    if progress_callback:
                        progress_callback(str(item), len(repos))
                    # Don't search inside a repo
                    continue
                
                # Recursively search subdirectories
                repos.extend(self._search_directory(item, depth + 1, progress_callback))
                
        except PermissionError:
            # Skip directories we can't access
            pass
        
        return repos
    
    def _is_git_repo(self, path: Path) -> bool:
        """
        Check if a directory is a Git repository.
        
        Args:
            path: Directory to check
            
        Returns:
            True if the directory is a Git repo
        """
        git_dir = path / '.git'
        return git_dir.exists() and git_dir.is_dir()
    
    def _get_repo_info(self, repo_path: Path) -> Dict[str, str]:
        """
        Get basic information about a repository.
        
        Args:
            repo_path: Path to the repository
            
        Returns:
            Dictionary with repository information
        """
        info = {
            'name': repo_path.name,
            'path': str(repo_path),
            'has_git': True
        }
        
        try:
            repo = git.Repo(repo_path)
            
            # Get current branch
            try:
                info['current_branch'] = repo.active_branch.name
            except:
                info['current_branch'] = 'detached'
            
            # Get last commit info
            try:
                last_commit = repo.head.commit
                info['last_commit_date'] = last_commit.committed_datetime.isoformat()
                info['last_commit_author'] = last_commit.author.name
                info['last_commit_message'] = last_commit.message.strip()
            except:
                pass
            
            # Get remote URL if available
            try:
                if repo.remotes:
                    info['remote_url'] = repo.remotes.origin.url
            except:
                pass
                
        except InvalidGitRepositoryError:
            info['has_git'] = False
        except Exception as e:
            info['error'] = str(e)
        
        return info


def find_repos(root_path: str, max_depth: int = 5) -> List[Dict[str, str]]:
    """
    Convenience function to find all repositories in a directory.
    
    Args:
        root_path: Root directory to search
        max_depth: Maximum depth to search
        
    Returns:
        List of repository information dictionaries
    """
    finder = RepoFinder(root_path, max_depth)
    return finder.find_repositories()
