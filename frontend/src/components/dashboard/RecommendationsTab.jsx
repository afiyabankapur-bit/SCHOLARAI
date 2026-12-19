import React, { useState } from 'react';
import {
  BrainCircuit,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Info,
  RefreshCw,
  ArrowUpRight,
  ExternalLink,
  ListChecks,
} from 'lucide-react';

export default function RecommendationsTab({
  recommendations,
  loading,
  onRefresh,
  onTrackApplication,
  onAskBot,
}) {
  const [activeBucket, setActiveBucket] = useState('eligible');

  const buckets = [
    {
      id: 'eligible',
      label: 'Eligible',
      items: recommendations?.eligible || [],
      badgeClass: 'bg-emerald-100 text-emerald-900 border-emerald-200',
      icon: CheckCircle2,
    },
    {
      id: 'possibly_eligible',
      label: 'Possibly Eligible – Additional Verification Required',
      items: recommendations?.possibly_eligible || [],
      badgeClass: 'bg-amber-100 text-amber-900 border-amber-200',
      icon: AlertTriangle,
    },
    {
      id: 'not_eligible',
      label: 'Not Eligible',
      items: recommendations?.not_eligible || [],
      badgeClass: 'bg-rose-100 text-rose-900 border-rose-200',
      icon: XCircle,
    },
  ];

  const currentBucket = buckets.find((b) => b.id === activeBucket) || buckets[0];

  return (
    <div className="space-y-6 animate-fade-in-up">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <span className="inline-flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-widest text-[#46533D]">
            <BrainCircuit className="w-4 h-4 text-[#183D2F]" /> Hybrid ML + Criteria Engine
          </span>
          <h2 className="text-2xl font-extrabold text-[#183D2F] mt-1">
            AI Eligibility Prediction &amp; Recommendations
          </h2>
        </div>

        <button
          type="button"
          onClick={onRefresh}
          disabled={loading}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-bold bg-[#183D2F] text-[#E9E5D8] hover:bg-[#46533D] transition-colors self-start"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Re-Run AI Prediction
        </button>
      </div>

      {/* Mandatory Responsible AI Disclaimer */}
      <div className="rounded-2xl bg-[#183D2F] text-[#E9E5D8] p-4 sm:p-5 flex items-start gap-3 shadow-sm">
        <Info className="w-5 h-5 shrink-0 mt-0.5 text-[#E9E5D8]" />
        <div className="text-xs leading-relaxed">
          <p className="font-bold text-sm mb-0.5">
            Eligibility Match Score ≠ Guaranteed Selection Probability
          </p>
          <p className="text-[#E9E5D8]/85">
            The <strong>Eligibility Match Score (%)</strong> measures how closely your profile satisfies published criteria (academics, family income, category, state, course, and institution conditions) combined with our Random Forest &amp; Content-Based Filtering score. Final award selection depends on official seat quotas, merit ranklists, and document verification by the scholarship provider — SCHOLARAI never guarantees selection.
          </p>
        </div>
      </div>

      {/* Bucket Selector Tabs */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        {buckets.map((b) => {
          const Icon = b.icon;
          const active = activeBucket === b.id;
          return (
            <button
              key={b.id}
              type="button"
              onClick={() => setActiveBucket(b.id)}
              className={`rounded-2xl p-4 text-left border transition-all ${
                active
                  ? 'bg-[#183D2F] text-[#E9E5D8] border-[#183D2F] shadow-md'
                  : 'bg-[#F6F4EC] text-[#183D2F] border-[#46533D]/20 hover:bg-white'
              }`}
            >
              <div className="flex items-center justify-between">
                <Icon className="w-5 h-5" />
                <span className="text-2xl font-extrabold">{b.items.length}</span>
              </div>
              <p className="mt-2 text-xs font-bold leading-snug">{b.label}</p>
            </button>
          );
        })}
      </div>

      {/* Results List */}
      <div className="space-y-4">
        {currentBucket.items.length === 0 ? (
          <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-8 text-center text-sm text-[#46533D]">
            No scholarships currently fall under <strong>{currentBucket.label}</strong>. Try updating your academic marks or income details in My Profile.
          </div>
        ) : (
          currentBucket.items.map((item) => {
            const sch = item.scholarship;
            return (
              <div
                key={sch.id}
                className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/20 p-5 sm:p-6 shadow-xs space-y-4"
              >
                <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 border-b border-[#46533D]/15 pb-4">
                  <div>
                    <div className="flex flex-wrap items-center gap-2 mb-2">
                      <span className={`px-3 py-1 rounded-full text-xs font-bold border ${currentBucket.badgeClass}`}>
                        {item.status}
                      </span>
                      <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-[#E9E5D8] text-[#183D2F]">
                        {sch.category_type}
                      </span>
                      <span className="text-xs font-semibold text-[#46533D]">
                        Deadline: {sch.last_date}
                      </span>
                    </div>
                    <h3 className="text-lg sm:text-xl font-extrabold text-[#183D2F]">{sch.name}</h3>
                    <p className="text-xs font-semibold text-[#46533D]">
                      {sch.organization} · Award: <span className="text-[#183D2F] font-bold">{sch.amount}</span>
                    </p>
                  </div>

                  {/* Match Score Gauge */}
                  <div className="rounded-2xl bg-white border border-[#46533D]/20 px-5 py-3 flex items-center gap-4 shrink-0">
                    <div>
                      <p className="text-[10px] font-bold uppercase tracking-wider text-[#46533D]">
                        Eligibility Match Score
                      </p>
                      <p className="text-3xl font-extrabold text-[#183D2F]">{item.match_score}%</p>
                      <p className="text-[10px] text-[#46533D]">
                        ML Confidence: {Math.round((item.ml_probability || 0) * 100)}%
                      </p>
                    </div>
                    <div className="w-16 h-16 rounded-full border-4 border-[#183D2F]/15 flex items-center justify-center relative">
                      <span className="text-xs font-extrabold text-[#183D2F]">{item.match_score}%</span>
                    </div>
                  </div>
                </div>

                {/* Criteria Breakdown */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="rounded-xl bg-white/80 p-4 border border-emerald-200/70">
                    <p className="text-xs font-extrabold text-emerald-900 mb-2 flex items-center gap-1.5">
                      <CheckCircle2 className="w-4 h-4" /> Matched Criteria
                    </p>
                    {item.matched_criteria?.length > 0 ? (
                      <ul className="space-y-1 text-xs text-[#183D2F]">
                        {item.matched_criteria.map((c, idx) => (
                          <li key={idx} className="flex items-start gap-1.5">
                            <span className="text-emerald-700 font-bold">•</span>
                            <span>{c}</span>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-xs text-[#46533D]">No direct criteria matched yet.</p>
                    )}
                  </div>

                  <div className="rounded-xl bg-white/80 p-4 border border-amber-200/80">
                    <p className="text-xs font-extrabold text-amber-900 mb-2 flex items-center gap-1.5">
                      <AlertTriangle className="w-4 h-4" /> Missing / Verification Criteria
                    </p>
                    {item.missing_criteria?.length > 0 ? (
                      <ul className="space-y-1 text-xs text-[#183D2F]">
                        {item.missing_criteria.map((c, idx) => (
                          <li key={idx} className="flex items-start gap-1.5">
                            <span className="text-amber-700 font-bold">•</span>
                            <span>{c}</span>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-xs text-emerald-800 font-medium">All primary eligibility checks passed!</p>
                    )}
                  </div>
                </div>

                {/* Reasons & Next Steps */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                  <div className="rounded-xl bg-[#E9E5D8]/70 p-4">
                    <p className="font-extrabold text-[#183D2F] mb-1">Reasons for Recommendation</p>
                    <p className="text-[#183D2F]/85 leading-relaxed">{item.reasons}</p>
                  </div>
                  <div className="rounded-xl bg-[#E9E5D8]/70 p-4">
                    <p className="font-extrabold text-[#183D2F] mb-1 flex items-center gap-1.5">
                      <ListChecks className="w-4 h-4" /> Required Next Steps
                    </p>
                    <ul className="space-y-1 text-[#183D2F]/85">
                      {(item.next_steps || []).map((step, i) => (
                        <li key={i}>
                          {i + 1}. {step}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>

                {/* Actions */}
                <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                  <a
                    href={sch.official_link}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 text-xs font-bold text-[#183D2F] underline underline-offset-4"
                  >
                    Official Application Portal <ExternalLink className="w-3.5 h-3.5" />
                  </a>

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() =>
                        onAskBot(
                          `Why was I marked "${item.status}" with ${item.match_score}% match for "${sch.name}", and what should I do next?`
                        )
                      }
                      className="px-3.5 py-2 rounded-xl text-xs font-bold bg-white border border-[#46533D]/25 text-[#183D2F] hover:bg-[#E9E5D8]"
                    >
                      Ask ScholarBot Why
                    </button>
                    <button
                      type="button"
                      onClick={() => onTrackApplication(sch)}
                      className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-bold bg-[#183D2F] text-[#E9E5D8] hover:bg-[#46533D]"
                    >
                      Start &amp; Track Application <ArrowUpRight className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
