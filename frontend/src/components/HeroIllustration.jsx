import React from 'react';
import { Sparkles, ShieldCheck, GraduationCap, FileCheck2, CheckCircle2 } from 'lucide-react';

export default function HeroIllustration() {
  return (
    <div className="relative w-full max-w-xl mx-auto select-none">
      {/* Subtle botanical background aura */}
      <div className="absolute -inset-4 rounded-[2.5rem] bg-gradient-to-br from-[#46533D]/20 via-[#183D2F]/10 to-[#E9E5D8]/40 blur-2xl pointer-events-none" />

      {/* Main Editorial Card */}
      <div className="relative rounded-[2rem] bg-[#183D2F] text-[#E9E5D8] p-6 sm:p-8 shadow-2xl border border-[#46533D]/40 overflow-hidden">
        {/* Decorative geometric SVG pattern */}
        <svg
          className="absolute right-0 top-0 w-72 h-72 opacity-10 pointer-events-none"
          viewBox="0 0 240 240"
          fill="none"
        >
          <circle cx="180" cy="60" r="95" stroke="#E9E5D8" strokeWidth="1.5" strokeDasharray="6 6" />
          <circle cx="180" cy="60" r="65" stroke="#E9E5D8" strokeWidth="1.2" />
          <path d="M60 200 Q140 120 220 180" stroke="#E9E5D8" strokeWidth="1.5" />
        </svg>

        {/* Top header inside illustration */}
        <div className="flex items-center justify-between gap-3 pb-5 border-b border-[#E9E5D8]/15">
          <div className="flex items-center gap-3">
            <div className="w-11 h-11 rounded-2xl bg-[#E9E5D8]/15 border border-[#E9E5D8]/20 flex items-center justify-center">
              <GraduationCap className="w-6 h-6 text-[#E9E5D8]" />
            </div>
            <div>
              <p className="text-xs uppercase tracking-widest text-[#E9E5D8]/70 font-semibold">
                AI Eligibility Engine
              </p>
              <p className="text-sm sm:text-base font-bold text-[#E9E5D8]">
                Illustrative Student Match Preview
              </p>
            </div>
          </div>
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-[#46533D] text-[#E9E5D8] border border-[#E9E5D8]/20">
            <Sparkles className="w-3.5 h-3.5" />
            AI Powered
          </span>
        </div>

        {/* Center student & neural match illustration */}
        <div className="grid grid-cols-1 sm:grid-cols-12 gap-4 my-6 items-center">
          <div className="sm:col-span-5 flex flex-col items-center justify-center rounded-2xl bg-[#46533D]/45 border border-[#E9E5D8]/15 p-4">
            {/* Custom SVG: Indian student with graduation mortarboard & AI orbit */}
            <svg viewBox="0 0 160 150" className="w-36 h-32" fill="none">
              <circle cx="80" cy="75" r="58" fill="#183D2F" stroke="#E9E5D8" strokeOpacity="0.25" strokeDasharray="4 4" />
              {/* Mortarboard */}
              <path d="M80 28L38 46L80 64L122 46L80 28Z" fill="#E9E5D8" />
              <path d="M54 54V71C54 78 66 84 80 84C94 84 106 78 106 71V54" stroke="#E9E5D8" strokeWidth="3" strokeLinecap="round" />
              <line x1="118" y1="48" x2="118" y2="75" stroke="#E9E5D8" strokeWidth="2.5" strokeLinecap="round" />
              <circle cx="118" cy="77" r="3.5" fill="#E9E5D8" />
              {/* Shoulders / Academic gown */}
              <path d="M44 128C46 105 62 96 80 96C98 96 114 105 116 128" fill="#46533D" stroke="#E9E5D8" strokeWidth="2.2" />
              {/* AI nodes */}
              <circle cx="28" cy="48" r="5" fill="#E9E5D8" fillOpacity="0.85" />
              <circle cx="132" cy="100" r="5" fill="#E9E5D8" fillOpacity="0.85" />
              <circle cx="28" cy="104" r="3.5" fill="#E9E5D8" fillOpacity="0.6" />
              <path d="M33 48H46M116 100H127" stroke="#E9E5D8" strokeOpacity="0.55" strokeWidth="1.5" strokeDasharray="3 2" />
            </svg>
            <span className="mt-1 text-[11px] font-medium text-[#E9E5D8]/80 text-center">
              Profile + Criteria Vector
            </span>
          </div>

          <div className="sm:col-span-7 space-y-3">
            {/* Match Score Card */}
            <div className="rounded-2xl bg-[#E9E5D8] text-[#183D2F] p-4 shadow-md">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-[#46533D]">
                  Eligibility Match Score
                </span>
                <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-[#183D2F]/10 text-[#183D2F]">
                  Demo Preview
                </span>
              </div>
              <div className="mt-2 flex items-baseline gap-2">
                <span className="text-3xl font-extrabold text-[#183D2F]">92%</span>
                <span className="text-xs font-semibold text-[#46533D]">Eligible Criteria Match</span>
              </div>
              <div className="mt-2.5 h-2 w-full rounded-full bg-[#183D2F]/15 overflow-hidden">
                <div className="h-full w-[92%] rounded-full bg-gradient-to-r from-[#46533D] to-[#183D2F]" />
              </div>
              <div className="mt-3 flex flex-wrap gap-1.5 text-[11px] font-medium text-[#183D2F]">
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-white/80">
                  <CheckCircle2 className="w-3 h-3 text-[#183D2F]" /> Income Met
                </span>
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-white/80">
                  <CheckCircle2 className="w-3 h-3 text-[#183D2F]" /> State Match
                </span>
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-white/80">
                  <CheckCircle2 className="w-3 h-3 text-[#183D2F]" /> Merit 85%+
                </span>
              </div>
            </div>

            {/* Document Screening Preview */}
            <div className="rounded-2xl bg-[#46533D]/60 border border-[#E9E5D8]/20 p-3.5 flex items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="w-9 h-9 rounded-xl bg-[#E9E5D8] text-[#183D2F] flex items-center justify-center shrink-0">
                  <FileCheck2 className="w-5 h-5" />
                </div>
                <div>
                  <p className="text-xs font-bold text-[#E9E5D8]">OCR + Anomaly Screening</p>
                  <p className="text-[11px] text-[#E9E5D8]/75">Income &amp; Marks Card Preliminary Check</p>
                </div>
              </div>
              <span className="text-[11px] font-bold px-2.5 py-1 rounded-full bg-[#E9E5D8] text-[#183D2F]">
                Verified
              </span>
            </div>
          </div>
        </div>

        {/* Bottom floating status bar */}
        <div className="flex flex-wrap items-center justify-between gap-2 pt-4 border-t border-[#E9E5D8]/15 text-xs text-[#E9E5D8]/80">
          <div className="flex items-center gap-1.5">
            <ShieldCheck className="w-4 h-4 text-[#E9E5D8]" />
            <span>Responsible AI Screening · Encrypted Uploads</span>
          </div>
          <span className="font-semibold text-[#E9E5D8]">Gov · State · Private · NGO · Global</span>
        </div>
      </div>

      {/* Floating badge */}
      <div className="hidden sm:flex animate-float-slow absolute -bottom-5 -left-5 items-center gap-2.5 rounded-2xl bg-[#F6F4EC] text-[#183D2F] px-4 py-3 shadow-xl border border-[#46533D]/20">
        <div className="w-8 h-8 rounded-xl bg-[#183D2F] text-[#E9E5D8] flex items-center justify-center font-bold text-xs">
          AI
        </div>
        <div>
          <p className="text-xs font-bold leading-tight">ScholarBot Ready</p>
          <p className="text-[11px] text-[#46533D]">Ask eligibility &amp; deadline queries</p>
        </div>
      </div>
    </div>
  );
}
