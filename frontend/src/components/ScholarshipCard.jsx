import React from 'react';
import {
  Bookmark,
  BookmarkCheck,
  Calendar,
  ExternalLink,
  Building2,
  IndianRupee,
  FileText,
  CheckCircle2,
  ArrowUpRight,
} from 'lucide-react';

export default function ScholarshipCard({
  scholarship,
  isSaved = false,
  onToggleSave,
  onTrackApplication,
  onAskBot,
  compact = false,
}) {
  const daysLeft = (() => {
    if (!scholarship.last_date) return null;
    const diff = Math.ceil((new Date(scholarship.last_date) - new Date()) / (1000 * 60 * 60 * 24));
    return diff;
  })();

  const docs = Array.isArray(scholarship.required_documents)
    ? scholarship.required_documents
    : String(scholarship.required_documents || '')
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);

  return (
    <div className="group rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 shadow-sm hover:shadow-xl hover:border-[#183D2F]/35 transition-all duration-300 flex flex-col justify-between p-5 sm:p-6">
      <div>
        {/* Top Row: Category Badge & Save */}
        <div className="flex items-start justify-between gap-3">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="px-2.5 py-1 rounded-full text-[11px] font-bold bg-[#183D2F] text-[#E9E5D8]">
              {scholarship.category_type}
            </span>
            {scholarship.state_eligibility && (
              <span className="px-2.5 py-1 rounded-full text-[11px] font-semibold bg-[#E9E5D8] text-[#46533D] border border-[#46533D]/15">
                {scholarship.state_eligibility}
              </span>
            )}
          </div>
          {onToggleSave && (
            <button
              type="button"
              onClick={() => onToggleSave(scholarship.id)}
              title={isSaved ? 'Remove from Saved' : 'Save Scholarship'}
              className={`p-2 rounded-xl border transition-colors ${
                isSaved
                  ? 'bg-[#183D2F] text-[#E9E5D8] border-[#183D2F]'
                  : 'bg-white text-[#46533D] border-[#46533D]/20 hover:bg-[#183D2F]/10'
              }`}
            >
              {isSaved ? <BookmarkCheck className="w-4 h-4" /> : <Bookmark className="w-4 h-4" />}
            </button>
          )}
        </div>

        {/* Title & Organization */}
        <h3 className="mt-3.5 text-lg font-bold text-[#183D2F] leading-snug group-hover:text-[#46533D] transition-colors">
          {scholarship.name}
        </h3>
        <p className="mt-1 flex items-center gap-1.5 text-xs font-semibold text-[#46533D]">
          <Building2 className="w-3.5 h-3.5 shrink-0" />
          <span>{scholarship.organization}</span>
        </p>

        {/* Description */}
        <p className="mt-3 text-sm text-[#183D2F]/80 leading-relaxed line-clamp-3">
          {scholarship.description}
        </p>

        {/* Amount & Deadline Highlight */}
        <div className="mt-4 grid grid-cols-2 gap-2.5">
          <div className="rounded-xl bg-white/80 border border-[#46533D]/15 p-3">
            <p className="text-[10px] uppercase tracking-wider font-bold text-[#46533D]/80 flex items-center gap-1">
              <IndianRupee className="w-3 h-3" /> Scholarship Amount
            </p>
            <p className="mt-0.5 text-sm font-extrabold text-[#183D2F]">{scholarship.amount}</p>
          </div>
          <div className="rounded-xl bg-white/80 border border-[#46533D]/15 p-3">
            <p className="text-[10px] uppercase tracking-wider font-bold text-[#46533D]/80 flex items-center gap-1">
              <Calendar className="w-3 h-3" /> Last Date to Apply
            </p>
            <div className="mt-0.5 flex items-center gap-1.5">
              <p className="text-sm font-extrabold text-[#183D2F]">{scholarship.last_date}</p>
              {daysLeft !== null && daysLeft >= 0 && daysLeft <= 21 && (
                <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-amber-100 text-amber-900">
                  {daysLeft}d left
                </span>
              )}
            </div>
          </div>
        </div>

        {/* Eligibility & Required Documents */}
        {!compact && (
          <div className="mt-4 space-y-2.5 text-xs">
            <div className="rounded-xl bg-[#E9E5D8]/60 p-3 border border-[#46533D]/10">
              <p className="font-bold text-[#183D2F] flex items-center gap-1.5 mb-1">
                <CheckCircle2 className="w-3.5 h-3.5 text-[#46533D]" /> Eligibility Criteria
              </p>
              <p className="text-[#183D2F]/85 leading-relaxed">{scholarship.eligibility_criteria}</p>
            </div>

            <div className="rounded-xl bg-white/65 p-3 border border-[#46533D]/10">
              <p className="font-bold text-[#183D2F] flex items-center gap-1.5 mb-1.5">
                <FileText className="w-3.5 h-3.5 text-[#46533D]" /> Required Documents
              </p>
              <div className="flex flex-wrap gap-1.5">
                {docs.map((doc, idx) => (
                  <span
                    key={idx}
                    className="px-2 py-0.5 rounded-md bg-[#E9E5D8] text-[#183D2F] text-[11px] font-medium"
                  >
                    {doc}
                  </span>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Footer Actions */}
      <div className="mt-5 pt-4 border-t border-[#46533D]/15 flex flex-wrap items-center justify-between gap-2">
        <a
          href={scholarship.official_link}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1.5 text-xs font-bold text-[#183D2F] hover:text-[#46533D] underline underline-offset-4"
        >
          Official Link <ExternalLink className="w-3.5 h-3.5" />
        </a>

        <div className="flex items-center gap-2">
          {onAskBot && (
            <button
              type="button"
              onClick={() => onAskBot(scholarship)}
              className="px-3 py-1.5 rounded-xl text-xs font-semibold bg-[#E9E5D8] text-[#183D2F] hover:bg-[#d8d2bf] transition-colors"
            >
              Ask ScholarBot
            </button>
          )}
          {onTrackApplication && (
            <button
              type="button"
              onClick={() => onTrackApplication(scholarship)}
              className="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-xl text-xs font-bold bg-[#183D2F] text-[#E9E5D8] hover:bg-[#46533D] transition-colors shadow-sm"
            >
              Track / Apply <ArrowUpRight className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
