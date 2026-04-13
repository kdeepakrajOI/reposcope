'use client';

import { useState, useEffect, useCallback } from 'react';

interface DirEntry {
  name: string;
  path: string;
  has_children: boolean;
}

interface BrowseResult {
  current: string;
  parent: string | null;
  directories: DirEntry[];
}

interface ScanProgress {
  status: string;
  progress: number;
  total: number;
  current_repo: string;
  message: string;
  start_time?: string;
}

export default function LocalScan() {
  const [path, setPath] = useState('');
  const [maxDepth, setMaxDepth] = useState(5);
  const [enableSecurity, setEnableSecurity] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [scanId, setScanId] = useState<string | null>(null);
  const [progress, setProgress] = useState<ScanProgress | null>(null);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState('');
  const [showBrowser, setShowBrowser] = useState(false);
  const [browseData, setBrowseData] = useState<BrowseResult | null>(null);
  const [browseLoading, setBrowseLoading] = useState(false);
  const [selectedFolder, setSelectedFolder] = useState('');

  // Load scan ID from sessionStorage on mount
  useEffect(() => {
    const savedScanId = sessionStorage.getItem('currentScanId');
    if (savedScanId) {
      setScanId(savedScanId);
      setScanning(true);
    }
  }, []);

  // Poll progress when scanning
  useEffect(() => {
    if (!scanId || !scanning) return;
    let stopped = false;

    const fetchProgress = async () => {
      try {
        const response = await fetch(`/api/scan/${scanId}/progress`);
        if (response.ok && !stopped) {
          const data = await response.json();
          setProgress(data);

          if (data.status === 'completed') {
            setScanning(false);
            setResult({ message: data.message });
            sessionStorage.removeItem('currentScanId');
          } else if (data.status === 'failed' || data.status === 'cancelled') {
            setScanning(false);
            setError(data.message || 'Scan failed');
            sessionStorage.removeItem('currentScanId');
          }
        }
      } catch (err) {
        console.error('Failed to fetch progress:', err);
      }
    };

    fetchProgress(); // Fetch immediately
    const interval = setInterval(fetchProgress, 1500);
    return () => { stopped = true; clearInterval(interval); };
  }, [scanId, scanning]);

  const handleScan = async () => {
    if (!path.trim()) {
      setError('Please enter a valid path');
      return;
    }

    setScanning(true);
    setError('');
    setResult(null);
    setProgress(null);

    try {
      const response = await fetch('/api/scan/local', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          path: path.trim(),
          max_depth: maxDepth,
          enable_security: enableSecurity,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Scan failed');
      }

      const data = await response.json();
      setScanId(data.scan_id);
      sessionStorage.setItem('currentScanId', data.scan_id);
      setProgress({
        status: 'running',
        progress: 0,
        total: data.total_repos || 0,
        current_repo: '',
        message: data.message,
      });
    } catch (err: any) {
      setError(err.message);
      setScanning(false);
    }
  };

  const handlePause = async () => {
    if (!scanId) return;
    try {
      await fetch(`/api/scan/${scanId}/pause`, { method: 'POST' });
    } catch (err) {
      console.error('Failed to pause:', err);
    }
  };

  const handleResume = async () => {
    if (!scanId) return;
    try {
      await fetch(`/api/scan/${scanId}/resume`, { method: 'POST' });
    } catch (err) {
      console.error('Failed to resume:', err);
    }
  };

  const browseTo = useCallback(async (dirPath: string | null) => {
    setBrowseLoading(true);
    try {
      const response = await fetch('/api/browse', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path: dirPath }),
      });
      if (response.ok) {
        const data = await response.json();
        setBrowseData(data);
        setSelectedFolder(data.current || '');
      }
    } catch (err) {
      console.error('Browse failed:', err);
    } finally {
      setBrowseLoading(false);
    }
  }, []);

  const openBrowser = () => {
    setShowBrowser(true);
    browseTo(path || null);
  };

  const selectFolder = () => {
    setPath(selectedFolder);
    setShowBrowser(false);
  };

  const handleCancel = async () => {
    if (!scanId) return;
    try {
      await fetch(`/api/scan/${scanId}/cancel`, { method: 'POST' });
      setScanning(false);
      setScanId(null);
      sessionStorage.removeItem('currentScanId');
    } catch (err) {
      console.error('Failed to cancel:', err);
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <div className="mb-8">
        <h1 className="text-4xl font-bold text-[#1b3a5c] mb-2">Scan Local Repositories</h1>
        <p className="text-gray-600">
          Analyze repositories on your local file system
        </p>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-8">
        <div className="space-y-6">
          {/* Path Input */}
          <div>
            <label htmlFor="path" className="block text-sm font-medium text-gray-700 mb-2">
              Directory Path <span className="text-red-500">*</span>
            </label>
            <div className="flex space-x-2">
              <input
                id="path"
                type="text"
                value={path}
                onChange={(e) => setPath(e.target.value)}
                placeholder="C:\Users\YourName\Projects or /home/user/projects"
                disabled={scanning}
                className="flex-1 px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-[#3498db] focus:border-transparent outline-none transition-all disabled:bg-gray-100 disabled:text-gray-500"
              />
              <button
                type="button"
                onClick={openBrowser}
                disabled={scanning}
                className="px-4 py-3 bg-[#29629a] text-white rounded-lg hover:bg-[#1b3a5c] transition-colors flex items-center space-x-2 whitespace-nowrap disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
                </svg>
                <span>Browse</span>
              </button>
            </div>
            <p className="mt-2 text-sm text-gray-500">
              Enter the full path or click Browse to select a directory
            </p>
          </div>

          {/* Max Depth */}
          <div>
            <label htmlFor="maxDepth" className="block text-sm font-medium text-gray-700 mb-2">
              Maximum Directory Depth
            </label>
            <input
              id="maxDepth"
              type="number"
              min="1"
              max="10"
              value={maxDepth}
              onChange={(e) => setMaxDepth(parseInt(e.target.value))}
              disabled={scanning}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-[#3498db] focus:border-transparent outline-none transition-all disabled:bg-gray-100 disabled:text-gray-500"
            />
            <p className="mt-2 text-sm text-gray-500">
              How deep to traverse subdirectories (1-10)
            </p>
          </div>

          {/* Security Scanning Toggle */}
          <div className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
            <div>
              <h3 className="text-sm font-medium text-gray-900">Enable Security Scanning</h3>
              <p className="text-sm text-gray-500">
                Scan for vulnerabilities and license compliance
              </p>
            </div>
            <button
              onClick={() => setEnableSecurity(!enableSecurity)}
              disabled={scanning}
              className={`
                relative inline-flex h-6 w-11 items-center rounded-full transition-colors disabled:opacity-50 disabled:cursor-not-allowed
                ${enableSecurity ? 'bg-[#3498db]' : 'bg-gray-300'}
              `}
            >
              <span
                className={`
                  inline-block h-4 w-4 transform rounded-full bg-white transition-transform
                  ${enableSecurity ? 'translate-x-6' : 'translate-x-1'}
                `}
              />
            </button>
          </div>

          {/* Scan Button / Progress */}
          {!scanning ? (
            <button
              onClick={handleScan}
              className="w-full py-4 rounded-lg font-semibold text-white bg-gradient-to-r from-[#1b3a5c] to-[#29629a] hover:shadow-lg transform hover:-translate-y-0.5 transition-all"
            >
              Start Scan
            </button>
          ) : (
            <div className="space-y-4">
              {/* Progress Bar */}
              <div className="bg-gray-100 rounded-lg p-6">
                <div className="flex justify-between items-center mb-2">
                  <span className="text-sm font-medium text-gray-700">
                    {progress?.status === 'paused' ? 'Paused' : progress && progress.progress === 0 && progress.total > 0 && !progress.current_repo ? 'Discovering repositories...' : progress && progress.progress === 0 && progress.total === 0 ? 'Discovering repositories...' : 'Scanning...'}
                  </span>
                  {progress && progress.progress > 0 && progress.total > 0 && (
                    <span className="text-sm font-semibold text-[#1b3a5c]">
                      {Math.round((progress.progress / progress.total) * 100)}%
                    </span>
                  )}
                </div>
                <div className="w-full bg-gray-200 rounded-full h-3 mb-3 overflow-hidden">
                  {progress && progress.progress > 0 && progress.total > 0 ? (
                    <div
                      className="bg-gradient-to-r from-[#1b3a5c] to-[#3498db] h-3 rounded-full transition-all duration-300"
                      style={{ width: `${(progress.progress / progress.total) * 100}%` }}
                    ></div>
                  ) : (
                    <div className="bg-gradient-to-r from-[#1b3a5c] to-[#3498db] h-3 rounded-full w-1/3 animate-indeterminate"></div>
                  )}
                </div>
                <div className="text-sm text-gray-600">
                  <div className="flex justify-between">
                    <span>
                      {progress && progress.progress > 0 && progress.total > 0
                        ? `Scanning repository ${(progress.progress || 0) + 1} of ${progress.total}`
                        : progress && progress.total > 0 && progress.progress === 0
                          ? `Discovered ${progress.total} repositories so far...`
                          : 'Searching for repositories...'}
                    </span>
                    <span className="font-medium text-[#1b3a5c]">{progress?.current_repo}</span>
                  </div>
                  <p className="mt-1 text-gray-500">{progress?.message}</p>
                </div>
              </div>

              {/* Control Buttons */}
              <div className="flex space-x-3">
                {progress?.status === 'paused' ? (
                  <button
                    onClick={handleResume}
                    className="flex-1 py-3 px-4 bg-green-500 text-white rounded-lg hover:bg-green-600 transition-colors font-medium flex items-center justify-center space-x-2"
                  >
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z" />
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    <span>Resume</span>
                  </button>
                ) : (
                  <button
                    onClick={handlePause}
                    className="flex-1 py-3 px-4 bg-yellow-500 text-white rounded-lg hover:bg-yellow-600 transition-colors font-medium flex items-center justify-center space-x-2"
                  >
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 9v6m4-6v6m7-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    <span>Pause</span>
                  </button>
                )}
                <button
                  onClick={handleCancel}
                  className="flex-1 py-3 px-4 bg-red-500 text-white rounded-lg hover:bg-red-600 transition-colors font-medium flex items-center justify-center space-x-2"
                >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                  <span>Cancel</span>
                </button>
              </div>
            </div>
          )}

          {/* Error Message */}
          {error && (
            <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
              <div className="flex items-center space-x-2">
                <svg className="w-5 h-5 text-red-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <span className="text-red-700 font-medium">{error}</span>
              </div>
            </div>
          )}

          {/* Success Message */}
          {result && !scanning && (
            <div className="p-6 bg-green-50 border border-green-200 rounded-lg">
              <div className="flex items-start space-x-3">
                <svg className="w-6 h-6 text-green-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <div>
                  <h3 className="text-lg font-semibold text-green-900">Scan Complete!</h3>
                  <p className="text-green-700 mt-1">{result.message}</p>
                  <div className="mt-4">
                    <a
                      href="/results"
                      className="inline-flex items-center px-4 py-2 bg-[#1b3a5c] text-white rounded-lg hover:bg-[#29629a] transition-colors"
                    >
                      View Results
                      <svg className="w-4 h-4 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                      </svg>
                    </a>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Folder Browser Modal */}
      {showBrowser && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-xl shadow-2xl w-full max-w-2xl max-h-[80vh] flex flex-col">
            {/* Header */}
            <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200">
              <h3 className="text-lg font-bold text-[#1b3a5c]">Select Folder</h3>
              <button onClick={() => setShowBrowser(false)} className="text-gray-400 hover:text-gray-600">
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>

            {/* Current Path */}
            <div className="px-6 py-3 bg-gray-50 border-b border-gray-200">
              <div className="flex items-center space-x-2">
                <svg className="w-4 h-4 text-gray-500 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
                </svg>
                <span className="text-sm font-mono text-gray-700 truncate">{selectedFolder || 'My Computer'}</span>
              </div>
            </div>

            {/* Navigation */}
            <div className="flex-1 overflow-y-auto min-h-0">
              {browseLoading ? (
                <div className="flex items-center justify-center py-12">
                  <svg className="animate-spin h-6 w-6 text-[#3498db]" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                  </svg>
                </div>
              ) : (
                <div className="divide-y divide-gray-100">
                  {/* Go Up */}
                  {browseData?.parent !== undefined && browseData.parent !== null && (
                    <button
                      onClick={() => browseTo(browseData.parent)}
                      className="w-full px-6 py-3 flex items-center space-x-3 hover:bg-blue-50 transition-colors text-left"
                    >
                      <svg className="w-5 h-5 text-[#29629a]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 17l-5-5m0 0l5-5m-5 5h12" />
                      </svg>
                      <span className="text-sm font-medium text-[#29629a]">..</span>
                    </button>
                  )}
                  {/* Directory List */}
                  {browseData?.directories.map((dir) => (
                    <button
                      key={dir.path}
                      onClick={() => browseTo(dir.path)}
                      className="w-full px-6 py-3 flex items-center space-x-3 hover:bg-gray-50 transition-colors text-left group"
                    >
                      <svg className="w-5 h-5 text-yellow-500 shrink-0" fill="currentColor" viewBox="0 0 20 20">
                        <path d="M2 6a2 2 0 012-2h5l2 2h5a2 2 0 012 2v6a2 2 0 01-2 2H4a2 2 0 01-2-2V6z" />
                      </svg>
                      <span className="text-sm text-gray-700 group-hover:text-[#1b3a5c] truncate">{dir.name}</span>
                      {dir.has_children && (
                        <svg className="w-4 h-4 text-gray-400 ml-auto shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                        </svg>
                      )}
                    </button>
                  ))}
                  {browseData?.directories.length === 0 && (
                    <div className="px-6 py-8 text-center text-gray-500 text-sm">No subdirectories found</div>
                  )}
                </div>
              )}
            </div>

            {/* Footer */}
            <div className="px-6 py-4 border-t border-gray-200 bg-gray-50 flex items-center justify-between rounded-b-xl">
              <span className="text-xs text-gray-500 truncate mr-4 max-w-[60%]">{selectedFolder}</span>
              <div className="flex space-x-3">
                <button
                  onClick={() => setShowBrowser(false)}
                  className="px-4 py-2 text-gray-700 border border-gray-300 rounded-lg hover:bg-gray-100 transition-colors text-sm"
                >
                  Cancel
                </button>
                <button
                  onClick={selectFolder}
                  disabled={!selectedFolder}
                  className="px-6 py-2 bg-[#1b3a5c] text-white rounded-lg hover:bg-[#29629a] transition-colors text-sm disabled:opacity-50"
                >
                  Select This Folder
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Info Panel */}
      <div className="mt-8 bg-blue-50 border border-blue-200 rounded-xl p-6">
        <div className="flex items-start space-x-3">
          <svg className="w-6 h-6 text-blue-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <div>
            <h3 className="font-semibold text-blue-900">What does this scan do?</h3>
            <ul className="mt-2 space-y-2 text-sm text-blue-700">
              <li className="flex items-start">
                <span className="mr-2">•</span>
                <span>Discovers all Git repositories in the specified directory</span>
              </li>
              <li className="flex items-start">
                <span className="mr-2">•</span>
                <span>Detects programming languages and tech stack</span>
              </li>
              <li className="flex items-start">
                <span className="mr-2">•</span>
                <span>Parses dependencies from package managers (npm, pip, maven, etc.)</span>
              </li>
              <li className="flex items-start">
                <span className="mr-2">•</span>
                <span>Calculates code metrics and repository statistics</span>
              </li>
              {enableSecurity && (
                <>
                  <li className="flex items-start">
                    <span className="mr-2">•</span>
                    <span>Scans for known vulnerabilities (when security scanning is enabled)</span>
                  </li>
                  <li className="flex items-start">
                    <span className="mr-2">•</span>
                    <span>Detects license information for compliance (when security scanning is enabled)</span>
                  </li>
                </>
              )}
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
