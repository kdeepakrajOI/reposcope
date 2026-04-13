'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';

interface Stats {
  total_scans: number;
  total_repositories: number;
  recent_scan_date?: string;
}

export default function Dashboard() {
  const [stats, setStats] = useState<Stats>({ total_scans: 0, total_repositories: 0 });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('/api/stats')
      .then((res) => res.json())
      .then((data) => {
        setStats(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      {/* Hero Section */}
      <div className="text-center mb-16">
        <h1 className="text-5xl font-bold text-[#1b3a5c] mb-4">
          Software Catalog Platform
        </h1>
        <p className="text-xl text-gray-600 max-w-3xl mx-auto">
          Discover, analyze, and secure your software repositories with comprehensive scanning, 
          dependency tracking, and compliance reporting.
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-16">
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Total Scans</p>
              <p className="text-3xl font-bold text-[#1b3a5c] mt-2">
                {loading ? '...' : stats.total_scans}
              </p>
            </div>
            <div className="bg-[#aed6f1] rounded-full p-3">
              <svg className="w-8 h-8 text-[#1b3a5c]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
              </svg>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Repositories</p>
              <p className="text-3xl font-bold text-[#29629a] mt-2">
                {loading ? '...' : stats.total_repositories}
              </p>
            </div>
            <div className="bg-[#aed6f1] rounded-full p-3">
              <svg className="w-8 h-8 text-[#29629a]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
              </svg>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Last Scan</p>
              <p className="text-lg font-semibold text-[#3498db] mt-2">
                {loading ? '...' : stats.recent_scan_date || 'No scans yet'}
              </p>
            </div>
            <div className="bg-[#aed6f1] rounded-full p-3">
              <svg className="w-8 h-8 text-[#3498db]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
          </div>
        </div>
      </div>

      {/* Action Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-16">
        <Link href="/local">
          <div className="bg-gradient-to-br from-[#1b3a5c] to-[#29629a] rounded-2xl p-8 text-white hover:shadow-xl transition-all duration-300 transform hover:-translate-y-1 cursor-pointer">
            <svg className="w-12 h-12 mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            <h2 className="text-2xl font-bold mb-2">Scan Local Repositories</h2>
            <p className="text-blue-100">
              Analyze repositories on your local file system with comprehensive scanning
            </p>
          </div>
        </Link>

        <Link href="/github">
          <div className="bg-gradient-to-br from-[#29629a] to-[#3498db] rounded-2xl p-8 text-white hover:shadow-xl transition-all duration-300 transform hover:-translate-y-1 cursor-pointer">
            <svg className="w-12 h-12 mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9m-9 9a9 9 0 019-9" />
            </svg>
            <h2 className="text-2xl font-bold mb-2">Scan GitHub Repositories</h2>
            <p className="text-blue-100">
              Connect to GitHub and scan users, organizations, or individual repositories
            </p>
          </div>
        </Link>
      </div>

      {/* Quick Links */}
      <div className="bg-white rounded-2xl shadow-sm border border-gray-200 p-8">
        <h3 className="text-xl font-bold text-[#1b3a5c] mb-6">Quick Links</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <Link href="/results" className="flex flex-col items-center p-4 rounded-lg hover:bg-gray-50 transition-colors">
            <svg className="w-8 h-8 text-[#1b3a5c] mb-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
            </svg>
            <span className="text-sm font-medium text-gray-700">View Results</span>
          </Link>

          <Link href="/dependencies" className="flex flex-col items-center p-4 rounded-lg hover:bg-gray-50 transition-colors">
            <svg className="w-8 h-8 text-[#29629a] mb-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
            <span className="text-sm font-medium text-gray-700">Dependencies</span>
          </Link>

          <Link href="/security" className="flex flex-col items-center p-4 rounded-lg hover:bg-gray-50 transition-colors">
            <svg className="w-8 h-8 text-[#3498db] mb-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
            </svg>
            <span className="text-sm font-medium text-gray-700">Security</span>
          </Link>

          <Link href="/history" className="flex flex-col items-center p-4 rounded-lg hover:bg-gray-50 transition-colors">
            <svg className="w-8 h-8 text-[#5dade2] mb-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span className="text-sm font-medium text-gray-700">Scan History</span>
          </Link>
        </div>
      </div>
    </div>
  );
}
