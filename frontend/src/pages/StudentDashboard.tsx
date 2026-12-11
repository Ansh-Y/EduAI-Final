import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { useNavigate } from 'react-router-dom';
import {
  BookOpen,
  Award,
  Flame,
  Clock,
  CheckCircle2,
  AlertCircle,
  ArrowRight,
  TrendingUp,
  Sparkles
} from 'lucide-react';
import { AdaptiveRemediationModal } from '../components/common/AdaptiveRemediationModal';

export const StudentDashboard: React.FC = () => {
  const [stats, setStats] = useState<any>(null);
  const [enrollments, setEnrollments] = useState<any[]>([]);
  const [publishedCourses, setPublishedCourses] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [enrollingId, setEnrollingId] = useState<string | null>(null);
  const [selectedConcept, setSelectedConcept] = useState<string | null>(null);
  const [activeSectionId, setActiveSectionId] = useState<string | null>(null);

  const navigate = useNavigate();

  const loadData = async () => {
    try {
      const [statsData, enrollData, catalogData] = await Promise.all([
        api.getStudentDashboardStats(),
        api.getMyEnrollments(),
        api.getCourses(true).catch(() => []),
      ]);
      setStats(statsData);
      setEnrollments(enrollData || []);
      setPublishedCourses(catalogData || []);
    } catch (e) {
      console.error('Failed to load dashboard data', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
    const onFocus = () => loadData();
    window.addEventListener('focus', onFocus);
    return () => window.removeEventListener('focus', onFocus);
  }, []);

  const handleOpenOrEnrollCourse = async (courseId: string, alreadyEnrolled: boolean) => {
    if (alreadyEnrolled) {
      navigate(`/courses/${courseId}`);
      return;
    }
    setEnrollingId(courseId);
    try {
      await api.enrollCourse(courseId);
      navigate(`/courses/${courseId}`);
    } catch (e) {
      console.error(e);
      navigate(`/courses/${courseId}`);
    } finally {
      setEnrollingId(null);
    }
  };

  if (loading) {
    return (
      <div className="py-12 text-center text-sm text-academic-graphite font-serif">
        Loading university academic workspace...
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Top Welcome Editorial Banner */}
      <div className="border-b border-academic-border pb-6 flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <span className="text-[10px] font-mono uppercase tracking-widest text-academic-forest font-semibold">
            Academic Term 2026 • Scholar Portal
          </span>
          <h2 className="font-editorial text-3xl font-bold text-academic-ink mt-1">
            Learning Progress & Mastery
          </h2>
          <p className="text-sm text-academic-graphite mt-1 font-serif italic">
            Continuous progress tracking, AI-grounded tutoring, and verified academic credentials.
          </p>
        </div>

        <button
          onClick={() => navigate('/catalog')}
          className="self-start md:self-auto inline-flex items-center gap-2 px-4 py-2 bg-academic-forest text-white text-xs font-semibold rounded-md shadow-academic-sm hover:bg-academic-forestHover transition-all"
        >
          <BookOpen className="w-3.5 h-3.5" /> Explore Course Catalog
        </button>
      </div>

      {/* 4 Metric Cards in Editorial Academic Style */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <div className="flex items-center justify-between text-academic-graphite mb-2">
            <span className="text-[11px] font-mono uppercase">Enrolled</span>
            <BookOpen className="w-4 h-4 text-academic-forest" />
          </div>
          <p className="text-2xl font-bold text-academic-ink font-mono">{stats?.enrolled_courses_count || 0}</p>
          <p className="text-[11px] text-academic-muted mt-1">{stats?.completed_courses_count || 0} courses completed</p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <div className="flex items-center justify-between text-academic-graphite mb-2">
            <span className="text-[11px] font-mono uppercase">Avg Exam Score</span>
            <TrendingUp className="w-4 h-4 text-academic-forest" />
          </div>
          <p className="text-2xl font-bold text-academic-ink font-mono">{stats?.average_score || 0}%</p>
          <p className="text-[11px] text-academic-forest mt-1">Passing threshold: 70%</p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <div className="flex items-center justify-between text-academic-graphite mb-2">
            <span className="text-[11px] font-mono uppercase">Study Streak</span>
            <Flame className="w-4 h-4 text-academic-orange" />
          </div>
          <p className="text-2xl font-bold text-academic-ink font-mono">{stats?.learning_streak_days || 1} Days</p>
          <p className="text-[11px] text-academic-muted mt-1">{stats?.total_learning_hours || 0} total lecture hours</p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
          <div className="flex items-center justify-between text-academic-graphite mb-2">
            <span className="text-[11px] font-mono uppercase">Credentials</span>
            <Award className="w-4 h-4 text-academic-orange" />
          </div>
          <p className="text-2xl font-bold text-academic-ink font-mono">{stats?.certificates_earned || 0}</p>
          <p className="text-[11px] text-academic-muted mt-1">Accredited diplomas</p>
        </div>
      </div>

      {/* Weak Concepts Alert & Remediation Box if student has struggle areas */}
      {stats?.weak_concepts && stats.weak_concepts.length > 0 && (
        <div className="p-5 bg-amber-50/60 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-800/40 rounded-lg">
          <div className="flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-academic-orange shrink-0 mt-0.5" />
            <div className="flex-1">
              <h3 className="font-editorial text-base font-bold text-academic-ink">
                Adaptive Learning Remediation Triggered
              </h3>
              <p className="text-xs text-academic-graphite mt-0.5">
                Our diagnostic engine identified {stats.weak_concepts.length} concepts where quiz accuracy was under 50%. Review these targeted micro-lessons to raise exam readiness.
              </p>
              <div className="mt-3 flex flex-wrap gap-2">
                {stats.weak_concepts.map((concept: string) => (
                  <button
                    key={concept}
                    onClick={async () => {
                      const detail = stats.weak_concept_details?.find((d: any) => d.concept === concept);
                      if (detail?.section_id) {
                        setActiveSectionId(detail.section_id);
                        setSelectedConcept(concept);
                        return;
                      }
                      if (enrollments.length > 0) {
                        try {
                          const c = await api.getCourseDetail(enrollments[0].course_id);
                          if (c.sections && c.sections.length > 0) {
                            setActiveSectionId(c.sections[0].id);
                          }
                        } catch {
                          // fallback handled by backend
                        }
                      }
                      setSelectedConcept(concept);
                    }}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-academic-paper border border-amber-300 dark:border-amber-700 text-academic-ink text-xs font-semibold rounded shadow-academic-sm hover:border-academic-forest transition-colors"
                  >
                    <Sparkles className="w-3.5 h-3.5 text-academic-orange" />
                    <span>Remediate: {concept}</span>
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Enrolled Courses Table */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="font-editorial text-xl font-bold text-academic-ink">
            My Enrolled Curricula
          </h3>
          <span className="text-xs text-academic-graphite font-mono">
            {enrollments.length} Active Courses
          </span>
        </div>

        {enrollments.length === 0 ? (
          <div className="p-8 text-center bg-academic-paper border border-academic-border rounded-lg text-academic-graphite text-xs">
            You are not enrolled in any courses yet.{' '}
            <button
              onClick={() => navigate('/catalog')}
              className="text-academic-forest font-semibold hover:underline"
            >
              Browse course catalog
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {enrollments.map((enr) => (
              <div
                key={enr.enrollment_id}
                className="p-5 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm hover:shadow-academic-md transition-all flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-2">
                    <span className="text-[10px] font-mono uppercase px-2 py-0.5 bg-academic-ivory border border-academic-borderSubtle rounded text-academic-forest font-semibold">
                      {enr.academic_level}
                    </span>
                    {enr.is_completed && (
                      <span className="inline-flex items-center gap-1 text-[11px] text-academic-forest font-bold">
                        <CheckCircle2 className="w-3.5 h-3.5" /> Completed
                      </span>
                    )}
                  </div>
                  <h4 className="font-editorial text-lg font-bold text-academic-ink line-clamp-1">
                    {enr.title}
                  </h4>
                  <p className="text-xs text-academic-graphite mt-1 line-clamp-2 leading-relaxed">
                    {enr.description}
                  </p>
                  <p className="text-[11px] text-academic-muted mt-2">
                    Faculty: <span className="text-academic-ink font-medium">{enr.teacher_name}</span> • {enr.sections_count} Sections
                  </p>
                </div>

                <div className="mt-5 pt-4 border-t border-academic-borderSubtle">
                  <div className="flex items-center justify-between text-xs mb-1.5 font-mono">
                    <span className="text-academic-graphite">Progress</span>
                    <span className="font-semibold text-academic-ink">{enr.progress_percentage}%</span>
                  </div>
                  <div className="w-full bg-academic-ivory h-2 rounded-full overflow-hidden border border-academic-borderSubtle">
                    <div
                      className="bg-academic-forest h-full rounded-full transition-all duration-500"
                      style={{ width: `${Math.max(5, enr.progress_percentage)}%` }}
                    />
                  </div>

                  <div className="mt-4 flex items-center justify-between">
                    <span className="text-[10px] text-academic-muted font-mono">
                      Enrolled: {new Date(enr.enrolled_at).toLocaleDateString()}
                    </span>
                    <button
                      onClick={() => navigate(`/courses/${enr.course_id}`)}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded shadow-academic-sm transition-all"
                    >
                      <span>Continue Lecture</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Newly Published & Available University Courses (visible immediately without re-login) */}
      {(() => {
        const enrolledSet = new Set(enrollments.map((e) => e.course_id));
        const availableToStart = publishedCourses.filter((c) => !enrolledSet.has(c.id));
        if (availableToStart.length === 0) return null;
        return (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="font-editorial text-xl font-bold text-academic-ink">
                  Available Published Courses
                </h3>
                <p className="text-xs text-academic-graphite mt-0.5">
                  Newly published courses ready to start immediately across your department.
                </p>
              </div>
              <span className="text-xs text-academic-forest font-mono font-semibold">
                {availableToStart.length} New Available
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {availableToStart.map((course) => (
                <div
                  key={course.id}
                  className="p-5 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm hover:border-academic-forest transition-all flex flex-col justify-between"
                >
                  <div>
                    <div className="flex items-center justify-between gap-2 mb-2">
                      <span className="text-[10px] font-mono uppercase px-2 py-0.5 bg-academic-ivory border border-academic-borderSubtle rounded text-academic-forest font-semibold">
                        {course.academic_level || 'Undergraduate'}
                      </span>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 font-semibold">
                        Published Live
                      </span>
                    </div>
                    <h4 className="font-editorial text-lg font-bold text-academic-ink line-clamp-1">
                      {course.title}
                    </h4>
                    <p className="text-xs text-academic-graphite mt-1 line-clamp-2 leading-relaxed">
                      {course.description}
                    </p>
                    <p className="text-[11px] text-academic-muted mt-2">
                      Faculty: <span className="text-academic-ink font-medium">{course.teacher_name}</span> • {course.sections_count || 0} Chapters
                    </p>
                  </div>

                  <div className="mt-4 pt-3 border-t border-academic-borderSubtle flex justify-end">
                    <button
                      onClick={() => handleOpenOrEnrollCourse(course.id, false)}
                      disabled={enrollingId === course.id}
                      className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded shadow-academic-sm transition-all disabled:opacity-50"
                    >
                      <span>{enrollingId === course.id ? 'Enrolling...' : 'Enroll & Start Course'}</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        );
      })()}

      {/* Continue Learning / Recommended Modules from Backend Analytics */}
      {stats?.recommended_lessons && stats.recommended_lessons.length > 0 && (
        <div className="space-y-3">
          <h3 className="font-editorial text-xl font-bold text-academic-ink">
            Continue Learning &amp; Recommended Lessons
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {stats.recommended_lessons.slice(0, 3).map((lsn: any) => (
              <button
                key={lsn.section_id}
                onClick={() =>
                  lsn.course_id
                    ? navigate(`/courses/${lsn.course_id}/sections/${lsn.section_id}`)
                    : navigate('/courses')
                }
                className="text-left p-4 bg-academic-paper border border-academic-border hover:border-academic-forest rounded-lg shadow-academic-sm transition-all flex items-center justify-between gap-3"
              >
                <div className="min-w-0">
                  <span className="text-[10px] font-mono text-academic-forest uppercase font-semibold block truncate">
                    {lsn.course_title}
                  </span>
                  <p className="text-sm font-semibold text-academic-ink truncate mt-0.5">{lsn.title}</p>
                  <span className="text-[10px] font-mono text-academic-muted flex items-center gap-1 mt-1">
                    <Clock className="w-3 h-3" /> ~{lsn.duration_minutes || 20} mins
                  </span>
                </div>
                <ArrowRight className="w-4 h-4 text-academic-forest shrink-0" />
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Adaptive Modal if user clicked remediation */}
      {selectedConcept && (
        <AdaptiveRemediationModal
          conceptTag={selectedConcept}
          sectionId={activeSectionId || ''}
          onCompleted={loadData}
          onClose={() => {
            setSelectedConcept(null);
            loadData();
          }}
        />
      )}
    </div>
  );
};
