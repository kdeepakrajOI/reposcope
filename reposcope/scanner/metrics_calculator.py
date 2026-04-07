"""Metrics Calculator - Calculates repository statistics"""

import os
from pathlib import Path
from typing import Dict
from .language_detector import SKIP_DIRS


class MetricsCalculator:
    """Calculates various metrics for a repository."""
    
    def __init__(self, repo_path: str):
        """
        Initialize the metrics calculator.
        
        Args:
            repo_path: Path to the repository
        """
        self.repo_path = Path(repo_path)
    
    def calculate_metrics(self) -> Dict:
        """
        Calculate all metrics for the repository.
        
        Returns:
            Dictionary with various metrics
        """
        total_files = 0
        total_lines = 0
        total_size = 0
        file_types = {}
        
        for root, dirs, files in os.walk(self.repo_path):
            # Skip directories we don't want to scan
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            
            for file in files:
                file_path = Path(root) / file
                total_files += 1
                
                try:
                    # Get file size
                    file_size = file_path.stat().st_size
                    total_size += file_size
                    
                    # Count lines for text files
                    if self._is_text_file(file_path):
                        lines = self._count_lines(file_path)
                        total_lines += lines
                    
                    # Track file type
                    ext = file_path.suffix.lower() or 'no-extension'
                    file_types[ext] = file_types.get(ext, 0) + 1
                    
                except:
                    pass
        
        return {
            'total_files': total_files,
            'total_lines': total_lines,
            'total_size_bytes': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'file_types': file_types,
        }
    
    def _is_text_file(self, file_path: Path) -> bool:
        """
        Check if a file is likely a text file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            True if the file is a text file
        """
        text_extensions = {
            '.py', '.js', '.jsx', '.ts', '.tsx', '.java', '.c', '.cpp', '.cs',
            '.go', '.rs', '.php', '.rb', '.swift', '.kt', '.scala', '.r',
            '.sh', '.bash', '.ps1', '.html', '.css', '.scss', '.sass',
            '.md', '.txt', '.json', '.yaml', '.yml', '.xml', '.toml', '.sql',
            '.h', '.hpp', '.cc', '.cxx'
        }
        
        return file_path.suffix.lower() in text_extensions
    
    def _count_lines(self, file_path: Path) -> int:
        """
        Count lines in a file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            Number of lines
        """
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                return sum(1 for line in f)
        except:
            return 0


def calculate_metrics(repo_path: str) -> Dict:
    """
    Convenience function to calculate repository metrics.
    
    Args:
        repo_path: Path to the repository
        
    Returns:
        Dictionary with metrics
    """
    calculator = MetricsCalculator(repo_path)
    return calculator.calculate_metrics()
