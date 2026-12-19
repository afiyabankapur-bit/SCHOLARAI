import React, { useEffect, useState } from 'react';
import { Save, CheckCircle2, AlertCircle, User, BookOpen, Sliders } from 'lucide-react';
import { INDIAN_STATES, STUDENT_CATEGORIES, EDUCATION_LEVELS, COURSES } from '../../data/indiaData';
import { profileAPI } from '../../services/api';

export default function ProfileTab({ profile, onProfileUpdated }) {
  const [form, setForm] = useState({
    full_name: '',
    age: '',
    gender: '',
    state: 'Karnataka',
    district: '',
    category: 'General',
    family_annual_income: '',
    education_level: 'Undergraduate (UG)',
    course_name: 'B.Tech / B.E. (Engineering)',
    college_university: '',
    previous_exam_marks: '',
    percentage_cgpa: '',
    academic_year: '2026-27',
    current_semester: '',
    disability_status: 'None',
    residence_type: 'Day Scholar',
    institution_type: 'Government',
  });

  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState({ type: '', text: '' });

  useEffect(() => {
    if (profile) {
      setForm({
        full_name: profile.full_name || '',
        age: profile.age ?? '',
        gender: profile.gender || '',
        state: profile.state || 'Karnataka',
        district: profile.district || '',
        category: profile.category || 'General',
        family_annual_income: profile.family_annual_income ?? '',
        education_level: profile.education_level || 'Undergraduate (UG)',
        course_name: profile.course_name || 'B.Tech / B.E. (Engineering)',
        college_university: profile.college_university || '',
        previous_exam_marks: profile.previous_exam_marks || '',
        percentage_cgpa: profile.percentage_cgpa ?? '',
        academic_year: profile.academic_year || '2026-27',
        current_semester: profile.current_semester || '',
        disability_status: profile.disability_status || 'None',
        residence_type: profile.residence_type || 'Day Scholar',
        institution_type: profile.institution_type || 'Government',
      });
    }
  }, [profile]);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setMsg({ type: '', text: '' });
    try {
      const payload = {
        ...form,
        age: form.age === '' ? null : Number(form.age),
        family_annual_income: form.family_annual_income === '' ? null : Number(form.family_annual_income),
        percentage_cgpa: form.percentage_cgpa === '' ? null : Number(form.percentage_cgpa),
      };
      const updated = await profileAPI.update(payload);
      onProfileUpdated(updated);
      setMsg({ type: 'success', text: 'Profile saved! Your AI Eligibility Predictions have been refreshed.' });
    } catch (err) {
      setMsg({ type: 'error', text: err.message });
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={handleSave} className="space-y-6 animate-fade-in-up max-w-5xl">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-extrabold text-[#183D2F]">My Scholarship Profile</h2>
          <p className="text-xs sm:text-sm text-[#46533D]">
            Accurate personal, financial, and academic details enable precise AI eligibility matching.
          </p>
        </div>
        <div className="px-4 py-2 rounded-2xl bg-[#183D2F] text-[#E9E5D8] text-xs font-bold self-start">
          Completion: {profile?.completion_percentage ?? 0}%
        </div>
      </div>

      {msg.text && (
        <div
          className={`p-3.5 rounded-xl text-xs font-semibold flex items-center gap-2 ${
            msg.type === 'success'
              ? 'bg-emerald-50 border border-emerald-200 text-emerald-900'
              : 'bg-red-50 border border-red-200 text-red-800'
          }`}
        >
          {msg.type === 'success' ? <CheckCircle2 className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
          <span>{msg.text}</span>
        </div>
      )}

      {/* Personal Information */}
      <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-5 sm:p-6 space-y-4">
        <h3 className="font-bold text-base text-[#183D2F] flex items-center gap-2">
          <User className="w-4 h-4" /> Personal Information
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-bold mb-1">Full Name</label>
            <input
              type="text"
              required
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Age</label>
            <input
              type="number"
              min="14"
              max="45"
              value={form.age}
              onChange={(e) => setForm({ ...form, age: e.target.value })}
              placeholder="e.g. 20"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Gender (Optional)</label>
            <select
              value={form.gender}
              onChange={(e) => setForm({ ...form, gender: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            >
              <option value="">Prefer not to say</option>
              <option value="Female">Female</option>
              <option value="Male">Male</option>
              <option value="Other">Other</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">State</label>
            <select
              value={form.state}
              onChange={(e) => setForm({ ...form, state: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            >
              {INDIAN_STATES.filter((s) => s !== 'All India').map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">District</label>
            <input
              type="text"
              value={form.district}
              onChange={(e) => setForm({ ...form, district: e.target.value })}
              placeholder="e.g. Bengaluru Urban"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Category</label>
            <select
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            >
              {STUDENT_CATEGORIES.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
          <div className="sm:col-span-2 lg:col-span-3">
            <label className="block text-xs font-bold mb-1">Family Annual Income (INR ₹)</label>
            <input
              type="number"
              min="0"
              step="5000"
              value={form.family_annual_income}
              onChange={(e) => setForm({ ...form, family_annual_income: e.target.value })}
              placeholder="e.g. 320000"
              className="w-full sm:max-w-xs px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            />
          </div>
        </div>
      </div>

      {/* Academic Information */}
      <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-5 sm:p-6 space-y-4">
        <h3 className="font-bold text-base text-[#183D2F] flex items-center gap-2">
          <BookOpen className="w-4 h-4" /> Academic Information
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-bold mb-1">Current Education Level</label>
            <select
              value={form.education_level}
              onChange={(e) => setForm({ ...form, education_level: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            >
              {EDUCATION_LEVELS.map((lvl) => (
                <option key={lvl} value={lvl}>{lvl}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Course Name</label>
            <select
              value={form.course_name}
              onChange={(e) => setForm({ ...form, course_name: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            >
              {COURSES.filter((c) => c !== 'All Courses').map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">College / University</label>
            <input
              type="text"
              value={form.college_university}
              onChange={(e) => setForm({ ...form, college_university: e.target.value })}
              placeholder="e.g. RV College of Engineering"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Previous Examination Marks</label>
            <input
              type="text"
              value={form.previous_exam_marks}
              onChange={(e) => setForm({ ...form, previous_exam_marks: e.target.value })}
              placeholder="e.g. 540 / 600 (Class 12)"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Percentage / CGPA (Scale 0-100%)</label>
            <input
              type="number"
              min="0"
              max="100"
              step="0.1"
              value={form.percentage_cgpa}
              onChange={(e) => setForm({ ...form, percentage_cgpa: e.target.value })}
              placeholder="e.g. 88.5 (convert CGPA × 9.5)"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Academic Year</label>
            <input
              type="text"
              value={form.academic_year}
              onChange={(e) => setForm({ ...form, academic_year: e.target.value })}
              placeholder="e.g. 2026-27"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Current Semester / Year</label>
            <input
              type="text"
              value={form.current_semester}
              onChange={(e) => setForm({ ...form, current_semester: e.target.value })}
              placeholder="e.g. Semester 3"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            />
          </div>
        </div>
      </div>

      {/* Additional Information */}
      <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-5 sm:p-6 space-y-4">
        <h3 className="font-bold text-base text-[#183D2F] flex items-center gap-2">
          <Sliders className="w-4 h-4" /> Additional Information
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-bold mb-1">Disability Status (Optional)</label>
            <select
              value={form.disability_status}
              onChange={(e) => setForm({ ...form, disability_status: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            >
              <option value="None">None</option>
              <option value="PWD (>=40%)">Person with Benchmark Disability (≥40%)</option>
              <option value="PWD (<40%)">Other Disability</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Hostel / Day Scholar</label>
            <select
              value={form.residence_type}
              onChange={(e) => setForm({ ...form, residence_type: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            >
              <option value="Day Scholar">Day Scholar</option>
              <option value="Hosteller">Hosteller</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Institution Type</label>
            <select
              value={form.institution_type}
              onChange={(e) => setForm({ ...form, institution_type: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            >
              <option value="Government">Government / Aided Institution</option>
              <option value="Private">Private Institution</option>
            </select>
          </div>
        </div>
      </div>

      <div className="flex justify-end">
        <button
          type="submit"
          disabled={saving}
          className="inline-flex items-center gap-2 px-6 py-3 rounded-xl text-sm font-bold bg-[#183D2F] text-[#E9E5D8] hover:bg-[#46533D] transition-colors shadow-md disabled:opacity-60"
        >
          <Save className="w-4 h-4" />
          {saving ? 'Saving Profile...' : 'Save & Recalculate AI Matches'}
        </button>
      </div>
    </form>
  );
}
