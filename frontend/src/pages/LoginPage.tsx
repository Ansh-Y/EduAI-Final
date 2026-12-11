import React, { useEffect, useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import { api } from '../services/api';
import { GraduationCap, Shield, BookOpen, Layers, ArrowRight } from 'lucide-react';

export const LoginPage: React.FC = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [demoEnabled, setDemoEnabled] = useState(false);
  const [institutionName, setInstitutionName] = useState('Demo University');

  const { setAuth } = useAuthStore();
  const navigate = useNavigate();

  useEffect(() => {
    api
      .demoStatus()
      .then((res) => setDemoEnabled(Boolean(res?.allow_demo_autologin)))
      .catch(() => setDemoEnabled(false));
    api
      .getBranding()
      .then((res) => {
        if (res?.name) setInstitutionName(res.name);
      })
      .catch(() => {});
  }, []);

  const routeForRole = (role: string) => {
    if (role === 'admin') return '/admin/dashboard';
    if (role === 'hod') return '/hod/dashboard';
    if (role === 'teacher') return '/teacher/dashboard';
    return '/dashboard';
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await api.login({ email, password });
      setAuth(res.user, res.access_token);
      navigate(routeForRole(res.user.role));
    } catch (err: any) {
      setError(err.message || 'Authentication failed. Please verify credentials.');
    } finally {
      setLoading(false);
    }
  };

  const handleDemoLogin = async (role: 'student' | 'teacher' | 'hod' | 'admin') => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.demoLogin(role);
      setAuth(res.user, res.access_token);
      navigate(routeForRole(res.user.role));
    } catch (err: any) {
      setError(err.message || 'Demo login unavailable.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-academic-ivory flex flex-col justify-center py-12 sm:px-6 lg:px-8 transition-colors">
      <div className="sm:mx-auto sm:w-full sm:max-w-md text-center">
        <div className="inline-flex items-center justify-center w-12 h-12 rounded bg-academic-forest text-white font-editorial text-2xl font-bold mb-4 shadow-academic-md">
          E
        </div>
        <h2 className="font-editorial text-3xl font-bold tracking-tight text-academic-ink">
          EduAI University
        </h2>
        <p className="mt-1 text-xs font-mono uppercase tracking-widest text-academic-forest font-semibold">
          {institutionName}
        </p>
        <p className="mt-2 text-sm text-academic-graphite font-serif italic">
          Automated Curricular Excellence &amp; Adaptive Learning Platform
        </p>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md">
        <div className="bg-academic-paper py-8 px-6 sm:px-10 border border-academic-border rounded-lg shadow-academic-lg">
          {error && (
            <div className="mb-4 p-3 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 rounded text-xs">
              {error}
            </div>
          )}

          <form className="space-y-5" onSubmit={handleLogin}>
            <div>
              <label className="block text-xs font-semibold text-academic-ink uppercase font-mono tracking-wider">
                Academic Email Address
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 block w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded-md text-academic-ink text-sm focus:outline-none focus:ring-1 focus:ring-academic-forest"
                placeholder="scholar@eduai.edu"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-academic-ink uppercase font-mono tracking-wider">
                Password
              </label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="mt-1 block w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded-md text-academic-ink text-sm focus:outline-none focus:ring-1 focus:ring-academic-forest"
                placeholder="••••••••"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full flex justify-center items-center gap-2 py-2.5 px-4 border border-transparent rounded-md shadow-academic-sm text-sm font-medium text-white bg-academic-forest hover:bg-academic-forestHover focus:outline-none transition-all disabled:opacity-50"
            >
              {loading ? 'Authenticating...' : 'Sign In to Workspace'}
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          {demoEnabled && (
            <div className="mt-6 pt-6 border-t border-academic-borderSubtle">
              <p className="text-[11px] font-mono uppercase tracking-widest text-academic-graphite text-center mb-3">
                One-Click Evaluator Roles
              </p>
              <div className="grid grid-cols-2 gap-2 text-xs">
                <button
                  type="button"
                  disabled={loading}
                  onClick={() => handleDemoLogin('student')}
                  className="flex items-center gap-1.5 p-2 bg-academic-ivory hover:bg-academic-sage/50 border border-academic-border rounded text-left transition-colors"
                >
                  <GraduationCap className="w-3.5 h-3.5 text-academic-forest shrink-0" />
                  <span className="truncate">Student Scholar</span>
                </button>
                <button
                  type="button"
                  disabled={loading}
                  onClick={() => handleDemoLogin('teacher')}
                  className="flex items-center gap-1.5 p-2 bg-academic-ivory hover:bg-academic-sage/50 border border-academic-border rounded text-left transition-colors"
                >
                  <BookOpen className="w-3.5 h-3.5 text-academic-forest shrink-0" />
                  <span className="truncate">Faculty Alan</span>
                </button>
                <button
                  type="button"
                  disabled={loading}
                  onClick={() => handleDemoLogin('hod')}
                  className="flex items-center gap-1.5 p-2 bg-academic-ivory hover:bg-academic-sage/50 border border-academic-border rounded text-left transition-colors"
                >
                  <Layers className="w-3.5 h-3.5 text-academic-orange shrink-0" />
                  <span className="truncate">HOD Sterling</span>
                </button>
                <button
                  type="button"
                  disabled={loading}
                  onClick={() => handleDemoLogin('admin')}
                  className="flex items-center gap-1.5 p-2 bg-academic-ivory hover:bg-academic-sage/50 border border-academic-border rounded text-left transition-colors"
                >
                  <Shield className="w-3.5 h-3.5 text-academic-forest shrink-0" />
                  <span className="truncate">Dean Vance (Admin)</span>
                </button>
              </div>
            </div>
          )}

          <div className="mt-6 text-center text-xs text-academic-graphite flex items-center justify-between">
            <Link to="/register" className="text-academic-forest hover:underline font-medium">
              Create Student Account
            </Link>
            <Link to="/verify-certificate/demo" className="text-academic-graphite hover:underline">
              Verify Certificate
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};
