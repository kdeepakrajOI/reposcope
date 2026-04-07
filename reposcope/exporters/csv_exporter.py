"""CSV Exporter - Exports catalog data to CSV/Excel format"""

import pandas as pd
from pathlib import Path
from typing import Dict, Any, List


class CSVExporter:
    """Exports repository catalog to CSV/Excel format."""
    
    def __init__(self, catalog_data: Dict[str, Any]):
        """
        Initialize the CSV exporter.
        
        Args:
            catalog_data: Catalog data to export
        """
        self.catalog_data = catalog_data
    
    def export(self, output_path: str, format: str = 'auto') -> None:
        """
        Export catalog data to CSV or Excel file.
        
        Args:
            output_path: Path to save the file
            format: 'csv', 'excel', or 'auto' (detect from extension)
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Detect format from extension if auto
        if format == 'auto':
            if output_file.suffix.lower() in ['.xlsx', '.xls']:
                format = 'excel'
            else:
                format = 'csv'
        
        # Prepare data for export
        df = self._prepare_dataframe()
        
        # Export based on format
        if format == 'excel':
            self._export_excel(df, output_file)
        else:
            self._export_csv(df, output_file)
        
        print(f"✓ Catalog exported to: {output_file}")
    
    def _prepare_dataframe(self) -> pd.DataFrame:
        """
        Prepare a flattened DataFrame from catalog data.
        
        Returns:
            pandas DataFrame
        """
        repos = self.catalog_data.get('repositories', [])
        
        rows = []
        for repo in repos:
            row = {
                'Name': repo.get('name', ''),
                'Path': repo.get('path', ''),
                'Primary Language': repo.get('primary_language', ''),
                'Total Files': repo.get('metrics', {}).get('total_files', 0),
                'Total Lines': repo.get('metrics', {}).get('total_lines', 0),
                'Size (MB)': repo.get('metrics', {}).get('total_size_mb', 0),
            }
            
            # Add language percentages
            languages = repo.get('languages', {})
            for lang, percentage in sorted(languages.items(), key=lambda x: x[1], reverse=True)[:3]:
                col_name = f'Language {len([k for k in row.keys() if k.startswith("Language")])}'
                row[col_name] = f'{lang} ({percentage}%)'
            
            # Add tech stack
            tech_stack = repo.get('tech_stack', [])
            row['Tech Stack'] = ', '.join(tech_stack[:5]) if tech_stack else ''
            
            # Add dependency info
            dependencies = repo.get('dependencies', {})
            dep_counts = []
            for pkg_manager, deps in dependencies.items():
                count = deps.get('total_count', 0)
                if count > 0:
                    dep_counts.append(f'{pkg_manager}({count})')
            row['Dependencies'] = ', '.join(dep_counts)
            
            # Git info
            git_info = repo.get('git_info', {})
            row['Current Branch'] = git_info.get('current_branch', '')
            row['Last Commit'] = git_info.get('last_commit_date', '')
            
            rows.append(row)
        
        return pd.DataFrame(rows)
    
    def _export_csv(self, df: pd.DataFrame, output_file: Path) -> None:
        """Export to CSV format."""
        df.to_csv(output_file, index=False, encoding='utf-8')
    
    def _export_excel(self, df: pd.DataFrame, output_file: Path) -> None:
        """Export to Excel format with formatting."""
        with pd.ExcelWriter(output_file, engine='xlsxwriter') as writer:
            df.to_excel(writer, index=False, sheet_name='Repository Catalog')
            
            # Get workbook and worksheet
            workbook = writer.book
            worksheet = writer.sheets['Repository Catalog']
            
            # Add formats
            header_format = workbook.add_format({
                'bold': True,
                'bg_color': '#1b3a5c',
                'font_color': 'white',
                'border': 1
            })
            
            # Format header row
            for col_num, value in enumerate(df.columns.values):
                worksheet.write(0, col_num, value, header_format)
            
            # Auto-adjust column widths
            for i, col in enumerate(df.columns):
                max_length = max(
                    df[col].astype(str).apply(len).max(),
                    len(col)
                ) + 2
                worksheet.set_column(i, i, min(max_length, 50))


def export_csv(catalog_data: Dict[str, Any], output_path: str) -> None:
    """
    Convenience function to export catalog to CSV/Excel.
    
    Args:
        catalog_data: Catalog data to export
        output_path: Path to save the file
    """
    exporter = CSVExporter(catalog_data)
    exporter.export(output_path)
