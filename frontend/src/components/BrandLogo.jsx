import React from 'react';

export default function BrandLogo({ dark = false, size = 'md' }) {
  const iconSize = size === 'sm' ? 'w-8 h-8' : size === 'lg' ? 'w-11 h-11' : 'w-9 h-9';
  const textSize = size === 'sm' ? 'text-lg' : size === 'lg' ? 'text-2xl' : 'text-xl';

  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <div
        className={`${iconSize} rounded-xl flex items-center justify-center shadow-sm transition-transform duration-300 hover:scale-105 ${
          dark
            ? 'bg-[#E9E5D8] text-[#183D2F]'
            : 'bg-gradient-to-br from-[#183D2F] to-[#46533D] text-[#E9E5D8]'
        }`}
      >
        <svg viewBox="0 0 36 36" className="w-5 h-5" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path
            d="M18 4L4 10.5L18 17L32 10.5L18 4Z"
            stroke="currentColor"
            strokeWidth="2.2"
            strokeLinejoin="round"
          />
          <path
            d="M9 13.5V22.5C9 25.5 13 28.5 18 28.5C23 28.5 27 25.5 27 22.5V13.5"
            stroke="currentColor"
            strokeWidth="2.2"
            strokeLinecap="round"
          />
          <circle cx="29" cy="24" r="3" fill="currentColor" opacity="0.85" />
          <path d="M29 18V21M29 27V30M26 24H23M35 24H32" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
        </svg>
      </div>
      <div className="flex flex-col leading-none">
        <span
          className={`${textSize} font-extrabold tracking-tight ${
            dark ? 'text-[#E9E5D8]' : 'text-[#183D2F]'
          }`}
        >
          SCHOLAR<span className={dark ? 'text-[#C8C3B2]' : 'text-[#46533D]'}>AI</span>
        </span>
        <span
          className={`text-[9px] font-semibold uppercase tracking-[0.18em] ${
            dark ? 'text-[#E9E5D8]/70' : 'text-[#46533D]/80'
          }`}
        >
          India Scholarship Intelligence
        </span>
      </div>
    </div>
  );
}
