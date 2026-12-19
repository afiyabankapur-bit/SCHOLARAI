import React, { useState } from 'react';
import { Shield, KeyRound, Bot, BellRing, CheckCircle2, AlertCircle } from 'lucide-react';
import { authAPI } from '../../services/api';

export default function SettingsTab({
  shareProfileConsent,
  onToggleConsent,
}) {
  const [passwords, setPasswords] = useState({ current_password: '', new_password: '' });
  const [deadlineAlerts, setDeadlineAlerts] = useState(true);
  const [msg, setMsg] = useState({ type: '', text: '' });
  const [saving, setSaving] = useState(false);

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setMsg({ type: '', text: '' });
    setSaving(true);
    try {
      const res = await authAPI.changePassword(passwords);
      setMsg({ type: 'success', text: res.message || 'Password updated successfully.' });
      setPasswords({ current_password: '', new_password: '' });
    } catch (err) {
      setMsg({ type: 'error', text: err.message });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in-up max-w-3xl">
      <div>
        <h2 className="text-2xl font-extrabold text-[#183D2F]">Settings &amp; Privacy Controls</h2>
        <p className="text-xs sm:text-sm text-[#46533D]">
          Manage AI profile-sharing permissions, deadline alerts, and account security.
        </p>
      </div>

      {/* AI & Privacy Preferences */}
      <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/20 p-5 sm:p-6 space-y-4">
        <h3 className="font-bold text-base text-[#183D2F] flex items-center gap-2">
          <Shield className="w-4 h-4" /> Data &amp; AI Consent
        </h3>

        <div className="flex items-center justify-between gap-4 p-4 rounded-xl bg-white border border-[#46533D]/15">
          <div className="flex items-start gap-3">
            <Bot className="w-5 h-5 text-[#183D2F] shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-bold text-[#183D2F]">Share Student Profile with ScholarBot</p>
              <p className="text-xs text-[#46533D]">
                When enabled, ScholarBot uses your profile state, category, income, and marks to answer personalized eligibility questions.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => onToggleConsent(!shareProfileConsent)}
            className={`px-4 py-2 rounded-xl text-xs font-bold shrink-0 transition-colors ${
              shareProfileConsent
                ? 'bg-[#183D2F] text-[#E9E5D8]'
                : 'bg-[#E9E5D8] text-[#46533D]'
            }`}
          >
            {shareProfileConsent ? 'Enabled' : 'Disabled'}
          </button>
        </div>

        <div className="flex items-center justify-between gap-4 p-4 rounded-xl bg-white border border-[#46533D]/15">
          <div className="flex items-start gap-3">
            <BellRing className="w-5 h-5 text-[#183D2F] shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-bold text-[#183D2F]">Smart Deadline Reminders</p>
              <p className="text-xs text-[#46533D]">
                Receive alerts 14 days before matched scholarship closing dates and on document status changes.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setDeadlineAlerts(!deadlineAlerts)}
            className={`px-4 py-2 rounded-xl text-xs font-bold shrink-0 transition-colors ${
              deadlineAlerts
                ? 'bg-[#183D2F] text-[#E9E5D8]'
                : 'bg-[#E9E5D8] text-[#46533D]'
            }`}
          >
            {deadlineAlerts ? 'Enabled' : 'Disabled'}
          </button>
        </div>
      </div>

      {/* Password Update */}
      <form
        onSubmit={handlePasswordChange}
        className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/20 p-5 sm:p-6 space-y-4"
      >
        <h3 className="font-bold text-base text-[#183D2F] flex items-center gap-2">
          <KeyRound className="w-4 h-4" /> Change Password
        </h3>

        {msg.text && (
          <div
            className={`p-3 rounded-xl text-xs font-semibold flex items-center gap-2 ${
              msg.type === 'success'
                ? 'bg-emerald-50 text-emerald-900 border border-emerald-200'
                : 'bg-red-50 text-red-800 border border-red-200'
            }`}
          >
            {msg.type === 'success' ? <CheckCircle2 className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
            <span>{msg.text}</span>
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-bold mb-1">Current Password</label>
            <input
              type="password"
              required
              value={passwords.current_password}
              onChange={(e) => setPasswords({ ...passwords, current_password: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">New Password</label>
            <input
              type="password"
              required
              minLength={6}
              value={passwords.new_password}
              onChange={(e) => setPasswords({ ...passwords, new_password: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={saving}
          className="px-5 py-2.5 rounded-xl text-xs font-bold bg-[#183D2F] text-[#E9E5D8] hover:bg-[#46533D]"
        >
          {saving ? 'Updating...' : 'Update Password'}
        </button>
      </form>
    </div>
  );
}
