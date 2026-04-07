"""
SBOM (Software Bill of Materials) exporter.
Generates SBOM in CycloneDX and SPDX formats.
"""

import json
from datetime import datetime
from typing import Dict, List, Optional
from pathlib import Path
import uuid


class SBOMExporter:
    """Exports Software Bill of Materials in standard formats."""
    
    def __init__(self):
        """Initialize SBOM exporter."""
        pass
    
    def export_cyclonedx(self, 
                        repo_data: Dict,
                        dependencies: Dict,
                        licenses: Dict,
                        vulnerabilities: Dict,
                        output_path: str) -> str:
        """Export SBOM in CycloneDX format.
        
        Args:
            repo_data: Repository metadata
            dependencies: Parsed dependencies
            licenses: License information
            vulnerabilities: Vulnerability scan results
            output_path: Path to save SBOM file
            
        Returns:
            Path to generated SBOM file
        """
        # Build CycloneDX BOM
        bom = {
            "bomFormat": "CycloneDX",
            "specVersion": "1.4",
            "serialNumber": f"urn:uuid:{uuid.uuid4()}",
            "version": 1,
            "metadata": self._build_metadata(repo_data),
            "components": self._build_components(dependencies, licenses, vulnerabilities),
            "dependencies": self._build_dependency_graph(dependencies),
            "vulnerabilities": self._build_vulnerabilities_list(vulnerabilities)
        }
        
        # Write to file
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(bom, f, indent=2)
        
        return str(output_file)
    
    def _build_metadata(self, repo_data: Dict) -> Dict:
        """Build metadata section for CycloneDX.
        
        Args:
            repo_data: Repository data
            
        Returns:
            Metadata dict
        """
        return {
            "timestamp": datetime.now().isoformat() + "Z",
            "tools": [
                {
                    "vendor": "OneIdentity",
                    "name": "RepoScope",
                    "version": "1.0.0"
                }
            ],
            "component": {
                "type": "application",
                "name": repo_data.get('name', 'Unknown'),
                "version": "1.0.0",
                "description": repo_data.get('description', ''),
                "purl": self._generate_purl(repo_data)
            }
        }
    
    def _generate_purl(self, repo_data: Dict) -> str:
        """Generate Package URL (purl) for component.
        
        Args:
            repo_data: Repository data
            
        Returns:
            purl string
        """
        # Example: pkg:github/facebook/react@18.2.0
        full_name = repo_data.get('full_name', '')
        if full_name:
            return f"pkg:github/{full_name}@main"
        
        name = repo_data.get('name', 'unknown')
        return f"pkg:generic/{name}@1.0.0"
    
    def _build_components(self, 
                         dependencies: Dict,
                         licenses: Dict,
                         vulnerabilities: Dict) -> List[Dict]:
        """Build components list for CycloneDX.
        
        Args:
            dependencies: Parsed dependencies
            licenses: License information
            vulnerabilities: Vulnerability scan results
            
        Returns:
            List of component dicts
        """
        components = []
        
        # Build license lookup
        license_lookup = {}
        if 'dependency_licenses' in licenses:
            for pm, license_list in licenses['dependency_licenses'].items():
                for lic in license_list:
                    package_name = lic.get('package', '')
                    license_lookup[f"{pm}:{package_name}"] = lic.get('license', 'Unknown')
        
        # Build vulnerability lookup
        vuln_lookup = {}
        for pm, vuln_list in vulnerabilities.items():
            for vuln in vuln_list:
                package_name = vuln.get('package', '')
                key = f"{pm}:{package_name}"
                if key not in vuln_lookup:
                    vuln_lookup[key] = []
                vuln_lookup[key].append(vuln)
        
        # Process each package manager's dependencies
        for pm, deps in dependencies.items():
            pm_type = self._map_ecosystem_to_type(pm)
            
            if isinstance(deps, dict):
                # Handle structured dependency data
                all_deps = []
                if 'dependencies' in deps:
                    all_deps.extend(deps['dependencies'].items() if isinstance(deps['dependencies'], dict) else deps['dependencies'])
                if 'devDependencies' in deps:
                    all_deps.extend(deps['devDependencies'].items() if isinstance(deps['devDependencies'], dict) else deps['devDependencies'])
            elif isinstance(deps, list):
                all_deps = deps
            else:
                continue
            
            for dep in all_deps:
                if isinstance(dep, tuple):
                    name, version = dep
                elif isinstance(dep, dict):
                    name = dep.get('name', dep.get('groupId', '') + ':' + dep.get('artifactId', ''))
                    version = dep.get('version', '')
                elif isinstance(dep, str):
                    name = dep.split('==')[0].split('>=')[0].strip()
                    version = ''
                else:
                    continue
                
                # Build component
                component = {
                    "type": "library",
                    "name": name,
                    "version": version if version else "unknown",
                    "purl": self._generate_package_purl(pm_type, name, version)
                }
                
                # Add license if available
                license_key = f"{pm}:{name}"
                if license_key in license_lookup:
                    license_id = license_lookup[license_key]
                    if license_id and license_id != 'Unknown':
                        component["licenses"] = [
                            {"license": {"id": license_id}}
                        ]
                
                # Add vulnerabilities reference
                if license_key in vuln_lookup:
                    component["vulnerabilities"] = [
                        {"ref": vuln.get('vulnerability_id', '')}
                        for vuln in vuln_lookup[license_key]
                    ]
                
                components.append(component)
        
        return components
    
    def _map_ecosystem_to_type(self, ecosystem: str) -> str:
        """Map ecosystem name to CycloneDX type.
        
        Args:
            ecosystem: Package manager/ecosystem name
            
        Returns:
            CycloneDX type string
        """
        mapping = {
            'npm': 'npm',
            'yarn': 'npm',
            'pip': 'pypi',
            'poetry': 'pypi',
            'pipenv': 'pypi',
            'maven': 'maven',
            'gradle': 'maven',
            'go': 'golang',
            'cargo': 'cargo',
            'gem': 'gem',
            'nuget': 'nuget',
            'composer': 'composer'
        }
        return mapping.get(ecosystem.lower(), 'generic')
    
    def _generate_package_purl(self, pm_type: str, name: str, version: str) -> str:
        """Generate Package URL for a dependency.
        
        Args:
            pm_type: Package manager type
            name: Package name
            version: Package version
            
        Returns:
            purl string
        """
        version_str = f"@{version}" if version else ""
        return f"pkg:{pm_type}/{name}{version_str}"
    
    def _build_dependency_graph(self, dependencies: Dict) -> List[Dict]:
        """Build dependency graph for CycloneDX.
        
        Args:
            dependencies: Parsed dependencies
            
        Returns:
            List of dependency relationship dicts
        """
        # Simplified: just list all dependencies as direct dependencies of root
        graph = []
        
        for pm, deps in dependencies.items():
            if isinstance(deps, dict):
                all_deps = []
                if 'dependencies' in deps:
                    if isinstance(deps['dependencies'], dict):
                        all_deps.extend(deps['dependencies'].keys())
                if 'devDependencies' in deps:
                    if isinstance(deps['devDependencies'], dict):
                        all_deps.extend(deps['devDependencies'].keys())
            elif isinstance(deps, list):
                for dep in deps:
                    if isinstance(dep, dict):
                        all_deps.append(dep.get('name', ''))
                    elif isinstance(dep, str):
                        all_deps.append(dep.split('==')[0].split('>=')[0].strip())
            
            # Add to graph
            for dep_name in all_deps[:100]:  # Limit to avoid huge graphs
                if dep_name:
                    graph.append({
                        "ref": dep_name
                    })
        
        return graph if graph else None
    
    def _build_vulnerabilities_list(self, vulnerabilities: Dict) -> Optional[List[Dict]]:
        """Build vulnerabilities list for CycloneDX.
        
        Args:
            vulnerabilities: Vulnerability scan results
            
        Returns:
            List of vulnerability dicts or None
        """
        vuln_list = []
        
        for pm, vulns in vulnerabilities.items():
            for vuln in vulns:
                vuln_entry = {
                    "id": vuln.get('vulnerability_id', ''),
                    "source": {
                        "name": "OSV",
                        "url": "https://osv.dev"
                    },
                    "description": vuln.get('summary', ''),
                    "published": vuln.get('published', ''),
                    "updated": vuln.get('modified', '')
                }
                
                # Add severity rating
                severity = vuln.get('severity', 'UNKNOWN')
                cvss_score = vuln.get('cvss_score')
                if cvss_score:
                    vuln_entry["ratings"] = [
                        {
                            "source": {"name": "OSV"},
                            "score": cvss_score,
                            "severity": severity.lower(),
                            "method": "CVSSv3"
                        }
                    ]
                
                # Add affected versions
                affected = vuln.get('affected_versions', [])
                if affected:
                    vuln_entry["affects"] = [
                        {
                            "ref": vuln.get('package', ''),
                            "versions": [{"version": v} for v in affected[:5]]
                        }
                    ]
                
                # Add references
                refs = vuln.get('references', [])
                if refs:
                    vuln_entry["references"] = [{"url": ref} for ref in refs]
                
                vuln_list.append(vuln_entry)
        
        return vuln_list if vuln_list else None
    
    def export_spdx(self,
                   repo_data: Dict,
                   dependencies: Dict,
                   licenses: Dict,
                   output_path: str) -> str:
        """Export SBOM in SPDX format.
        
        Args:
            repo_data: Repository metadata
            dependencies: Parsed dependencies
            licenses: License information
            output_path: Path to save SBOM file
            
        Returns:
            Path to generated SBOM file
        """
        # Build SPDX document
        spdx = {
            "spdxVersion": "SPDX-2.3",
            "dataLicense": "CC0-1.0",
            "SPDXID": "SPDXRef-DOCUMENT",
            "name": f"{repo_data.get('name', 'Unknown')} SBOM",
            "documentNamespace": f"https://sbom.reposcan.io/{repo_data.get('name', 'unknown')}/{uuid.uuid4()}",
            "creationInfo": {
                "created": datetime.now().isoformat() + "Z",
                "creators": [
                    "Tool: RepoScope-1.0.0"
                ]
            },
            "packages": self._build_spdx_packages(repo_data, dependencies, licenses),
            "relationships": self._build_spdx_relationships(dependencies)
        }
        
        # Write to file
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(spdx, f, indent=2)
        
        return str(output_file)
    
    def _build_spdx_packages(self, 
                            repo_data: Dict,
                            dependencies: Dict,
                            licenses: Dict) -> List[Dict]:
        """Build packages list for SPDX.
        
        Args:
            repo_data: Repository data
            dependencies: Parsed dependencies
            licenses: License information
            
        Returns:
            List of SPDX package dicts
        """
        packages = []
        
        # Root package
        root_license = licenses.get('repository_license', {})
        packages.append({
            "SPDXID": "SPDXRef-Package-Root",
            "name": repo_data.get('name', 'Unknown'),
            "versionInfo": "1.0.0",
            "downloadLocation": repo_data.get('url', 'NOASSERTION'),
            "filesAnalyzed": False,
            "licenseConcluded": root_license.get('license', 'NOASSERTION'),
            "licenseDeclared": root_license.get('license', 'NOASSERTION'),
            "copyrightText": "NOASSERTION"
        })
        
        # Build license lookup
        license_lookup = {}
        if 'dependency_licenses' in licenses:
            for pm, license_list in licenses['dependency_licenses'].items():
                for lic in license_list:
                    package_name = lic.get('package', '')
                    license_lookup[package_name] = lic.get('license', 'NOASSERTION')
        
        # Dependencies
        pkg_id = 1
        for pm, deps in dependencies.items():
            if isinstance(deps, dict):
                all_deps = []
                if 'dependencies' in deps:
                    items = deps['dependencies'].items() if isinstance(deps['dependencies'], dict) else deps['dependencies']
                    all_deps.extend(items)
            elif isinstance(deps, list):
                all_deps = deps
            else:
                continue
            
            for dep in all_deps[:100]:  # Limit
                if isinstance(dep, tuple):
                    name, version = dep
                elif isinstance(dep, dict):
                    name = dep.get('name', '')
                    version = dep.get('version', '')
                elif isinstance(dep, str):
                    name = dep.split('==')[0].split('>=')[0].strip()
                    version = ''
                else:
                    continue
                
                packages.append({
                    "SPDXID": f"SPDXRef-Package-{pkg_id}",
                    "name": name,
                    "versionInfo": version if version else "unknown",
                    "downloadLocation": "NOASSERTION",
                    "filesAnalyzed": False,
                    "licenseConcluded": license_lookup.get(name, 'NOASSERTION'),
                    "licenseDeclared": license_lookup.get(name, 'NOASSERTION'),
                    "copyrightText": "NOASSERTION"
                })
                pkg_id += 1
        
        return packages
    
    def _build_spdx_relationships(self, dependencies: Dict) -> List[Dict]:
        """Build relationships for SPDX.
        
        Args:
            dependencies: Parsed dependencies
            
        Returns:
            List of SPDX relationship dicts
        """
        relationships = []
        
        # All packages are dependencies of root
        pkg_id = 1
        for pm, deps in dependencies.items():
            count = 0
            if isinstance(deps, dict):
                count = len(deps.get('dependencies', {})) + len(deps.get('devDependencies', {}))
            elif isinstance(deps, list):
                count = len(deps)
            
            for i in range(min(count, 100)):
                relationships.append({
                    "spdxElementId": "SPDXRef-Package-Root",
                    "relatedSpdxElement": f"SPDXRef-Package-{pkg_id}",
                    "relationshipType": "DEPENDS_ON"
                })
                pkg_id += 1
        
        return relationships
