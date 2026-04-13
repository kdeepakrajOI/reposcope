'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import Image from 'next/image';

const navItems = [
  { name: 'Dashboard', href: '/' },
  { name: 'Local Scan', href: '/local' },
  { name: 'GitHub Scan', href: '/github' },
  { name: 'Results', href: '/results' },
  { name: 'Dependencies', href: '/dependencies' },
  { name: 'Security', href: '/security' },
  { name: 'History', href: '/history' },
];

export default function Navigation() {
  const pathname = usePathname();

  return (
    <nav className="bg-white border-b border-gray-200 shadow-sm">
      <div className="max-w-7xl mx-auto px-8 sm:px-12 lg:px-16">
        <div className="flex justify-between items-center h-24">
          {/* Logo */}
          <div className="flex items-center space-x-4 ml-8">
            <Image 
              src="/oneidentity-logo.png" 
              alt="One Identity" 
              width={140} 
              height={140}
              className="object-contain"
            />
            <div className="flex flex-col">
              <h1 className="text-2xl font-bold text-[#1b3a5c]">RepoScope</h1>
              <p className="text-sm text-gray-600">Software Catalog Platform</p>
            </div>
          </div>

          {/* Navigation Links */}
          <div className="hidden md:flex space-x-1">
            {navItems.map((item) => {
              const isActive = pathname === item.href;
              return (
                <Link
                  key={item.name}
                  href={item.href}
                  className={`
                    px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200
                    ${
                      isActive
                        ? 'bg-[#1b3a5c] text-white'
                        : 'text-gray-700 hover:bg-gray-100'
                    }
                  `}
                >
                  {item.name}
                </Link>
              );
            })}
          </div>

          {/* Mobile menu button */}
          <div className="md:hidden">
            <button className="p-2 rounded-lg hover:bg-gray-100">
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            </button>
          </div>
        </div>
      </div>
    </nav>
  );
}
