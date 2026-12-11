import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { useNavigate } from 'react-router-dom';
import { UploadCloud, Activity, Plus, Settings, X } from 'lucide-react';

export const AdminDashboard: React.FC = () => {
  const [institution, setInstitution] = useState<any>(null);
  const [departments, setDepartments] = useState<any[]>([]);
  const [health, setHealth] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  const [showDeptModal, setShowDeptModal] = useState(false);
  const [deptName, setDeptName] = useState('');
  const [deptCode, setDeptCode] = useState('');

  const [showInstModal, setShowInstModal] = useState(false);
  const [instName, setInstName] = useState('');
  const [instDomain, setInstDomain] = useState('');
  const [statusBanner, setStatusBanner] = useState<string | null>(null);

  const navigate = useNavigate();

  const fetchData = async () => {
    try {
      const [instData, deptData, healthData] = await Promise.all([
        api.getInstitution(),
        api.getDepartments(),
        api.getSystemHealth()
      ]);
      setInstitution(instData);
      setInstName(instData?.name || '');
      setInstDomain(instData?.domain || '');
      setDepartments(deptData);
      setHealth(healthData);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleCreateDept = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.createDepartment({ name: deptName, code: deptCode.toUpperCase() });
      setDeptName('');
      setDeptCode('');
      setShowDeptModal(false);
      fetchData();
    } catch (err: any) {
      alert(err.message || 'Failed to create department');
    }
  };

  const handleUpdateInstitution = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const updated = await api.updateInstitution({ name: instName, domain: instDomain });
      setShowInstModal(false);
      window.dispatchEvent(new CustomEvent('eduai-institution-updated', { detail: updated }));
      setStatusBanner(`Institution branding updated to "${updated?.name || instName}". Downloaded notes will reflect the updated university branding.`);
      fetchData();
    } catch (err: any) {
      alert(err.message || 'Failed to update institution');
    }
  };

  if (loading) {
    return <div className="py-12 text-center text-sm text-academic-graphite font-serif">Loading administration workspace...</div>;
  }

  return (
    <div className="space-y-8">
      {statusBanner && (
        <div className="p-3.5 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-lg text-xs text-emerald-800 dark:text-emerald-200 flex items-center justify-between">
          <span>{statusBanner}</span>
          <button onClick={() => setStatusBanner(null)} className="underline font-mono ml-4">Dismiss</button>
        </div>
      )}
      {/* Top Banner */}
      <div className="border-b border-academic-border pb-6 flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <span className="text-[10px] font-mono uppercase tracking-widest text-academic-forest font-semibold">
            Institutional Governance & Compliance
          </span>
          <h1 className="font-editorial text-3xl font-bold text-academic-ink mt-1">
            {institution?.name || 'Demo University'}
          </h1>
          <p className="text-sm text-academic-graphite mt-1 font-serif italic">
            Institution code: {institution?.code} • Domain: {institution?.domain || 'eduai.edu'}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            onClick={() => setShowInstModal(true)}
            className="inline-flex items-center gap-2 px-3 py-2 bg-academic-paper border border-academic-border rounded text-xs font-semibold text-academic-ink hover:border-academic-forest transition-all"
          >
            <Settings className="w-3.5 h-3.5 text-academic-graphite" /> Branding & Settings
          </button>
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

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm min-w-0">
          <span className="text-[10px] font-mono uppercase text-academic-muted block">Database Status</span>
          <p className="text-lg sm:text-xl font-bold text-academic-forest font-mono mt-1 truncate">
            {health?.database_connected ? 'CONNECTED' : 'DISCONNECTED'}
          </p>
          <p className="text-[10px] text-academic-graphite mt-1 truncate">{health?.database_mode || 'Relational schema'}</p>
        </div>
      </div>

      {/* Departments Table */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="font-editorial text-xl font-bold text-academic-ink">
            University Departments
          </h3>
          <button
            onClick={() => setShowDeptModal(true)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-academic-forest text-white text-xs font-semibold rounded shadow-academic-sm hover:bg-academic-forestHover transition-all"
          >
            <Plus className="w-3.5 h-3.5" /> Add Department
          </button>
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

      {/* Create Department Modal */}
      {showDeptModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
          <div className="bg-academic-paper border border-academic-border rounded-lg shadow-academic-lg max-w-md w-full p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-academic-border pb-3">
              <h3 className="font-editorial text-lg font-bold text-academic-ink">Create Academic Department</h3>
              <button onClick={() => setShowDeptModal(false)}><X className="w-4 h-4 text-academic-graphite" /></button>
            </div>
            <form onSubmit={handleCreateDept} className="space-y-4 text-xs">
              <div>
                <label className="block font-mono uppercase font-semibold text-academic-ink mb-1">Department Name</label>
                <input
                  type="text"
                  required
                  value={deptName}
                  onChange={(e) => setDeptName(e.target.value)}
                  placeholder="e.g. Department of Physics"
                  className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-academic-ink"
                />
              </div>
              <div>
                <label className="block font-mono uppercase font-semibold text-academic-ink mb-1">Department Code</label>
                <input
                  type="text"
                  required
                  value={deptCode}
                  onChange={(e) => setDeptCode(e.target.value)}
                  placeholder="e.g. PHYS"
                  className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded font-mono text-academic-ink"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowDeptModal(false)} className="px-3 py-2 border border-academic-border rounded">Cancel</button>
                <button type="submit" className="px-4 py-2 bg-academic-forest text-white font-semibold rounded">Create Department</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Institution Settings Modal */}
      {showInstModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
          <div className="bg-academic-paper border border-academic-border rounded-lg shadow-academic-lg max-w-md w-full p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-academic-border pb-3">
              <h3 className="font-editorial text-lg font-bold text-academic-ink">Institution Branding Settings</h3>
              <button onClick={() => setShowInstModal(false)}><X className="w-4 h-4 text-academic-graphite" /></button>
            </div>
            <form onSubmit={handleUpdateInstitution} className="space-y-4 text-xs">
              <div>
                <label className="block font-mono uppercase font-semibold text-academic-ink mb-1">University Name</label>
                <input
                  type="text"
                  required
                  value={instName}
                  onChange={(e) => setInstName(e.target.value)}
                  className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-academic-ink"
                />
              </div>
              <div>
                <label className="block font-mono uppercase font-semibold text-academic-ink mb-1">Domain</label>
                <input
                  type="text"
                  required
                  value={instDomain}
                  onChange={(e) => setInstDomain(e.target.value)}
                  className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded font-mono text-academic-ink"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowInstModal(false)} className="px-3 py-2 border border-academic-border rounded">Cancel</button>
                <button type="submit" className="px-4 py-2 bg-academic-forest text-white font-semibold rounded">Save Changes</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
