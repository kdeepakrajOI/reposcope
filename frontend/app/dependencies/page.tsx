'use client';

export default function Dependencies() {
  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <div className="mb-8">
        <h1 className="text-4xl font-bold text-[#1b3a5c] mb-2">Dependencies Catalog</h1>
        <p className="text-gray-600">
          Explore all dependencies across your repositories
        </p>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-12 text-center">
        <svg className="w-20 h-20 text-gray-400 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
        </svg>
        <h2 className="text-2xl font-bold text-gray-900 mb-2">Dependencies View</h2>
        <p className="text-gray-600">Dependency analysis interface coming soon</p>
      </div>
    </div>
  );
}
