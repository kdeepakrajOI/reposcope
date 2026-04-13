"""Workspace Manager - SQLite-based persistence for scan results"""

import sqlite3
import json
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any


class WorkspaceManager:
    """Manages persistent storage of scan results using SQLite."""
    
    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize workspace manager.
        
        Args:
            db_path: Path to SQLite database. Defaults to ~/.reposcope/workspaces.db
        """
        if db_path is None:
            # Default to user's home directory
            home = Path.home()
            db_dir = home / '.reposcope'
            db_dir.mkdir(exist_ok=True)
            db_path = str(db_dir / 'workspaces.db')
        
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create scans table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                scan_type TEXT NOT NULL,
                target TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                catalog_data TEXT NOT NULL,
                is_latest INTEGER DEFAULT 0
            )
        ''')
        
        # Create index for fast lookup
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_created_at ON scans(created_at DESC)
        ''')
        
        conn.commit()
        conn.close()
    
    def save_scan(self, catalog_data: Dict[str, Any], name: Optional[str] = None) -> int:
        """
        Save a scan to database.
        
        Args:
            catalog_data: Catalog data dictionary
            name: Optional custom name for the scan
            
        Returns:
            Scan ID
        """
        metadata = catalog_data.get('catalog_metadata', {})
        scan_type = metadata.get('scan_type', 'unknown')
        target = metadata.get('local_path', metadata.get('github_org', metadata.get('github_user', 'unknown')))
        
        # Generate name if not provided
        if name is None:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            name = f"{scan_type.title()} - {target} ({timestamp})"
        
        created_at = metadata.get('scan_date', datetime.now().isoformat())
        updated_at = datetime.now().isoformat()
        
        # Serialize catalog data
        catalog_json = json.dumps(catalog_data)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Mark all scans as not latest
        cursor.execute('UPDATE scans SET is_latest = 0')
        
        # Insert new scan
        cursor.execute('''
            INSERT INTO scans (name, scan_type, target, created_at, updated_at, catalog_data, is_latest)
            VALUES (?, ?, ?, ?, ?, ?, 1)
        ''', (name, scan_type, target, created_at, updated_at, catalog_json))
        
        scan_id = cursor.lastrowid
        
        conn.commit()
        conn.close()
        
        return scan_id
    
    def get_scan(self, scan_id: int) -> Optional[Dict[str, Any]]:
        """
        Get a scan by ID.
        
        Args:
            scan_id: Scan ID
            
        Returns:
            Catalog data dictionary or None if not found
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT id, scan_type, created_at, catalog_data FROM scans WHERE id = ?', (scan_id,))
        row = cursor.fetchone()
        
        conn.close()
        
        if row:
            data = json.loads(row[3])
            data['scan_id'] = row[0]
            data['scan_type'] = row[1]
            data['scan_date'] = row[2]
            return data
        return None
    
    def get_latest_scan(self) -> Optional[Dict[str, Any]]:
        """
        Get the most recent scan.
        
        Returns:
            Catalog data dictionary with scan metadata, or None if no scans exist
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT id, scan_type, created_at, catalog_data FROM scans WHERE is_latest = 1 LIMIT 1')
        row = cursor.fetchone()
        
        conn.close()
        
        if row:
            data = json.loads(row[3])
            data['scan_id'] = row[0]
            data['scan_type'] = row[1]
            data['scan_date'] = row[2]
            return data
        return None
    
    def list_scans(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        List all scans.
        
        Args:
            limit: Maximum number of scans to return
            
        Returns:
            List of scan metadata dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, name, scan_type, target, created_at, updated_at, 
                   json_extract(catalog_data, '$.catalog_metadata.total_repos') as total_repos,
                   is_latest
            FROM scans
            ORDER BY created_at DESC
            LIMIT ?
        ''', (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        
        scans = []
        for row in rows:
            scans.append({
                'scan_id': row[0],
                'name': row[1],
                'scan_type': row[2],
                'target': row[3],
                'scan_date': row[4],
                'updated_at': row[5],
                'total_repositories': row[6] or 0,
                'is_latest': bool(row[7])
            })
        
        return scans
    
    def delete_scan(self, scan_id: int) -> bool:
        """
        Delete a scan.
        
        Args:
            scan_id: Scan ID
            
        Returns:
            True if deleted, False if not found
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM scans WHERE id = ?', (scan_id,))
        deleted = cursor.rowcount > 0
        
        conn.commit()
        conn.close()
        
        return deleted
    
    def clear_history(self, keep_latest: bool = True) -> int:
        """
        Clear scan history.
        
        Args:
            keep_latest: If True, keeps the latest scan
            
        Returns:
            Number of scans deleted
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if keep_latest:
            cursor.execute('DELETE FROM scans WHERE is_latest = 0')
        else:
            cursor.execute('DELETE FROM scans')
        
        deleted = cursor.rowcount
        
        conn.commit()
        conn.close()
        
        return deleted
    
    def update_scan_name(self, scan_id: int, new_name: str) -> bool:
        """
        Update scan name.
        
        Args:
            scan_id: Scan ID
            new_name: New name
            
        Returns:
            True if updated, False if not found
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE scans 
            SET name = ?, updated_at = ?
            WHERE id = ?
        ''', (new_name, datetime.now().isoformat(), scan_id))
        
        updated = cursor.rowcount > 0
        
        conn.commit()
        conn.close()
        
        return updated
    
    def export_scan(self, scan_id: int, output_path: str) -> bool:
        """
        Export scan to JSON file.
        
        Args:
            scan_id: Scan ID
            output_path: Output file path
            
        Returns:
            True if exported, False if not found
        """
        scan_data = self.get_scan(scan_id)
        
        if scan_data:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(scan_data, f, indent=2)
            return True
        
        return False
    
    def import_scan(self, input_path: str, name: Optional[str] = None) -> Optional[int]:
        """
        Import scan from JSON file.
        
        Args:
            input_path: Input file path
            name: Optional custom name
            
        Returns:
            Scan ID if imported, None if failed
        """
        try:
            with open(input_path, 'r', encoding='utf-8') as f:
                catalog_data = json.load(f)
            
            return self.save_scan(catalog_data, name)
        except Exception:
            return None
    
    def get_database_size(self) -> int:
        """
        Get database file size in bytes.
        
        Returns:
            Database size in bytes
        """
        return Path(self.db_path).stat().st_size if Path(self.db_path).exists() else 0
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get database statistics.
        
        Returns:
            Statistics dictionary
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM scans')
        total_scans = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(DISTINCT target) FROM scans')
        unique_targets = cursor.fetchone()[0]
        
        cursor.execute('SELECT MIN(created_at), MAX(created_at) FROM scans')
        date_range = cursor.fetchone()
        
        conn.close()
        
        return {
            'total_scans': total_scans,
            'unique_targets': unique_targets,
            'oldest_scan': date_range[0],
            'newest_scan': date_range[1],
            'database_size_mb': self.get_database_size() / (1024 * 1024)
        }
