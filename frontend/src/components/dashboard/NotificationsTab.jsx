import React from 'react';
import {
  Bell,
  CalendarClock,
  Sparkles,
  FileWarning,
  Send,
  FileCheck2,
  CheckCheck,
} from 'lucide-react';
import { notificationsAPI } from '../../services/api';

const TYPE_META = {
  deadline_approaching: { label: 'Deadline Approaching', icon: CalendarClock, color: 'bg-amber-100 text-amber-900' },
  new_match: { label: 'New Matching Scholarship', icon: Sparkles, color: 'bg-emerald-100 text-emerald-900' },
  missing_document: { label: 'Missing Document Alert', icon: FileWarning, color: 'bg-rose-100 text-rose-900' },
  submission_reminder: { label: 'Submission Reminder', icon: Send, color: 'bg-blue-100 text-blue-900' },
  document_update: { label: 'Document Verification Update', icon: FileCheck2, color: 'bg-indigo-100 text-indigo-900' },
};

export default function NotificationsTab({ notifications, onRefresh }) {
  const handleMarkRead = async (id) => {
    await notificationsAPI.markRead(id);
    await onRefresh();
  };

  const handleMarkAllRead = async () => {
    await notificationsAPI.markAllRead();
    await onRefresh();
  };

  return (
    <div className="space-y-6 animate-fade-in-up max-w-4xl">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-extrabold text-[#183D2F]">Smart Deadline &amp; Alert Center</h2>
          <p className="text-xs sm:text-sm text-[#46533D]">
            Automated reminders for approaching deadlines, new matches, missing documents, and verification updates.
          </p>
        </div>
        {notifications.some((n) => !n.is_read) && (
          <button
            type="button"
            onClick={handleMarkAllRead}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-bold bg-[#183D2F] text-[#E9E5D8] self-start"
          >
            <CheckCheck className="w-4 h-4" /> Mark All Read
          </button>
        )}
      </div>

      {notifications.length === 0 ? (
        <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-10 text-center text-sm text-[#46533D]">
          <Bell className="w-8 h-8 mx-auto mb-2 opacity-50" />
          You&apos;re all caught up! Smart deadline alerts appear here automatically.
        </div>
      ) : (
        <div className="space-y-3">
          {notifications.map((n) => {
            const meta = TYPE_META[n.notification_type] || TYPE_META.deadline_approaching;
            const Icon = meta.icon;
            return (
              <div
                key={n.id}
                className={`rounded-2xl p-4 sm:p-5 border transition-all flex items-start justify-between gap-4 ${
                  n.is_read
                    ? 'bg-[#F6F4EC]/70 border-[#46533D]/15 opacity-80'
                    : 'bg-white border-[#183D2F]/35 shadow-sm'
                }`}
              >
                <div className="flex items-start gap-3.5">
                  <div className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${meta.color}`}>
                    <Icon className="w-5 h-5" />
                  </div>
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${meta.color}`}>
                        {meta.label}
                      </span>
                      {!n.is_read && (
                        <span className="w-2 h-2 rounded-full bg-[#183D2F]" title="Unread" />
                      )}
                    </div>
                    <h4 className="mt-1 font-bold text-sm text-[#183D2F]">{n.title}</h4>
                    <p className="mt-1 text-xs text-[#46533D] leading-relaxed">{n.message}</p>
                    <p className="mt-1.5 text-[10px] text-[#46533D]/70">
                      {new Date(n.created_at).toLocaleString()}
                    </p>
                  </div>
                </div>

                {!n.is_read && (
                  <button
                    type="button"
                    onClick={() => handleMarkRead(n.id)}
                    className="shrink-0 px-3 py-1.5 rounded-xl text-xs font-bold bg-[#E9E5D8] text-[#183D2F] hover:bg-[#183D2F] hover:text-[#E9E5D8] transition-colors"
                  >
                    Mark Read
                  </button>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
