import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { Users, Search, Shield, CheckCircle2, XCircle } from 'lucide-react';

export const AdminUsersPage: React.FC = () => {
  const [users, setUsers] = useState<any[]>([]);
  const [roleFilter, setRoleFilter] = useState('');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);

  const loadUsers = async () => {
    try {
      const data = await api.getUsers({
        role: roleFilter || undefined,
        search: search || undefined,
      });
      setUsers(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadUsers();
  }, [roleFilter, search]);

  const handleRoleChange = async (userId: string, newRole: string) => {
    try {
      await api.updateUserRole(userId, newRole);
      alert('Role updated successfully.');
      loadUsers();
    } catch (e: any) {
      alert(e.message || 'Failed to update role');
    }
  };

  const handleToggleStatus = async (userId: string) => {
    try {
      await api.toggleUserStatus(userId);
      loadUsers();
    } catch (e: any) {
      alert(e.message || 'Failed to toggle status');
    }
  };

  return (
    <div className="space-y-6">
      <div className="border-b border-academic-border pb-4">
        <span className="text-[10px] font-mono uppercase tracking-widest text-academic-forest font-semibold">
          Access Control & Identity Management
        </span>
        <h1 className="font-editorial text-2xl font-bold text-academic-ink mt-1">
          University User Directory
        </h1>
      </div>

      {/* Filter and Search Bar */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1 relative">
          <Search className="w-4 h-4 text-academic-graphite absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by full name or email address..."
            className="w-full pl-9 pr-3 py-2 bg-academic-paper border border-academic-border rounded text-xs text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
          />
        </div>

        <select
          value={roleFilter}
          onChange={(e) => setRoleFilter(e.target.value)}
          className="px-3 py-2 bg-academic-paper border border-academic-border rounded text-xs text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
        >
          <option value="">All Roles</option>
          <option value="student">Student</option>
          <option value="teacher">Teacher / Faculty</option>
          <option value="hod">Department Head</option>
          <option value="admin">University Admin</option>
        </select>
      </div>

      {/* Users Table */}
      <div className="bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm overflow-hidden">
        <table className="w-full text-left text-xs">
          <thead className="bg-academic-ivory border-b border-academic-border text-[10px] font-mono uppercase text-academic-graphite">
            <tr>
              <th className="py-3 px-4">User Details</th>
              <th className="py-3 px-4">Current Role</th>
              <th className="py-3 px-4">Account Status</th>
              <th className="py-3 px-4">Created Date</th>
              <th className="py-3 px-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-academic-borderSubtle">
            {users.map((u) => (
              <tr key={u.id} className="hover:bg-academic-ivory/50 transition-colors">
                <td className="py-3 px-4">
                  <p className="font-semibold text-academic-ink">{u.full_name}</p>
                  <p className="text-[11px] text-academic-graphite font-mono">{u.email}</p>
                </td>
                <td className="py-3 px-4">
                  <select
                    value={u.role}
                    onChange={(e) => handleRoleChange(u.id, e.target.value)}
                    className="p-1 bg-academic-ivory border border-academic-border rounded text-xs font-mono capitalize text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
                  >
                    <option value="student">student</option>
                    <option value="teacher">teacher</option>
                    <option value="hod">hod</option>
                    <option value="admin">admin</option>
                  </select>
                </td>
                <td className="py-3 px-4">
                  <span
                    className={`inline-block px-2 py-0.5 rounded text-[10px] font-mono uppercase font-bold ${
                      u.is_active ? 'bg-academic-sage text-academic-forest' : 'bg-red-100 text-red-800'
                    }`}
                  >
                    {u.is_active ? 'Active' : 'Deactivated'}
                  </span>
                </td>
                <td className="py-3 px-4 text-academic-muted font-mono">
                  {new Date(u.created_at).toLocaleDateString()}
                </td>
                <td className="py-3 px-4 text-right">
                  <button
                    onClick={() => handleToggleStatus(u.id)}
                    className={`px-2.5 py-1 rounded text-xs font-semibold border transition-all ${
                      u.is_active
                        ? 'border-red-200 text-red-700 hover:bg-red-50'
                        : 'border-academic-forest text-academic-forest hover:bg-academic-sage/30'
                    }`}
                  >
                    {u.is_active ? 'Deactivate' : 'Reactivate'}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
