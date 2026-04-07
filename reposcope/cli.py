"""Command-line interface for RepoScope"""

import click
import sys
from pathlib import Path
from datetime import datetime
from typing import List

from reposcope.scanner.repo_finder import RepoFinder
from reposcope.scanner.language_detector import LanguageDetector
from reposcope.scanner.dependency_parser import DependencyParser
from reposcope.scanner.tech_stack_analyzer import TechStackAnalyzer
from reposcope.scanner.metrics_calculator import MetricsCalculator

from reposcope.exporters.json_exporter import export_json
from reposcope.exporters.csv_exporter import export_csv
from reposcope.exporters.html_exporter import export_html


@click.group()
@click.version_option(version='0.1.0')
def cli():
    """RepoScope - Software Catalog Generator for Git Repositories"""
    pass


@cli.command()
@click.argument('path', type=click.Path(exists=True))
@click.option('--format', '-f', default='json', 
              help='Output format: json, csv, excel, html, or all')
@click.option('--output', '-o', help='Output file path (default: catalog.<format>)')
@click.option('--max-depth', '-d', default=5, help='Maximum directory depth to search')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
def scan(path: str, format: str, output: str, max_depth: int, verbose: bool):
    """
    Scan a directory for Git repositories and generate a software catalog.
    
    Examples:
    
        reposcope scan /path/to/repos
        
        reposcope scan . --format html --output dashboard.html
        
        reposcope scan ~/projects --format all
    """
    click.echo(f"🔍 RepoScope - Scanning repositories in: {path}")
    click.echo("")
    
    # Find repositories
    if verbose:
        click.echo("Finding repositories...")
    
    finder = RepoFinder(path, max_depth)
    repos = finder.find_repositories()
    
    if not repos:
        click.echo("❌ No Git repositories found.", err=True)
        sys.exit(1)
    
    click.echo(f"✓ Found {len(repos)} repositories")
    click.echo("")
    
    # Analyze each repository
    catalog_data = {
        'catalog_metadata': {
            'generated_at': datetime.now().isoformat(),
            'scanned_path': str(Path(path).resolve()),
            'total_repos': len(repos)
        },
        'repositories': []
    }
    
    with click.progressbar(repos, label='Analyzing repositories') as bar:
        for repo_info in bar:
            if verbose:
                click.echo(f"\nAnalyzing: {repo_info['name']}")
            
            repo_path = repo_info['path']
            
            # Language detection
            lang_detector = LanguageDetector(repo_path)
            languages = lang_detector.get_language_percentages()
            primary_language = lang_detector.get_primary_language()
            
            # Dependency parsing
            dep_parser = DependencyParser(repo_path)
            dependencies = dep_parser.parse_dependencies()
            
            # Tech stack analysis
            tech_analyzer = TechStackAnalyzer(repo_path, dependencies)
            tech_stack = tech_analyzer.analyze_tech_stack()
            
            # Metrics calculation
            metrics_calc = MetricsCalculator(repo_path)
            metrics = metrics_calc.calculate_metrics()
            
            # Documentation extraction
            docs = _find_documentation(repo_path)
            
            # Compile repository data
            repo_data = {
                'name': repo_info['name'],
                'path': repo_path,
                'description': _extract_description(repo_path),
                'languages': languages,
                'primary_language': primary_language,
                'dependencies': dependencies,
                'tech_stack': tech_stack,
                'metrics': metrics,
                'git_info': {
                    'has_git': repo_info.get('has_git', False),
                    'current_branch': repo_info.get('current_branch', ''),
                    'last_commit_date': repo_info.get('last_commit_date', ''),
                    'remote_url': repo_info.get('remote_url', '')
                },
                'documentation': docs
            }
            
            catalog_data['repositories'].append(repo_data)
    
    click.echo("")
    click.echo("✓ Analysis complete")
    click.echo("")
    
    # Export data
    formats = format.lower().split(',')
    if 'all' in formats:
        formats = ['json', 'csv', 'excel', 'html']
    
    for fmt in formats:
        fmt = fmt.strip()
        _export_catalog(catalog_data, fmt, output, path)
    
    click.echo("")
    click.echo("✨ Done!")


def _find_documentation(repo_path: str) -> dict:
    """Find common documentation files in the repository."""
    repo = Path(repo_path)
    doc_files = {
        'readme': None,
        'architecture': None,
        'contributing': None,
        'changelog': None,
        'license': None
    }
    
    # Check for README
    for readme in ['README.md', 'README.MD', 'readme.md', 'README', 'README.txt']:
        if (repo / readme).exists():
            doc_files['readme'] = readme
            break
    
    # Check for other docs
    doc_patterns = {
        'architecture': ['ARCHITECTURE.md', 'ARCHITECTURE.MD', 'docs/ARCHITECTURE.md'],
        'contributing': ['CONTRIBUTING.md', 'CONTRIBUTING.MD'],
        'changelog': ['CHANGELOG.md', 'CHANGELOG.MD', 'HISTORY.md'],
        'license': ['LICENSE', 'LICENSE.md', 'LICENSE.txt']
    }
    
    for doc_type, patterns in doc_patterns.items():
        for pattern in patterns:
            if (repo / pattern).exists():
                doc_files[doc_type] = pattern
                break
    
    return {k: v for k, v in doc_files.items() if v is not None}


def _extract_description(repo_path: str) -> str:
    """Extract repository description from README or package.json."""
    repo = Path(repo_path)
    
    # Try README first
    for readme in ['README.md', 'README.MD', 'readme.md']:
        readme_path = repo / readme
        if readme_path.exists():
            try:
                with open(readme_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    # Look for first non-empty line after title
                    for i, line in enumerate(lines):
                        if line.strip().startswith('#'):
                            # Look at next few lines for description
                            for j in range(i + 1, min(i + 5, len(lines))):
                                desc = lines[j].strip()
                                if desc and not desc.startswith('#'):
                                    return desc[:200]
            except:
                pass
    
    # Try package.json
    package_json = repo / 'package.json'
    if package_json.exists():
        try:
            import json
            with open(package_json, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if 'description' in data:
                    return data['description'][:200]
        except:
            pass
    
    return ''


def _export_catalog(catalog_data: dict, format: str, output: str, scan_path: str):
    """Export catalog in the specified format."""
    if not output:
        # Generate default output path
        output_dir = Path(scan_path).resolve()
        if format == 'json':
            output = output_dir / 'catalog.json'
        elif format == 'csv':
            output = output_dir / 'catalog.csv'
        elif format == 'excel':
            output = output_dir / 'catalog.xlsx'
        elif format == 'html':
            output = output_dir / 'catalog_dashboard.html'
        else:
            click.echo(f"⚠️  Unknown format: {format}", err=True)
            return
    
    try:
        if format == 'json':
            export_json(catalog_data, str(output))
        elif format == 'csv':
            export_csv(catalog_data, str(output))
        elif format == 'excel':
            export_csv(catalog_data, str(output))
        elif format == 'html':
            export_html(catalog_data, str(output))
    except Exception as e:
        click.echo(f"❌ Error exporting {format}: {e}", err=True)


@cli.command()
@click.argument('catalog_file', type=click.Path(exists=True))
@click.option('--port', '-p', default=8000, help='Port to run the server on')
def serve(catalog_file: str, port: int):
    """
    Start a web server to view the catalog (Coming in Phase 2).
    
    Example:
        reposcope serve catalog.json --port 8000
    """
    click.echo("🚧 Web server feature coming soon in Phase 2!")
    click.echo("💡 For now, use the HTML dashboard: reposcope scan <path> --format html")


def main():
    """Main entry point for the CLI."""
    cli()


if __name__ == '__main__':
    main()
