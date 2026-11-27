import React from 'react';
import { useAuthStore } from '../../store/authStore';
import { Sun, Moon, Monitor, LogOut, GraduationCap, Shield, BookOpen, Layers } from 'lucide-react';
import { NotificationsDropdown } from './NotificationsDropdown';
import { useNavigate } from 'react-router-dom';
import { api } from '../../services/api';

export const Header: React.FC = () => {
  const { user, theme, setTheme, logout, setAuth } = useAuthStore();
  const navigate = useNavigate();

  // Quick switch role utility to allow easy evaluation of all 4 roles
  const handleQuickSwitchRole = async (targetRole: 'admin' | 'hod' | 'teacher' | 'student') => {
    const creds = {
      admin: { email: 'admin@eduai.edu', password: 'admin123' },
      hod: { email: 'hod.cs@eduai.edu', password: 'hod123' },
      teacher: { email: 'teacher.alan@eduai.edu', password: 'teacher123' },
      student: { email: 'student1@eduai.edu', password: 'student123' },
    }[targetRole];

    try {
      const res = await api.login(creds);
      setAuth(res.user, res.access_token);
      navigate(targetRole === 'student' ? '/dashboard' : (targetRole === 'teacher' ? '/teacher/dashboard' : (targetRole === 'hod' ? '/hod/dashboard' : '/admin/dashboard')));
    } catch (e) {
      console.error(e);
    }
  };

  const getRoleIcon = () => {
    switch (user?.role) {
      case 'admin': return <Shield className="w-3.5 h-3.5 text-academic-forest" />;
      case 'hod': return <Layers className="w-3.5 h-3.5 text-academic-orange" />;
      case 'teacher': return <BookOpen className="w-3.5 h-3.5 text-academic-forest" />;
      default: return <GraduationCap className="w-3.5 h-3.5 text-academic-forest" />;
    }
  };

  return (
    <header className="h-16 border-b border-academic-border bg-academic-paper px-6 flex items-center justify-between sticky top-0 z-40 transition-colors">
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded bg-academic-forest flex items-center justify-center text-white font-editorial text-lg font-bold">
            E
          </div>
          <div>
            <h1 className="font-editorial text-base font-bold text-academic-ink tracking-tight">EduAI</h1>
            <p className="text-[10px] text-academic-graphite uppercase tracking-widest font-mono">University Platform</p>
          </div>
        </div>

        {/* Quick Role Switcher Bar */}
        <div className="hidden md:flex items-center ml-4 lg:ml-8 bg-academic-ivory border border-academic-border rounded-md p-0.5 text-xs">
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
      </div>

      <div className="flex items-center gap-3">
        {/* Theme Mode Selector */}
        <div className="flex items-center border border-academic-border rounded-md p-0.5 bg-academic-ivory">
          <button
            onClick={() => setTheme('light')}
            className={`p-1.5 rounded transition-all ${theme === 'light' ? 'bg-academic-paper text-academic-ink shadow-academic-sm' : 'text-academic-graphite'}`}
            title="Light Theme (Warm Ivory)"
          >
            <Sun className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={() => setTheme('dark')}
            className={`p-1.5 rounded transition-all ${theme === 'dark' ? 'bg-academic-paper text-academic-ink shadow-academic-sm' : 'text-academic-graphite'}`}
            title="Dark Theme (Deep Charcoal)"
          >
            <Moon className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={() => setTheme('system')}
            className={`p-1.5 rounded transition-all ${theme === 'system' ? 'bg-academic-paper text-academic-ink shadow-academic-sm' : 'text-academic-graphite'}`}
            title="System Theme"
          >
            <Monitor className="w-3.5 h-3.5" />
          </button>
        </div>

        {/* In-App Notifications */}
        <NotificationsDropdown />

        {/* User Profile Pill */}
        <div className="flex items-center gap-2 pl-3 border-l border-academic-border">
          <div className="w-8 h-8 rounded-full bg-academic-sage flex items-center justify-center font-editorial font-bold text-academic-forest text-xs">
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
            className="p-1.5 text-academic-graphite hover:text-academic-orange rounded transition-colors ml-1"
            title="Sign Out"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </header>
  );
};
