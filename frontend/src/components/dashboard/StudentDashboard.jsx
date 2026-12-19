import React, { useCallback, useEffect, useState } from 'react';
import {
  LayoutDashboard,
  UserCircle,
  Compass,
  BrainCircuit,
  ShieldCheck,
  Bookmark,
  ClipboardList,
  Bot,
  Bell,
  Settings,
  LogOut,
  Menu,
  X,
} from 'lucide-react';
import BrandLogo from '../BrandLogo';
import OverviewTab from './OverviewTab';
import ProfileTab from './ProfileTab';
import DiscoverTab from './DiscoverTab';
import RecommendationsTab from './RecommendationsTab';
import DocumentVerificationTab from './DocumentVerificationTab';
import ApplicationTrackerTab from './ApplicationTrackerTab';
import NotificationsTab from './NotificationsTab';
import SettingsTab from './SettingsTab';
import ScholarshipCard from '../ScholarshipCard';
import ScholarBotWidget from '../ScholarBotWidget';
import {
  scholarshipsAPI,
  recommendationsAPI,
  documentsAPI,
  applicationsAPI,
  notificationsAPI,
} from '../../services/api';

const SIDEBAR_ITEMS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'profile', label: 'My Profile', icon: UserCircle },
  { id: 'discover', label: 'Discover Scholarships', icon: Compass },
  { id: 'recommendations', label: 'AI Recommendations', icon: BrainCircuit },
  { id: 'documents', label: 'Document Verification', icon: ShieldCheck },
  { id: 'saved', label: 'Saved Scholarships', icon: Bookmark },
  { id: 'tracker', label: 'Application Tracker', icon: ClipboardList },
  { id: 'scholarbot', label: 'ScholarBot', icon: Bot },
  { id: 'notifications', label: 'Notifications', icon: Bell },
  { id: 'settings', label: 'Settings', icon: Settings },
  { id: 'logout', label: 'Logout', icon: LogOut },
];

export default function StudentDashboard({ user, profile, setProfile, onLogout }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const [scholarships, setScholarships] = useState([]);
  const [savedIds, setSavedIds] = useState([]);
  const [recommendations, setRecommendations] = useState({
    eligible: [],
    possibly_eligible: [],
    not_eligible: [],
  });
  const [recLoading, setRecLoading] = useState(false);
  const [documents, setDocuments] = useState([]);
  const [applications, setApplications] = useState([]);
  const [notifications, setNotifications] = useState([]);

  const [shareProfileConsent, setShareProfileConsent] = useState(true);
  const [botPrompt, setBotPrompt] = useState('');
  const [botOpen, setBotOpen] = useState(false);
  const [toast, setToast] = useState('');

  const showToast = (msg) => {
    setToast(msg);
    setTimeout(() => setToast(''), 3200);
  };

  const loadAllData = useCallback(async () => {
    try {
      const [schRes, savedRes, docRes, appRes, notifRes] = await Promise.all([
        scholarshipsAPI.list({ limit: 100 }),
        scholarshipsAPI.savedIds(),
        documentsAPI.list(),
        applicationsAPI.list(),
        notificationsAPI.list(),
      ]);
      setScholarships(schRes.items || []);
      setSavedIds(savedRes.saved_ids || []);
      setDocuments(docRes.items || []);
      setApplications(appRes.items || []);
      setNotifications(notifRes.items || []);
    } catch {
      // handled gracefully
    }
  }, []);

  const loadRecommendations = useCallback(async () => {
    setRecLoading(true);
    try {
      const res = await recommendationsAPI.predict();
      setRecommendations(res);
    } catch {
      // ignore
    } finally {
      setRecLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAllData();
    loadRecommendations();
  }, [loadAllData, loadRecommendations]);

  const handleToggleSave = async (scholarshipId) => {
    try {
      const res = await scholarshipsAPI.toggleSave(scholarshipId);
      setSavedIds(res.saved_ids || []);
      showToast(res.saved ? 'Scholarship saved to bookmarks.' : 'Removed from saved scholarships.');
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleTrackApplication = async (scholarship) => {
    try {
      await applicationsAPI.createOrUpdate({
        scholarship_id: scholarship.id,
        status: 'Application Started',
        application_date: new Date().toISOString().slice(0, 10),
        notes: 'Started via SCHOLARAI dashboard.',
      });
      const appRes = await applicationsAPI.list();
      setApplications(appRes.items || []);
      showToast(`Added "${scholarship.name}" to Application Tracker.`);
      setActiveTab('tracker');
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleAskBot = (promptText) => {
    setBotPrompt(promptText);
    setBotOpen(true);
  };

  const unreadCount = notifications.filter((n) => !n.is_read).length;
  const savedScholarships = scholarships.filter((s) => savedIds.includes(s.id));

  return (
    <div className="min-h-screen bg-[#E9E5D8] flex">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed lg:sticky top-0 left-0 z-50 h-screen w-72 bg-[#183D2F] text-[#E9E5D8] flex flex-col justify-between transition-transform duration-300 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="p-5 overflow-y-auto">
          <div className="flex items-center justify-between mb-7">
            <BrandLogo dark size="sm" />
            <button
              type="button"
              onClick={() => setSidebarOpen(false)}
              className="lg:hidden p-1.5 rounded-lg hover:bg-[#46533D]"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          <nav className="space-y-1">
            {SIDEBAR_ITEMS.map((item) => {
              const Icon = item.icon;
              const active = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => {
                    if (item.id === 'logout') {
                      onLogout();
                      return;
                    }
                    setActiveTab(item.id);
                    setSidebarOpen(false);
                  }}
                  className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl text-xs font-bold transition-all ${
                    active
                      ? 'bg-[#E9E5D8] text-[#183D2F] shadow-sm'
                      : item.id === 'logout'
                      ? 'text-rose-200 hover:bg-rose-900/30 mt-3'
                      : 'text-[#E9E5D8]/85 hover:bg-[#46533D]/60'
                  }`}
                >
                  <span className="flex items-center gap-3">
                    <Icon className="w-4 h-4 shrink-0" />
                    <span>{item.label}</span>
                  </span>
                  {item.id === 'notifications' && unreadCount > 0 && (
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-extrabold ${
                        active ? 'bg-[#183D2F] text-[#E9E5D8]' : 'bg-[#E9E5D8] text-[#183D2F]'
                      }`}
                    >
                      {unreadCount}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>
        </div>

        <div className="p-4 border-t border-[#E9E5D8]/15 text-xs">
          <p className="font-bold truncate">{user?.full_name}</p>
          <p className="text-[#E9E5D8]/70 truncate">
            {profile?.state || user?.state} · {profile?.category || user?.category}
          </p>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Bar */}
        <header className="sticky top-0 z-30 h-16 bg-[#E9E5D8]/90 backdrop-blur-md border-b border-[#46533D]/15 px-4 sm:px-8 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-xl bg-[#F6F4EC] text-[#183D2F]"
              aria-label="Open Sidebar"
            >
              <Menu className="w-5 h-5" />
            </button>
            <h1 className="text-sm sm:text-base font-extrabold text-[#183D2F] capitalize">
              {SIDEBAR_ITEMS.find((i) => i.id === activeTab)?.label || 'Dashboard'}
            </h1>
          </div>

          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setActiveTab('notifications')}
              className="relative p-2.5 rounded-xl bg-[#F6F4EC] border border-[#46533D]/20 text-[#183D2F] hover:bg-white"
              aria-label="Notifications"
            >
              <Bell className="w-4 h-4" />
              {unreadCount > 0 && (
                <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-[#183D2F] text-[#E9E5D8] text-[10px] font-bold flex items-center justify-center">
                  {unreadCount}
                </span>
              )}
            </button>
          </div>
        </header>

        {toast && (
          <div className="mx-4 sm:mx-8 mt-4 p-3 rounded-xl bg-[#183D2F] text-[#E9E5D8] text-xs font-bold shadow-md">
            {toast}
          </div>
        )}

        <main className="flex-1 p-4 sm:p-8 max-w-7xl w-full mx-auto">
          {activeTab === 'overview' && (
            <OverviewTab
              user={user}
              profile={profile}
              recommendations={recommendations}
              savedIds={savedIds}
              applications={applications}
              documents={documents}
              onNavigateTab={setActiveTab}
            />
          )}

          {activeTab === 'profile' && (
            <ProfileTab
              profile={profile}
              onProfileUpdated={(updated) => {
                setProfile(updated);
                loadRecommendations();
                loadAllData();
              }}
            />
          )}

          {activeTab === 'discover' && (
            <DiscoverTab
              scholarships={scholarships}
              savedIds={savedIds}
              onToggleSave={handleToggleSave}
              onTrackApplication={handleTrackApplication}
              onAskBot={handleAskBot}
            />
          )}

          {activeTab === 'recommendations' && (
            <RecommendationsTab
              recommendations={recommendations}
              loading={recLoading}
              onRefresh={loadRecommendations}
              onTrackApplication={handleTrackApplication}
              onAskBot={handleAskBot}
            />
          )}

          {activeTab === 'documents' && (
            <DocumentVerificationTab
              documents={documents}
              onDocumentsChanged={loadAllData}
              onAskBot={handleAskBot}
            />
          )}

          {activeTab === 'saved' && (
            <div className="space-y-6 animate-fade-in-up">
              <div>
                <h2 className="text-2xl font-extrabold text-[#183D2F]">Saved Scholarships</h2>
                <p className="text-xs sm:text-sm text-[#46533D]">
                  Your bookmarked scholarships for quick comparison and application planning.
                </p>
              </div>
              {savedScholarships.length === 0 ? (
                <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-10 text-center text-sm text-[#46533D]">
                  No saved scholarships yet. Browse Discover Scholarships to bookmark opportunities.
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
                  {savedScholarships.map((s) => (
                    <ScholarshipCard
                      key={s.id}
                      scholarship={s}
                      isSaved
                      onToggleSave={handleToggleSave}
                      onTrackApplication={handleTrackApplication}
                      onAskBot={(sch) => handleAskBot(`What are the key criteria for "${sch.name}"?`)}
                    />
                  ))}
                </div>
              )}
            </div>
          )}

          {activeTab === 'tracker' && (
            <ApplicationTrackerTab
              applications={applications}
              scholarships={scholarships}
              onRefresh={loadAllData}
            />
          )}

          {activeTab === 'scholarbot' && (
            <div className="space-y-4 animate-fade-in-up">
              <div>
                <h2 className="text-2xl font-extrabold text-[#183D2F]">ScholarBot AI Assistant</h2>
                <p className="text-xs sm:text-sm text-[#46533D]">
                  Ask personalized questions grounded in verified scholarship records and your profile consent.
                </p>
              </div>
              <ScholarBotWidget
                embedded
                shareProfileConsent={shareProfileConsent}
                onToggleConsent={setShareProfileConsent}
              />
            </div>
          )}

          {activeTab === 'notifications' && (
            <NotificationsTab notifications={notifications} onRefresh={loadAllData} />
          )}

          {activeTab === 'settings' && (
            <SettingsTab
              shareProfileConsent={shareProfileConsent}
              onToggleConsent={setShareProfileConsent}
            />
          )}
        </main>
      </div>

      {/* Floating ScholarBot Widget (hidden when already in dedicated ScholarBot tab) */}
      {activeTab !== 'scholarbot' && (
        <ScholarBotWidget
          shareProfileConsent={shareProfileConsent}
          onToggleConsent={setShareProfileConsent}
          externalPrompt={botPrompt}
          onClearExternalPrompt={() => setBotPrompt('')}
          isOpenExternal={botOpen}
          onCloseExternal={() => setBotOpen(false)}
        />
      )}
    </div>
  );
}
