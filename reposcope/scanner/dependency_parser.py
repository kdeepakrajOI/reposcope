"""Dependency Parser - Extracts dependencies from various package managers"""

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Any
import re


class DependencyParser:
    """Parses dependencies from various package manager files."""
    
    DEPENDENCY_FILES = {
        'npm': ['package.json', 'package-lock.json'],
        'pip': ['requirements.txt', 'setup.py', 'Pipfile', 'pyproject.toml'],
        'maven': ['pom.xml'],
        'gradle': ['build.gradle', 'build.gradle.kts'],
        'nuget': ['.csproj', 'packages.config'],
        'composer': ['composer.json'],
        'cargo': ['Cargo.toml'],
        'go': ['go.mod', 'go.sum'],
        'bundler': ['Gemfile', 'Gemfile.lock'],
    }
    
    def __init__(self, repo_path: str):
        """
        Initialize the dependency parser.
        
        Args:
            repo_path: Path to the repository
        """
        self.repo_path = Path(repo_path)
    
    def parse_dependencies(self) -> Dict[str, Any]:
        """
        Parse all dependencies from the repository.
        
        Returns:
            Dictionary mapping package manager to dependencies
        """
        dependencies = {}
        
        # Check for each package manager type
        if self._has_file('package.json'):
            dependencies['npm'] = self._parse_npm()
        
        if self._has_file('requirements.txt'):
            dependencies['pip'] = self._parse_pip_requirements()
        
        if self._has_file('setup.py'):
            if 'pip' not in dependencies:
                dependencies['pip'] = {}
            dependencies['pip'].update(self._parse_setup_py())
        
        if self._has_file('Pipfile'):
            if 'pip' not in dependencies:
                dependencies['pip'] = {}
            dependencies['pip'].update(self._parse_pipfile())
        
        if self._has_file('pom.xml'):
            dependencies['maven'] = self._parse_maven()
        
        if self._has_file('build.gradle'):
            dependencies['gradle'] = self._parse_gradle()
        
        if self._has_file('Cargo.toml'):
            dependencies['cargo'] = self._parse_cargo()
        
        if self._has_file('go.mod'):
            dependencies['go'] = self._parse_go_mod()
        
        if self._has_file('composer.json'):
            dependencies['composer'] = self._parse_composer()
        
        if self._has_file('Gemfile'):
            dependencies['bundler'] = self._parse_gemfile()
        
        return dependencies
    
    def _has_file(self, filename: str) -> bool:
        """Check if a file exists in the repository."""
        # Check root directory
        if (self.repo_path / filename).exists():
            return True
        
        # Check subdirectories for .csproj files
        if filename.endswith('.csproj'):
            return len(list(self.repo_path.rglob('*.csproj'))) > 0
        
        return False
    
    def _parse_npm(self) -> Dict[str, Any]:
        """Parse npm package.json."""
        try:
            with open(self.repo_path / 'package.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            return {
                'dependencies': data.get('dependencies', {}),
                'devDependencies': data.get('devDependencies', {}),
                'peerDependencies': data.get('peerDependencies', {}),
                'total_count': len(data.get('dependencies', {})) + len(data.get('devDependencies', {}))
            }
        except:
            return {}
    
    def _parse_pip_requirements(self) -> Dict[str, Any]:
        """Parse pip requirements.txt."""
        try:
            with open(self.repo_path / 'requirements.txt', 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            dependencies = {}
            for line in lines:
                line = line.strip()
                if line and not line.startswith('#'):
                    # Parse package==version or package>=version
                    match = re.match(r'^([a-zA-Z0-9-_.]+)([>=<~!]+)(.+)$', line)
                    if match:
                        package, operator, version = match.groups()
                        dependencies[package] = f"{operator}{version}"
                    else:
                        # Package without version
                        dependencies[line.split('[')[0]] = 'any'
            
            return {
                'dependencies': dependencies,
                'total_count': len(dependencies)
            }
        except:
            return {}
    
    def _parse_setup_py(self) -> Dict[str, Any]:
        """Parse pip setup.py (basic extraction)."""
        try:
            with open(self.repo_path / 'setup.py', 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Try to extract install_requires
            match = re.search(r'install_requires\s*=\s*\[(.*?)\]', content, re.DOTALL)
            if match:
                deps_str = match.group(1)
                dependencies = {}
                for dep in re.findall(r'["\']([^"\']+)["\']', deps_str):
                    if '==' in dep or '>=' in dep or '<=' in dep:
                        parts = re.split(r'[>=<]+', dep)
                        if len(parts) >= 2:
                            dependencies[parts[0]] = dep.replace(parts[0], '')
                    else:
                        dependencies[dep] = 'any'
                
                return {
                    'dependencies': dependencies,
                    'total_count': len(dependencies)
                }
        except:
            pass
        return {}
    
    def _parse_pipfile(self) -> Dict[str, Any]:
        """Parse Pipfile (TOML format)."""
        try:
            import toml
            with open(self.repo_path / 'Pipfile', 'r', encoding='utf-8') as f:
                data = toml.load(f)
            
            packages = data.get('packages', {})
            dev_packages = data.get('dev-packages', {})
            
            return {
                'dependencies': packages,
                'devDependencies': dev_packages,
                'total_count': len(packages) + len(dev_packages)
            }
        except:
            return {}
    
    def _parse_maven(self) -> Dict[str, Any]:
        """Parse Maven pom.xml."""
        try:
            tree = ET.parse(self.repo_path / 'pom.xml')
            root = tree.getroot()
            
            # Handle XML namespace
            ns = {'mvn': 'http://maven.apache.org/POM/4.0.0'}
            dependencies = {}
            
            for dep in root.findall('.//mvn:dependency', ns):
                group_id = dep.find('mvn:groupId', ns)
                artifact_id = dep.find('mvn:artifactId', ns)
                version = dep.find('mvn:version', ns)
                
                if artifact_id is not None:
                    key = artifact_id.text
                    if group_id is not None:
                        key = f"{group_id.text}:{artifact_id.text}"
                    dependencies[key] = version.text if version is not None else 'unknown'
            
            # If no namespace, try without
            if not dependencies:
                for dep in root.findall('.//dependency'):
                    group_id = dep.find('groupId')
                    artifact_id = dep.find('artifactId')
                    version = dep.find('version')
                    
                    if artifact_id is not None:
                        key = artifact_id.text
                        if group_id is not None:
                            key = f"{group_id.text}:{artifact_id.text}"
                        dependencies[key] = version.text if version is not None else 'unknown'
            
            return {
                'dependencies': dependencies,
                'total_count': len(dependencies)
            }
        except:
            return {}
    
    def _parse_gradle(self) -> Dict[str, Any]:
        """Parse Gradle build files (basic extraction)."""
        try:
            gradle_file = self.repo_path / 'build.gradle'
            if not gradle_file.exists():
                gradle_file = self.repo_path / 'build.gradle.kts'
            
            with open(gradle_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            dependencies = {}
            # Look for implementation, compile, api dependencies
            for match in re.finditer(r'(implementation|compile|api|testImplementation)\s*[\'"]([^\'"]+)[\'"]', content):
                dep_type, dep_string = match.groups()
                dependencies[dep_string] = dep_type
            
            return {
                'dependencies': dependencies,
                'total_count': len(dependencies)
            }
        except:
            return {}
    
    def _parse_cargo(self) -> Dict[str, Any]:
        """Parse Cargo.toml."""
        try:
            import toml
            with open(self.repo_path / 'Cargo.toml', 'r', encoding='utf-8') as f:
                data = toml.load(f)
            
            dependencies = data.get('dependencies', {})
            dev_dependencies = data.get('dev-dependencies', {})
            
            return {
                'dependencies': dependencies,
                'devDependencies': dev_dependencies,
                'total_count': len(dependencies) + len(dev_dependencies)
            }
        except:
            return {}
    
    def _parse_go_mod(self) -> Dict[str, Any]:
        """Parse go.mod."""
        try:
            with open(self.repo_path / 'go.mod', 'r', encoding='utf-8') as f:
                content = f.read()
            
            dependencies = {}
            in_require_block = False
            
            for line in content.split('\n'):
                line = line.strip()
                
                if line.startswith('require ('):
                    in_require_block = True
                    continue
                
                if in_require_block:
                    if line == ')':
                        in_require_block = False
                    elif line:
                        parts = line.split()
                        if len(parts) >= 2:
                            dependencies[parts[0]] = parts[1]
                
                if line.startswith('require ') and not in_require_block:
                    parts = line.replace('require ', '').split()
                    if len(parts) >= 2:
                        dependencies[parts[0]] = parts[1]
            
            return {
                'dependencies': dependencies,
                'total_count': len(dependencies)
            }
        except:
            return {}
    
    def _parse_composer(self) -> Dict[str, Any]:
        """Parse composer.json."""
        try:
            with open(self.repo_path / 'composer.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            return {
                'dependencies': data.get('require', {}),
                'devDependencies': data.get('require-dev', {}),
                'total_count': len(data.get('require', {})) + len(data.get('require-dev', {}))
            }
        except:
            return {}
    
    def _parse_gemfile(self) -> Dict[str, Any]:
        """Parse Gemfile (basic extraction)."""
        try:
            with open(self.repo_path / 'Gemfile', 'r', encoding='utf-8') as f:
                content = f.read()
            
            dependencies = {}
            for match in re.finditer(r"gem\s+['\"]([^'\"]+)['\"](?:,\s*['\"]([^'\"]+)['\"])?", content):
                gem_name = match.group(1)
                version = match.group(2) if match.group(2) else 'any'
                dependencies[gem_name] = version
            
            return {
                'dependencies': dependencies,
                'total_count': len(dependencies)
            }
        except:
            return {}


def parse_dependencies(repo_path: str) -> Dict[str, Any]:
    """
    Convenience function to parse dependencies.
    
    Args:
        repo_path: Path to the repository
        
    Returns:
        Dictionary with dependencies by package manager
    """
    parser = DependencyParser(repo_path)
    return parser.parse_dependencies()
