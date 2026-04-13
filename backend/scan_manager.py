"""
Scan Manager - Handles background scanning with progress tracking and control
"""
from typing import Dict, Any, Optional
from threading import Lock, Event
import time
from datetime import datetime
import json
from pathlib import Path

class ScanManager:
    def __init__(self):
        self.scans: Dict[str, Dict[str, Any]] = {}
        self.lock = Lock()
        self.state_file = Path.home() / ".reposcope" / "active_scans.json"
        self.state_file.parent.mkdir(exist_ok=True)
        self._load_state()
    
    def _save_state(self):
        """Save scan state to disk"""
        try:
            # Remove threading objects before saving
            save_data = {}
            for scan_id, scan_data in self.scans.items():
                save_data[scan_id] = {k: v for k, v in scan_data.items() 
                                     if k not in ['pause_event', 'cancel_event']}
            
            with open(self.state_file, 'w') as f:
                json.dump(save_data, f)
        except Exception as e:
            print(f"Error saving scan state: {e}")
    
    def _load_state(self):
        """Load scan state from disk"""
        try:
            if self.state_file.exists():
                with open(self.state_file, 'r') as f:
                    saved_scans = json.load(f)
                
                # Restore scans and recreate threading objects
                for scan_id, scan_data in saved_scans.items():
                    self.scans[scan_id] = scan_data
                    self.scans[scan_id]['pause_event'] = Event()
                    self.scans[scan_id]['cancel_event'] = Event()
                    
                    # Set pause event based on status
                    if scan_data.get('status') != 'paused':
                        self.scans[scan_id]['pause_event'].set()
        except Exception as e:
            print(f"Error loading scan state: {e}")
    
    def create_scan(self, scan_id: str, total_repos: int) -> None:
        """Initialize a new scan"""
        with self.lock:
            self.scans[scan_id] = {
                'status': 'running',
                'progress': 0,
                'total': total_repos,
                'current_repo': '',
                'start_time': datetime.now().isoformat(),
                'message': 'Starting scan...',
                'pause_event': Event(),
                'cancel_event': Event(),
                'results': []
            }
            # Set pause event to allow running by default
            self.scans[scan_id]['pause_event'].set()
            self._save_state()
    
    def set_total(self, scan_id: str, total: int) -> None:
        """Update the total repo count after discovery"""
        with self.lock:
            if scan_id in self.scans:
                self.scans[scan_id]['total'] = total
                self._save_state()
    
    def update_progress(self, scan_id: str, progress: int, current_repo: str, message: str) -> bool:
        """Update scan progress. Returns False if scan should be cancelled."""
        with self.lock:
            if scan_id not in self.scans:
                return False
            
            scan = self.scans[scan_id]
            
            # Check if cancelled
            if scan['cancel_event'].is_set():
                scan['status'] = 'cancelled'
                scan['message'] = 'Scan cancelled by user'
                return False
            
            # Check if paused
            if not scan['pause_event'].is_set():
                scan['status'] = 'paused'
                scan['message'] = 'Scan paused'
            else:
                scan['status'] = 'running'
                scan['message'] = message
            
            scan['progress'] = progress
            scan['current_repo'] = current_repo
            self._save_state()
            
            return True
    
    def wait_if_paused(self, scan_id: str) -> bool:
        """Wait if scan is paused. Returns False if cancelled."""
        if scan_id not in self.scans:
            return False
        
        scan = self.scans[scan_id]
        
        # Check if cancelled before waiting
        if scan['cancel_event'].is_set():
            return False
        
        # Wait until pause is released (or cancelled)
        scan['pause_event'].wait()
        
        # Check if cancelled after waking up
        if scan['cancel_event'].is_set():
            return False
        
        return True
    
    def complete_scan(self, scan_id: str, results: Any) -> None:
        """Mark scan as complete"""
        with self.lock:
            if scan_id in self.scans:
                self.scans[scan_id]['status'] = 'completed'
                self.scans[scan_id]['progress'] = self.scans[scan_id]['total']
                self.scans[scan_id]['message'] = 'Scan completed successfully'
                self.scans[scan_id]['results'] = results
                self.scans[scan_id]['end_time'] = datetime.now().isoformat()
                self._save_state()
    
    def fail_scan(self, scan_id: str, error: str) -> None:
        """Mark scan as failed"""
        with self.lock:
            if scan_id in self.scans:
                self.scans[scan_id]['status'] = 'failed'
                self.scans[scan_id]['message'] = f'Error: {error}'
                self.scans[scan_id]['end_time'] = datetime.now().isoformat()
                self._save_state()
    
    def pause_scan(self, scan_id: str) -> bool:
        """Pause a running scan"""
        with self.lock:
            if scan_id in self.scans and self.scans[scan_id]['status'] == 'running':
                self.scans[scan_id]['pause_event'].clear()
                self.scans[scan_id]['status'] = 'paused'
                self.scans[scan_id]['message'] = 'Scan paused by user'
                self._save_state()
                return True
            return False
    
    def resume_scan(self, scan_id: str) -> bool:
        """Resume a paused scan"""
        with self.lock:
            if scan_id in self.scans and self.scans[scan_id]['status'] == 'paused':
                self.scans[scan_id]['pause_event'].set()
                self.scans[scan_id]['status'] = 'running'
                self.scans[scan_id]['message'] = 'Scan resumed'
                self._save_state()
                return True
            return False
    
    def cancel_scan(self, scan_id: str) -> bool:
        """Cancel a running or paused scan"""
        with self.lock:
            if scan_id in self.scans:
                scan = self.scans[scan_id]
                if scan['status'] in ['running', 'paused']:
                    scan['cancel_event'].set()
                    scan['pause_event'].set()  # Release if paused
                    scan['status'] = 'cancelled'
                    scan['message'] = 'Scan cancelled by user'
                    scan['end_time'] = datetime.now().isoformat()
                    self._save_state()
                    return True
            return False
    
    def get_scan_status(self, scan_id: str) -> Optional[Dict[str, Any]]:
        """Get current scan status"""
        with self.lock:
            if scan_id in self.scans:
                scan = self.scans[scan_id].copy()
                # Remove threading objects from response
                scan.pop('pause_event', None)
                scan.pop('cancel_event', None)
                return scan
            return None
    
    def delete_scan(self, scan_id: str) -> bool:
        """Delete scan data"""
        with self.lock:
            if scan_id in self.scans:
                del self.scans[scan_id]
                self._save_state()
                return True
            return False
    
    def cleanup_old_scans(self):
        """Remove completed/failed/cancelled scans older than 1 hour"""
        with self.lock:
            current_time = datetime.now()
            to_delete = []
            
            for scan_id, scan in self.scans.items():
                if scan['status'] in ['completed', 'failed', 'cancelled']:
                    end_time = datetime.fromisoformat(scan.get('end_time', scan['start_time']))
                    if (current_time - end_time).total_seconds() > 3600:  # 1 hour
                        to_delete.append(scan_id)
            
            for scan_id in to_delete:
                del self.scans[scan_id]
            
            if to_delete:
                self._save_state()

# Global scan manager instance
scan_manager = ScanManager()
