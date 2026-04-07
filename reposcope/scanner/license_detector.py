"""
License detection for repositories and dependencies.
"""

import re
from pathlib import Path
from typing import Dict, List, Optional
import requests


class LicenseDetector:
    """Detects licenses in repositories and dependencies."""
    
    # Common license patterns
    LICENSE_PATTERNS = {
        'MIT': [
            r'MIT License',
            r'Permission is hereby granted, free of charge',
            r'MIT/X Consortium License'
        ],
        'Apache-2.0': [
            r'Apache License.*Version 2\.0',
            r'Licensed under the Apache License, Version 2\.0'
        ],
        'GPL-3.0': [
            r'GNU GENERAL PUBLIC LICENSE.*Version 3',
            r'GPL-3\.0'
        ],
        'GPL-2.0': [
            r'GNU GENERAL PUBLIC LICENSE.*Version 2',
            r'GPL-2\.0'
        ],
        'BSD-3-Clause': [
            r'BSD 3-Clause License',
            r'Redistribution and use in source and binary forms.*are permitted'
        ],
        'BSD-2-Clause': [
            r'BSD 2-Clause License',
            r'Redistribution and use in source and binary forms'
        ],
        'ISC': [
            r'ISC License',
            r'Permission to use, copy, modify, and/or distribute this software'
        ],
        'LGPL-3.0': [
            r'GNU LESSER GENERAL PUBLIC LICENSE.*Version 3',
            r'LGPL-3\.0'
        ],
        'LGPL-2.1': [
            r'GNU LESSER GENERAL PUBLIC LICENSE.*Version 2\.1',
            r'LGPL-2\.1'
        ],
        'MPL-2.0': [
            r'Mozilla Public License.*Version 2\.0',
            r'MPL-2\.0'
        ],
        'AGPL-3.0': [
            r'GNU AFFERO GENERAL PUBLIC LICENSE.*Version 3',
            r'AGPL-3\.0'
        ],
        'Unlicense': [
            r'This is free and unencumbered software released into the public domain',
            r'UNLICENSE'
        ],
        'CC0-1.0': [
            r'Creative Commons.*CC0',
            r'No Copyright'
        ]
    }
    
    # License categories
    LICENSE_CATEGORIES = {
        'Permissive': ['MIT', 'Apache-2.0', 'BSD-3-Clause', 'BSD-2-Clause', 'ISC', 'Unlicense', 'CC0-1.0'],
        'Copyleft': ['GPL-2.0', 'GPL-3.0', 'AGPL-3.0'],
        'Weak Copyleft': ['LGPL-2.1', 'LGPL-3.0', 'MPL-2.0'],
        'Proprietary': ['Proprietary', 'Commercial', 'All Rights Reserved']
    }
    
    def __init__(self, repo_path: str):
        """Initialize license detector.
        
        Args:
            repo_path: Path to repository
        """
        self.repo_path = Path(repo_path)
    
    def detect_repo_license(self) -> Dict[str, any]:
        """Detect the repository's main license.
        
        Returns:
            Dict with license info: {
                'license': 'MIT',
                'category': 'Permissive',
                'file': 'LICENSE',
                'confidence': 'high'
            }
        """
        # Look for common license files
        license_files = [
            'LICENSE', 'LICENSE.txt', 'LICENSE.md',
            'COPYING', 'COPYING.txt',
            'LICENSE-MIT', 'LICENSE-APACHE',
            'LICENCE', 'LICENCE.txt'
        ]
        
        for filename in license_files:
            license_file = self.repo_path / filename
            if license_file.exists():
                try:
                    content = license_file.read_text(encoding='utf-8', errors='ignore')
                    detected = self._detect_license_from_text(content)
                    if detected:
                        return {
                            'license': detected,
                            'category': self._get_license_category(detected),
                            'file': filename,
                            'confidence': 'high'
                        }
                except Exception:
                    continue
        
        # Check package.json for license field
        package_json = self.repo_path / 'package.json'
        if package_json.exists():
            try:
                import json
                data = json.loads(package_json.read_text())
                if 'license' in data:
                    license_id = data['license']
                    return {
                        'license': license_id,
                        'category': self._get_license_category(license_id),
                        'file': 'package.json',
                        'confidence': 'medium'
                    }
            except Exception:
                pass
        
        # Check pyproject.toml for license
        pyproject = self.repo_path / 'pyproject.toml'
        if pyproject.exists():
            try:
                content = pyproject.read_text()
                match = re.search(r'license\s*=\s*["\']([^"\']+)["\']', content)
                if match:
                    return {
                        'license': match.group(1),
                        'category': self._get_license_category(match.group(1)),
                        'file': 'pyproject.toml',
                        'confidence': 'medium'
                    }
            except Exception:
                pass
        
        return {
            'license': 'Unknown',
            'category': 'Unknown',
            'file': None,
            'confidence': 'none'
        }
    
    def _detect_license_from_text(self, text: str) -> Optional[str]:
        """Detect license from text content using pattern matching.
        
        Args:
            text: License file content
            
        Returns:
            License identifier (SPDX) or None
        """
        text = text[:5000]  # Only check first 5000 chars
        
        for license_id, patterns in self.LICENSE_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE | re.DOTALL):
                    return license_id
        
        return None
    
    def _get_license_category(self, license_id: str) -> str:
        """Get license category.
        
        Args:
            license_id: SPDX license identifier
            
        Returns:
            Category string
        """
        for category, licenses in self.LICENSE_CATEGORIES.items():
            if license_id in licenses:
                return category
        return 'Other'
    
    def get_dependency_licenses(self, dependencies: Dict) -> Dict[str, List[Dict]]:
        """Get licenses for dependencies using package registry APIs.
        
        Args:
            dependencies: Parsed dependencies from dependency_parser
            
        Returns:
            Dict mapping package manager to list of dependency licenses
        """
        result = {}
        
        if 'npm' in dependencies:
            result['npm'] = self._get_npm_licenses(dependencies['npm'])
        
        if 'pip' in dependencies:
            result['pip'] = self._get_pypi_licenses(dependencies['pip'])
        
        return result
    
    def _get_npm_licenses(self, npm_deps: Dict) -> List[Dict]:
        """Get licenses for npm packages.
        
        Args:
            npm_deps: npm dependencies dict
            
        Returns:
            List of dicts with package info and licenses
        """
        licenses = []
        
        all_deps = {}
        if 'dependencies' in npm_deps:
            all_deps.update(npm_deps['dependencies'])
        if 'devDependencies' in npm_deps:
            all_deps.update(npm_deps['devDependencies'])
        
        for package_name, version in list(all_deps.items())[:50]:  # Limit to 50 to avoid rate limits
            try:
                # Query npm registry
                response = requests.get(
                    f'https://registry.npmjs.org/{package_name}',
                    timeout=3
                )
                if response.status_code == 200:
                    data = response.json()
                    license_info = data.get('license', 'Unknown')
                    
                    licenses.append({
                        'package': package_name,
                        'version': version,
                        'license': license_info if isinstance(license_info, str) else 'Complex',
                        'category': self._get_license_category(license_info if isinstance(license_info, str) else 'Unknown')
                    })
            except Exception:
                licenses.append({
                    'package': package_name,
                    'version': version,
                    'license': 'Unknown',
                    'category': 'Unknown'
                })
        
        return licenses
    
    def _get_pypi_licenses(self, pip_deps) -> List[Dict]:
        """Get licenses for PyPI packages.
        
        Args:
            pip_deps: List or dict of pip dependencies
            
        Returns:
            List of dicts with package info and licenses
        """
        licenses = []
        
        # Handle different data structures
        if isinstance(pip_deps, dict):
            pip_deps = list(pip_deps.values()) if pip_deps else []
        elif not isinstance(pip_deps, list):
            return licenses
        
        for package_info in pip_deps[:50]:  # Limit to 50
            package_name = package_info if isinstance(package_info, str) else package_info.get('name', '')
            
            try:
                # Query PyPI API
                response = requests.get(
                    f'https://pypi.org/pypi/{package_name}/json',
                    timeout=3
                )
                if response.status_code == 200:
                    data = response.json()
                    license_info = data.get('info', {}).get('license', 'Unknown')
                    
                    licenses.append({
                        'package': package_name,
                        'version': package_info.get('version', 'latest') if isinstance(package_info, dict) else 'unspecified',
                        'license': license_info or 'Unknown',
                        'category': self._get_license_category(license_info or 'Unknown')
                    })
            except Exception:
                licenses.append({
                    'package': package_name,
                    'version': 'unknown',
                    'license': 'Unknown',
                    'category': 'Unknown'
                })
        
        return licenses
    
    def get_license_summary(self, repo_license: Dict, dependency_licenses: Dict) -> Dict:
        """Generate summary of license usage.
        
        Args:
            repo_license: Repository license info
            dependency_licenses: Dependency licenses by package manager
            
        Returns:
            Summary dict with counts and risks
        """
        summary = {
            'repository_license': repo_license,
            'dependency_licenses': dependency_licenses,
            'license_breakdown': {},
            'category_breakdown': {},
            'compliance_risks': []
        }
        
        # Count licenses and categories
        all_licenses = []
        for pm, licenses in dependency_licenses.items():
            all_licenses.extend(licenses)
        
        license_counts = {}
        category_counts = {}
        
        for lic in all_licenses:
            license_id = lic.get('license', 'Unknown')
            category = lic.get('category', 'Unknown')
            
            license_counts[license_id] = license_counts.get(license_id, 0) + 1
            category_counts[category] = category_counts.get(category, 0) + 1
        
        summary['license_breakdown'] = license_counts
        summary['category_breakdown'] = category_counts
        
        # Identify compliance risks
        if repo_license.get('category') == 'Permissive':
            # Check for copyleft dependencies
            copyleft_deps = [lic for lic in all_licenses if lic.get('category') in ['Copyleft', 'Weak Copyleft']]
            if copyleft_deps:
                summary['compliance_risks'].append({
                    'risk': 'Copyleft dependency in permissive project',
                    'severity': 'high',
                    'packages': [d['package'] for d in copyleft_deps[:5]]
                })
        
        # Check for unknown licenses
        unknown_count = license_counts.get('Unknown', 0)
        if unknown_count > 0:
            summary['compliance_risks'].append({
                'risk': f'{unknown_count} dependencies with unknown licenses',
                'severity': 'medium',
                'recommendation': 'Review and document licenses'
            })
        
        # Check for proprietary licenses
        proprietary_deps = [lic for lic in all_licenses if lic.get('category') == 'Proprietary']
        if proprietary_deps:
            summary['compliance_risks'].append({
                'risk': 'Proprietary dependencies detected',
                'severity': 'high',
                'packages': [d['package'] for d in proprietary_deps]
            })
        
        return summary
