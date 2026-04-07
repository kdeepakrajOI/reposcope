"""
Lockfile parser for transitive dependencies.
Parses package manager lockfiles to get complete dependency trees.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Set
import re


class LockfileParser:
    """Parses lockfiles to extract transitive dependencies."""
    
    def __init__(self, repo_path: str):
        """Initialize lockfile parser.
        
        Args:
            repo_path: Path to repository
        """
        self.repo_path = Path(repo_path)
    
    def parse_all_lockfiles(self) -> Dict[str, List[Dict]]:
        """Parse all supported lockfiles in repository.
        
        Returns:
            Dict mapping package manager to list of all dependencies (direct + transitive)
        """
        result = {}
        
        # npm/yarn
        npm_lock = self.parse_package_lock()
        if npm_lock:
            result['npm'] = npm_lock
        else:
            yarn_lock = self.parse_yarn_lock()
            if yarn_lock:
                result['yarn'] = yarn_lock
        
        # Python
        poetry_lock = self.parse_poetry_lock()
        if poetry_lock:
            result['poetry'] = poetry_lock
        else:
            pipfile_lock = self.parse_pipfile_lock()
            if pipfile_lock:
                result['pipenv'] = pipfile_lock
        
        # Go
        go_sum = self.parse_go_sum()
        if go_sum:
            result['go'] = go_sum
        
        # Rust
        cargo_lock = self.parse_cargo_lock()
        if cargo_lock:
            result['cargo'] = cargo_lock
        
        return result
    
    def parse_package_lock(self) -> Optional[List[Dict]]:
        """Parse package-lock.json for npm dependencies.
        
        Returns:
            List of all dependencies with versions, or None if file doesn't exist
        """
        lockfile = self.repo_path / 'package-lock.json'
        if not lockfile.exists():
            return None
        
        try:
            data = json.loads(lockfile.read_text(encoding='utf-8'))
            dependencies = []
            
            # Handle both lockfile v1 and v2/v3 formats
            if 'dependencies' in data:
                # v1 format
                for name, info in data['dependencies'].items():
                    dependencies.append({
                        'name': name,
                        'version': info.get('version', ''),
                        'resolved': info.get('resolved', ''),
                        'integrity': info.get('integrity', ''),
                        'dev': info.get('dev', False),
                        'requires': list(info.get('requires', {}).keys()) if 'requires' in info else []
                    })
            
            if 'packages' in data:
                # v2/v3 format
                for path, info in data['packages'].items():
                    if path == '':  # Skip root package
                        continue
                    
                    name = path.replace('node_modules/', '')
                    dependencies.append({
                        'name': name,
                        'version': info.get('version', ''),
                        'resolved': info.get('resolved', ''),
                        'integrity': info.get('integrity', ''),
                        'dev': info.get('dev', False),
                        'dependencies': list(info.get('dependencies', {}).keys())
                    })
            
            return dependencies if dependencies else None
        
        except Exception:
            return None
    
    def parse_yarn_lock(self) -> Optional[List[Dict]]:
        """Parse yarn.lock for Yarn dependencies.
        
        Returns:
            List of all dependencies, or None if file doesn't exist
        """
        lockfile = self.repo_path / 'yarn.lock'
        if not lockfile.exists():
            return None
        
        try:
            content = lockfile.read_text(encoding='utf-8')
            dependencies = []
            
            # Parse yarn.lock format (YAML-like)
            current_package = None
            current_version = None
            
            for line in content.split('\n'):
                # Package declaration
                if line and not line.startswith(' ') and not line.startswith('#'):
                    # Extract package name
                    match = re.match(r'^"?([^@\s]+)@', line)
                    if match:
                        current_package = match.group(1)
                
                # Version line
                if current_package and line.strip().startswith('version'):
                    match = re.search(r'version\s+"([^"]+)"', line)
                    if match:
                        current_version = match.group(1)
                        dependencies.append({
                            'name': current_package,
                            'version': current_version
                        })
                        current_package = None
                        current_version = None
            
            return dependencies if dependencies else None
        
        except Exception:
            return None
    
    def parse_poetry_lock(self) -> Optional[List[Dict]]:
        """Parse poetry.lock for Poetry dependencies.
        
        Returns:
            List of all dependencies, or None if file doesn't exist
        """
        lockfile = self.repo_path / 'poetry.lock'
        if not lockfile.exists():
            return None
        
        try:
            content = lockfile.read_text(encoding='utf-8')
            dependencies = []
            
            # Parse TOML-like structure
            packages = re.findall(r'\[\[package\]\](.*?)(?=\[\[package\]\]|\Z)', content, re.DOTALL)
            
            for package_block in packages:
                name_match = re.search(r'name\s*=\s*"([^"]+)"', package_block)
                version_match = re.search(r'version\s*=\s*"([^"]+)"', package_block)
                category_match = re.search(r'category\s*=\s*"([^"]+)"', package_block)
                
                if name_match and version_match:
                    dependencies.append({
                        'name': name_match.group(1),
                        'version': version_match.group(1),
                        'category': category_match.group(1) if category_match else 'main',
                        'dev': category_match.group(1) == 'dev' if category_match else False
                    })
            
            return dependencies if dependencies else None
        
        except Exception:
            return None
    
    def parse_pipfile_lock(self) -> Optional[List[Dict]]:
        """Parse Pipfile.lock for Pipenv dependencies.
        
        Returns:
            List of all dependencies, or None if file doesn't exist
        """
        lockfile = self.repo_path / 'Pipfile.lock'
        if not lockfile.exists():
            return None
        
        try:
            data = json.loads(lockfile.read_text(encoding='utf-8'))
            dependencies = []
            
            # Parse default dependencies
            if 'default' in data:
                for name, info in data['default'].items():
                    dependencies.append({
                        'name': name,
                        'version': info.get('version', '').lstrip('='),
                        'dev': False
                    })
            
            # Parse dev dependencies
            if 'develop' in data:
                for name, info in data['develop'].items():
                    dependencies.append({
                        'name': name,
                        'version': info.get('version', '').lstrip('='),
                        'dev': True
                    })
            
            return dependencies if dependencies else None
        
        except Exception:
            return None
    
    def parse_go_sum(self) -> Optional[List[Dict]]:
        """Parse go.sum for Go module dependencies.
        
        Returns:
            List of all dependencies, or None if file doesn't exist
        """
        lockfile = self.repo_path / 'go.sum'
        if not lockfile.exists():
            return None
        
        try:
            content = lockfile.read_text(encoding='utf-8')
            dependencies = {}
            
            for line in content.split('\n'):
                if not line.strip():
                    continue
                
                parts = line.split()
                if len(parts) >= 2:
                    module = parts[0]
                    version = parts[1]
                    
                    # Skip /go.mod entries
                    if '/go.mod' not in version:
                        # Keep only unique module@version
                        key = f"{module}@{version}"
                        if key not in dependencies:
                            dependencies[key] = {
                                'name': module,
                                'version': version
                            }
            
            return list(dependencies.values()) if dependencies else None
        
        except Exception:
            return None
    
    def parse_cargo_lock(self) -> Optional[List[Dict]]:
        """Parse Cargo.lock for Rust dependencies.
        
        Returns:
            List of all dependencies, or None if file doesn't exist
        """
        lockfile = self.repo_path / 'Cargo.lock'
        if not lockfile.exists():
            return None
        
        try:
            content = lockfile.read_text(encoding='utf-8')
            dependencies = []
            
            # Parse TOML structure
            packages = re.findall(r'\[\[package\]\](.*?)(?=\[\[package\]\]|\Z)', content, re.DOTALL)
            
            for package_block in packages:
                name_match = re.search(r'name\s*=\s*"([^"]+)"', package_block)
                version_match = re.search(r'version\s*=\s*"([^"]+)"', package_block)
                
                if name_match and version_match:
                    dependencies.append({
                        'name': name_match.group(1),
                        'version': version_match.group(1)
                    })
            
            return dependencies if dependencies else None
        
        except Exception:
            return None
    
    def get_dependency_stats(self, lockfile_data: Dict[str, List[Dict]]) -> Dict:
        """Calculate statistics about dependencies.
        
        Args:
            lockfile_data: Parsed lockfile data
            
        Returns:
            Statistics dict
        """
        stats = {
            'total_dependencies': 0,
            'by_package_manager': {},
            'direct_vs_transitive': {},
            'dev_dependencies': 0
        }
        
        for pm, deps in lockfile_data.items():
            count = len(deps)
            stats['total_dependencies'] += count
            stats['by_package_manager'][pm] = count
            
            # Count dev dependencies
            dev_count = sum(1 for d in deps if d.get('dev', False))
            stats['dev_dependencies'] += dev_count
        
        return stats
    
    def merge_with_direct_dependencies(self, 
                                       direct_deps: Dict, 
                                       lockfile_deps: Dict) -> Dict:
        """Merge direct dependencies with lockfile (transitive) dependencies.
        
        Args:
            direct_deps: Direct dependencies from dependency_parser
            lockfile_deps: All dependencies from lockfiles
            
        Returns:
            Enhanced dependency dict with direct/transitive flags
        """
        result = {}
        
        # Handle npm
        if 'npm' in lockfile_deps:
            direct_npm = set()
            if 'npm' in direct_deps:
                npm_direct = direct_deps['npm']
                if 'dependencies' in npm_direct:
                    direct_npm.update(npm_direct['dependencies'].keys())
                if 'devDependencies' in npm_direct:
                    direct_npm.update(npm_direct['devDependencies'].keys())
            
            npm_all = lockfile_deps['npm']
            result['npm'] = {
                'direct': [d for d in npm_all if d['name'] in direct_npm],
                'transitive': [d for d in npm_all if d['name'] not in direct_npm],
                'total': len(npm_all),
                'direct_count': len([d for d in npm_all if d['name'] in direct_npm]),
                'transitive_count': len([d for d in npm_all if d['name'] not in direct_npm])
            }
        
        # Handle Python
        for py_pm in ['poetry', 'pipenv']:
            if py_pm in lockfile_deps:
                direct_py = set()
                if 'pip' in direct_deps:
                    for dep in direct_deps['pip']:
                        dep_name = dep if isinstance(dep, str) else dep.get('name', '')
                        dep_name = dep_name.split('[')[0].split('==')[0].split('>=')[0].strip()
                        direct_py.add(dep_name.lower())
                
                py_all = lockfile_deps[py_pm]
                result[py_pm] = {
                    'direct': [d for d in py_all if d['name'].lower() in direct_py],
                    'transitive': [d for d in py_all if d['name'].lower() not in direct_py],
                    'total': len(py_all),
                    'direct_count': len([d for d in py_all if d['name'].lower() in direct_py]),
                    'transitive_count': len([d for d in py_all if d['name'].lower() not in direct_py])
                }
        
        return result
