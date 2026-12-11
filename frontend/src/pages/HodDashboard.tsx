import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { CheckCircle2, XCircle, Eye, BookOpen, Users, Layers, FileText, X } from 'lucide-react';

export const HodDashboard: React.FC = () => {
  const [courses, setCourses] = useState<any[]>([]);
  const [hodStats, setHodStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [reviewComments, setReviewComments] = useState<{ [key: string]: string }>({});
  const [statusBanner, setStatusBanner] = useState<{ type: 'success' | 'error'; msg: string } | null>(null);
  const [inspectCourse, setInspectCourse] = useState<any>(null);
  const [inspectLoading, setInspectLoading] = useState(false);

  const loadData = async () => {
    try {
      const [coursesData, statsData] = await Promise.all([
        api.getCourses(),
        api.getHodAnalytics().catch(() => null),
      ]);
      setCourses(coursesData || []);
      setHodStats(statsData);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setInspectCourse(null);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

  const handleInspect = async (courseId: string) => {
    setInspectLoading(true);
    try {
      const detail = await api.getCourseDetail(courseId);
      setInspectCourse(detail);
    } catch (e: any) {
      setStatusBanner({ type: 'error', msg: e.message || 'Unable to load course details' });
    } finally {
      setInspectLoading(false);
    }
  };

  const handleApproval = async (courseId: string, status: 'approved' | 'rejected') => {
    const comment =
      reviewComments[courseId] ||
      (status === 'approved'
        ? 'Approved by Department Head for academic delivery.'
        : 'Returned to faculty for syllabus expansion and revision.');
    try {
      await api.approveCourse(courseId, { status, comment });
      setStatusBanner({
        type: 'success',
        msg: `Course marked ${status.toUpperCase()} (${status === 'approved' ? 'now published to students' : 'returned to faculty'}).`,
      });
      await loadData();
    } catch (e: any) {
      setStatusBanner({ type: 'error', msg: e.message || 'Approval action failed' });
    }
  };

  if (loading) {
    return (
      <div className="py-12 text-center text-sm text-academic-graphite font-serif">
        Loading department governance console...
      </div>
    );
  }

  const pendingCourses = courses.filter((c) => c.approval_status === 'pending_approval' || !c.is_published);
  const approvedCourses = courses.filter((c) => c.is_published && c.approval_status === 'approved');
  const facultyRoster: any[] = hodStats?.faculty_roster || [];
  const departments: any[] = hodStats?.departments || [];

  return (
    <div className="space-y-8">
      {/* Top Banner */}
      <div className="border-b border-academic-border pb-6">
        <span className="text-[10px] font-mono uppercase tracking-widest text-academic-forest font-semibold">
          Departmental Executive & Curricular Governance
        </span>
        <h1 className="font-editorial text-3xl font-bold text-academic-ink mt-1">
          Department Head (HOD) Console
        </h1>
        <p className="text-sm text-academic-graphite mt-1 font-serif italic">
          Audit submitted course chapters, verify pedagogical depth, and authorize publication across departments.
        </p>
      </div>

      {statusBanner && (
        <div
          className={`p-3.5 rounded-lg border text-xs flex items-center justify-between ${
            statusBanner.type === 'success'
              ? 'bg-emerald-50 dark:bg-emerald-950/40 border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-200'
              : 'bg-red-50 dark:bg-red-950/40 border-red-200 dark:border-red-800 text-red-800 dark:text-red-200'
          }`}
        >
          <span>{statusBanner.msg}</span>
          <button onClick={() => setStatusBanner(null)} className="underline ml-4">
            Dismiss
          </button>
        </div>
      )}

      {/* Live KPI Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <span className="text-[10px] font-mono uppercase text-academic-muted block">Pending Reviews</span>
          <p className="text-2xl font-bold text-academic-orange font-mono mt-1">{pendingCourses.length}</p>
          <p className="text-[10px] text-academic-graphite mt-1">Courses awaiting approval or draft review</p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <span className="text-[10px] font-mono uppercase text-academic-muted block">Approved & Published</span>
          <p className="text-2xl font-bold text-academic-forest font-mono mt-1">{approvedCourses.length}</p>
          <p className="text-[10px] text-academic-graphite mt-1">Live curricula across departments</p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <span className="text-[10px] font-mono uppercase text-academic-muted block">Department Faculty</span>
          <p className="text-2xl font-bold text-academic-ink font-mono mt-1">
            {hodStats?.faculty_count ?? facultyRoster.length} Appointed
          </p>
          <p className="text-[11px] text-academic-graphite mt-1 truncate">
            {facultyRoster.length > 0
              ? facultyRoster.map((f) => f.full_name).join(', ')
              : 'No active faculty assigned'}
          </p>
        </div>
      </div>

      {/* Department Performance Summary */}
      {departments.length > 0 && (
        <div className="space-y-3">
          <h3 className="font-editorial text-lg font-bold text-academic-ink flex items-center gap-2">
            <Layers className="w-4 h-4 text-academic-forest" /> Departmental Oversight Metrics
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {departments.map((d) => (
              <div
                key={d.id}
                className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm space-y-2"
              >
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-mono font-bold px-2 py-0.5 rounded bg-academic-ivory border border-academic-border text-academic-forest">
                    {d.code}
                  </span>
                  <span className="text-xs font-mono text-academic-graphite">
                    Avg Score: <strong className="text-academic-ink">{d.average_score}%</strong>
                  </span>
                </div>
                <p className="font-semibold text-sm text-academic-ink">{d.name}</p>
                <div className="flex flex-wrap gap-3 text-[11px] font-mono text-academic-graphite pt-1 border-t border-academic-borderSubtle">
                  <span className="flex items-center gap-1">
                    <Users className="w-3.5 h-3.5" /> {d.faculty_count} Faculty
                  </span>
                  <span className="flex items-center gap-1">
                    <BookOpen className="w-3.5 h-3.5" /> {d.courses_count} Courses
                  </span>
                  <span>{d.enrollments_count} Enrollments</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Course Approval Queue */}
      <div className="space-y-4">
        <h3 className="font-editorial text-xl font-bold text-academic-ink">
          Course Approval & Quality Audit Queue
        </h3>

        {pendingCourses.length === 0 ? (
          <div className="p-8 text-center bg-academic-paper border border-academic-border rounded-lg text-xs text-academic-graphite">
            No courses currently pending review. All submitted curricula have been processed.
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
                      {c.approval_status === 'pending_approval' ? 'Pending Approval' : c.approval_status}
                    </span>
                    <h4 className="font-editorial text-lg font-bold text-academic-ink mt-1">{c.title}</h4>
                    <p className="text-xs text-academic-graphite">
                      Instructor: {c.teacher_name} • {c.subject_domain} • {c.sections_count} Chapters • {c.academic_level}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleInspect(c.id)}
                    disabled={inspectLoading}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-mono border border-academic-border bg-academic-ivory hover:border-academic-forest rounded text-academic-ink transition-colors self-start"
                  >
                    <Eye className="w-3.5 h-3.5 text-academic-forest" /> Inspect Syllabus & Chapters
                  </button>
                </div>

                <p className="text-xs text-academic-graphite line-clamp-2">{c.description}</p>

                <div className="flex flex-col sm:flex-row gap-3 pt-2">
                  <input
                    type="text"
                    placeholder="Add official HOD review note or feedback for instructor..."
                    value={reviewComments[c.id] || ''}
                    onChange={(e) => setReviewComments((prev) => ({ ...prev, [c.id]: e.target.value }))}
                    className="flex-1 px-3 py-2 text-xs bg-academic-ivory border border-academic-border rounded text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
                  />
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => handleApproval(c.id, 'approved')}
                      className="inline-flex items-center gap-1.5 px-4 py-2 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded transition-colors"
                    >
                      <CheckCircle2 className="w-4 h-4" /> Approve & Publish
                    </button>
                    <button
                      onClick={() => handleApproval(c.id, 'rejected')}
                      className="inline-flex items-center gap-1.5 px-4 py-2 bg-red-50 hover:bg-red-100 text-red-700 border border-red-200 text-xs font-semibold rounded transition-colors"
                    >
                      <XCircle className="w-4 h-4" /> Request Revision
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Published Catalog Audit */}
      {approvedCourses.length > 0 && (
        <div className="space-y-3">
          <h3 className="font-editorial text-lg font-bold text-academic-ink">Published Department Courses</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {approvedCourses.map((c) => (
              <div
                key={c.id}
                className="p-4 bg-academic-paper border border-academic-border rounded-lg flex items-center justify-between gap-3"
              >
                <div className="min-w-0">
                  <p className="font-semibold text-sm text-academic-ink truncate">{c.title}</p>
                  <p className="text-xs text-academic-graphite">
                    {c.teacher_name} • {c.sections_count} Chapters • {c.enrolled_count} Students
                  </p>
                </div>
                <button
                  onClick={() => handleInspect(c.id)}
                  className="px-3 py-1.5 text-xs font-mono border border-academic-border rounded hover:border-academic-forest text-academic-forest flex-shrink-0"
                >
                  Inspect
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Course Inspection Modal */}
      {inspectCourse && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-academic-paper border border-academic-border rounded-xl max-w-3xl w-full max-h-[85vh] flex flex-col shadow-2xl">
            <div className="flex items-center justify-between px-6 py-4 border-b border-academic-border">
              <div>
                <span className="text-[10px] font-mono uppercase text-academic-forest font-semibold">
                  HOD Syllabus Inspection
                </span>
                <h4 className="font-editorial text-xl font-bold text-academic-ink">{inspectCourse.title}</h4>
              </div>
              <button
                type="button"
                aria-label="Close modal"
                onClick={() => setInspectCourse(null)}
                className="p-1.5 rounded hover:bg-academic-ivory text-academic-graphite"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="p-6 overflow-y-auto space-y-4">
              <p className="text-sm text-academic-graphite">{inspectCourse.description}</p>
              <div className="space-y-2.5">
                <h5 className="text-xs font-mono uppercase font-semibold text-academic-muted">
                  Chapters & Artifacts ({inspectCourse.sections?.length || 0})
                </h5>
                {(inspectCourse.sections || []).map((sec: any) => {
                  const scriptArt = (sec.artifacts || []).find((a: any) => a.artifact_type === 'script');
                  const lessons = scriptArt?.content_json?.lessons || [];
                  return (
                    <div
                      key={sec.id}
                      className="p-4 rounded-lg bg-academic-ivory border border-academic-border space-y-1.5"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-sm text-academic-ink">
                          Ch {sec.section_number}: {sec.title}
                        </span>
                        <span className="text-[11px] font-mono text-academic-forest">
                          {sec.word_count || scriptArt?.content_json?.word_count || 0} words • Bloom: {sec.bloom_level}
                        </span>
                      </div>
                      {lessons.length > 0 && (
                        <ul className="text-xs text-academic-graphite list-disc pl-5 space-y-0.5">
                          {lessons.map((l: any, idx: number) => (
                            <li key={idx}>
                              <FileText className="w-3 h-3 inline mr-1" />
                              {l.lesson_title}
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
