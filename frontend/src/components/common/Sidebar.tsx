import React from 'react';
import { NavLink } from 'react-router-dom';
import { useAuthStore } from '../../store/authStore';
import {
  LayoutDashboard,
  BookOpen,
  Sparkles,
  BarChart3,
  Award,
  CheckSquare,
  Building2,
  Users,
  UploadCloud,
  Activity,
  Mic,
  Compass,
} from 'lucide-react';

export const Sidebar: React.FC = () => {
  const { user } = useAuthStore();
  const role = user?.role || 'student';

  const navClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-3 px-3 py-2 rounded-md text-xs font-medium transition-all ${
      isActive
        ? 'bg-academic-ivory text-academic-forest font-semibold border-l-2 border-academic-forest shadow-academic-sm'
        : 'text-academic-graphite hover:text-academic-ink hover:bg-academic-ivory/50'
    }`;

  return (
    <aside className="w-64 border-r border-academic-border bg-academic-paper min-h-[calc(100vh-4rem)] p-4 flex flex-col justify-between shrink-0">
      <div className="space-y-6">
        {/* Navigation Group based on Role */}
        {role === 'student' && (
          <div>
            <p className="px-3 text-[10px] font-mono uppercase tracking-widest text-academic-muted mb-2">
              Student Workspace
            </p>
            <nav className="space-y-1">
              <NavLink to="/dashboard" className={navClass} end>
                <LayoutDashboard className="w-4 h-4" />
                <span>My Dashboard</span>
              </NavLink>
              <NavLink to="/courses" className={navClass}>
                <BookOpen className="w-4 h-4" />
                <span>Enrolled Courses</span>
              </NavLink>
              <NavLink to="/catalog" className={navClass}>
                <Compass className="w-4 h-4" />
                <span>Course Catalog</span>
              </NavLink>
              <NavLink to="/certificates" className={navClass}>
                <Award className="w-4 h-4" />
                <span>Certificates</span>
              </NavLink>
            </nav>
          </div>
        )}

        {role === 'teacher' && (
          <div>
            <p className="px-3 text-[10px] font-mono uppercase tracking-widest text-academic-muted mb-2">
              Faculty Workspace
            </p>
            <nav className="space-y-1">
              <NavLink to="/teacher/dashboard" className={navClass} end>
                <LayoutDashboard className="w-4 h-4" />
                <span>Overview</span>
              </NavLink>
              <NavLink to="/teacher/create-course" className={navClass}>
                <Sparkles className="w-4 h-4 text-academic-orange" />
                <span className="font-semibold text-academic-ink">AI Course Generator</span>
              </NavLink>
              <NavLink to="/teacher/courses" className={navClass}>
                <BookOpen className="w-4 h-4" />
                <span>Course Library</span>
              </NavLink>
              <NavLink to="/teacher/analytics" className={navClass}>
                <BarChart3 className="w-4 h-4" />
                <span>Teaching Analytics</span>
              </NavLink>
              <NavLink to="/teacher/voice-profile" className={navClass}>
                <Mic className="w-4 h-4" />
                <span>Voice & Media Consent</span>
              </NavLink>
            </nav>
          </div>
        )}

        {role === 'hod' && (
          <div>
            <p className="px-3 text-[10px] font-mono uppercase tracking-widest text-academic-muted mb-2">
              Department Executive
            </p>
            <nav className="space-y-1">
              <NavLink to="/hod/dashboard" className={navClass} end>
                <LayoutDashboard className="w-4 h-4" />
                <span>Department Overview</span>
              </NavLink>
              <NavLink to="/hod/approvals" className={navClass}>
                <CheckSquare className="w-4 h-4 text-academic-orange" />
                <span>Course Approval Queue</span>
              </NavLink>
              <NavLink to="/teacher/analytics" className={navClass}>
                <BarChart3 className="w-4 h-4" />
                <span>Academic Analytics</span>
              </NavLink>
            </nav>
          </div>
        )}

        {role === 'admin' && (
          <div>
            <p className="px-3 text-[10px] font-mono uppercase tracking-widest text-academic-muted mb-2">
              University Administration
            </p>
            <nav className="space-y-1">
              <NavLink to="/admin/dashboard" className={navClass} end>
                <LayoutDashboard className="w-4 h-4" />
                <span>Admin Overview</span>
              </NavLink>
              <NavLink to="/admin/departments" className={navClass}>
                <Building2 className="w-4 h-4" />
                <span>Departments</span>
              </NavLink>
              <NavLink to="/admin/users" className={navClass}>
                <Users className="w-4 h-4" />
                <span>User Directory</span>
              </NavLink>
              <NavLink to="/admin/bulk-enroll" className={navClass}>
                <UploadCloud className="w-4 h-4" />
                <span>Bulk CSV Enrollment</span>
              </NavLink>
              <NavLink to="/admin/system-health" className={navClass}>
                <Activity className="w-4 h-4" />
                <span>Health & Integrations</span>
              </NavLink>
            </nav>
          </div>
        )}

        {/* Global Catalog Link */}
        <div className="pt-4 border-t border-academic-borderSubtle">
          <p className="px-3 text-[10px] font-mono uppercase tracking-widest text-academic-muted mb-2">
            Academic Registry
          </p>
          <nav className="space-y-1">
            <NavLink to="/verify-certificate/demo" className={navClass}>
              <Award className="w-4 h-4" />
              <span>Public Credential Verify</span>
            </NavLink>
          </nav>
        </div>
      </div>

      {/* University Metadata Badge */}
      <div className="p-3 bg-academic-ivory border border-academic-border rounded-md text-[11px] text-academic-graphite">
        <div className="flex items-center justify-between font-mono font-medium text-academic-ink mb-1">
          <span>INSTITUTION</span>
          <span className="text-academic-forest text-[10px]">ACTIVE</span>
        </div>
        <p className="truncate font-semibold text-academic-ink">EduAI University of Tech</p>
        <p className="text-[10px] text-academic-muted mt-0.5">Code: DEMO-UNIV</p>
      </div>
    </aside>
  );
};
