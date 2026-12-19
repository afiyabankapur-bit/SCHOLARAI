import React from 'react';
import {
  Sparkles,
  Bookmark,
  CalendarClock,
  FileCheck2,
  ArrowRight,
  UserCheck,
  TrendingUp,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';

export default function OverviewTab({
  user,
  profile,
  recommendations,
  savedIds,
  applications,
  documents,
  onNavigateTab,
}) {
  const completion = profile?.completion_percentage ?? 0;
  const eligibleCount = recommendations?.eligible?.length ?? 0;
  const possibleCount = recommendations?.possibly_eligible?.length ?? 0;
  const notEligibleCount = recommendations?.not_eligible?.length ?? 0;

  const upcomingDeadlines = [...(recommendations?.eligible || []), ...(recommendations?.possibly_eligible || [])]
    .sort((a, b) => new Date(a.scholarship.last_date) - new Date(b.scholarship.last_date))
    .slice(0, 4);

  const verifiedDocs = documents.filter((d) => d.status === 'Verified').length;
  const suspiciousDocs = documents.filter((d) => d.status === 'Suspicious').length;

  const chartData = [
    { name: 'Eligible', count: eligibleCount },
    { name: 'Possibly Eligible', count: possibleCount },
    { name: 'Not Eligible', count: notEligibleCount },
    { name: 'Saved', count: savedIds.length },
    { name: 'Applied', count: applications.filter((a) => a.status !== 'Not Applied').length },
  ];

  return (
    <div className="space-y-6 animate-fade-in-up">
      {/* Welcome Banner */}
      <div className="rounded-3xl bg-gradient-to-br from-[#183D2F] to-[#46533D] text-[#E9E5D8] p-6 sm:p-8 shadow-lg flex flex-col lg:flex-row lg:items-center justify-between gap-6">
        <div className="space-y-2 max-w-2xl">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#E9E5D8]/15 text-xs font-bold">
            <Sparkles className="w-3.5 h-3.5" /> Student Command Center
          </span>
          <h2 className="text-2xl sm:text-3xl font-extrabold">
            Welcome back, {user?.full_name || 'Scholar'}!
          </h2>
          <p className="text-sm text-[#E9E5D8]/85">
            Your AI eligibility profile is {completion}% complete. Keep your academic marks and documents up to date for sharper recommendations.
          </p>
        </div>

        <div className="min-w-[240px] rounded-2xl bg-[#E9E5D8]/12 border border-[#E9E5D8]/20 p-4">
          <div className="flex items-center justify-between text-xs font-bold mb-2">
            <span className="flex items-center gap-1.5">
              <UserCheck className="w-4 h-4" /> Profile Completion
            </span>
            <span>{completion}%</span>
          </div>
          <div className="h-2.5 w-full rounded-full bg-[#E9E5D8]/20 overflow-hidden">
            <div
              className="h-full rounded-full bg-[#E9E5D8] transition-all duration-500"
              style={{ width: `${completion}%` }}
            />
          </div>
          <button
            type="button"
            onClick={() => onNavigateTab('profile')}
            className="mt-3 text-xs font-bold underline underline-offset-4 text-[#E9E5D8] hover:text-white"
          >
            Complete / Update Profile →
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-[#46533D] uppercase tracking-wider">Matching Schemes</span>
            <TrendingUp className="w-5 h-5 text-[#183D2F]" />
          </div>
          <p className="mt-2 text-3xl font-extrabold text-[#183D2F]">{eligibleCount + possibleCount}</p>
          <p className="mt-1 text-xs text-[#46533D]">
            {eligibleCount} Eligible · {possibleCount} Need Verification
          </p>
        </div>

        <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-[#46533D] uppercase tracking-wider">Saved Scholarships</span>
            <Bookmark className="w-5 h-5 text-[#183D2F]" />
          </div>
          <p className="mt-2 text-3xl font-extrabold text-[#183D2F]">{savedIds.length}</p>
          <p className="mt-1 text-xs text-[#46533D]">Bookmarked for review</p>
        </div>

        <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-[#46533D] uppercase tracking-wider">Upcoming Deadlines</span>
            <CalendarClock className="w-5 h-5 text-[#183D2F]" />
          </div>
          <p className="mt-2 text-3xl font-extrabold text-[#183D2F]">{upcomingDeadlines.length}</p>
          <p className="mt-1 text-xs text-[#46533D]">Active schemes closing soon</p>
        </div>

        <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-[#46533D] uppercase tracking-wider">Document Screening</span>
            <FileCheck2 className="w-5 h-5 text-[#183D2F]" />
          </div>
          <p className="mt-2 text-3xl font-extrabold text-[#183D2F]">{documents.length}</p>
          <p className="mt-1 text-xs text-[#46533D]">
            {verifiedDocs} Verified · {suspiciousDocs} Flagged for Review
          </p>
        </div>
      </div>

      {/* Analytics + Upcoming Deadlines */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-5 sm:p-6 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="font-bold text-base text-[#183D2F]">Scholarship Readiness Analytics</h3>
              <p className="text-xs text-[#46533D]">Eligibility breakdown, saved items &amp; active applications</p>
            </div>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#46533D22" />
                <XAxis dataKey="name" tick={{ fill: '#183D2F', fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fill: '#183D2F', fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#F6F4EC',
                    borderColor: '#46533D40',
                    borderRadius: '12px',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="count" fill="#183D2F" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-5 rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-5 sm:p-6 shadow-xs flex flex-col justify-between">
          <div>
            <h3 className="font-bold text-base text-[#183D2F]">Upcoming Deadlines</h3>
            <p className="text-xs text-[#46533D] mb-4">Prioritize top matching schemes before close</p>
            <div className="space-y-3">
              {upcomingDeadlines.length === 0 ? (
                <p className="text-xs text-[#46533D]">Complete your profile to see matched deadlines.</p>
              ) : (
                upcomingDeadlines.map((rec) => (
                  <div
                    key={rec.scholarship.id}
                    className="rounded-xl bg-white p-3.5 border border-[#46533D]/15 flex items-center justify-between gap-3"
                  >
                    <div className="min-w-0">
                      <p className="text-xs font-bold text-[#183D2F] truncate">{rec.scholarship.name}</p>
                      <p className="text-[11px] text-[#46533D]">
                        {rec.match_score}% Match · Due {rec.scholarship.last_date}
                      </p>
                    </div>
                    <span className="shrink-0 px-2.5 py-1 rounded-lg text-[11px] font-bold bg-[#E9E5D8] text-[#183D2F]">
                      {rec.scholarship.amount}
                    </span>
                  </div>
                ))
              )}
            </div>
          </div>

          <button
            type="button"
            onClick={() => onNavigateTab('recommendations')}
            className="mt-4 w-full py-2.5 rounded-xl text-xs font-bold bg-[#183D2F] text-[#E9E5D8] hover:bg-[#46533D] transition-colors inline-flex items-center justify-center gap-1.5"
          >
            View All AI Recommendations <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Top AI Recommended Preview */}
      <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-5 sm:p-6 shadow-xs">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="font-bold text-base text-[#183D2F]">Top AI-Recommended Scholarships</h3>
            <p className="text-xs text-[#46533D]">Ranked by criteria alignment &amp; ML eligibility model</p>
          </div>
          <button
            type="button"
            onClick={() => onNavigateTab('recommendations')}
            className="text-xs font-bold text-[#183D2F] hover:underline"
          >
            See full breakdown →
          </button>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {(recommendations?.eligible || []).slice(0, 3).map((rec) => (
            <div key={rec.scholarship.id} className="rounded-2xl bg-white p-4 border border-[#46533D]/15">
              <div className="flex items-center justify-between gap-2">
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-emerald-100 text-emerald-900">
                  {rec.match_score}% Match
                </span>
                <span className="text-[11px] font-semibold text-[#46533D]">{rec.scholarship.last_date}</span>
              </div>
              <h4 className="mt-2.5 font-bold text-sm text-[#183D2F] line-clamp-2">{rec.scholarship.name}</h4>
              <p className="mt-1 text-xs text-[#46533D]">{rec.scholarship.organization}</p>
              <p className="mt-2 text-xs font-extrabold text-[#183D2F]">{rec.scholarship.amount}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
