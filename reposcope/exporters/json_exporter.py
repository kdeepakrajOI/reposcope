"""JSON Exporter - Exports catalog data to JSON format"""

import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any


class JSONExporter:
    """Exports repository catalog to JSON format."""
    
    def __init__(self, catalog_data: Dict[str, Any]):
        """
        Initialize the JSON exporter.
        
        Args:
            catalog_data: Catalog data to export
        """
        self.catalog_data = catalog_data
    
    def export(self, output_path: str, indent: int = 2) -> None:
        """
        Export catalog data to JSON file.
        
        Args:
            output_path: Path to save the JSON file
            indent: JSON indentation (default: 2)
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(self.catalog_data, f, indent=indent, ensure_ascii=False, default=str)
        
        print(f"✓ JSON catalog exported to: {output_file}")
    
    def to_string(self, indent: int = 2) -> str:
        """
        Convert catalog data to JSON string.
        
        Args:
            indent: JSON indentation (default: 2)
            
        Returns:
            JSON string
        """
        return json.dumps(self.catalog_data, indent=indent, ensure_ascii=False, default=str)


def export_json(catalog_data: Dict[str, Any], output_path: str) -> None:
    """
    Convenience function to export catalog to JSON.
    
    Args:
        catalog_data: Catalog data to export
        output_path: Path to save the JSON file
    """
    exporter = JSONExporter(catalog_data)
    exporter.export(output_path)
