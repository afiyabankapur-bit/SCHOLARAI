import React, { useMemo, useState } from 'react';
import { Search, Filter, RotateCcw } from 'lucide-react';
import ScholarshipCard from '../ScholarshipCard';
import {
  INDIAN_STATES,
  STUDENT_CATEGORIES,
  SCHOLARSHIP_TYPES,
  EDUCATION_LEVELS,
  COURSES,
} from '../../data/indiaData';

export default function DiscoverTab({
  scholarships,
  savedIds,
  onToggleSave,
  onTrackApplication,
  onAskBot,
}) {
  const [search, setSearch] = useState('');
  const [stateFilter, setStateFilter] = useState('All');
  const [courseFilter, setCourseFilter] = useState('All Courses');
  const [categoryFilter, setCategoryFilter] = useState('All');
  const [incomeFilter, setIncomeFilter] = useState('All');
  const [typeFilter, setTypeFilter] = useState('All');
  const [levelFilter, setLevelFilter] = useState('All');

  const filtered = useMemo(() => {
    return scholarships.filter((s) => {
      const q = search.trim().toLowerCase();
      if (
        q &&
        !`${s.name} ${s.organization} ${s.description} ${s.eligibility_criteria}`
          .toLowerCase()
          .includes(q)
      ) {
        return false;
      }
      if (typeFilter !== 'All' && s.category_type !== typeFilter) return false;
      if (
        stateFilter !== 'All' &&
        s.state_eligibility !== 'All India' &&
        s.state_eligibility !== stateFilter
      ) {
        return false;
      }
      if (
        categoryFilter !== 'All' &&
        s.allowed_categories &&
        !s.allowed_categories.includes('All') &&
        !s.allowed_categories.includes(categoryFilter)
      ) {
        return false;
      }
      if (
        levelFilter !== 'All' &&
        s.education_level &&
        !s.education_level.includes('All') &&
        !s.education_level.toLowerCase().includes(levelFilter.toLowerCase())
      ) {
        return false;
      }
      if (
        courseFilter !== 'All Courses' &&
        s.allowed_courses &&
        !s.allowed_courses.includes('All') &&
        !s.allowed_courses.toLowerCase().includes(courseFilter.split(' ')[0].toLowerCase())
      ) {
        return false;
      }
      if (incomeFilter !== 'All' && s.max_income) {
        const cap = Number(incomeFilter);
        if (s.max_income < cap) return false;
      }
      return true;
    });
  }, [scholarships, search, stateFilter, courseFilter, categoryFilter, incomeFilter, typeFilter, levelFilter]);

  const resetFilters = () => {
    setSearch('');
    setStateFilter('All');
    setCourseFilter('All Courses');
    setCategoryFilter('All');
    setIncomeFilter('All');
    setTypeFilter('All');
    setLevelFilter('All');
  };

  return (
    <div className="space-y-6 animate-fade-in-up">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-extrabold text-[#183D2F]">Discover Scholarships</h2>
          <p className="text-xs sm:text-sm text-[#46533D]">
            Unified catalog across Government, State, Private, NGO, Merit, Need, Minority &amp; International schemes.
          </p>
        </div>
        <button
          type="button"
          onClick={resetFilters}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-bold bg-[#F6F4EC] border border-[#46533D]/25 text-[#183D2F] hover:bg-white self-start"
        >
          <RotateCcw className="w-3.5 h-3.5" /> Reset Filters
        </button>
      </div>

      {/* Category Pills */}
      <div className="flex flex-wrap gap-2">
        {['All', ...SCHOLARSHIP_TYPES].map((type) => (
          <button
            key={type}
            type="button"
            onClick={() => setTypeFilter(type)}
            className={`px-3.5 py-1.5 rounded-full text-xs font-bold transition-all ${
              typeFilter === type
                ? 'bg-[#183D2F] text-[#E9E5D8] shadow-xs'
                : 'bg-[#F6F4EC] text-[#46533D] border border-[#46533D]/15 hover:bg-white'
            }`}
          >
            {type}
          </button>
        ))}
      </div>

      {/* Search & Filter Panel */}
      <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-4 sm:p-5 space-y-4">
        <div className="relative">
          <Search className="w-4 h-4 text-[#46533D] absolute left-3.5 top-3.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by scholarship name, organization, eligibility keyword..."
            className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm focus:outline-none focus:ring-2 focus:ring-[#183D2F]"
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <div>
            <label className="block text-[11px] font-bold text-[#46533D] mb-1">State</label>
            <select
              value={stateFilter}
              onChange={(e) => setStateFilter(e.target.value)}
              className="w-full px-3 py-2 rounded-xl bg-white border border-[#46533D]/25 text-xs font-medium"
            >
              <option value="All">All States</option>
              {INDIAN_STATES.map((st) => (
                <option key={st} value={st}>{st}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-bold text-[#46533D] mb-1">Course</label>
            <select
              value={courseFilter}
              onChange={(e) => setCourseFilter(e.target.value)}
              className="w-full px-3 py-2 rounded-xl bg-white border border-[#46533D]/25 text-xs font-medium"
            >
              {COURSES.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-bold text-[#46533D] mb-1">Category</label>
            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="w-full px-3 py-2 rounded-xl bg-white border border-[#46533D]/25 text-xs font-medium"
            >
              <option value="All">All Categories</option>
              {STUDENT_CATEGORIES.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-bold text-[#46533D] mb-1">Family Income Bracket</label>
            <select
              value={incomeFilter}
              onChange={(e) => setIncomeFilter(e.target.value)}
              className="w-full px-3 py-2 rounded-xl bg-white border border-[#46533D]/25 text-xs font-medium"
            >
              <option value="All">Any Income</option>
              <option value="250000">Up to ₹2.5 Lakhs</option>
              <option value="500000">Up to ₹5 Lakhs</option>
              <option value="800000">Up to ₹8 Lakhs</option>
              <option value="1500000">Up to ₹15 Lakhs</option>
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-bold text-[#46533D] mb-1">Education Level</label>
            <select
              value={levelFilter}
              onChange={(e) => setLevelFilter(e.target.value)}
              className="w-full px-3 py-2 rounded-xl bg-white border border-[#46533D]/25 text-xs font-medium"
            >
              <option value="All">All Levels</option>
              {EDUCATION_LEVELS.map((lvl) => (
                <option key={lvl} value={lvl}>{lvl}</option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Result Count */}
      <div className="flex items-center justify-between text-xs font-bold text-[#46533D]">
        <span className="inline-flex items-center gap-1.5">
          <Filter className="w-3.5 h-3.5" /> Showing {filtered.length} of {scholarships.length} scholarships
        </span>
      </div>

      {/* Grid */}
      {filtered.length === 0 ? (
        <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-10 text-center">
          <p className="text-sm font-bold text-[#183D2F]">No scholarships matched your selected filters.</p>
          <p className="text-xs text-[#46533D] mt-1">Try widening your income bracket or resetting filters.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
          {filtered.map((s) => (
            <ScholarshipCard
              key={s.id}
              scholarship={s}
              isSaved={savedIds.includes(s.id)}
              onToggleSave={onToggleSave}
              onTrackApplication={onTrackApplication}
              onAskBot={(sch) =>
                onAskBot(`Tell me the documents and application steps for "${sch.name}".`)
              }
            />
          ))}
        </div>
      )}
    </div>
  );
}
