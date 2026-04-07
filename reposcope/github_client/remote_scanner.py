"""Remote Repository Scanner - Analyzes GitHub repositories without cloning"""

import json
import re
from typing import Dict, Any, Optional
from github.Repository import Repository

from reposcope.github_client.api_client import GitHubClient


class RemoteRepoScanner:
    """Scans GitHub repositories remotely using the API."""
    
    def __init__(self, github_client: GitHubClient):
        """
        Initialize the remote scanner.
        
        Args:
            github_client: GitHubClient instance
        """
        self.client = github_client
    
    def scan_repository(self, repo: Repository) -> Dict[str, Any]:
        """
        Scan a single repository and extract all relevant information.
        
        Args:
            repo: GitHub Repository object
            
        Returns:
            Dictionary with repository analysis
        """
        print(f"  Scanning: {repo.full_name}")
        
        # Get basic info
        repo_info = self.client.get_repo_info(repo)
        
        # Get languages
        languages = self._analyze_languages(repo)
        primary_language = self._get_primary_language(languages)
        
        # Get dependencies
        dependencies = self._parse_dependencies(repo)
        
        # Analyze tech stack
        tech_stack = self._analyze_tech_stack(repo, dependencies)
        
        # Get documentation
        documentation = self._find_documentation(repo)
        
        # Calculate metrics
        metrics = self._calculate_metrics(repo, languages)
        
        return {
            'name': repo.name,
            'full_name': repo.full_name,
            'description': repo_info.get('description', ''),
            'url': repo_info.get('url', ''),
            'languages': languages,
            'primary_language': primary_language,
            'dependencies': dependencies,
            'tech_stack': tech_stack,
            'metrics': metrics,
            'github_info': {
                'stars': repo_info.get('stars', 0),
                'forks': repo_info.get('forks', 0),
                'watchers': repo_info.get('watchers', 0),
                'open_issues': repo_info.get('open_issues', 0),
                'size_kb': repo_info.get('size', 0),
                'created_at': repo_info.get('created_at'),
                'updated_at': repo_info.get('updated_at'),
                'pushed_at': repo_info.get('pushed_at'),
                'default_branch': repo_info.get('default_branch', 'main'),
                'is_fork': repo_info.get('is_fork', False),
                'is_archived': repo_info.get('is_archived', False),
                'is_private': repo_info.get('is_private', False),
                'owner': repo_info.get('owner', ''),
                'license': repo_info.get('license'),
                'topics': repo_info.get('topics', []),
            },
            'documentation': documentation,
            'source': 'github_api'
        }
    
    def _analyze_languages(self, repo: Repository) -> Dict[str, float]:
        """Get language percentages from GitHub API."""
        try:
            language_bytes = self.client.get_repo_languages(repo)
            
            if not language_bytes:
                return {}
            
            # Ensure all values are integers
            language_bytes = {
                lang: int(bytes_count) if isinstance(bytes_count, (int, str)) else 0
                for lang, bytes_count in language_bytes.items()
            }
            
            total_bytes = sum(language_bytes.values())
            if total_bytes == 0:
                return {}
            
            # Convert to percentages
            language_percentages = {
                lang: round((bytes_count / total_bytes) * 100, 2)
                for lang, bytes_count in language_bytes.items()
            }
            
            return dict(sorted(language_percentages.items(), key=lambda x: x[1], reverse=True))
        except Exception as e:
            print(f"   Warning: Error analyzing languages: {e}")
            return {}
    
    def _get_primary_language(self, languages: Dict[str, float]) -> str:
        """Get the primary language."""
        if not languages:
            return 'Unknown'
        return list(languages.keys())[0]
    
    def _parse_dependencies(self, repo: Repository) -> Dict[str, Any]:
        """Parse dependencies from package manager files."""
        dependencies = {}
        ref = repo.default_branch
        
        # npm - package.json
        package_json = self.client.get_file_content(repo, 'package.json', ref)
        if package_json:
            dependencies['npm'] = self._parse_npm(package_json)
        
        # pip - requirements.txt
        requirements_txt = self.client.get_file_content(repo, 'requirements.txt', ref)
        if requirements_txt:
            dependencies['pip'] = self._parse_requirements_txt(requirements_txt)
        
        # pip - setup.py
        setup_py = self.client.get_file_content(repo, 'setup.py', ref)
        if setup_py and 'pip' not in dependencies:
            dependencies['pip'] = self._parse_setup_py(setup_py)
        
        # pip - Pipfile
        pipfile = self.client.get_file_content(repo, 'Pipfile', ref)
        if pipfile:
            if 'pip' not in dependencies:
                dependencies['pip'] = {}
            dependencies['pip'].update(self._parse_pipfile(pipfile))
        
        # Maven - pom.xml
        pom_xml = self.client.get_file_content(repo, 'pom.xml', ref)
        if pom_xml:
            dependencies['maven'] = self._parse_pom_xml(pom_xml)
        
        # Gradle - build.gradle
        build_gradle = self.client.get_file_content(repo, 'build.gradle', ref)
        if build_gradle:
            dependencies['gradle'] = self._parse_gradle(build_gradle)
        
        # Cargo - Cargo.toml
        cargo_toml = self.client.get_file_content(repo, 'Cargo.toml', ref)
        if cargo_toml:
            dependencies['cargo'] = self._parse_cargo_toml(cargo_toml)
        
        # Go - go.mod
        go_mod = self.client.get_file_content(repo, 'go.mod', ref)
        if go_mod:
            dependencies['go'] = self._parse_go_mod(go_mod)
        
        # Composer - composer.json
        composer_json = self.client.get_file_content(repo, 'composer.json', ref)
        if composer_json:
            dependencies['composer'] = self._parse_composer(composer_json)
        
        # Bundler - Gemfile
        gemfile = self.client.get_file_content(repo, 'Gemfile', ref)
        if gemfile:
            dependencies['bundler'] = self._parse_gemfile(gemfile)
        
        return dependencies
    
    def _parse_npm(self, content: str) -> Dict[str, Any]:
        """Parse package.json."""
        try:
            data = json.loads(content)
            return {
                'dependencies': data.get('dependencies', {}),
                'devDependencies': data.get('devDependencies', {}),
                'peerDependencies': data.get('peerDependencies', {}),
                'total_count': len(data.get('dependencies', {})) + len(data.get('devDependencies', {}))
            }
        except:
            return {}
    
    def _parse_requirements_txt(self, content: str) -> Dict[str, Any]:
        """Parse requirements.txt."""
        dependencies = {}
        for line in content.split('\n'):
            line = line.strip()
            if line and not line.startswith('#'):
                match = re.match(r'^([a-zA-Z0-9-_.]+)([>=<~!]+)(.+)$', line)
                if match:
                    package, operator, version = match.groups()
                    dependencies[package] = f"{operator}{version}"
                else:
                    dependencies[line.split('[')[0]] = 'any'
        
        return {
            'dependencies': dependencies,
            'total_count': len(dependencies)
        }
    
    def _parse_setup_py(self, content: str) -> Dict[str, Any]:
        """Parse setup.py (basic)."""
        dependencies = {}
        match = re.search(r'install_requires\s*=\s*\[(.*?)\]', content, re.DOTALL)
        if match:
            deps_str = match.group(1)
            for dep in re.findall(r'["\']([^"\']+)["\']', deps_str):
                if '==' in dep or '>=' in dep:
                    parts = re.split(r'[>=<]+', dep)
                    if len(parts) >= 2:
                        dependencies[parts[0]] = dep.replace(parts[0], '')
                else:
                    dependencies[dep] = 'any'
        
        return {
            'dependencies': dependencies,
            'total_count': len(dependencies)
        }
    
    def _parse_pipfile(self, content: str) -> Dict[str, Any]:
        """Parse Pipfile."""
        try:
            import toml
            data = toml.loads(content)
            packages = data.get('packages', {})
            dev_packages = data.get('dev-packages', {})
            return {
                'dependencies': packages,
                'devDependencies': dev_packages,
                'total_count': len(packages) + len(dev_packages)
            }
        except:
            return {}
    
    def _parse_pom_xml(self, content: str) -> Dict[str, Any]:
        """Parse pom.xml (basic regex)."""
        dependencies = {}
        # Simple regex-based parsing
        for match in re.finditer(r'<dependency>.*?<groupId>(.*?)</groupId>.*?<artifactId>(.*?)</artifactId>.*?(?:<version>(.*?)</version>)?.*?</dependency>', content, re.DOTALL):
            group_id, artifact_id, version = match.groups()
            key = f"{group_id}:{artifact_id}"
            dependencies[key] = version if version else 'unknown'
        
        return {
            'dependencies': dependencies,
            'total_count': len(dependencies)
        }
    
    def _parse_gradle(self, content: str) -> Dict[str, Any]:
        """Parse build.gradle."""
        dependencies = {}
        for match in re.finditer(r'(implementation|compile|api|testImplementation)\s*[\'"]([^\'"]+)[\'"]', content):
            dep_type, dep_string = match.groups()
            dependencies[dep_string] = dep_type
        
        return {
            'dependencies': dependencies,
            'total_count': len(dependencies)
        }
    
    def _parse_cargo_toml(self, content: str) -> Dict[str, Any]:
        """Parse Cargo.toml."""
        try:
            import toml
            data = toml.loads(content)
            dependencies = data.get('dependencies', {})
            dev_dependencies = data.get('dev-dependencies', {})
            return {
                'dependencies': dependencies,
                'devDependencies': dev_dependencies,
                'total_count': len(dependencies) + len(dev_dependencies)
            }
        except:
            return {}
    
    def _parse_go_mod(self, content: str) -> Dict[str, Any]:
        """Parse go.mod."""
        dependencies = {}
        in_require = False
        
        for line in content.split('\n'):
            line = line.strip()
            
            if line.startswith('require ('):
                in_require = True
                continue
            
            if in_require:
                if line == ')':
                    in_require = False
                elif line:
                    parts = line.split()
                    if len(parts) >= 2:
                        dependencies[parts[0]] = parts[1]
            
            if line.startswith('require ') and not in_require:
                parts = line.replace('require ', '').split()
                if len(parts) >= 2:
                    dependencies[parts[0]] = parts[1]
        
        return {
            'dependencies': dependencies,
            'total_count': len(dependencies)
        }
    
    def _parse_composer(self, content: str) -> Dict[str, Any]:
        """Parse composer.json."""
        try:
            data = json.loads(content)
            return {
                'dependencies': data.get('require', {}),
                'devDependencies': data.get('require-dev', {}),
                'total_count': len(data.get('require', {})) + len(data.get('require-dev', {}))
            }
        except:
            return {}
    
    def _parse_gemfile(self, content: str) -> Dict[str, Any]:
        """Parse Gemfile."""
        dependencies = {}
        for match in re.finditer(r"gem\s+['\"]([^'\"]+)['\"](?:,\s*['\"]([^'\"]+)['\"])?", content):
            gem_name = match.group(1)
            version = match.group(2) if match.group(2) else 'any'
            dependencies[gem_name] = version
        
        return {
            'dependencies': dependencies,
            'total_count': len(dependencies)
        }
    
    def _analyze_tech_stack(self, repo: Repository, dependencies: Dict[str, Any]) -> list:
        """Analyze tech stack from dependencies and repo metadata."""
        tech_stack = set()
        
        # Import tech patterns from local scanner
        from reposcope.scanner.tech_stack_analyzer import TECH_PATTERNS, FILE_PATTERNS
        
        # Check dependencies
        all_deps = []
        for pkg_manager, deps_data in dependencies.items():
            if isinstance(deps_data, dict) and 'dependencies' in deps_data:
                all_deps.extend(deps_data['dependencies'].keys())
            if isinstance(deps_data, dict) and 'devDependencies' in deps_data:
                all_deps.extend(deps_data['devDependencies'].keys())
        
        # Match against tech patterns
        for tech_name, patterns in TECH_PATTERNS.items():
            for pattern in patterns:
                for dep in all_deps:
                    if pattern.lower() in dep.lower():
                        tech_stack.add(tech_name)
                        break
        
        # Check for file patterns (Docker, etc.)
        ref = repo.default_branch
        for tech_name, patterns in FILE_PATTERNS.items():
            for pattern in patterns:
                # Simple check - just look for common files
                if pattern in ['Dockerfile', '.dockerignore']:
                    if self.client.get_file_content(repo, pattern, ref):
                        tech_stack.add(tech_name)
                elif pattern == 'docker-compose.yml':
                    if self.client.get_file_content(repo, pattern, ref):
                        tech_stack.add('Docker')
        
        # Add language-based tech
        if repo.language:
            if repo.language in ['TypeScript', 'JavaScript']:
                tech_stack.add('Node.js')
        
        return sorted(list(tech_stack))
    
    def _find_documentation(self, repo: Repository) -> Dict[str, str]:
        """Find common documentation files."""
        docs = {}
        ref = repo.default_branch
        
        doc_files = {
            'readme': ['README.md', 'README.MD', 'readme.md', 'README', 'README.txt'],
            'architecture': ['ARCHITECTURE.md', 'ARCHITECTURE.MD', 'docs/ARCHITECTURE.md'],
            'contributing': ['CONTRIBUTING.md', 'CONTRIBUTING.MD'],
            'changelog': ['CHANGELOG.md', 'CHANGELOG.MD', 'HISTORY.md'],
            'license': ['LICENSE', 'LICENSE.md', 'LICENSE.txt']
        }
        
        for doc_type, filenames in doc_files.items():
            for filename in filenames:
                if self.client.get_file_content(repo, filename, ref):
                    docs[doc_type] = filename
                    break
        
        return docs
    
    def _calculate_metrics(self, repo: Repository, languages: Dict[str, float]) -> Dict[str, Any]:
        """Calculate approximate metrics from GitHub data."""
        # GitHub gives us size in KB
        size_kb = repo.size
        size_mb = round(size_kb / 1024, 2)
        
        # Estimate lines based on size (very rough approximation)
        # Average: ~50 bytes per line of code
        estimated_lines = int(size_kb * 1024 / 50) if size_kb > 0 else 0
        
        return {
            'size_kb': size_kb,
            'size_mb': size_mb,
            'estimated_lines': estimated_lines,
            'language_count': len(languages),
        }


def scan_remote_repository(github_client: GitHubClient, repo: Repository) -> Dict[str, Any]:
    """
    Convenience function to scan a single remote repository.
    
    Args:
        github_client: GitHubClient instance
        repo: Repository object
        
    Returns:
        Dictionary with repository analysis
    """
    scanner = RemoteRepoScanner(github_client)
    return scanner.scan_repository(repo)
