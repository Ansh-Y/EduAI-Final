import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuthStore, UserRole } from '../store/authStore';
import { api } from '../services/api';
import { ArrowRight } from 'lucide-react';

export const RegisterPage: React.FC = () => {
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState<UserRole>('student');
  const [instCode, setInstCode] = useState('DEMO-UNIV');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const { setAuth } = useAuthStore();
  const navigate = useNavigate();

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await api.register({
        full_name: fullName,
        email,
        password,
        role,
        institution_code: instCode
      });
      setAuth(res.user, res.access_token);
      if (res.user.role === 'admin') navigate('/admin/dashboard');
      else if (res.user.role === 'hod') navigate('/hod/dashboard');
      else if (res.user.role === 'teacher') navigate('/teacher/dashboard');
      else navigate('/dashboard');
    } catch (err: any) {
      setError(err.message || 'Registration failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-academic-ivory flex flex-col justify-center py-12 sm:px-6 lg:px-8 transition-colors">
      <div className="sm:mx-auto sm:w-full sm:max-w-md text-center">
        <h2 className="font-editorial text-3xl font-bold tracking-tight text-academic-ink">
          University Registration
        </h2>
        <p className="mt-2 text-sm text-academic-graphite font-serif italic">
          Enroll into EduAI Academic Registry
        </p>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md">
        <div className="bg-academic-paper py-8 px-6 sm:px-10 border border-academic-border rounded-lg shadow-academic-lg">
          {error && (
            <div className="mb-4 p-3 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 rounded text-xs">
              {error}
            </div>
          )}

          <form className="space-y-4" onSubmit={handleRegister}>
            <div>
              <label className="block text-xs font-semibold text-academic-ink uppercase font-mono tracking-wider">
                Full Name & Academic Title
              </label>
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="mt-1 block w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded-md text-academic-ink text-sm focus:outline-none focus:ring-1 focus:ring-academic-forest"
                placeholder="Dr. Katherine Johnson"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-academic-ink uppercase font-mono tracking-wider">
                University Email Address
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 block w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded-md text-academic-ink text-sm focus:outline-none focus:ring-1 focus:ring-academic-forest"
                placeholder="kjohnson@eduai.edu"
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

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-academic-ink uppercase font-mono tracking-wider">
                  Role
                </label>
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value as UserRole)}
                  className="mt-1 block w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded-md text-academic-ink text-sm focus:outline-none focus:ring-1 focus:ring-academic-forest"
                >
                  <option value="student">Student</option>
                  <option value="teacher">Teacher / Faculty</option>
                  <option value="hod">Department Head</option>
                  <option value="admin">University Admin</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-academic-ink uppercase font-mono tracking-wider">
                  Institution Code
                </label>
                <input
                  type="text"
                  required
                  value={instCode}
                  onChange={(e) => setInstCode(e.target.value)}
                  className="mt-1 block w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded-md text-academic-ink text-sm font-mono focus:outline-none focus:ring-1 focus:ring-academic-forest"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full mt-4 flex justify-center items-center gap-2 py-2.5 px-4 border border-transparent rounded-md shadow-academic-sm text-sm font-medium text-white bg-academic-forest hover:bg-academic-forestHover focus:outline-none transition-all disabled:opacity-50"
            >
              {loading ? 'Creating Credentials...' : 'Register Profile'}
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          <div className="mt-6 text-center text-xs text-academic-graphite">
            Already registered?{' '}
            <Link to="/login" className="text-academic-forest hover:underline font-medium">
              Sign In
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};
