import React, { useEffect, useState } from 'react';
import { useAuthStore } from '../../store/authStore';
import { Sun, Moon, Monitor, LogOut, GraduationCap, Shield, BookOpen, Layers, Menu, X } from 'lucide-react';
import { NotificationsDropdown } from './NotificationsDropdown';
import { useNavigate } from 'react-router-dom';
import { api } from '../../services/api';

interface HeaderProps {
  mobileNavOpen?: boolean;
  onToggleMobileNav?: () => void;
}

export const Header: React.FC<HeaderProps> = ({ mobileNavOpen, onToggleMobileNav }) => {
  const { user, theme, setTheme, logout, setAuth } = useAuthStore();
  const navigate = useNavigate();
  const [demoEnabled, setDemoEnabled] = useState(false);

  useEffect(() => {
    api
      .demoStatus()
      .then((res) => setDemoEnabled(Boolean(res?.allow_demo_autologin)))
      .catch(() => setDemoEnabled(false));
  }, []);

  const handleQuickSwitchRole = async (targetRole: 'admin' | 'hod' | 'teacher' | 'student') => {
    try {
      const res = await api.demoLogin(targetRole);
      setAuth(res.user, res.access_token);
      navigate(
        targetRole === 'student'
          ? '/dashboard'
          : targetRole === 'teacher'
          ? '/teacher/dashboard'
          : targetRole === 'hod'
          ? '/hod/dashboard'
          : '/admin/dashboard'
      );
    } catch (e) {
      console.error(e);
    }
  };

  const getRoleIcon = () => {
    switch (user?.role) {
      case 'admin':
        return <Shield className="w-3.5 h-3.5 text-academic-forest" />;
      case 'hod':
        return <Layers className="w-3.5 h-3.5 text-academic-orange" />;
      case 'teacher':
        return <BookOpen className="w-3.5 h-3.5 text-academic-forest" />;
      default:
        return <GraduationCap className="w-3.5 h-3.5 text-academic-forest" />;
    }
  };

  return (
    <header className="h-16 border-b border-academic-border bg-academic-paper px-3 sm:px-6 flex items-center justify-between gap-2 sticky top-0 z-40 transition-colors">
      <div className="flex items-center gap-2 sm:gap-4 min-w-0">
        {onToggleMobileNav && (
          <button
            type="button"
            aria-label="Toggle navigation menu"
            onClick={onToggleMobileNav}
            className="md:hidden p-1.5 rounded border border-academic-border bg-academic-ivory text-academic-ink shrink-0"
          >
            {mobileNavOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        )}
        <div className="flex items-center gap-2 shrink-0">
          <div className="w-8 h-8 rounded bg-academic-forest flex items-center justify-center text-white font-editorial text-lg font-bold shrink-0">
            E
          </div>
          <div className="whitespace-nowrap">
            <h1 className="font-editorial text-sm sm:text-base font-bold text-academic-ink tracking-tight leading-tight">EduAI</h1>
            <p className="hidden sm:block text-[10px] text-academic-graphite uppercase tracking-wider font-mono">University Platform</p>
          </div>
        </div>

        {/* Server-Gated Demo Role Switcher Bar */}
        {demoEnabled && (
          <div className="hidden md:flex items-center ml-2 lg:ml-6 bg-academic-ivory border border-academic-border rounded-md p-0.5 text-xs shrink-0">
            <span className="px-2 text-[10px] font-mono text-academic-graphite uppercase">Role:</span>
            {(['student', 'teacher', 'hod', 'admin'] as const).map((r) => (
              <button
                key={r}
                onClick={() => handleQuickSwitchRole(r)}
                className={`px-2.5 py-1 rounded text-xs capitalize transition-all ${
                  user?.role === r
                    ? 'bg-academic-paper text-academic-forest font-semibold shadow-academic-sm border border-academic-border'
                    : 'text-academic-graphite hover:text-academic-ink'
                }`}
              >
                {r}
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="flex items-center gap-1.5 sm:gap-3 shrink-0">
        {/* Theme Mode Selector */}
        <div className="flex items-center border border-academic-border rounded-md p-0.5 bg-academic-ivory">
          <button
            onClick={() => setTheme('light')}
            className={`p-1 sm:p-1.5 rounded transition-all ${
              theme === 'light' ? 'bg-academic-paper text-academic-ink shadow-academic-sm' : 'text-academic-graphite'
            }`}
            title="Light Theme (Warm Ivory)"
          >
            <Sun className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={() => setTheme('dark')}
            className={`p-1 sm:p-1.5 rounded transition-all ${
              theme === 'dark' ? 'bg-academic-paper text-academic-ink shadow-academic-sm' : 'text-academic-graphite'
            }`}
            title="Dark Theme (Deep Charcoal)"
          >
            <Moon className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={() => setTheme('system')}
            className={`hidden sm:inline-flex p-1.5 rounded transition-all ${
              theme === 'system' ? 'bg-academic-paper text-academic-ink shadow-academic-sm' : 'text-academic-graphite'
            }`}
            title="System Theme"
          >
            <Monitor className="w-3.5 h-3.5" />
          </button>
        </div>

        {/* In-App Notifications */}
        <NotificationsDropdown />

        {/* User Profile Pill */}
        <div className="flex items-center gap-1.5 sm:gap-2 pl-1.5 sm:pl-3 border-l border-academic-border">
          <div className="w-7 h-7 sm:w-8 sm:h-8 rounded-full bg-academic-sage flex items-center justify-center font-editorial font-bold text-academic-forest text-xs shrink-0">
            {user?.full_name ? user.full_name[0] : 'U'}
          </div>
          <div className="hidden sm:block text-left">
            <p className="text-xs font-semibold text-academic-ink leading-tight">{user?.full_name}</p>
            <div className="flex items-center gap-1 text-[10px] text-academic-graphite capitalize">
              {getRoleIcon()}
              <span>{user?.role}</span>
            </div>
          </div>
          <button
            onClick={logout}
            aria-label="Sign Out"
            className="p-1.5 text-academic-graphite hover:text-academic-orange rounded transition-colors shrink-0"
            title="Sign Out"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </header>
  );
};
