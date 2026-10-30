import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { Layers, CheckCircle2, XCircle, Clock, Users, BookOpen, AlertCircle } from 'lucide-react';

export const HodDashboard: React.FC = () => {
  const [courses, setCourses] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [reviewComments, setReviewComments] = useState<{ [key: string]: string }>({});

  const loadCourses = async () => {
    try {
      const data = await api.getCourses();
      setCourses(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCourses();
  }, []);

  const handleApproval = async (courseId: string, status: 'approved' | 'rejected') => {
    const comment = reviewComments[courseId] || (status === 'approved' ? 'Approved by Department Head for academic delivery.' : 'Returned to faculty for revision.');
    try {
      await api.approveCourse(courseId, { status, comment });
      alert(`Course status updated to: ${status.toUpperCase()}`);
      loadCourses();
    } catch (e: any) {
      alert(e.message || 'Approval action failed');
    }
  };

  if (loading) {
    return <div className="py-12 text-center text-sm text-academic-graphite font-serif">Loading department governance portal...</div>;
  }

  const pendingCourses = courses.filter(c => c.approval_status === 'pending_approval' || !c.is_published);
  const approvedCourses = courses.filter(c => c.is_published && c.approval_status === 'approved');

  return (
    <div className="space-y-8">
      {/* Top Banner */}
      <div className="border-b border-academic-border pb-6">
        <span className="text-[10px] font-mono uppercase tracking-widest text-academic-forest font-semibold">
          Departmental Executive & Curricular Approval
        </span>
        <h1 className="font-editorial text-3xl font-bold text-academic-ink mt-1">
          School of Computing & Data Science — HOD Console
        </h1>
        <p className="text-sm text-academic-graphite mt-1 font-serif italic">
          Review syllabi submitted by faculty members, audit learning artifacts, and authorize publication.
        </p>
      </div>

      {/* KPI Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <span className="text-[10px] font-mono uppercase text-academic-muted block">Pending Reviews</span>
          <p className="text-2xl font-bold text-academic-orange font-mono mt-1">{pendingCourses.length}</p>
          <p className="text-[10px] text-academic-graphite mt-1">Courses awaiting approval</p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <span className="text-[10px] font-mono uppercase text-academic-muted block">Active Department Courses</span>
          <p className="text-2xl font-bold text-academic-forest font-mono mt-1">{approvedCourses.length}</p>
          <p className="text-[10px] text-academic-graphite mt-1">Approved & published</p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <span className="text-[10px] font-mono uppercase text-academic-muted block">Department Faculty</span>
          <p className="text-2xl font-bold text-academic-ink font-mono mt-1">2 Appointed</p>
          <p className="text-[10px] text-academic-graphite mt-1">Prof. Turing, Dr. Lovelace</p>
        </div>
      </div>

      {/* Pending Course Approvals Queue */}
      <div className="space-y-4">
        <h3 className="font-editorial text-xl font-bold text-academic-ink">
          Course Approval Queue
        </h3>

        {pendingCourses.length === 0 ? (
          <div className="p-8 text-center bg-academic-paper border border-academic-border rounded-lg text-xs text-academic-graphite">
            No courses currently pending review. All faculty curricula have been processed.
          </div>
        ) : (
          <div className="space-y-4">
            {pendingCourses.map((c) => (
              <div
                key={c.id}
                className="p-6 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm space-y-4"
              >
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-academic-borderSubtle pb-3">
                  <div>
                    <span className="text-[10px] font-mono uppercase px-2 py-0.5 bg-academic-ivory border border-academic-border rounded font-semibold text-academic-forest">
                      {c.academic_level} • {c.subject_domain}
                    </span>
                    <h4 className="font-editorial text-xl font-bold text-academic-ink mt-1">
                      {c.title}
                    </h4>
                    <p className="text-xs text-academic-graphite mt-0.5">
                      Authored by: <span className="font-semibold text-academic-ink">{c.teacher_name}</span> • {c.sections_count} Sections
                    </p>
                  </div>

                  <span className="px-2.5 py-1 bg-amber-100 text-amber-800 text-[10px] font-mono uppercase font-bold rounded self-start sm:self-auto">
                    {c.approval_status}
                  </span>
                </div>

                <p className="text-xs text-academic-graphite leading-relaxed font-serif">
                  {c.description}
                </p>

                {/* HOD Review Comment Input & Actions */}
                <div className="pt-2 flex flex-col sm:flex-row sm:items-center gap-3">
                  <input
                    type="text"
                    placeholder="Enter review comments or approval accreditation note..."
                    value={reviewComments[c.id] || ''}
                    onChange={(e) => setReviewComments({ ...reviewComments, [c.id]: e.target.value })}
                    className="flex-1 px-3 py-2 bg-academic-ivory border border-academic-border rounded text-xs text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
                  />

                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => handleApproval(c.id, 'approved')}
                      className="inline-flex items-center gap-1.5 px-4 py-2 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded shadow-academic-sm transition-all"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" /> Approve & Publish
                    </button>
                    <button
                      onClick={() => handleApproval(c.id, 'rejected')}
                      className="inline-flex items-center gap-1.5 px-3 py-2 bg-red-50 hover:bg-red-100 text-red-700 border border-red-200 text-xs font-semibold rounded transition-all"
                    >
                      <XCircle className="w-3.5 h-3.5" /> Reject / Revise
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
