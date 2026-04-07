"""HTML Exporter - Exports catalog data to interactive HTML dashboard"""

import json
from pathlib import Path
from typing import Dict, Any, List
from jinja2 import Template
from datetime import datetime


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>RepoScope - Software Catalog</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: #f5f7fa;
            color: #333;
            padding: 20px;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
        }
        
        header {
            background: linear-gradient(135deg, #1b3a5c 0%, #29629a 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 30px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        
        h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        
        .subtitle {
            opacity: 0.9;
            font-size: 1.1em;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .stat-card {
            background: white;
            padding: 25px;
            border-radius: 10px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            border-left: 4px solid #29629a;
        }
        
        .stat-value {
            font-size: 2.5em;
            font-weight: bold;
            color: #1b3a5c;
            margin-bottom: 5px;
        }
        
        .stat-label {
            color: #666;
            font-size: 1em;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        
        .charts-section {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .chart-card {
            background: white;
            padding: 25px;
            border-radius: 10px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        
        .chart-title {
            font-size: 1.3em;
            margin-bottom: 20px;
            color: #1b3a5c;
            font-weight: 600;
        }
        
        .table-container {
            background: white;
            padding: 25px;
            border-radius: 10px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            overflow-x: auto;
        }
        
        table {
            width: 100%;
            border-collapse: collapse;
        }
        
        th {
            background: #1b3a5c;
            color: white;
            padding: 15px;
            text-align: left;
            font-weight: 600;
        }
        
        td {
            padding: 12px 15px;
            border-bottom: 1px solid #eee;
        }
        
        tr:hover {
            background: #f8f9fa;
        }
        
        .tag {
            display: inline-block;
            padding: 4px 10px;
            margin: 2px;
            background: #5dade2;
            color: white;
            border-radius: 4px;
            font-size: 0.85em;
        }
        
        .search-box {
            width: 100%;
            padding: 12px 20px;
            margin-bottom: 20px;
            border: 2px solid #ddd;
            border-radius: 8px;
            font-size: 1em;
        }
        
        .search-box:focus {
            outline: none;
            border-color: #29629a;
        }
        
        .footer {
            text-align: center;
            margin-top: 40px;
            padding: 20px;
            color: #666;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🔍 RepoScope</h1>
            <div class="subtitle">Software Catalog Dashboard</div>
            <div class="subtitle">Generated: {{ generated_at }}</div>
        </header>
        
        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-value">{{ total_repos }}</div>
                <div class="stat-label">Repositories</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{ total_languages }}</div>
                <div class="stat-label">Languages</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{ total_lines|format_number }}</div>
                <div class="stat-label">Lines of Code</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{ total_size_mb }} MB</div>
                <div class="stat-label">Total Size</div>
            </div>
        </div>
        
        <div class="charts-section">
            <div class="chart-card">
                <div class="chart-title">Languages Distribution</div>
                <canvas id="languagesChart"></canvas>
            </div>
            <div class="chart-card">
                <div class="chart-title">Top Technologies</div>
                <canvas id="techChart"></canvas>
            </div>
        </div>
        
        <div class="table-container">
            <h2 class="chart-title">Repository Details</h2>
            <input type="text" class="search-box" id="searchBox" placeholder="Search repositories..." onkeyup="filterTable()">
            <table id="repoTable">
                <thead>
                    <tr>
                        <th>Name</th>
                        <th>Primary Language</th>
                        <th>Lines</th>
                        <th>Files</th>
                        <th>Tech Stack</th>
                    </tr>
                </thead>
                <tbody>
                    {% for repo in repositories %}
                    <tr>
                        <td><strong>{{ repo.name }}</strong></td>
                        <td>{{ repo.primary_language }}</td>
                        <td>{{ repo.total_lines|format_number }}</td>
                        <td>{{ repo.total_files }}</td>
                        <td>
                            {% for tech in repo.tech_stack[:5] %}
                            <span class="tag">{{ tech }}</span>
                            {% endfor %}
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
        
        <div class="footer">
            <p>Generated by RepoScope - Software Catalog Generator</p>
        </div>
    </div>
    
    <script>
        // Chart data
        const languageData = {{ language_data|tojson }};
        const techData = {{ tech_data|tojson }};
        
        // Languages Chart
        new Chart(document.getElementById('languagesChart'), {
            type: 'doughnut',
            data: {
                labels: languageData.labels,
                datasets: [{
                    data: languageData.values,
                    backgroundColor: [
                        '#1b3a5c', '#29629a', '#3498db', '#5dade2', '#aed6f1',
                        '#e74c3c', '#f39c12', '#27ae60', '#8e44ad', '#34495e'
                    ]
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: 'right'
                    }
                }
            }
        });
        
        // Tech Stack Chart
        new Chart(document.getElementById('techChart'), {
            type: 'bar',
            data: {
                labels: techData.labels,
                datasets: [{
                    label: 'Number of Repositories',
                    data: techData.values,
                    backgroundColor: '#29629a'
                }]
            },
            options: {
                responsive: true,
                indexAxis: 'y',
                plugins: {
                    legend: {
                        display: false
                    }
                }
            }
        });
        
        // Search functionality
        function filterTable() {
            const input = document.getElementById('searchBox');
            const filter = input.value.toUpperCase();
            const table = document.getElementById('repoTable');
            const tr = table.getElementsByTagName('tr');
            
            for (let i = 1; i < tr.length; i++) {
                const td = tr[i].getElementsByTagName('td');
                let found = false;
                
                for (let j = 0; j < td.length; j++) {
                    if (td[j].textContent.toUpperCase().indexOf(filter) > -1) {
                        found = true;
                        break;
                    }
                }
                
                tr[i].style.display = found ? '' : 'none';
            }
        }
    </script>
</body>
</html>
"""


class HTMLExporter:
    """Exports repository catalog to interactive HTML dashboard."""
    
    def __init__(self, catalog_data: Dict[str, Any]):
        """
        Initialize the HTML exporter.
        
        Args:
            catalog_data: Catalog data to export
        """
        self.catalog_data = catalog_data
    
    def export(self, output_path: str) -> None:
        """
        Export catalog data to HTML dashboard.
        
        Args:
            output_path: Path to save the HTML file
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Prepare template data
        template_data = self._prepare_template_data()
        
        # Render template with custom filter
        from jinja2 import Environment
        env = Environment()
        env.filters['format_number'] = self._format_number
        template = env.from_string(HTML_TEMPLATE)
        html_content = template.render(**template_data)
        
        # Write to file
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"✓ HTML dashboard exported to: {output_file}")
    
    def _prepare_template_data(self) -> Dict[str, Any]:
        """Prepare data for the HTML template."""
        repos = self.catalog_data.get('repositories', [])
        metadata = self.catalog_data.get('catalog_metadata', {})
        
        # Basic stats
        total_repos = len(repos)
        total_lines = sum(repo.get('metrics', {}).get('total_lines', 0) for repo in repos)
        total_size_mb = round(sum(repo.get('metrics', {}).get('total_size_mb', 0) for repo in repos), 2)
        
        # Language distribution
        all_languages = {}
        for repo in repos:
            for lang, percentage in repo.get('languages', {}).items():
                lines = repo.get('metrics', {}).get('total_lines', 0) * (percentage / 100)
                all_languages[lang] = all_languages.get(lang, 0) + lines
        
        language_data = {
            'labels': list(all_languages.keys())[:10],
            'values': [round(v) for v in list(all_languages.values())[:10]]
        }
        
        # Tech stack distribution
        tech_counts = {}
        for repo in repos:
            for tech in repo.get('tech_stack', []):
                tech_counts[tech] = tech_counts.get(tech, 0) + 1
        
        sorted_tech = sorted(tech_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        tech_data = {
            'labels': [t[0] for t in sorted_tech],
            'values': [t[1] for t in sorted_tech]
        }
        
        # Prepare repository table data
        repo_table_data = []
        for repo in repos:
            repo_table_data.append({
                'name': repo.get('name', ''),
                'primary_language': repo.get('primary_language', 'Unknown'),
                'total_lines': repo.get('metrics', {}).get('total_lines', 0),
                'total_files': repo.get('metrics', {}).get('total_files', 0),
                'tech_stack': repo.get('tech_stack', [])
            })
        
        return {
            'generated_at': metadata.get('generated_at', datetime.now().isoformat()),
            'total_repos': total_repos,
            'total_languages': len(all_languages),
            'total_lines': total_lines,
            'total_size_mb': total_size_mb,
            'language_data': language_data,
            'tech_data': tech_data,
            'repositories': repo_table_data
        }
    
    @staticmethod
    def _format_number(value):
        """Format numbers with thousand separators."""
        try:
            return f"{int(value):,}"
        except:
            return value


def export_html(catalog_data: Dict[str, Any], output_path: str) -> None:
    """
    Convenience function to export catalog to HTML.
    
    Args:
        catalog_data: Catalog data to export
        output_path: Path to save the HTML file
    """
    exporter = HTMLExporter(catalog_data)
    exporter.export(output_path)
