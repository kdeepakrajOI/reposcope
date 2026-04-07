"""Language Detector - Identifies programming languages in a repository"""

import os
from pathlib import Path
from typing import Dict
from collections import defaultdict


# Language to file extensions mapping
LANGUAGE_EXTENSIONS = {
    'Python': ['.py', '.pyw', '.pyx'],
    'JavaScript': ['.js', '.jsx', '.mjs', '.cjs'],
    'TypeScript': ['.ts', '.tsx'],
    'Java': ['.java'],
    'C': ['.c', '.h'],
    'C++': ['.cpp', '.cc', '.cxx', '.hpp', '.hh', '.hxx'],
    'C#': ['.cs'],
    'Go': ['.go'],
    'Rust': ['.rs'],
    'PHP': ['.php'],
    'Ruby': ['.rb'],
    'Swift': ['.swift'],
    'Kotlin': ['.kt', '.kts'],
    'Scala': ['.scala'],
    'R': ['.r', '.R'],
    'Shell': ['.sh', '.bash', '.zsh'],
    'PowerShell': ['.ps1', '.psm1', '.psd1'],
    'HTML': ['.html', '.htm'],
    'CSS': ['.css', '.scss', '.sass', '.less'],
    'SQL': ['.sql'],
    'Markdown': ['.md', '.markdown'],
    'YAML': ['.yaml', '.yml'],
    'JSON': ['.json'],
    'XML': ['.xml'],
    'TOML': ['.toml'],
    'Dockerfile': ['Dockerfile'],
}

# Build reverse mapping: extension -> language
EXTENSION_TO_LANGUAGE = {}
for lang, exts in LANGUAGE_EXTENSIONS.items():
    for ext in exts:
        EXTENSION_TO_LANGUAGE[ext.lower()] = lang

# Directories to skip
SKIP_DIRS = {
    'node_modules', '.git', '__pycache__', 'venv', 'env', '.env',
    'build', 'dist', 'target', '.next', '.nuxt', 'coverage',
    '.pytest_cache', '.tox', 'vendor', 'bin', 'obj', 'packages'
}


class LanguageDetector:
    """Detects programming languages used in a repository."""
    
    def __init__(self, repo_path: str):
        """
        Initialize the language detector.
        
        Args:
            repo_path: Path to the repository
        """
        self.repo_path = Path(repo_path)
    
    def detect_languages(self) -> Dict[str, int]:
        """
        Detect all languages in the repository and count lines of code.
        
        Returns:
            Dictionary mapping language name to line count
        """
        language_lines = defaultdict(int)
        
        for file_path in self._get_code_files():
            language = self._detect_file_language(file_path)
            if language:
                lines = self._count_lines(file_path)
                language_lines[language] += lines
        
        return dict(language_lines)
    
    def get_language_percentages(self) -> Dict[str, float]:
        """
        Get language distribution as percentages.
        
        Returns:
            Dictionary mapping language name to percentage
        """
        language_lines = self.detect_languages()
        total_lines = sum(language_lines.values())
        
        if total_lines == 0:
            return {}
        
        return {
            lang: round((lines / total_lines) * 100, 2)
            for lang, lines in language_lines.items()
        }
    
    def get_primary_language(self) -> str:
        """
        Get the primary (most used) language in the repository.
        
        Returns:
            Name of the primary language, or 'Unknown'
        """
        language_lines = self.detect_languages()
        if not language_lines:
            return 'Unknown'
        
        return max(language_lines, key=language_lines.get)
    
    def _get_code_files(self):
        """
        Generator that yields all code files in the repository.
        
        Yields:
            Path to each code file
        """
        for root, dirs, files in os.walk(self.repo_path):
            # Skip directories we don't want to scan
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            
            for file in files:
                file_path = Path(root) / file
                yield file_path
    
    def _detect_file_language(self, file_path: Path) -> str:
        """
        Detect the language of a single file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            Language name or None
        """
        # Check by filename first (e.g., Dockerfile)
        if file_path.name in ['Dockerfile', 'Makefile', 'Rakefile', 'Gemfile']:
            filename_mapping = {
                'Dockerfile': 'Dockerfile',
                'Makefile': 'Makefile',
                'Rakefile': 'Ruby',
                'Gemfile': 'Ruby',
            }
            return filename_mapping.get(file_path.name)
        
        # Check by extension
        suffix = file_path.suffix.lower()
        return EXTENSION_TO_LANGUAGE.get(suffix)
    
    def _count_lines(self, file_path: Path) -> int:
        """
        Count lines of code in a file.
        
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


def detect_languages(repo_path: str) -> Dict[str, float]:
    """
    Convenience function to detect languages with percentages.
    
    Args:
        repo_path: Path to the repository
        
    Returns:
        Dictionary mapping language name to percentage
    """
    detector = LanguageDetector(repo_path)
    return detector.get_language_percentages()
