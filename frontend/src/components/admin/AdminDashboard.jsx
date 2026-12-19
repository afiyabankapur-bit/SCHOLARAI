import React, { useCallback, useEffect, useState } from 'react';
import {
  LayoutDashboard,
  Users,
  GraduationCap,
  ShieldAlert,
  BellPlus,
  Activity,
  LogOut,
  Plus,
  Edit3,
  Trash2,
  CheckCircle2,
  XCircle,
  Menu,
  X,
  Send,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import BrandLogo from '../BrandLogo';
import { adminAPI, scholarshipsAPI } from '../../services/api';
import { INDIAN_STATES, SCHOLARSHIP_TYPES, EDUCATION_LEVELS } from '../../data/indiaData';

const ADMIN_TABS = [
  { id: 'overview', label: 'Analytics & Stats', icon: LayoutDashboard },
  { id: 'scholarships', label: 'Manage Scholarships', icon: GraduationCap },
  { id: 'documents', label: 'Document Review Queue', icon: ShieldAlert },
  { id: 'students', label: 'Student Accounts', icon: Users },
  { id: 'notifications', label: 'Broadcast Alerts', icon: BellPlus },
  { id: 'activity', label: 'System Activity', icon: Activity },
];

const PIE_COLORS = ['#183D2F', '#46533D', '#8A9A7B', '#C2B99B'];

export default function AdminDashboard({ user, onLogout }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const [overview, setOverview] = useState(null);
  const [scholarships, setScholarships] = useState([]);
  const [students, setStudents] = useState([]);
  const [docQueue, setDocQueue] = useState([]);
  const [activityLogs, setActivityLogs] = useState([]);

  const [toast, setToast] = useState('');
  const [schModalOpen, setSchModalOpen] = useState(false);
  const [editingSch, setEditingSch] = useState(null);
  const [schForm, setSchForm] = useState({
    name: '',
    organization: '',
    amount: '',
    category_type: SCHOLARSHIP_TYPES[0],
    state_eligibility: 'All India',
    allowed_categories: 'All',
    education_level: 'Undergraduate (UG)',
    allowed_courses: 'All',
    min_percentage: 60,
    max_income: 800000,
    institution_type: 'All',
    eligibility_criteria: '',
    required_documents: 'Income Certificate, Marks Card, Bank Passbook',
    last_date: '2027-03-31',
    description: '',
    official_link: 'https://scholarships.gov.in/',
  });

  const [broadcast, setBroadcast] = useState({
    title: '',
    message: '',
    notification_type: 'new_match',
  });

  const [reviewNotes, setReviewNotes] = useState({});

  const showToast = (m) => {
    setToast(m);
    setTimeout(() => setToast(''), 3200);
  };

  const loadAdminData = useCallback(async () => {
    try {
      const [ov, sch, stu, docs, act] = await Promise.all([
        adminAPI.overview(),
        scholarshipsAPI.list({ limit: 150 }),
        adminAPI.students(),
        adminAPI.documentsQueue(),
        adminAPI.activityLogs(),
      ]);
      setOverview(ov);
      setScholarships(sch.items || []);
      setStudents(stu.items || []);
      setDocQueue(docs.items || []);
      setActivityLogs(act.items || []);
    } catch (err) {
      showToast(err.message);
    }
  }, []);

  useEffect(() => {
    loadAdminData();
  }, [loadAdminData]);

  const openCreateSch = () => {
    setEditingSch(null);
    setSchForm({
      name: '',
      organization: '',
      amount: '',
      category_type: SCHOLARSHIP_TYPES[0],
      state_eligibility: 'All India',
      allowed_categories: 'All',
      education_level: 'Undergraduate (UG)',
      allowed_courses: 'All',
      min_percentage: 60,
      max_income: 800000,
      institution_type: 'All',
      eligibility_criteria: '',
      required_documents: 'Income Certificate, Marks Card, Bank Passbook',
      last_date: '2027-03-31',
      description: '',
      official_link: 'https://scholarships.gov.in/',
    });
    setSchModalOpen(true);
  };

  const openEditSch = (s) => {
    setEditingSch(s);
    setSchForm({
      name: s.name,
      organization: s.organization,
      amount: s.amount,
      category_type: s.category_type,
      state_eligibility: s.state_eligibility,
      allowed_categories: s.allowed_categories || 'All',
      education_level: s.education_level || 'All',
      allowed_courses: s.allowed_courses || 'All',
      min_percentage: s.min_percentage ?? 0,
      max_income: s.max_income ?? 0,
      institution_type: s.institution_type || 'All',
      eligibility_criteria: s.eligibility_criteria,
      required_documents: Array.isArray(s.required_documents)
        ? s.required_documents.join(', ')
        : s.required_documents || '',
      last_date: s.last_date,
      description: s.description,
      official_link: s.official_link,
    });
    setSchModalOpen(true);
  };

  const handleSaveScholarship = async (e) => {
    e.preventDefault();
    const payload = {
      ...schForm,
      min_percentage: Number(schForm.min_percentage) || 0,
      max_income: Number(schForm.max_income) || 0,
      required_documents: schForm.required_documents
        .split(',')
        .map((x) => x.trim())
        .filter(Boolean),
    };
    if (editingSch) {
      await adminAPI.updateScholarship(editingSch.id, payload);
      showToast('Scholarship record updated.');
    } else {
      await adminAPI.createScholarship(payload);
      showToast('New scholarship added to unified catalog.');
    }
    setSchModalOpen(false);
    await loadAdminData();
  };

  const handleDeleteScholarship = async (id) => {
    await adminAPI.deleteScholarship(id);
    showToast('Scholarship removed.');
    await loadAdminData();
  };

  const handleReviewDocument = async (docId, decision) => {
    await adminAPI.reviewDocument(docId, {
      decision,
      notes: reviewNotes[docId] || `Manually marked ${decision} by Admin.`,
    });
    showToast(`Document #${docId} marked as ${decision}.`);
    await loadAdminData();
  };

  const handleToggleStudent = async (userId) => {
    await adminAPI.toggleStudentStatus(userId);
    showToast('Student account status updated.');
    await loadAdminData();
  };

  const handleBroadcast = async (e) => {
    e.preventDefault();
    await adminAPI.broadcastNotification(broadcast);
    showToast('Notification broadcast sent to all student accounts.');
    setBroadcast({ title: '', message: '', notification_type: 'new_match' });
    await loadAdminData();
  };

  return (
    <div className="min-h-screen bg-[#E9E5D8] flex">
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Admin Sidebar */}
      <aside
        className={`fixed lg:sticky top-0 left-0 z-50 h-screen w-72 bg-[#183D2F] text-[#E9E5D8] flex flex-col justify-between transition-transform duration-300 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="p-5 overflow-y-auto">
          <div className="flex items-center justify-between mb-2">
            <BrandLogo dark size="sm" />
            <button
              type="button"
              onClick={() => setSidebarOpen(false)}
              className="lg:hidden p-1.5 rounded-lg hover:bg-[#46533D]"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
          <p className="text-[11px] font-bold uppercase tracking-widest text-[#E9E5D8]/60 mb-6 px-1">
            Administrator Console
          </p>

          <nav className="space-y-1">
            {ADMIN_TABS.map((t) => {
              const Icon = t.icon;
              const active = activeTab === t.id;
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => {
                    setActiveTab(t.id);
                    setSidebarOpen(false);
                  }}
                  className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-xs font-bold transition-all ${
                    active
                      ? 'bg-[#E9E5D8] text-[#183D2F]'
                      : 'text-[#E9E5D8]/85 hover:bg-[#46533D]/60'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span>{t.label}</span>
                </button>
              );
            })}

            <button
              type="button"
              onClick={onLogout}
              className="w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-xs font-bold text-rose-200 hover:bg-rose-900/30 mt-4"
            >
              <LogOut className="w-4 h-4" />
              <span>Logout</span>
            </button>
          </nav>
        </div>

        <div className="p-4 border-t border-[#E9E5D8]/15 text-xs">
          <p className="font-bold">{user?.full_name}</p>
          <p className="text-[#E9E5D8]/70">Role: System Admin</p>
        </div>
      </aside>

      {/* Main */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 h-16 bg-[#E9E5D8]/90 backdrop-blur-md border-b border-[#46533D]/15 px-4 sm:px-8 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-xl bg-[#F6F4EC] text-[#183D2F]"
            >
              <Menu className="w-5 h-5" />
            </button>
            <h1 className="text-base font-extrabold text-[#183D2F]">
              {ADMIN_TABS.find((t) => t.id === activeTab)?.label}
            </h1>
          </div>
          <span className="px-3 py-1 rounded-full text-xs font-bold bg-[#183D2F] text-[#E9E5D8]">
            Role-Protected Admin Session
          </span>
        </header>

        {toast && (
          <div className="mx-4 sm:mx-8 mt-4 p-3 rounded-xl bg-[#183D2F] text-[#E9E5D8] text-xs font-bold">
            {toast}
          </div>
        )}

        <main className="flex-1 p-4 sm:p-8 max-w-7xl w-full mx-auto space-y-6">
          {/* Overview */}
          {activeTab === 'overview' && overview && (
            <div className="space-y-6 animate-fade-in-up">
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-5">
                  <p className="text-xs font-bold text-[#46533D] uppercase">Registered Students</p>
                  <p className="mt-2 text-3xl font-extrabold text-[#183D2F]">{overview.total_students}</p>
                </div>
                <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-5">
                  <p className="text-xs font-bold text-[#46533D] uppercase">Active Scholarships</p>
                  <p className="mt-2 text-3xl font-extrabold text-[#183D2F]">{overview.total_scholarships}</p>
                </div>
                <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-5">
                  <p className="text-xs font-bold text-[#46533D] uppercase">Tracked Applications</p>
                  <p className="mt-2 text-3xl font-extrabold text-[#183D2F]">{overview.total_applications}</p>
                </div>
                <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-5">
                  <p className="text-xs font-bold text-[#46533D] uppercase">Flagged / Review Docs</p>
                  <p className="mt-2 text-3xl font-extrabold text-amber-800">{overview.flagged_documents}</p>
                </div>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-6">
                  <h3 className="font-bold text-sm text-[#183D2F] mb-4">Applications by Status</h3>
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={overview.applications_by_status || []}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#46533D22" />
                        <XAxis dataKey="status" tick={{ fill: '#183D2F', fontSize: 10 }} />
                        <YAxis allowDecimals={false} tick={{ fill: '#183D2F', fontSize: 11 }} />
                        <Tooltip />
                        <Bar dataKey="count" fill="#183D2F" radius={[6, 6, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-6">
                  <h3 className="font-bold text-sm text-[#183D2F] mb-4">Document Verification Distribution</h3>
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={overview.documents_by_status || []}
                          dataKey="count"
                          nameKey="status"
                          outerRadius={88}
                          label
                        >
                          {(overview.documents_by_status || []).map((_, idx) => (
                            <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Manage Scholarships */}
          {activeTab === 'scholarships' && (
            <div className="space-y-4 animate-fade-in-up">
              <div className="flex items-center justify-between">
                <h2 className="text-xl font-extrabold text-[#183D2F]">
                  Scholarship Records ({scholarships.length})
                </h2>
                <button
                  type="button"
                  onClick={openCreateSch}
                  className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-xs font-bold bg-[#183D2F] text-[#E9E5D8]"
                >
                  <Plus className="w-4 h-4" /> Add Scholarship
                </button>
              </div>

              <div className="overflow-x-auto rounded-2xl bg-[#F6F4EC] border border-[#46533D]/20">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[#183D2F] text-[#E9E5D8]">
                    <tr>
                      <th className="p-3.5">Scholarship Name</th>
                      <th className="p-3.5">Category</th>
                      <th className="p-3.5">State</th>
                      <th className="p-3.5">Amount</th>
                      <th className="p-3.5">Deadline</th>
                      <th className="p-3.5 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#46533D]/15">
                    {scholarships.map((s) => (
                      <tr key={s.id} className="hover:bg-white/60">
                        <td className="p-3.5 font-bold text-[#183D2F]">{s.name}</td>
                        <td className="p-3.5">{s.category_type}</td>
                        <td className="p-3.5">{s.state_eligibility}</td>
                        <td className="p-3.5 font-semibold">{s.amount}</td>
                        <td className="p-3.5">{s.last_date}</td>
                        <td className="p-3.5 text-right space-x-2 whitespace-nowrap">
                          <button
                            type="button"
                            onClick={() => openEditSch(s)}
                            className="p-1.5 rounded-lg bg-white border border-[#46533D]/20 text-[#183D2F]"
                          >
                            <Edit3 className="w-3.5 h-3.5" />
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDeleteScholarship(s.id)}
                            className="p-1.5 rounded-lg bg-white border border-rose-200 text-rose-700"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Document Review Queue */}
          {activeTab === 'documents' && (
            <div className="space-y-4 animate-fade-in-up">
              <h2 className="text-xl font-extrabold text-[#183D2F]">
                AI Document Screening &amp; Manual Review Queue ({docQueue.length})
              </h2>

              {docQueue.length === 0 ? (
                <div className="rounded-2xl bg-[#F6F4EC] p-8 text-center text-sm text-[#46533D]">
                  No documents uploaded by students yet.
                </div>
              ) : (
                docQueue.map((doc) => (
                  <div
                    key={doc.id}
                    className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/20 p-5 space-y-3"
                  >
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                      <div>
                        <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-[#183D2F] text-[#E9E5D8]">
                          AI Status: {doc.status}
                        </span>
                        <span className="ml-2 text-xs font-bold text-[#46533D]">
                          Student: {doc.student_name} ({doc.student_email})
                        </span>
                        <h4 className="mt-1 font-bold text-sm text-[#183D2F]">
                          {doc.document_label || doc.document_type} — {doc.filename}
                        </h4>
                      </div>
                      <span className="text-xs font-bold text-[#46533D]">
                        Admin Decision: {doc.admin_decision || 'Pending Review'}
                      </span>
                    </div>

                    <div className="rounded-xl bg-white p-3 border border-[#46533D]/15 text-xs space-y-1">
                      <p className="font-bold text-[#46533D]">
                        Anomaly Score: {Math.round((doc.anomaly_score || 0) * 100)}%
                      </p>
                      {(doc.issues || []).map((iss, idx) => (
                        <p key={idx}>• {iss}</p>
                      ))}
                    </div>

                    <div className="flex flex-col sm:flex-row gap-2">
                      <input
                        type="text"
                        placeholder="Reviewer notes (optional)..."
                        value={reviewNotes[doc.id] || ''}
                        onChange={(e) => setReviewNotes({ ...reviewNotes, [doc.id]: e.target.value })}
                        className="flex-1 px-3 py-2 rounded-xl bg-white border border-[#46533D]/25 text-xs"
                      />
                      <button
                        type="button"
                        onClick={() => handleReviewDocument(doc.id, 'Approved')}
                        className="inline-flex items-center gap-1 px-4 py-2 rounded-xl text-xs font-bold bg-emerald-800 text-white"
                      >
                        <CheckCircle2 className="w-3.5 h-3.5" /> Manually Approve
                      </button>
                      <button
                        type="button"
                        onClick={() => handleReviewDocument(doc.id, 'Rejected')}
                        className="inline-flex items-center gap-1 px-4 py-2 rounded-xl text-xs font-bold bg-rose-700 text-white"
                      >
                        <XCircle className="w-3.5 h-3.5" /> Reject / Request Re-upload
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          )}

          {/* Student Accounts */}
          {activeTab === 'students' && (
            <div className="space-y-4 animate-fade-in-up">
              <h2 className="text-xl font-extrabold text-[#183D2F]">
                Student Accounts ({students.length})
              </h2>
              <div className="overflow-x-auto rounded-2xl bg-[#F6F4EC] border border-[#46533D]/20">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[#183D2F] text-[#E9E5D8]">
                    <tr>
                      <th className="p-3.5">Name</th>
                      <th className="p-3.5">Email</th>
                      <th className="p-3.5">State / Category</th>
                      <th className="p-3.5">Profile %</th>
                      <th className="p-3.5">Status</th>
                      <th className="p-3.5 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#46533D]/15">
                    {students.map((st) => (
                      <tr key={st.id} className="hover:bg-white/60">
                        <td className="p-3.5 font-bold">{st.full_name}</td>
                        <td className="p-3.5">{st.email}</td>
                        <td className="p-3.5">{st.state} · {st.category}</td>
                        <td className="p-3.5 font-bold">{st.completion_percentage ?? 0}%</td>
                        <td className="p-3.5">
                          <span
                            className={`px-2.5 py-0.5 rounded-full font-bold ${
                              st.is_active ? 'bg-emerald-100 text-emerald-900' : 'bg-rose-100 text-rose-900'
                            }`}
                          >
                            {st.is_active ? 'Active' : 'Disabled'}
                          </span>
                        </td>
                        <td className="p-3.5 text-right">
                          <button
                            type="button"
                            onClick={() => handleToggleStudent(st.id)}
                            className="px-3 py-1.5 rounded-lg bg-[#183D2F] text-[#E9E5D8] font-bold"
                          >
                            {st.is_active ? 'Disable' : 'Activate'}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Broadcast Notifications */}
          {activeTab === 'notifications' && (
            <form
              onSubmit={handleBroadcast}
              className="max-w-2xl rounded-2xl bg-[#F6F4EC] border border-[#46533D]/20 p-6 space-y-4 animate-fade-in-up"
            >
              <h2 className="text-xl font-extrabold text-[#183D2F]">Broadcast Notification to Students</h2>
              <div>
                <label className="block text-xs font-bold mb-1">Notification Type</label>
                <select
                  value={broadcast.notification_type}
                  onChange={(e) => setBroadcast({ ...broadcast, notification_type: e.target.value })}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
                >
                  <option value="new_match">New Matching Scholarship</option>
                  <option value="deadline_approaching">Deadline Approaching</option>
                  <option value="submission_reminder">Application Submission Reminder</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-bold mb-1">Title</label>
                <input
                  type="text"
                  required
                  value={broadcast.title}
                  onChange={(e) => setBroadcast({ ...broadcast, title: e.target.value })}
                  placeholder="NSP Portal Extension Notice"
                  className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-bold mb-1">Message</label>
                <textarea
                  rows={4}
                  required
                  value={broadcast.message}
                  onChange={(e) => setBroadcast({ ...broadcast, message: e.target.value })}
                  placeholder="Reminder: Upload verified Income & Bonafide certificates before the closing window."
                  className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
                />
              </div>
              <button
                type="submit"
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl text-xs font-bold bg-[#183D2F] text-[#E9E5D8]"
              >
                <Send className="w-4 h-4" /> Send Broadcast Alert
              </button>
            </form>
          )}

          {/* System Activity */}
          {activeTab === 'activity' && (
            <div className="space-y-4 animate-fade-in-up">
              <h2 className="text-xl font-extrabold text-[#183D2F]">System Activity Logs</h2>
              <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/20 divide-y divide-[#46533D]/15">
                {activityLogs.map((log) => (
                  <div key={log.id} className="p-4 flex items-center justify-between gap-4 text-xs">
                    <div>
                      <span className="px-2 py-0.5 rounded bg-[#183D2F] text-[#E9E5D8] font-bold mr-2">
                        {log.action}
                      </span>
                      <span className="font-semibold text-[#183D2F]">{log.details}</span>
                    </div>
                    <span className="text-[#46533D] shrink-0">
                      {new Date(log.created_at).toLocaleString()}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </main>
      </div>

      {/* Create/Edit Scholarship Modal */}
      {schModalOpen && (
        <div className="fixed inset-0 z-50 bg-black/45 flex items-center justify-center p-4 overflow-y-auto">
          <form
            onSubmit={handleSaveScholarship}
            className="w-full max-w-2xl rounded-3xl bg-[#F6F4EC] p-6 space-y-4 shadow-2xl my-8"
          >
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-extrabold text-[#183D2F]">
                {editingSch ? 'Edit Scholarship' : 'Add New Scholarship'}
              </h3>
              <button type="button" onClick={() => setSchModalOpen(false)}>
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
              <div>
                <label className="font-bold block mb-1">Scholarship Name</label>
                <input
                  required
                  value={schForm.name}
                  onChange={(e) => setSchForm({ ...schForm, name: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-white border border-[#46533D]/25"
                />
              </div>
              <div>
                <label className="font-bold block mb-1">Organization</label>
                <input
                  required
                  value={schForm.organization}
                  onChange={(e) => setSchForm({ ...schForm, organization: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-white border border-[#46533D]/25"
                />
              </div>
              <div>
                <label className="font-bold block mb-1">Scholarship Amount</label>
                <input
                  required
                  value={schForm.amount}
                  onChange={(e) => setSchForm({ ...schForm, amount: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-white border border-[#46533D]/25"
                />
              </div>
              <div>
                <label className="font-bold block mb-1">Category Type</label>
                <select
                  value={schForm.category_type}
                  onChange={(e) => setSchForm({ ...schForm, category_type: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-white border border-[#46533D]/25"
                >
                  {SCHOLARSHIP_TYPES.map((t) => (
                    <option key={t} value={t}>{t}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="font-bold block mb-1">State Eligibility</label>
                <select
                  value={schForm.state_eligibility}
                  onChange={(e) => setSchForm({ ...schForm, state_eligibility: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-white border border-[#46533D]/25"
                >
                  {INDIAN_STATES.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="font-bold block mb-1">Education Level</label>
                <select
                  value={schForm.education_level}
                  onChange={(e) => setSchForm({ ...schForm, education_level: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-white border border-[#46533D]/25"
                >
                  <option value="All">All</option>
                  {EDUCATION_LEVELS.map((l) => (
                    <option key={l} value={l}>{l}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="font-bold block mb-1">Allowed Categories (comma-separated or All)</label>
                <input
                  value={schForm.allowed_categories}
                  onChange={(e) => setSchForm({ ...schForm, allowed_categories: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-white border border-[#46533D]/25"
                />
              </div>
              <div>
                <label className="font-bold block mb-1">Min Percentage (%) / Max Income (₹)</label>
                <div className="flex gap-2">
                  <input
                    type="number"
                    value={schForm.min_percentage}
                    onChange={(e) => setSchForm({ ...schForm, min_percentage: e.target.value })}
                    placeholder="Min %"
                    className="w-1/2 px-3 py-2 rounded-xl bg-white border border-[#46533D]/25"
                  />
                  <input
                    type="number"
                    value={schForm.max_income}
                    onChange={(e) => setSchForm({ ...schForm, max_income: e.target.value })}
                    placeholder="Max ₹ (0=None)"
                    className="w-1/2 px-3 py-2 rounded-xl bg-white border border-[#46533D]/25"
                  />
                </div>
              </div>
              <div>
                <label className="font-bold block mb-1">Last Date to Apply</label>
                <input
                  type="date"
                  required
                  value={schForm.last_date}
                  onChange={(e) => setSchForm({ ...schForm, last_date: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-white border border-[#46533D]/25"
                />
              </div>
              <div>
                <label className="font-bold block mb-1">Official Application Link</label>
                <input
                  type="url"
                  required
                  value={schForm.official_link}
                  onChange={(e) => setSchForm({ ...schForm, official_link: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-white border border-[#46533D]/25"
                />
              </div>
            </div>

            <div className="text-xs space-y-3">
              <div>
                <label className="font-bold block mb-1">Required Documents (comma-separated)</label>
                <input
                  required
                  value={schForm.required_documents}
                  onChange={(e) => setSchForm({ ...schForm, required_documents: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-white border border-[#46533D]/25"
                />
              </div>
              <div>
                <label className="font-bold block mb-1">Eligibility Criteria Summary</label>
                <textarea
                  rows={2}
                  required
                  value={schForm.eligibility_criteria}
                  onChange={(e) => setSchForm({ ...schForm, eligibility_criteria: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-white border border-[#46533D]/25"
                />
              </div>
              <div>
                <label className="font-bold block mb-1">Description</label>
                <textarea
                  rows={2}
                  required
                  value={schForm.description}
                  onChange={(e) => setSchForm({ ...schForm, description: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-white border border-[#46533D]/25"
                />
              </div>
            </div>

            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setSchModalOpen(false)}
                className="px-4 py-2 rounded-xl text-xs font-bold border border-[#46533D]/25"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-5 py-2 rounded-xl text-xs font-bold bg-[#183D2F] text-[#E9E5D8]"
              >
                Save Scholarship
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
