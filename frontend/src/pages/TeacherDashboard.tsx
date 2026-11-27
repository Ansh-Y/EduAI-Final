import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../services/api';
import {
  BookOpen,
  Sparkles,
  Users,
  Award,
  TrendingUp,
  ArrowRight,
  BarChart3,
  Search,
  Trash2
} from 'lucide-react';

export const TeacherDashboard: React.FC = () => {
  const [analytics, setAnalytics] = useState<any>(null);
  const [courses, setCourses] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  const fetchData = async () => {
    try {
      const [aData, cData] = await Promise.all([
        api.getTeacherAnalytics(),
        api.getCourses()
      ]);
      setAnalytics(aData);
      setCourses(cData);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleDeleteCourse = async (courseId: string, title: string) => {
    if (!window.confirm(`Delete "${title}"? This action cannot be undone.`)) return;
    try {
      await api.deleteCourse(courseId);
      fetchData();
    } catch (e: any) {
      alert(e.message || 'Failed to delete course');
    }
  };

  const filteredCourses = courses.filter((c) => {
    const matchesSearch =
      c.title.toLowerCase().includes(search.toLowerCase()) ||
      (c.subject_domain || '').toLowerCase().includes(search.toLowerCase());
    const matchesStatus =
      statusFilter === 'all' ||
      (statusFilter === 'published' && c.is_published) ||
      (statusFilter !== 'published' && !c.is_published && c.approval_status === statusFilter);
    return matchesSearch && matchesStatus;
  });

  if (loading) {
    return <div className="py-12 text-center text-sm text-academic-graphite font-serif">Loading faculty workspace...</div>;
  }

  return (
    <div className="space-y-8">
      {/* Top Banner */}
      <div className="border-b border-academic-border pb-6 flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <span className="text-[10px] font-mono uppercase tracking-widest text-academic-forest font-semibold">
            Faculty Workspace • Academic Term 2026
          </span>
          <h2 className="font-editorial text-3xl font-bold text-academic-ink mt-1">
            Course Management & Academic Governance
          </h2>
          <p className="text-sm text-academic-graphite mt-1 font-serif italic">
            Automated course synthesis, lecture production, and real-time student telemetry.
          </p>
        </div>

        <button
          onClick={() => navigate('/teacher/create-course')}
          className="self-start md:self-auto inline-flex items-center gap-2 px-4 py-2.5 bg-academic-forest text-white text-xs font-semibold rounded-md shadow-academic-sm hover:bg-academic-forestHover transition-all"
        >
          <Sparkles className="w-3.5 h-3.5 text-academic-orange" /> Generate New Course via AI
        </button>
      </div>

      {/* Overview Metric Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <div className="flex items-center justify-between text-academic-graphite mb-2">
            <span className="text-[11px] font-mono uppercase">Total Curricula</span>
            <BookOpen className="w-4 h-4 text-academic-forest" />
          </div>
          <p className="text-2xl font-bold text-academic-ink font-mono">{analytics?.total_courses || 0}</p>
          <p className="text-[11px] text-academic-muted mt-1">{analytics?.published_courses || 0} published • {analytics?.draft_courses || 0} drafts</p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <div className="flex items-center justify-between text-academic-graphite mb-2">
            <span className="text-[11px] font-mono uppercase">Enrolled Students</span>
            <Users className="w-4 h-4 text-academic-forest" />
          </div>
          <p className="text-2xl font-bold text-academic-ink font-mono">{analytics?.total_students || 0}</p>
          <p className="text-[11px] text-academic-muted mt-1">Active scholars</p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <div className="flex items-center justify-between text-academic-graphite mb-2">
            <span className="text-[11px] font-mono uppercase">Class Avg Score</span>
            <TrendingUp className="w-4 h-4 text-academic-forest" />
          </div>
          <p className="text-2xl font-bold text-academic-ink font-mono">{analytics?.average_score || 0}%</p>
          <p className="text-[11px] text-academic-forest mt-1">Passing standard: 70%</p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <div className="flex items-center justify-between text-academic-graphite mb-2">
            <span className="text-[11px] font-mono uppercase">Completion Rate</span>
            <Award className="w-4 h-4 text-academic-orange" />
          </div>
          <p className="text-2xl font-bold text-academic-ink font-mono">{analytics?.completion_rate || 0}%</p>
          <p className="text-[11px] text-academic-muted mt-1">Of enrolled cohort</p>
        </div>
      </div>

      {/* Course Library Table */}
      <div className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <h3 className="font-editorial text-xl font-bold text-academic-ink">
            Faculty Course Library
          </h3>
          <button
            onClick={() => navigate('/teacher/analytics')}
            className="text-xs text-academic-forest hover:underline font-semibold flex items-center gap-1"
          >
            <BarChart3 className="w-3.5 h-3.5" /> View Detailed Analytics
          </button>
        </div>

        {/* Search & Filter */}
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="flex-1 relative">
            <Search className="w-4 h-4 text-academic-graphite absolute left-3 top-2.5" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search courses by title or subject domain..."
              className="w-full pl-9 pr-3 py-2 bg-academic-paper border border-academic-border rounded text-xs text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-2 bg-academic-paper border border-academic-border rounded text-xs text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
          >
            <option value="all">All Statuses</option>
            <option value="published">Published</option>
            <option value="pending_approval">Pending Approval</option>
            <option value="draft">Draft</option>
          </select>
        </div>

        <div className="bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-academic-ivory border-b border-academic-border text-[10px] font-mono uppercase text-academic-graphite">
              <tr>
                <th className="py-3 px-4">Course Title & Domain</th>
                <th className="py-3 px-4">Level</th>
                <th className="py-3 px-4">Sections</th>
                <th className="py-3 px-4">Students</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-academic-borderSubtle">
              {filteredCourses.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-academic-graphite">
                    No matching courses found.
                  </td>
                </tr>
              ) : (
                filteredCourses.map((c) => (
                  <tr key={c.id} className="hover:bg-academic-ivory/50 transition-colors">
                    <td className="py-3 px-4">
                      <p className="font-semibold text-academic-ink">{c.title}</p>
                      <p className="text-[10px] text-academic-muted">{c.subject_domain}</p>
                    </td>
                    <td className="py-3 px-4 font-mono">{c.academic_level}</td>
                    <td className="py-3 px-4 font-mono">{c.sections_count}</td>
                    <td className="py-3 px-4 font-mono">{c.enrolled_count}</td>
                    <td className="py-3 px-4">
                      <span
                        className={`inline-block px-2 py-0.5 rounded text-[10px] font-mono uppercase font-bold ${
                          c.is_published
                            ? 'bg-academic-sage text-academic-forest'
                            : (c.approval_status === 'pending_approval' ? 'bg-amber-100 text-amber-800' : 'bg-gray-100 text-gray-700')
                        }`}
                      >
                        {c.is_published ? 'Published' : c.approval_status}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right space-x-2 whitespace-nowrap">
                      {!c.is_published && (
                        <button
                          onClick={() => handleDeleteCourse(c.id, c.title)}
                          className="p-1.5 text-academic-graphite hover:text-red-600 rounded border border-transparent hover:border-red-200 transition-colors inline-flex items-center"
                          title="Delete Draft"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      )}
                      <button
                        onClick={() => navigate(`/teacher/courses/${c.id}/builder`)}
                        className="px-3 py-1.5 bg-academic-ivory hover:bg-academic-paper border border-academic-border rounded text-xs font-semibold text-academic-forest transition-colors inline-flex items-center gap-1"
                      >
                        <span>Course Builder</span>
                        <ArrowRight className="w-3 h-3" />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
