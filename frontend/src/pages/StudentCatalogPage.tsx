import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { useNavigate } from 'react-router-dom';
import { Search, CheckCircle2, ArrowRight } from 'lucide-react';

export const StudentCatalogPage: React.FC = () => {
  const [courses, setCourses] = useState<any[]>([]);
  const [enrolledCourseIds, setEnrolledCourseIds] = useState<Set<string>>(new Set());
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [enrollingId, setEnrollingId] = useState<string | null>(null);
  const navigate = useNavigate();

  const loadCourses = async () => {
    try {
      const [data, myEnr] = await Promise.all([
        api.getCourses(true),
        api.getMyEnrollments().catch(() => []),
      ]);
      setCourses(data || []);
      setEnrolledCourseIds(new Set((myEnr || []).map((e: any) => e.course_id)));
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCourses();
  }, []);

  const handleEnroll = async (courseId: string) => {
    if (enrolledCourseIds.has(courseId)) {
      navigate(`/courses/${courseId}`);
      return;
    }
    setEnrollingId(courseId);
    try {
      await api.enrollCourse(courseId);
      navigate(`/courses/${courseId}`);
    } catch (e: any) {
      alert(e.message || 'Enrollment failed');
    } finally {
      setEnrollingId(null);
    }
  };

  const filtered = courses.filter(
    (c) =>
      c.title.toLowerCase().includes(search.toLowerCase()) ||
      (c.subject_domain && c.subject_domain.toLowerCase().includes(search.toLowerCase()))
  );

  if (loading) {
    return (
      <div className="py-12 text-center text-sm text-academic-graphite font-serif">
        Querying university academic catalog...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="border-b border-academic-border pb-4 flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <span className="text-[10px] font-mono uppercase tracking-widest text-academic-forest font-semibold">
            Course Discovery
          </span>
          <h1 className="font-editorial text-2xl font-bold text-academic-ink mt-1">
            University Academic Catalog
          </h1>
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="w-4 h-4 text-academic-graphite absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search disciplines or topics..."
            className="w-full pl-9 pr-3 py-1.5 bg-academic-paper border border-academic-border rounded text-xs text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
          />
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filtered.map((c) => {
          const isEnrolled = enrolledCourseIds.has(c.id);
          const countLabel = `${c.sections_count} ${c.sections_count === 1 ? 'Module' : 'Modules'}`;
          return (
            <div
              key={c.id}
              className="p-5 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between text-[10px] font-mono mb-2">
                  <span className="px-2 py-0.5 bg-academic-ivory border border-academic-borderSubtle rounded font-semibold text-academic-forest uppercase">
                    {c.academic_level}
                  </span>
                  <span className="text-academic-muted">{countLabel}</span>
                </div>
                <h3 className="font-editorial text-lg font-bold text-academic-ink line-clamp-1">{c.title}</h3>
                <p className="text-xs text-academic-graphite mt-1 line-clamp-2 leading-relaxed font-serif">
                  {c.description}
                </p>
                <p className="text-[11px] text-academic-muted mt-3">
                  Faculty: <span className="font-semibold text-academic-ink">{c.teacher_name}</span>
                </p>
              </div>

              <div className="mt-5 pt-3 border-t border-academic-borderSubtle flex items-center justify-between gap-2">
                <span className="text-[10px] font-mono text-academic-muted">
                  {c.enrolled_count} {c.enrolled_count === 1 ? 'Student' : 'Students'} Enrolled
                </span>
                <button
                  onClick={() => handleEnroll(c.id)}
                  disabled={enrollingId === c.id}
                  className={`inline-flex items-center gap-1.5 px-3.5 py-1.5 text-xs font-semibold rounded shadow-academic-sm transition-all disabled:opacity-50 ${
                    isEnrolled
                      ? 'bg-academic-ivory border border-academic-forest text-academic-forest hover:bg-academic-sage/40'
                      : 'bg-academic-forest hover:bg-academic-forestHover text-white'
                  }`}
                >
                  {isEnrolled ? (
                    <>
                      <CheckCircle2 className="w-3.5 h-3.5" /> Enrolled • Open <ArrowRight className="w-3 h-3" />
                    </>
                  ) : enrollingId === c.id ? (
                    'Enrolling...'
                  ) : (
                    'Enroll in Course'
                  )}
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
