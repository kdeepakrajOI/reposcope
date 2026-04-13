'use client';

import { useState, useEffect } from 'react';

interface ScanProgress {
  status: string;
  progress: number;
  total: number;
  current_repo: string;
  message: string;
}

export default function GitHubScan() {
  const [scanType, setScanType] = useState<'user' | 'org' | 'repo'>('repo');
  const [target, setTarget] = useState('');
  const [token, setToken] = useState('');
  const [scanning, setScanning] = useState(false);
  const [scanId, setScanId] = useState<string | null>(null);
  const [progress, setProgress] = useState<ScanProgress | null>(null);
  const [error, setError] = useState('');
  const [result, setResult] = useState<{ message: string } | null>(null);

  // Restore in-progress scan on mount
  useEffect(() => {
    const saved = sessionStorage.getItem('githubScanId');
    if (saved) {
      setScanId(saved);
      setScanning(true);
    }
  }, []);

  // Poll progress
  useEffect(() => {
    if (!scanId || !scanning) return;
    let stopped = false;

    const poll = async () => {
      try {
        const res = await fetch(`/api/scan/${scanId}/progress`);
        if (res.ok && !stopped) {
          const data: ScanProgress = await res.json();
          setProgress(data);

          if (data.status === 'completed') {
            setScanning(false);
            setResult({ message: data.message || 'Scan complete' });
            sessionStorage.removeItem('githubScanId');
          } else if (data.status === 'failed' || data.status === 'cancelled') {
            setScanning(false);
            setError(data.message || 'Scan failed');
            sessionStorage.removeItem('githubScanId');
          }
        }
      } catch {
        // ignore transient fetch errors
      }
    };

    poll();
    const interval = setInterval(poll, 1500);
    return () => { stopped = true; clearInterval(interval); };
  }, [scanId, scanning]);

  const handleScan = async (e: React.FormEvent) => {
    e.preventDefault();
    setScanning(true);
    setError('');
    setResult(null);
    setProgress(null);

    try {
      const response = await fetch('/api/scan/github', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          scan_type: scanType,
          target,
          github_token: token || undefined,
        }),
      });

      if (!response.ok) {
        let detail = `HTTP ${response.status}`;
        try {
          const errBody = await response.json();
          detail = errBody.detail || detail;
        } catch {
          const text = await response.text();
          detail = text || detail;
        }
        throw new Error(detail);
      }

      const data = await response.json();
      setScanId(data.scan_id);
      sessionStorage.setItem('githubScanId', data.scan_id);
      setProgress({
        status: 'running',
        progress: 0,
        total: data.total_repos || 0,
        current_repo: '',
        message: data.message,
      });
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      setError(msg);
      setScanning(false);
    }
  };

  const handlePause = async () => {
    if (!scanId) return;
    try { await fetch(`/api/scan/${scanId}/pause`, { method: 'POST' }); } catch { /* */ }
  };

  const handleResume = async () => {
    if (!scanId) return;
    try { await fetch(`/api/scan/${scanId}/resume`, { method: 'POST' }); } catch { /* */ }
  };

  const handleCancel = async () => {
    if (!scanId) return;
    try {
      await fetch(`/api/scan/${scanId}/cancel`, { method: 'POST' });
      setScanning(false);
      setScanId(null);
      sessionStorage.removeItem('githubScanId');
    } catch { /* */ }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <div className="mb-8">
        <h1 className="text-4xl font-bold text-[#1b3a5c] mb-2">Scan GitHub Repositories</h1>
        <p className="text-gray-600">
          Connect to GitHub and scan users, organizations, or individual repositories
        </p>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-8">
        <form onSubmit={handleScan} className="space-y-6">
          {/* Scan Type Selection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-3">
              Scan Type
            </label>
            <div className="grid grid-cols-3 gap-4">
              <button
                type="button"
                onClick={() => setScanType('repo')}
                disabled={scanning}
                className={`p-4 rounded-lg border-2 transition-all disabled:opacity-50 disabled:cursor-not-allowed ${
                  scanType === 'repo'
                    ? 'border-[#1b3a5c] bg-[#f0f4f8]'
                    : 'border-gray-200 hover:border-gray-300'
                }`}
              >
                <div className="text-center">
                  <svg className="w-8 h-8 mx-auto mb-2 text-[#1b3a5c]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
                  </svg>
                  <div className="font-semibold text-gray-900">Repository</div>
                  <div className="text-xs text-gray-500 mt-1">owner/repo</div>
                </div>
              </button>

              <button
                type="button"
                onClick={() => setScanType('user')}
                disabled={scanning}
                className={`p-4 rounded-lg border-2 transition-all disabled:opacity-50 disabled:cursor-not-allowed ${
                  scanType === 'user'
                    ? 'border-[#1b3a5c] bg-[#f0f4f8]'
                    : 'border-gray-200 hover:border-gray-300'
                }`}
              >
                <div className="text-center">
                  <svg className="w-8 h-8 mx-auto mb-2 text-[#29629a]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                  </svg>
                  <div className="font-semibold text-gray-900">User</div>
                  <div className="text-xs text-gray-500 mt-1">username</div>
                </div>
              </button>

              <button
                type="button"
                onClick={() => setScanType('org')}
                disabled={scanning}
                className={`p-4 rounded-lg border-2 transition-all disabled:opacity-50 disabled:cursor-not-allowed ${
                  scanType === 'org'
                    ? 'border-[#1b3a5c] bg-[#f0f4f8]'
                    : 'border-gray-200 hover:border-gray-300'
                }`}
              >
                <div className="text-center">
                  <svg className="w-8 h-8 mx-auto mb-2 text-[#3498db]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
                  </svg>
                  <div className="font-semibold text-gray-900">Organization</div>
                  <div className="text-xs text-gray-500 mt-1">org-name</div>
                </div>
              </button>
            </div>
          </div>

          {/* Target Input */}
          <div>
            <label htmlFor="target" className="block text-sm font-medium text-gray-700 mb-2">
              {scanType === 'repo' ? 'Repository (owner/repo)' : scanType === 'user' ? 'Username' : 'Organization Name'}
            </label>
            <input
              id="target"
              type="text"
              value={target}
              onChange={(e) => setTarget(e.target.value)}
              placeholder={scanType === 'repo' ? 'facebook/react' : scanType === 'user' ? 'octocat' : 'github'}
              disabled={scanning}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-[#1b3a5c] focus:border-transparent disabled:bg-gray-100 disabled:text-gray-500"
              required
            />
          </div>

          {/* GitHub Token */}
          <div>
            <label htmlFor="token" className="block text-sm font-medium text-gray-700 mb-2">
              GitHub Personal Access Token (Optional)
            </label>
            <input
              id="token"
              type="password"
              value={token}
              onChange={(e) => setToken(e.target.value)}
              placeholder="ghp_xxxxxxxxxxxx"
              disabled={scanning}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-[#1b3a5c] focus:border-transparent disabled:bg-gray-100 disabled:text-gray-500"
            />
            <p className="mt-2 text-sm text-gray-500">
              Optional. Provides higher rate limits (5,000/hr vs 60/hr) and access to private repositories.
            </p>
          </div>

          {/* Submit / Progress */}
          {!scanning ? (
            <button
              type="submit"
              disabled={!target}
              className="w-full bg-gradient-to-r from-[#1b3a5c] to-[#29629a] text-white py-3 px-6 rounded-lg font-semibold hover:shadow-lg transform hover:-translate-y-0.5 transition-all disabled:bg-gray-400 disabled:cursor-not-allowed disabled:transform-none disabled:shadow-none disabled:from-gray-400 disabled:to-gray-400"
            >
              Start Scan
            </button>
          ) : (
            <div className="space-y-4">
              {/* Progress Bar */}
              <div className="bg-gray-100 rounded-lg p-6">
                <div className="flex justify-between items-center mb-2">
                  <span className="text-sm font-medium text-gray-700">
                    {progress?.status === 'paused' ? 'Paused' :
                     progress && progress.total > 0 && progress.progress > 0
                       ? 'Scanning...' : 'Discovering repositories...'}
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
                    <div className="bg-gradient-to-r from-[#1b3a5c] to-[#3498db] h-3 rounded-full w-1/3 animate-pulse"></div>
                  )}
                </div>
                <div className="text-sm text-gray-600">
                  <div className="flex justify-between">
                    <span>
                      {progress && progress.total > 0 && progress.progress > 0
                        ? `Scanning repository ${progress.progress + 1} of ${progress.total}`
                        : progress && progress.total > 0
                          ? `Found ${progress.total} repositories...`
                          : 'Connecting to GitHub...'}
                    </span>
                    {progress?.current_repo && (
                      <span className="font-medium text-[#1b3a5c] truncate ml-2 max-w-[250px]">{progress.current_repo}</span>
                    )}
                  </div>
                  {progress?.message && <p className="mt-1 text-gray-500">{progress.message}</p>}
                </div>
              </div>

              {/* Control Buttons */}
              <div className="flex space-x-3">
                {progress?.status === 'paused' ? (
                  <button
                    type="button"
                    onClick={handleResume}
                    className="flex-1 py-3 px-4 bg-green-500 text-white rounded-lg hover:bg-green-600 transition-colors font-medium flex items-center justify-center space-x-2"
                  >
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
                    <span>Resume</span>
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={handlePause}
                    className="flex-1 py-3 px-4 bg-yellow-500 text-white rounded-lg hover:bg-yellow-600 transition-colors font-medium flex items-center justify-center space-x-2"
                  >
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 9v6m4-6v6m7-3a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
                    <span>Pause</span>
                  </button>
                )}
                <button
                  type="button"
                  onClick={handleCancel}
                  className="flex-1 py-3 px-4 bg-red-500 text-white rounded-lg hover:bg-red-600 transition-colors font-medium flex items-center justify-center space-x-2"
                >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
                  <span>Cancel</span>
                </button>
              </div>
            </div>
          )}

          {/* Error Message */}
          {error && (
            <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
              <div className="flex items-start space-x-2">
                <svg className="w-5 h-5 text-red-500 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <span className="text-red-700">{error}</span>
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
                    <a href="/results" className="inline-flex items-center px-4 py-2 bg-[#1b3a5c] text-white rounded-lg hover:bg-[#29629a] transition-colors">
                      View Results
                      <svg className="w-4 h-4 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" /></svg>
                    </a>
                  </div>
                </div>
              </div>
            </div>
          )}
        </form>
      </div>

      {/* Info Section */}
      <div className="mt-8 bg-blue-50 border border-blue-200 rounded-lg p-6">
        <h3 className="font-semibold text-[#1b3a5c] mb-2">💡 Tips</h3>
        <ul className="text-sm text-gray-700 space-y-1">
          <li>• Repository format: owner/repo (e.g., facebook/react)</li>
          <li>• Token increases rate limits from 60 to 5,000 requests/hour</li>
          <li>• Organization scans may take longer depending on repo count</li>
          <li>• Results will appear in the Results and History sections</li>
        </ul>
      </div>
    </div>
  );
}
