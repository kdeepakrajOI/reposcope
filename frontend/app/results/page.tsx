'use client';

import { useEffect, useState, useMemo, Suspense } from 'react';
import Link from 'next/link';
import { useSearchParams } from 'next/navigation';
import {
  Chart as ChartJS,
  ArcElement,
  CategoryScale,
  LinearScale,
  BarElement,
  Tooltip,
  Legend,
} from 'chart.js';
import { Doughnut, Bar } from 'react-chartjs-2';

ChartJS.register(ArcElement, CategoryScale, LinearScale, BarElement, Tooltip, Legend);

interface Repository {
  name: string;
  path?: string;
  primary_language: string;
  languages: Record<string, number>;
  dependencies: Record<string, {
    dependencies?: Record<string, string>;
    devDependencies?: Record<string, string>;
    peerDependencies?: Record<string, string>;
    total_count?: number;
  }>;
  tech_stack?: string[];
  metrics?: {
    total_files?: number;
    total_lines?: number;
    total_size_mb?: number;
    file_types?: Record<string, number>;
  };
  git_info?: {
    has_git?: boolean;
    current_branch?: string;
    last_commit_date?: string;
  };
  security?: any;
}

interface ScanData {
  scan_id: number;
  scan_date: string;
  scan_type: string;
  repositories: Repository[];
}

function getDependencyCount(deps: Repository['dependencies']): number {
  if (!deps || Array.isArray(deps)) return Array.isArray(deps) ? deps.length : 0;
  let count = 0;
  for (const pm of Object.values(deps)) {
    count += pm.total_count || 0;
  }
  return count;
}

function LanguageBar({ languages }: { languages: Record<string, number> }) {
  const total = Object.values(languages).reduce((s, v) => s + v, 0);
  if (total === 0) return null;
  const sorted = Object.entries(languages).sort((a, b) => b[1] - a[1]);
  const colors = ['#1b3a5c', '#29629a', '#3498db', '#5dade2', '#aed6f1', '#d4e6f1', '#85929e', '#aab7b8'];
  return (
    <div>
      <div className="flex rounded-full h-3 overflow-hidden mb-2">
        {sorted.map(([lang, lines], i) => (
          <div
            key={lang}
            style={{ width: `${(lines / total) * 100}%`, backgroundColor: colors[i % colors.length] }}
            title={`${lang}: ${lines.toLocaleString()} lines (${((lines / total) * 100).toFixed(1)}%)`}
          />
        ))}
      </div>
      <div className="flex flex-wrap gap-2">
        {sorted.map(([lang, lines], i) => (
          <span key={lang} className="inline-flex items-center text-xs text-gray-600">
            <span className="w-2.5 h-2.5 rounded-full mr-1.5 shrink-0" style={{ backgroundColor: colors[i % colors.length] }} />
            {lang} <span className="ml-1 text-gray-400">{((lines / total) * 100).toFixed(1)}%</span>
          </span>
        ))}
      </div>
    </div>
  );
}

function DependencySection({ deps }: { deps: Repository['dependencies'] }) {
  if (!deps || typeof deps !== 'object' || Array.isArray(deps)) return <p className="text-sm text-gray-500">No dependencies detected</p>;

  return (
    <div className="space-y-3">
      {Object.entries(deps).map(([pm, data]) => {
        const allDeps = { ...data.dependencies, ...data.devDependencies };
        const devKeys = new Set(Object.keys(data.devDependencies || {}));
        return (
          <div key={pm}>
            <h5 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">{pm} ({data.total_count || Object.keys(allDeps).length} packages)</h5>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-1">
              {Object.entries(allDeps).map(([name, version]) => (
                <div key={name} className="flex items-center justify-between px-2 py-1 rounded text-xs hover:bg-gray-50">
                  <span className="font-medium text-gray-800 truncate mr-2">{name}</span>
                  <span className="flex items-center space-x-1 shrink-0">
                    <span className="text-gray-400 font-mono">{version}</span>
                    {devKeys.has(name) && <span className="text-[10px] px-1.5 py-0.5 bg-yellow-100 text-yellow-700 rounded">dev</span>}
                  </span>
                </div>
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}

export default function ResultsPage() {
  return (
    <Suspense fallback={
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="flex items-center justify-center h-64">
          <span className="text-lg text-gray-600">Loading results...</span>
        </div>
      </div>
    }>
      <Results />
    </Suspense>
  );
}

function Results() {
  const searchParams = useSearchParams();
  const scanIdParam = searchParams.get('scan_id');
  const [scanData, setScanData] = useState<ScanData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [expandedRepo, setExpandedRepo] = useState<number | null>(null);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    const fetchScan = async () => {
      try {
        const url = scanIdParam
          ? `/api/scans/${scanIdParam}`
          : '/api/scans/latest';
        const response = await fetch(url);
        if (!response.ok) {
          throw new Error('No scans found');
        }
        const data = await response.json();
        setScanData(data);
      } catch (err: any) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };
    fetchScan();
  }, [scanIdParam]);

  // All useMemo hooks MUST be called before any early returns (Rules of Hooks)
  const langAgg = useMemo(() => {
    if (!scanData) return [];
    const agg: Record<string, number> = {};
    scanData.repositories.forEach(repo => {
      Object.entries(repo.languages || {}).forEach(([lang, lines]) => {
        agg[lang] = (agg[lang] || 0) + lines;
      });
    });
    return Object.entries(agg).sort((a, b) => b[1] - a[1]).slice(0, 12);
  }, [scanData]);

  const techAgg = useMemo(() => {
    if (!scanData) return [];
    const agg: Record<string, number> = {};
    scanData.repositories.forEach(repo => {
      (repo.tech_stack || []).forEach(tech => {
        agg[tech] = (agg[tech] || 0) + 1;
      });
    });
    return Object.entries(agg).sort((a, b) => b[1] - a[1]).slice(0, 15);
  }, [scanData]);

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="flex items-center justify-center h-64">
          <div className="flex items-center space-x-3">
            <svg className="animate-spin h-8 w-8 text-[#3498db]" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
            </svg>
            <span className="text-lg text-gray-600">Loading results...</span>
          </div>
        </div>
      </div>
    );
  }

  if (error || !scanData) {
    return (
      <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="bg-yellow-50 border border-yellow-200 rounded-xl p-8 text-center">
          <svg className="w-16 h-16 text-yellow-500 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
          <h2 className="text-2xl font-bold text-gray-900 mb-2">No Scan Results Found</h2>
          <p className="text-gray-600 mb-6">Run a scan to see results here</p>
          <div className="flex justify-center space-x-4">
            <Link href="/local" className="px-6 py-3 bg-[#1b3a5c] text-white rounded-lg hover:bg-[#29629a] transition-colors">Scan Local</Link>
            <Link href="/github" className="px-6 py-3 bg-[#29629a] text-white rounded-lg hover:bg-[#3498db] transition-colors">Scan GitHub</Link>
          </div>
        </div>
      </div>
    );
  }

  const totalDeps = scanData.repositories.reduce((sum, repo) => sum + getDependencyCount(repo.dependencies), 0);
  const allLanguages = new Set(scanData.repositories.map(r => r.primary_language).filter(Boolean));
  const totalLines = scanData.repositories.reduce((sum, repo) => sum + (repo.metrics?.total_lines || 0), 0);
  const totalFiles = scanData.repositories.reduce((sum, repo) => sum + (repo.metrics?.total_files || 0), 0);
  const totalSize = scanData.repositories.reduce((sum, repo) => sum + (repo.metrics?.total_size_mb || 0), 0);

  const chartColors = ['#1b3a5c', '#29629a', '#3498db', '#5dade2', '#aed6f1', '#1a5276', '#2980b9', '#85c1e9', '#154360', '#1f618d', '#2471a3', '#5499c7'];

  const langChartData = {
    labels: langAgg.map(([l]) => l),
    datasets: [{
      data: langAgg.map(([, v]) => v),
      backgroundColor: chartColors,
      borderWidth: 2,
      borderColor: '#fff',
    }],
  };

  const techChartData = {
    labels: techAgg.map(([t]) => t),
    datasets: [{
      label: 'Repositories',
      data: techAgg.map(([, v]) => v),
      backgroundColor: '#29629a',
      borderRadius: 4,
    }],
  };

  const filteredRepos = searchQuery
    ? scanData.repositories.filter(r =>
        r.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        r.primary_language?.toLowerCase().includes(searchQuery.toLowerCase()) ||
        r.tech_stack?.some(t => t.toLowerCase().includes(searchQuery.toLowerCase()))
      )
    : scanData.repositories;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      {/* Header */}
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-4xl font-bold text-[#1b3a5c] mb-2">Scan Results</h1>
          <p className="text-gray-600">
            Scan #{scanData.scan_id} &bull; {new Date(scanData.scan_date).toLocaleString()} &bull; {scanData.scan_type}
          </p>
        </div>
        <Link href="/history" className="px-4 py-2 text-[#1b3a5c] border border-[#1b3a5c] rounded-lg hover:bg-[#1b3a5c] hover:text-white transition-colors">
          View All Scans
        </Link>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-2 md:grid-cols-6 gap-4 mb-8">
        {[
          { label: 'Repositories', value: scanData.repositories.length, color: '#1b3a5c' },
          { label: 'Languages', value: allLanguages.size, color: '#29629a' },
          { label: 'Dependencies', value: totalDeps, color: '#3498db' },
          { label: 'Total Files', value: totalFiles.toLocaleString(), color: '#5dade2' },
          { label: 'Lines of Code', value: totalLines.toLocaleString(), color: '#1b3a5c' },
          { label: 'Total Size', value: `${totalSize.toFixed(1)} MB`, color: '#29629a' },
        ].map((card) => (
          <div key={card.label} className="bg-white rounded-lg shadow-sm border border-gray-200 p-5">
            <p className="text-xs text-gray-500 mb-1">{card.label}</p>
            <p className="text-2xl font-bold" style={{ color: card.color }}>{card.value}</p>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
        {langAgg.length > 0 && (
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <h2 className="text-lg font-bold text-[#1b3a5c] mb-4">Languages Distribution</h2>
            <div className="h-72 flex items-center justify-center">
              <Doughnut data={langChartData} options={{ responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'right', labels: { boxWidth: 12, padding: 10, font: { size: 11 } } } } }} />
            </div>
          </div>
        )}
        {techAgg.length > 0 && (
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <h2 className="text-lg font-bold text-[#1b3a5c] mb-4">Top Technologies</h2>
            <div className="h-72">
              <Bar data={techChartData} options={{ responsive: true, maintainAspectRatio: false, indexAxis: 'y', plugins: { legend: { display: false } }, scales: { x: { grid: { display: false } }, y: { grid: { display: false } } } }} />
            </div>
          </div>
        )}
      </div>

      {/* Search */}
      {scanData.repositories.length > 3 && (
        <div className="mb-6">
          <input
            type="text"
            placeholder="Search repositories by name, language, or tech..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-[#3498db] focus:border-transparent outline-none"
          />
        </div>
      )}

      {/* Repository Cards */}
      <div className="space-y-4">
        {filteredRepos.map((repo, idx) => {
          const depCount = getDependencyCount(repo.dependencies);
          const isExpanded = expandedRepo === idx;
          const totalLangLines = Object.values(repo.languages || {}).reduce((s, v) => s + v, 0);

          return (
            <div key={idx} className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
              {/* Summary Row (always visible) */}
              <button
                onClick={() => setExpandedRepo(isExpanded ? null : idx)}
                className="w-full px-6 py-5 flex items-center justify-between hover:bg-gray-50 transition-colors text-left"
              >
                <div className="flex items-center space-x-4 min-w-0">
                  <div className="bg-[#1b3a5c] text-white rounded-lg w-10 h-10 flex items-center justify-center shrink-0 text-sm font-bold">
                    {repo.name.charAt(0).toUpperCase()}
                  </div>
                  <div className="min-w-0">
                    <h3 className="font-semibold text-gray-900 truncate">{repo.name}</h3>
                    <div className="flex items-center space-x-3 mt-1">
                      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-[#aed6f1] text-[#1b3a5c]">
                        {repo.primary_language || 'Unknown'}
                      </span>
                      {repo.git_info?.current_branch && (
                        <span className="text-xs text-gray-500 flex items-center">
                          <svg className="w-3 h-3 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" /></svg>
                          {repo.git_info.current_branch}
                        </span>
                      )}
                      {repo.tech_stack && repo.tech_stack.length > 0 && (
                        <span className="text-xs text-gray-400">{repo.tech_stack.join(', ')}</span>
                      )}
                    </div>
                  </div>
                </div>
                <div className="flex items-center space-x-6 shrink-0">
                  <div className="text-right hidden sm:block">
                    <p className="text-xs text-gray-500">Files</p>
                    <p className="text-sm font-semibold text-gray-700">{repo.metrics?.total_files?.toLocaleString() || '-'}</p>
                  </div>
                  <div className="text-right hidden sm:block">
                    <p className="text-xs text-gray-500">Lines</p>
                    <p className="text-sm font-semibold text-gray-700">{repo.metrics?.total_lines?.toLocaleString() || '-'}</p>
                  </div>
                  <div className="text-right hidden md:block">
                    <p className="text-xs text-gray-500">Deps</p>
                    <p className="text-sm font-semibold text-gray-700">{depCount}</p>
                  </div>
                  <svg className={`w-5 h-5 text-gray-400 transition-transform ${isExpanded ? 'rotate-180' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                </div>
              </button>

              {/* Expanded Details */}
              {isExpanded && (
                <div className="border-t border-gray-200 px-6 py-6 bg-gray-50 space-y-6">
                  {/* Path & Git */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {repo.path && (
                      <div>
                        <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1">Path</h4>
                        <p className="text-sm text-gray-700 font-mono break-all">{repo.path}</p>
                      </div>
                    )}
                    {repo.git_info && (
                      <div>
                        <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1">Git Info</h4>
                        <div className="text-sm text-gray-700 space-y-1">
                          <p>Branch: <span className="font-medium">{repo.git_info.current_branch || 'N/A'}</span></p>
                          {repo.git_info.last_commit_date && (
                            <p>Last commit: <span className="font-medium">{new Date(repo.git_info.last_commit_date).toLocaleDateString()}</span></p>
                          )}
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Metrics */}
                  {repo.metrics && (
                    <div>
                      <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">Metrics</h4>
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                        <div className="bg-white rounded-lg p-3 border border-gray-200">
                          <p className="text-xs text-gray-500">Files</p>
                          <p className="text-lg font-bold text-[#1b3a5c]">{repo.metrics.total_files?.toLocaleString()}</p>
                        </div>
                        <div className="bg-white rounded-lg p-3 border border-gray-200">
                          <p className="text-xs text-gray-500">Lines of Code</p>
                          <p className="text-lg font-bold text-[#29629a]">{repo.metrics.total_lines?.toLocaleString()}</p>
                        </div>
                        <div className="bg-white rounded-lg p-3 border border-gray-200">
                          <p className="text-xs text-gray-500">Size</p>
                          <p className="text-lg font-bold text-[#3498db]">{repo.metrics.total_size_mb?.toFixed(2)} MB</p>
                        </div>
                        <div className="bg-white rounded-lg p-3 border border-gray-200">
                          <p className="text-xs text-gray-500">File Types</p>
                          <p className="text-lg font-bold text-[#5dade2]">{Object.keys(repo.metrics.file_types || {}).length}</p>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Languages */}
                  {repo.languages && totalLangLines > 0 && (
                    <div>
                      <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">Languages</h4>
                      <LanguageBar languages={repo.languages} />
                    </div>
                  )}

                  {/* Tech Stack */}
                  {repo.tech_stack && repo.tech_stack.length > 0 && (
                    <div>
                      <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">Tech Stack</h4>
                      <div className="flex flex-wrap gap-2">
                        {repo.tech_stack.map((tech) => (
                          <span key={tech} className="px-3 py-1.5 bg-[#1b3a5c] text-white rounded-lg text-xs font-medium">{tech}</span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Dependencies */}
                  <div>
                    <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">Dependencies ({depCount})</h4>
                    <DependencySection deps={repo.dependencies} />
                  </div>

                  {/* File Types */}
                  {repo.metrics?.file_types && Object.keys(repo.metrics.file_types).length > 0 && (
                    <div>
                      <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">File Types</h4>
                      <div className="flex flex-wrap gap-2">
                        {Object.entries(repo.metrics.file_types)
                          .sort((a, b) => b[1] - a[1])
                          .map(([ext, count]) => (
                            <span key={ext} className="px-2 py-1 bg-white border border-gray-200 rounded text-xs text-gray-600">
                              {ext} <span className="font-semibold text-gray-800">{count}</span>
                            </span>
                          ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {filteredRepos.length === 0 && searchQuery && (
        <div className="text-center py-12 text-gray-500">
          No repositories match &ldquo;{searchQuery}&rdquo;
        </div>
      )}
    </div>
  );
}
