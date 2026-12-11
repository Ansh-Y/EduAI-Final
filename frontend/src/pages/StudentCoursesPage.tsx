import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { useNavigate } from 'react-router-dom';
import { BookOpen, ArrowRight, CheckCircle2, Search } from 'lucide-react';

export const StudentCoursesPage: React.FC = () => {
  const [enrollments, setEnrollments] = useState<any[]>([]);
  const [publishedCourses, setPublishedCourses] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [enrollingId, setEnrollingId] = useState<string | null>(null);
  const navigate = useNavigate();

  const loadAll = async () => {
    try {
      const [enr, pub] = await Promise.all([
        api.getMyEnrollments().catch(() => []),
        api.getCourses(true).catch(() => []),
      ]);
      setEnrollments(enr || []);
      setPublishedCourses(pub || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
    const onFocus = () => loadAll();
    window.addEventListener('focus', onFocus);
    return () => window.removeEventListener('focus', onFocus);
  }, []);

  const enrolledMap = new Map(enrollments.map((e) => [e.course_id, e]));
  const combinedCourses = [
    ...enrollments.map((e) => ({
      course_id: e.course_id,
      title: e.title,
      description: e.description,
      academic_level: e.academic_level,
      subject_domain: e.subject_domain,
      teacher_name: e.teacher_name,
      sections_count: e.sections_count,
      progress_percentage: e.progress_percentage,
      is_completed: e.is_completed,
      is_enrolled: true,
    })),
    ...publishedCourses
      .filter((c) => !enrolledMap.has(c.id))
      .map((c) => ({
        course_id: c.id,
        title: c.title,
        description: c.description,
        academic_level: c.academic_level,
        subject_domain: c.subject_domain,
        teacher_name: c.teacher_name,
        sections_count: c.sections_count,
        progress_percentage: 0,
        is_completed: false,
        is_enrolled: false,
      })),
  ].filter(
    (c) =>
      !search.trim() ||
      (c.title || '').toLowerCase().includes(search.toLowerCase()) ||
      (c.subject_domain || '').toLowerCase().includes(search.toLowerCase())
  );

  const handleEnterCourse = async (item: any) => {
    if (item.is_enrolled) {
      navigate(`/courses/${item.course_id}`);
      return;
    }
    setEnrollingId(item.course_id);
    try {
      await api.enrollCourse(item.course_id);
      navigate(`/courses/${item.course_id}`);
    } catch {
      navigate(`/courses/${item.course_id}`);
    } finally {
      setEnrollingId(null);
    }
  };

  if (loading) {
    return <div className="py-12 text-center text-sm text-academic-graphite font-serif">Loading university courses...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="border-b border-academic-border pb-4 flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <span className="text-[10px] font-mono uppercase tracking-widest text-academic-forest font-semibold">
            Curricular Registry
          </span>
          <h1 className="font-editorial text-2xl font-bold text-academic-ink mt-1">
            My Courses &amp; Published Catalog
          </h1>
          <p className="text-xs text-academic-graphite mt-0.5">
            Access your enrolled classes and newly published faculty courses right here.
          </p>
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="w-4 h-4 text-academic-graphite absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter courses or disciplines..."
            className="w-full pl-9 pr-3 py-1.5 bg-academic-paper border border-academic-border rounded text-xs text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
          />
        </div>
      </div>

      {combinedCourses.length === 0 ? (
        <div className="p-12 text-center bg-academic-paper border border-academic-border rounded-lg text-xs text-academic-graphite">
          No published or enrolled courses match your filter.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {combinedCourses.map((enr) => (
            <div
              key={enr.course_id}
              className="p-5 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm hover:shadow-academic-md transition-all flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[10px] font-mono uppercase px-2 py-0.5 bg-academic-ivory border border-academic-borderSubtle rounded font-semibold text-academic-forest">
                    {enr.academic_level}
                  </span>
                  <span
                    className={`text-[10px] font-mono px-2 py-0.5 rounded font-semibold ${
                      enr.is_enrolled
                        ? 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300'
                        : 'bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300'
                    }`}
                  >
                    {enr.is_enrolled ? (enr.is_completed ? 'Completed' : 'Enrolled') : 'New Course'}
                  </span>
                </div>
                <h3 className="font-editorial text-lg font-bold text-academic-ink mt-2 line-clamp-1">
                  {enr.title}
                </h3>
                <p className="text-xs text-academic-graphite mt-1 line-clamp-2 leading-relaxed font-serif">
                  {enr.description}
                </p>
                <p className="text-[11px] text-academic-muted mt-3">
                  Lead Faculty: <span className="font-semibold text-academic-ink">{enr.teacher_name}</span> • {enr.sections_count || 0} Chapters
                </p>
              </div>

              <div className="mt-5 pt-3 border-t border-academic-borderSubtle">
                {enr.is_enrolled ? (
                  <>
                    <div className="flex justify-between text-xs font-mono mb-1.5">
                      <span className="text-academic-graphite">Progress</span>
                      <span className="font-bold text-academic-ink">{enr.progress_percentage}%</span>
                    </div>
                    <div className="w-full bg-academic-ivory h-2 rounded-full overflow-hidden border border-academic-borderSubtle mb-4">
                      <div className="bg-academic-forest h-full rounded-full" style={{ width: `${Math.max(5, enr.progress_percentage)}%` }} />
                    </div>
                  </>
                ) : (
                  <p className="text-[11px] text-academic-graphite mb-3 font-mono">
                    Open access for university scholars
                  </p>
                )}

                <button
                  onClick={() => handleEnterCourse(enr)}
                  disabled={enrollingId === enr.course_id}
                  className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded shadow-academic-sm transition-all disabled:opacity-50"
                >
                  <span>
                    {enrollingId === enr.course_id
                      ? 'Enrolling...'
                      : enr.is_enrolled
                      ? 'Enter Lecture Hall'
                      : 'Enroll & Start Course'}
                  </span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
