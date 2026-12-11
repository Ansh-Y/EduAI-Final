import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '../services/api';
import { useAuthStore } from '../store/authStore';

export const RegisterPage: React.FC = () => {
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [instCode, setInstCode] = useState('DEMO-UNIV');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const navigate = useNavigate();
  const { setAuth } = useAuthStore();

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (password.length < 6) {
      setError('Password must be at least 6 characters long.');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await api.register({
        full_name: fullName,
        email,
        password,
        role: 'student',
        institution_code: instCode,
      });
      setAuth(res.user, res.access_token);
      navigate('/dashboard');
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
          Student Registration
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
                Full Name
              </label>
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="mt-1 block w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded-md text-academic-ink text-sm focus:outline-none focus:ring-1 focus:ring-academic-forest"
                placeholder="Aarav Deshmukh"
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
                placeholder="student@eduai.edu"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-academic-ink uppercase font-mono tracking-wider">
                Password (min 6 characters)
              </label>
              <input
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="mt-1 block w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded-md text-academic-ink text-sm focus:outline-none focus:ring-1 focus:ring-academic-forest"
                placeholder="••••••••"
              />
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
                className="mt-1 block w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded-md text-academic-ink text-sm focus:outline-none focus:ring-1 focus:ring-academic-forest"
              />
            </div>

            <div className="p-2.5 rounded bg-academic-ivory border border-academic-borderSubtle text-[11px] text-academic-graphite">
              Public self-registration creates a <strong>Student</strong> account. Faculty, HOD, and Administrator accounts are provisioned via University Admin User Management.
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 px-4 bg-academic-forest hover:bg-academic-forestHover text-white font-medium text-sm rounded-md transition-colors disabled:opacity-50"
            >
              {loading ? 'Creating Student Account...' : 'Create Student Account'}
            </button>
          </form>

          <div className="mt-5 text-center text-xs text-academic-graphite">
            Already registered?{' '}
            <Link to="/login" className="text-academic-forest font-semibold hover:underline">
              Sign In
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};
