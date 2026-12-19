import React, { useState } from 'react';
import {
  Plus,
  ExternalLink,
  Calendar,
  FileText,
  Trash2,
  Edit3,
  CheckCircle2,
  X,
} from 'lucide-react';
import { APPLICATION_STATUSES } from '../../data/indiaData';
import { applicationsAPI } from '../../services/api';

const STATUS_COLORS = {
  'Not Applied': 'bg-slate-100 text-slate-800',
  'Application Started': 'bg-blue-100 text-blue-900',
  Submitted: 'bg-indigo-100 text-indigo-900',
  'Under Review': 'bg-amber-100 text-amber-900',
  Approved: 'bg-emerald-100 text-emerald-900',
  Rejected: 'bg-rose-100 text-rose-900',
};

export default function ApplicationTrackerTab({
  applications,
  scholarships,
  onRefresh,
}) {
  const [modalOpen, setModalOpen] = useState(false);
  const [editingApp, setEditingApp] = useState(null);
  const [form, setForm] = useState({
    scholarship_id: '',
    status: 'Application Started',
    application_date: new Date().toISOString().slice(0, 10),
    application_reference: '',
    notes: '',
  });
  const [saving, setSaving] = useState(false);

  const openNewModal = () => {
    setEditingApp(null);
    setForm({
      scholarship_id: scholarships[0]?.id || '',
      status: 'Application Started',
      application_date: new Date().toISOString().slice(0, 10),
      application_reference: '',
      notes: '',
    });
    setModalOpen(true);
  };

  const openEditModal = (app) => {
    setEditingApp(app);
    setForm({
      scholarship_id: app.scholarship_id,
      status: app.status,
      application_date: app.application_date || new Date().toISOString().slice(0, 10),
      application_reference: app.application_reference || '',
      notes: app.notes || '',
    });
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      if (editingApp) {
        await applicationsAPI.update(editingApp.id, {
          status: form.status,
          application_date: form.application_date,
          application_reference: form.application_reference,
          notes: form.notes,
        });
      } else {
        await applicationsAPI.createOrUpdate({
          scholarship_id: Number(form.scholarship_id),
          status: form.status,
          application_date: form.application_date,
          application_reference: form.application_reference,
          notes: form.notes,
        });
      }
      setModalOpen(false);
      await onRefresh();
    } finally {
      setSaving(false);
    }
  };

  const handleRemove = async (id) => {
    await applicationsAPI.remove(id);
    await onRefresh();
  };

  return (
    <div className="space-y-6 animate-fade-in-up">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-extrabold text-[#183D2F]">Application Tracker</h2>
          <p className="text-xs sm:text-sm text-[#46533D]">
            Monitor every scholarship submission, reference ID, deadline, and status update in one place.
          </p>
        </div>
        <button
          type="button"
          onClick={openNewModal}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-bold bg-[#183D2F] text-[#E9E5D8] hover:bg-[#46533D] self-start"
        >
          <Plus className="w-4 h-4" /> Add Application
        </button>
      </div>

      {/* Summary Chips */}
      <div className="flex flex-wrap gap-2">
        {APPLICATION_STATUSES.map((st) => {
          const count = applications.filter((a) => a.status === st).length;
          return (
            <div
              key={st}
              className="px-3.5 py-1.5 rounded-full bg-[#F6F4EC] border border-[#46533D]/20 text-xs font-bold text-[#183D2F]"
            >
              {st}: <span className="ml-1">{count}</span>
            </div>
          );
        })}
      </div>

      {/* Applications List */}
      {applications.length === 0 ? (
        <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-10 text-center text-sm text-[#46533D]">
          No tracked applications yet. Click <strong>Track / Apply</strong> on any scholarship or <strong>Add Application</strong> above.
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {applications.map((app) => (
            <div
              key={app.id}
              className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/20 p-5 space-y-3 shadow-xs"
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <span
                    className={`inline-block px-3 py-1 rounded-full text-[11px] font-bold ${
                      STATUS_COLORS[app.status] || 'bg-slate-100 text-slate-800'
                    }`}
                  >
                    {app.status}
                  </span>
                  <h3 className="mt-2 font-extrabold text-base text-[#183D2F]">{app.scholarship_name}</h3>
                </div>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => openEditModal(app)}
                    className="p-2 rounded-xl bg-white border border-[#46533D]/20 text-[#183D2F] hover:bg-[#E9E5D8]"
                    title="Update Application"
                  >
                    <Edit3 className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => handleRemove(app.id)}
                    className="p-2 rounded-xl bg-white border border-rose-200 text-rose-700 hover:bg-rose-50"
                    title="Delete Tracker Entry"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2.5 text-xs">
                <div className="rounded-xl bg-white p-3 border border-[#46533D]/10">
                  <p className="text-[#46533D] font-semibold flex items-center gap-1">
                    <Calendar className="w-3.5 h-3.5" /> Application Date
                  </p>
                  <p className="mt-0.5 font-bold text-[#183D2F]">{app.application_date || 'Not set'}</p>
                </div>
                <div className="rounded-xl bg-white p-3 border border-[#46533D]/10">
                  <p className="text-[#46533D] font-semibold flex items-center gap-1">
                    <Calendar className="w-3.5 h-3.5" /> Deadline
                  </p>
                  <p className="mt-0.5 font-bold text-[#183D2F]">{app.deadline || 'N/A'}</p>
                </div>
              </div>

              <div className="rounded-xl bg-white p-3 border border-[#46533D]/10 text-xs space-y-1">
                <p>
                  <span className="font-bold text-[#46533D]">Application Reference:</span>{' '}
                  <span className="font-mono font-bold text-[#183D2F]">
                    {app.application_reference || 'Pending reference ID'}
                  </span>
                </p>
                {app.notes && (
                  <p className="text-[#183D2F]/85 flex items-start gap-1.5 pt-1">
                    <FileText className="w-3.5 h-3.5 shrink-0 mt-0.5 text-[#46533D]" />
                    <span>{app.notes}</span>
                  </p>
                )}
              </div>

              {app.official_link && (
                <div className="pt-1 flex justify-end">
                  <a
                    href={app.official_link}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 text-xs font-bold text-[#183D2F] underline underline-offset-4"
                  >
                    Open Official Portal <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-xs flex items-center justify-center p-4">
          <form
            onSubmit={handleSave}
            className="w-full max-w-lg rounded-3xl bg-[#F6F4EC] border border-[#46533D]/25 p-6 shadow-2xl space-y-4"
          >
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-extrabold text-[#183D2F]">
                {editingApp ? 'Update Application Tracker' : 'Track Scholarship Application'}
              </h3>
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="p-1.5 rounded-xl hover:bg-[#E9E5D8]"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {!editingApp && (
              <div>
                <label className="block text-xs font-bold mb-1">Select Scholarship</label>
                <select
                  required
                  value={form.scholarship_id}
                  onChange={(e) => setForm({ ...form, scholarship_id: e.target.value })}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
                >
                  {scholarships.map((s) => (
                    <option key={s.id} value={s.id}>{s.name}</option>
                  ))}
                </select>
              </div>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-bold mb-1">Application Status</label>
                <select
                  value={form.status}
                  onChange={(e) => setForm({ ...form, status: e.target.value })}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
                >
                  {APPLICATION_STATUSES.map((st) => (
                    <option key={st} value={st}>{st}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-bold mb-1">Application Date</label>
                <input
                  type="date"
                  value={form.application_date}
                  onChange={(e) => setForm({ ...form, application_date: e.target.value })}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold mb-1">Application Reference ID</label>
              <input
                type="text"
                value={form.application_reference}
                onChange={(e) => setForm({ ...form, application_reference: e.target.value })}
                placeholder="e.g. NSP-KA-2026-88412"
                className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-bold mb-1">Notes &amp; Updates</label>
              <textarea
                rows={3}
                value={form.notes}
                onChange={(e) => setForm({ ...form, notes: e.target.value })}
                placeholder="Bonafide signed by registrar; awaiting institute nodal officer verification..."
                className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
              />
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="px-4 py-2 rounded-xl text-xs font-bold border border-[#46533D]/25"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={saving}
                className="inline-flex items-center gap-1.5 px-5 py-2 rounded-xl text-xs font-bold bg-[#183D2F] text-[#E9E5D8]"
              >
                <CheckCircle2 className="w-4 h-4" />
                {saving ? 'Saving...' : 'Save Application'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
