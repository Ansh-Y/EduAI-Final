import { create } from 'zustand';

export type UserRole = 'admin' | 'hod' | 'teacher' | 'student';
export type ThemeMode = 'light' | 'dark' | 'system';

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  institution_id?: string;
  department_id?: string;
  avatar_url?: string;
}

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  theme: ThemeMode;
  setAuth: (user: User, token: string) => void;
  logout: () => void;
  setTheme: (theme: ThemeMode) => void;
  initTheme: () => void;
}

function applyTheme(theme: ThemeMode) {
  const root = document.documentElement;
  if (theme === 'dark') {
    root.classList.add('dark');
  } else if (theme === 'light') {
    root.classList.remove('dark');
  } else {
    // System default
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    if (prefersDark) {
      root.classList.add('dark');
    } else {
      root.classList.remove('dark');
    }
  }
}

export const useAuthStore = create<AuthState>((set, get) => {
  // Initialize stored state
  const storedToken = localStorage.getItem('eduai_token');
  const storedUser = localStorage.getItem('eduai_user');
  const storedTheme = (localStorage.getItem('eduai_theme') as ThemeMode) || 'light';

  let initialUser: User | null = null;
  if (storedUser) {
    try {
      initialUser = JSON.parse(storedUser);
    } catch {
      initialUser = null;
    }
  }

  // Apply initial theme immediately
  applyTheme(storedTheme);

  return {
    user: initialUser,
    token: storedToken,
    isAuthenticated: !!storedToken && !!initialUser,
    theme: storedTheme,

    setAuth: (user, token) => {
      localStorage.setItem('eduai_token', token);
      localStorage.setItem('eduai_user', JSON.stringify(user));
      set({ user, token, isAuthenticated: true });
    },

    logout: () => {
      localStorage.removeItem('eduai_token');
      localStorage.removeItem('eduai_user');
      set({ user: null, token: null, isAuthenticated: false });
    },

    setTheme: (theme) => {
      localStorage.setItem('eduai_theme', theme);
      applyTheme(theme);
      set({ theme });
    },

    initTheme: () => {
      applyTheme(get().theme);
    }
  };
});
