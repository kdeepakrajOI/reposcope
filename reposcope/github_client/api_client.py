"""GitHub API Client - Interfaces with GitHub to scan remote repositories"""

import os
import time
from typing import List, Dict, Any, Optional
from pathlib import Path
import base64

from github import Github, GithubException, RateLimitExceededException
from github.Repository import Repository
from github.ContentFile import ContentFile


class GitHubClient:
    """Client for interacting with the GitHub API."""
    
    def __init__(self, token: Optional[str] = None):
        """
        Initialize the GitHub client.
        
        Args:
            token: GitHub personal access token. If None, tries to read from
                   GITHUB_TOKEN environment variable or uses unauthenticated access.
        """
        if token is None:
            token = os.environ.get('GITHUB_TOKEN')
        
        if token:
            self.github = Github(token)
            self.authenticated = True
        else:
            self.github = Github()
            self.authenticated = False
            print("⚠️  Warning: Running without authentication. Rate limits will be lower.")
            print("   Set GITHUB_TOKEN environment variable for authenticated access.")
        
        # Check rate limit
        self._check_rate_limit()
    
    def _check_rate_limit(self):
        """Check and display current rate limit status."""
        try:
            rate_limit = self.github.get_rate_limit()
            
            remaining = rate_limit.core.remaining
            limit = rate_limit.core.limit
            
            if remaining < 100:
                print(f"⚠️  Low rate limit: {remaining}/{limit} remaining")
                reset_time = rate_limit.core.reset
                print(f"   Resets at: {reset_time}")
            else:
                print(f"✓ Rate limit: {remaining}/{limit} requests remaining")
        except Exception as e:
            # Silently ignore rate limit check errors
            pass
    
    def get_organization_repos(self, org_name: str, repo_type: str = 'all') -> List[Repository]:
        """
        Get all repositories for an organization.
        
        Args:
            org_name: Organization name
            repo_type: Type of repos ('all', 'public', 'private', 'forks', 'sources', 'member')
            
        Returns:
            List of Repository objects
        """
        try:
            org = self.github.get_organization(org_name)
            repos = list(org.get_repos(type=repo_type))
            print(f"✓ Found {len(repos)} repositories in {org_name}")
            return repos
        except GithubException as e:
            print(f"❌ Error accessing organization {org_name}: {e}")
            return []
    
    def get_user_repos(self, username: Optional[str] = None) -> List[Repository]:
        """
        Get repositories for a user.
        
        Args:
            username: GitHub username. If None, gets authenticated user's repos.
            
        Returns:
            List of Repository objects
        """
        try:
            if username:
                user = self.github.get_user(username)
            else:
                if not self.authenticated:
                    print("❌ Authentication required to get your own repos")
                    return []
                user = self.github.get_user()
            
            repos = list(user.get_repos())
            print(f"✓ Found {len(repos)} repositories for {user.login}")
            return repos
        except GithubException as e:
            print(f"❌ Error accessing user repositories: {e}")
            return []
    
    def get_repo_by_name(self, full_name: str) -> Optional[Repository]:
        """
        Get a single repository by full name (owner/repo).
        
        Args:
            full_name: Repository full name (e.g., 'owner/repo')
            
        Returns:
            Repository object or None
            
        Raises:
            GithubException: Re-raised so callers can see the actual error
        """
        try:
            repo = self.github.get_repo(full_name)
            # Force a request to validate the repo exists (lazy loading)
            _ = repo.full_name
            return repo
        except GithubException as e:
            print(f"❌ Error accessing repository {full_name}: {e.status} {e.data}")
            raise
    
    def get_file_content(self, repo: Repository, path: str, ref: str = 'main') -> Optional[str]:
        """
        Get the content of a file from a repository.
        
        Args:
            repo: Repository object
            path: Path to the file
            ref: Git reference (branch, tag, or commit SHA)
            
        Returns:
            File content as string or None
        """
        try:
            # Try main branch first, then master
            try:
                file_content = repo.get_contents(path, ref=ref)
            except:
                if ref == 'main':
                    file_content = repo.get_contents(path, ref='master')
                else:
                    raise
            
            if isinstance(file_content, list):
                return None  # It's a directory
            
            # Decode base64 content
            content = base64.b64decode(file_content.content).decode('utf-8')
            return content
        except GithubException as e:
            if e.status != 404:  # Ignore not found errors
                print(f"   Warning: Could not read {path}: {e}")
            return None
        except Exception as e:
            return None
    
    def get_repo_contents(self, repo: Repository, path: str = "", ref: str = 'main') -> List[ContentFile]:
        """
        Get contents of a directory in a repository.
        
        Args:
            repo: Repository object
            path: Path to directory (empty string for root)
            ref: Git reference
            
        Returns:
            List of ContentFile objects
        """
        try:
            # Try main branch first, then master
            try:
                contents = repo.get_contents(path, ref=ref)
            except:
                if ref == 'main':
                    contents = repo.get_contents(path, ref='master')
                else:
                    raise
            
            if not isinstance(contents, list):
                contents = [contents]
            
            return contents
        except GithubException as e:
            if e.status != 404:
                print(f"   Warning: Could not list {path}: {e}")
            return []
    
    def get_repo_languages(self, repo: Repository) -> Dict[str, int]:
        """
        Get language statistics for a repository.
        
        Args:
            repo: Repository object
            
        Returns:
            Dictionary mapping language name to bytes of code
        """
        try:
            languages = repo.get_languages()
            # Ensure we got a dictionary, not a URL or other object
            if not isinstance(languages, dict):
                return {}
            return languages
        except GithubException:
            return {}
        except Exception as e:
            print(f"   Warning: Error fetching languages: {e}")
            return {}
    
    def get_repo_info(self, repo: Repository) -> Dict[str, Any]:
        """
        Extract basic information from a repository.
        
        Args:
            repo: Repository object
            
        Returns:
            Dictionary with repository information
        """
        try:
            info = {
                'name': repo.name,
                'full_name': repo.full_name,
                'description': repo.description or '',
                'url': repo.html_url,
                'clone_url': repo.clone_url,
                'ssh_url': repo.ssh_url,
                'size': repo.size,  # Size in KB
                'stars': repo.stargazers_count,
                'watchers': repo.watchers_count,
                'forks': repo.forks_count,
                'open_issues': repo.open_issues_count,
                'language': repo.language,
                'created_at': repo.created_at.isoformat() if repo.created_at else None,
                'updated_at': repo.updated_at.isoformat() if repo.updated_at else None,
                'pushed_at': repo.pushed_at.isoformat() if repo.pushed_at else None,
                'default_branch': repo.default_branch,
                'is_fork': repo.fork,
                'is_archived': repo.archived,
                'is_private': repo.private,
                'owner': repo.owner.login,
                'owner_type': repo.owner.type,
            }
            
            # Get topics/tags if available
            try:
                info['topics'] = repo.get_topics()
            except:
                info['topics'] = []
            
            # Get license
            try:
                if repo.license:
                    info['license'] = repo.license.name
                else:
                    info['license'] = None
            except:
                info['license'] = None
            
            return info
        except Exception as e:
            print(f"Warning: Error extracting repo info: {e}")
            return {'name': repo.name, 'error': str(e)}
    
    def handle_rate_limit(self, e: RateLimitExceededException):
        """
        Handle rate limit exceeded exception by waiting.
        
        Args:
            e: RateLimitExceededException
        """
        rate_limit = self.github.get_rate_limit()
        reset_time = rate_limit.core.reset
        sleep_time = (reset_time - time.time()) + 10  # Add 10 seconds buffer
        
        if sleep_time > 0:
            print(f"⏳ Rate limit exceeded. Waiting {int(sleep_time)} seconds...")
            time.sleep(sleep_time)
        
        # Check rate limit again
        self._check_rate_limit()
    
    def search_repositories(self, query: str, max_results: int = 100) -> List[Repository]:
        """
        Search for repositories using GitHub search.
        
        Args:
            query: Search query (e.g., 'language:python stars:>100')
            max_results: Maximum number of results to return
            
        Returns:
            List of Repository objects
        """
        try:
            results = self.github.search_repositories(query=query)
            repos = []
            
            for i, repo in enumerate(results):
                if i >= max_results:
                    break
                repos.append(repo)
            
            print(f"✓ Found {len(repos)} repositories matching '{query}'")
            return repos
        except GithubException as e:
            print(f"❌ Error searching repositories: {e}")
            return []


def create_github_client(token: Optional[str] = None) -> GitHubClient:
    """
    Convenience function to create a GitHub client.
    
    Args:
        token: GitHub personal access token
        
    Returns:
        GitHubClient instance
    """
    return GitHubClient(token)
