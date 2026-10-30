import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { useNavigate } from 'react-router-dom';
import { Building2, Users, UploadCloud, Activity, Shield, Award, CheckCircle2 } from 'lucide-react';

export const AdminDashboard: React.FC = () => {
  const [institution, setInstitution] = useState<any>(null);
  const [departments, setDepartments] = useState<any[]>([]);
  const [health, setHealth] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [instData, deptData, healthData] = await Promise.all([
          api.getInstitution(),
          api.getDepartments(),
          api.getSystemHealth()
        ]);
        setInstitution(instData);
        setDepartments(deptData);
        setHealth(healthData);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (loading) {
    return <div className="py-12 text-center text-sm text-academic-graphite font-serif">Loading administration workspace...</div>;
  }

  return (
    <div className="space-y-8">
      {/* Top Banner */}
      <div className="border-b border-academic-border pb-6 flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <span className="text-[10px] font-mono uppercase tracking-widest text-academic-forest font-semibold">
            Institutional Governance & Compliance
          </span>
          <h1 className="font-editorial text-3xl font-bold text-academic-ink mt-1">
            {institution?.name || 'EduAI University of Technology'}
          </h1>
          <p className="text-sm text-academic-graphite mt-1 font-serif italic">
            Institution code: {institution?.code} • Domain: {institution?.domain || 'eduai.edu'}
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate('/admin/bulk-enroll')}
            className="inline-flex items-center gap-2 px-3 py-2 bg-academic-paper border border-academic-border rounded text-xs font-semibold text-academic-ink hover:border-academic-forest transition-all"
          >
            <UploadCloud className="w-3.5 h-3.5 text-academic-forest" /> Bulk Enrollment
          </button>
          <button
            onClick={() => navigate('/admin/system-health')}
            className="inline-flex items-center gap-2 px-4 py-2 bg-academic-forest text-white rounded text-xs font-semibold shadow-academic-sm hover:bg-academic-forestHover transition-all"
          >
            <Activity className="w-3.5 h-3.5" /> Health & Integrations
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <span className="text-[10px] font-mono uppercase text-academic-muted block">Academic Divisions</span>
          <p className="text-2xl font-bold text-academic-ink font-mono mt-1">{departments.length}</p>
          <p className="text-[10px] text-academic-graphite mt-1">Active university departments</p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <span className="text-[10px] font-mono uppercase text-academic-muted block">Active User Registry</span>
          <p className="text-2xl font-bold text-academic-forest font-mono mt-1">{health?.active_users || 0}</p>
          <p className="text-[10px] text-academic-graphite mt-1">Students, faculty & executives</p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <span className="text-[10px] font-mono uppercase text-academic-muted block">Storage Consumption</span>
          <p className="text-2xl font-bold text-academic-ink font-mono mt-1">{health?.storage_consumed_mb || 0} MB</p>
          <p className="text-[10px] text-academic-graphite mt-1">Media, notes & certificates</p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <span className="text-[10px] font-mono uppercase text-academic-muted block">Database Status</span>
          <p className="text-2xl font-bold text-academic-forest font-mono mt-1">
            {health?.database_connected ? 'CONNECTED' : 'DISCONNECTED'}
          </p>
          <p className="text-[10px] text-academic-graphite mt-1">Relational PostgreSQL schema</p>
        </div>
      </div>

      {/* Departments Table */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="font-editorial text-xl font-bold text-academic-ink">
            University Departments
          </h3>
        </div>

        <div className="bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm overflow-hidden">
          <table className="w-full text-left text-xs">
            <thead className="bg-academic-ivory border-b border-academic-border text-[10px] font-mono uppercase text-academic-graphite">
              <tr>
                <th className="py-3 px-4">Department Name</th>
                <th className="py-3 px-4">Code</th>
                <th className="py-3 px-4">Department Head</th>
                <th className="py-3 px-4">Faculty Members</th>
                <th className="py-3 px-4">Curricula</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-academic-borderSubtle">
              {departments.map((d) => (
                <tr key={d.id} className="hover:bg-academic-ivory/50 transition-colors">
                  <td className="py-3 px-4 font-semibold text-academic-ink">{d.name}</td>
                  <td className="py-3 px-4 font-mono">{d.code}</td>
                  <td className="py-3 px-4">{d.hod_name}</td>
                  <td className="py-3 px-4 font-mono">{d.faculty_count}</td>
                  <td className="py-3 px-4 font-mono">{d.courses_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
