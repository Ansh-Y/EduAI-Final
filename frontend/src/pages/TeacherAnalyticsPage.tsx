import React, { useState, useEffect } from 'react';
import { api, resolveApiUrl } from '../services/api';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell
} from 'recharts';
import { Download, AlertCircle, TrendingUp, Users, BookOpen } from 'lucide-react';

export const TeacherAnalyticsPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);

  const handleExportCsv = async () => {
    setExporting(true);
    try {
      const token = localStorage.getItem('eduai_token');
      const res = await fetch(resolveApiUrl('/api/v1/analytics/export/csv'), {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok) throw new Error('Failed to export CSV');
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'eduai_analytics_export.csv';
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch (e: any) {
      alert(e.message || 'CSV export failed');
    } finally {
      setExporting(false);
    }
  };

  useEffect(() => {
    const fetchAnalytics = async () => {
      try {
        const res = await api.getTeacherAnalytics();
        setData(res);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchAnalytics();
  }, []);

  if (loading) {
    return <div className="py-12 text-center text-sm text-academic-graphite font-serif">Loading analytics telemetry...</div>;
  }

  // Academic Colors
  const COLORS = ['#245B49', '#D8794A', '#747A75', '#91B99D', '#D98A69', '#343D37'];

  return (
    <div className="space-y-8">
      {/* Top Banner */}
      <div className="border-b border-academic-border pb-6 flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <span className="text-[10px] font-mono uppercase tracking-widest text-academic-forest font-semibold">
            Faculty Telemetry & Governance
          </span>
          <h1 className="font-editorial text-3xl font-bold text-academic-ink mt-1">
            Student Performance Analytics
          </h1>
          <p className="text-sm text-academic-graphite mt-1 font-serif italic">
            Live database-backed telemetry tracking examination scores, Bloom's cognitive distribution, and missed concepts.
          </p>
        </div>

        <button
          onClick={handleExportCsv}
          disabled={exporting}
          className="self-start md:self-auto inline-flex items-center gap-2 px-4 py-2 bg-academic-paper border border-academic-border rounded-md text-xs font-semibold text-academic-ink shadow-academic-sm hover:border-academic-forest transition-all disabled:opacity-50"
        >
          <Download className="w-3.5 h-3.5 text-academic-forest" /> {exporting ? 'Exporting...' : 'Export Analytics CSV'}
        </button>
      </div>

      {/* Primary KPI Row */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <span className="text-[10px] font-mono uppercase text-academic-muted block">Enrolled Cohort</span>
          <p className="text-2xl font-bold text-academic-ink font-mono mt-1">{data?.total_students || 0}</p>
          <p className="text-[10px] text-academic-graphite mt-1">Students across active curricula</p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <span className="text-[10px] font-mono uppercase text-academic-muted block">Class Average Score</span>
          <p className="text-2xl font-bold text-academic-forest font-mono mt-1">{data?.average_score || 0}%</p>
          <p className="text-[10px] text-academic-graphite mt-1">Passing threshold: 70%</p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <span className="text-[10px] font-mono uppercase text-academic-muted block">Curricula Published</span>
          <p className="text-2xl font-bold text-academic-ink font-mono mt-1">{data?.published_courses || 0}</p>
          <p className="text-[10px] text-academic-graphite mt-1">Of {data?.total_courses || 0} total created</p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <span className="text-[10px] font-mono uppercase text-academic-muted block">Graduation / Completion</span>
          <p className="text-2xl font-bold text-academic-orange font-mono mt-1">{data?.completion_rate || 0}%</p>
          <p className="text-[10px] text-academic-graphite mt-1">Fully credentialed scholars</p>
        </div>
      </div>

      {/* Two Column Charts: Section Scores & Bloom's Distribution */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Section Average Scores */}
        <div className="p-6 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm space-y-4">
          <h3 className="font-editorial text-lg font-bold text-academic-ink">
            Average Assessment Score by Curriculum Section
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.section_performance || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E3DC" opacity={0.5} />
                <XAxis dataKey="section_title" tick={{ fontSize: 10, fill: '#747A75' }} interval={0} angle={-15} textAnchor="end" height={50} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 10, fill: '#747A75' }} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#F7F6F2', border: '1px solid #E5E3DC', fontSize: '11px' }}
                />
                <Bar dataKey="average_score" fill="#245B49" name="Average Score (%)" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Bloom's Taxonomy Cognitive Level Breakdown */}
        <div className="p-6 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm space-y-4">
          <h3 className="font-editorial text-lg font-bold text-academic-ink">
            Bloom's Taxonomy Curricular Distribution
          </h3>
          <div className="h-64 flex items-center justify-center">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data?.bloom_breakdown || []}
                  dataKey="count"
                  nameKey="level"
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  label={({ level, count }) => `${level} (${count})`}
                >
                  {(data?.bloom_breakdown || []).map((entry: any, index: number) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ backgroundColor: '#F7F6F2', border: '1px solid #E5E3DC', fontSize: '11px' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Missed Concepts & Video Engagement Distribution */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Most Missed Concepts */}
        <div className="p-6 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm space-y-4">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-5 h-5 text-academic-orange" />
            <h3 className="font-editorial text-lg font-bold text-academic-ink">
              Most Frequently Missed Concepts (Intervention Queue)
            </h3>
          </div>
          <div className="space-y-3">
            {data?.missed_concepts && data.missed_concepts.length > 0 ? (
              data.missed_concepts.map((m: any, idx: number) => (
                <div key={idx} className="p-3 bg-academic-ivory border border-academic-borderSubtle rounded flex items-center justify-between text-xs">
                  <div>
                    <span className="font-mono text-[10px] text-academic-muted">TAG: {m.concept}</span>
                    <p className="font-bold text-academic-ink mt-0.5">{m.concept}</p>
                  </div>
                  <span className="px-2.5 py-1 bg-red-100 dark:bg-red-950/40 text-red-700 dark:text-red-300 font-mono text-[11px] font-bold rounded">
                    {m.miss_count} failed answers
                  </span>
                </div>
              ))
            ) : (
              <p className="text-xs text-academic-graphite">No persistent conceptual deficiencies recorded.</p>
            )}
          </div>
        </div>

        {/* Video Retention Distribution */}
        <div className="p-6 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm space-y-4">
          <h3 className="font-editorial text-lg font-bold text-academic-ink">
            Lecture Video Watch Percentage Distribution
          </h3>
          <div className="space-y-3">
            {data?.video_engagement?.map((v: any, idx: number) => (
              <div key={idx} className="space-y-1 text-xs">
                <div className="flex justify-between text-[11px] font-mono">
                  <span className="text-academic-graphite">Watch Cohort: {v.range}</span>
                  <span className="font-bold text-academic-ink">{v.students} Students</span>
                </div>
                <div className="w-full bg-academic-ivory h-2 rounded-full overflow-hidden border border-academic-borderSubtle">
                  <div
                    className="bg-academic-forest h-full rounded-full"
                    style={{ width: `${Math.min(100, (v.students / Math.max(1, data.total_students)) * 100)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
