import React, { useState, useEffect } from 'react';
import { Bell, CheckCheck, ExternalLink } from 'lucide-react';
import { api } from '../../services/api';
import { useNavigate } from 'react-router-dom';

export const NotificationsDropdown: React.FC = () => {
  const [open, setOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [notifications, setNotifications] = useState<any[]>([]);
  const navigate = useNavigate();

  const fetchNotifs = async () => {
    try {
      const data = await api.getNotifications();
      setUnreadCount(data.unread_count);
      setNotifications(data.notifications);
    } catch {
      // Ignore background notification fetch errors
    }
  };

  useEffect(() => {
    fetchNotifs();
    const interval = setInterval(fetchNotifs, 15000);
    return () => clearInterval(interval);
  }, []);

  const handleMarkAll = async () => {
    try {
      await api.markAllNotificationsRead();
      setUnreadCount(0);
      setNotifications(prev => prev.map(n => ({ ...n, is_read: true })));
    } catch (e) {
      console.error(e);
    }
  };

  const handleItemClick = async (n: any) => {
    try {
      if (!n.is_read) {
        await api.markNotificationRead(n.id);
        setUnreadCount(prev => Math.max(0, prev - 1));
      }
      setOpen(false);
      if (n.link_url) {
        navigate(n.link_url);
      }
    } catch (e) {
      console.error(e);
    }
  };

  return (
    <div className="relative">
      <button
        onClick={() => setOpen(!open)}
        className="relative p-2 text-academic-graphite hover:text-academic-ink rounded-md transition-colors"
        title="Notifications"
      >
        <Bell className="w-5 h-5" />
        {unreadCount > 0 && (
          <span className="absolute top-1 right-1 w-4 h-4 bg-academic-orange text-white text-[10px] font-bold rounded-full flex items-center justify-center">
            {unreadCount}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 mt-2 w-80 sm:w-96 bg-academic-paper border border-academic-border shadow-academic-lg rounded-md z-50 overflow-hidden">
          <div className="px-4 py-3 border-b border-academic-border flex items-center justify-between bg-academic-ivory">
            <h4 className="font-editorial text-sm font-semibold text-academic-ink">Academic Notifications</h4>
            {unreadCount > 0 && (
              <button
                onClick={handleMarkAll}
                className="text-xs text-academic-forest hover:underline flex items-center gap-1 font-medium"
              >
                <CheckCheck className="w-3.5 h-3.5" /> Mark all read
              </button>
            )}
          </div>

          <div className="max-h-80 overflow-y-auto divide-y divide-academic-borderSubtle">
            {notifications.length === 0 ? (
              <div className="p-6 text-center text-xs text-academic-graphite">
                No notifications in your academic feed.
              </div>
            ) : (
              notifications.map((n) => (
                <div
                  key={n.id}
                  onClick={() => handleItemClick(n)}
                  className={`p-3 text-xs cursor-pointer hover:bg-academic-ivory transition-colors ${
                    !n.is_read ? 'bg-academic-sage/30' : ''
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <p className="font-semibold text-academic-ink">{n.title}</p>
                    {!n.is_read && <span className="w-2 h-2 rounded-full bg-academic-orange shrink-0 mt-1" />}
                  </div>
                  <p className="text-academic-graphite mt-1 leading-relaxed">{n.message}</p>
                  <div className="mt-2 flex items-center justify-between text-[10px] text-academic-muted">
                    <span>{new Date(n.created_at).toLocaleDateString()}</span>
                    {n.link_url && (
                      <span className="flex items-center gap-1 text-academic-forest">
                        View <ExternalLink className="w-2.5 h-2.5" />
                      </span>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
};
