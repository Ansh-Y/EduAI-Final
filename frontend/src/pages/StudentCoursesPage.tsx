import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { useNavigate } from 'react-router-dom';
import { BookOpen, ArrowRight, CheckCircle2 } from 'lucide-react';

export const StudentCoursesPage: React.FC = () => {
  const [enrollments, setEnrollments] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    api.getMyEnrollments()
      .then(setEnrollments)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="py-12 text-center text-sm text-academic-graphite font-serif">Loading enrolled curricula...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="border-b border-academic-border pb-4">
        <span className="text-[10px] font-mono uppercase tracking-widest text-academic-forest font-semibold">
          Curricular Registry
        </span>
        <h1 className="font-editorial text-2xl font-bold text-academic-ink mt-1">
          My Enrolled Courses
        </h1>
      </div>

      {enrollments.length === 0 ? (
        <div className="p-12 text-center bg-academic-paper border border-academic-border rounded-lg text-xs text-academic-graphite">
          No courses currently enrolled. Explore the university catalog.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {enrollments.map((enr) => (
            <div
              key={enr.enrollment_id}
              className="p-5 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm hover:shadow-academic-md transition-all flex flex-col justify-between"
            >
              <div>
                <span className="text-[10px] font-mono uppercase px-2 py-0.5 bg-academic-ivory border border-academic-borderSubtle rounded font-semibold text-academic-forest">
                  {enr.academic_level}
                </span>
                <h3 className="font-editorial text-lg font-bold text-academic-ink mt-2 line-clamp-1">
                  {enr.title}
                </h3>
                <p className="text-xs text-academic-graphite mt-1 line-clamp-2 leading-relaxed font-serif">
                  {enr.description}
                </p>
                <p className="text-[11px] text-academic-muted mt-3">
                  Lead Faculty: <span className="font-semibold text-academic-ink">{enr.teacher_name}</span>
                </p>
              </div>

              <div className="mt-5 pt-3 border-t border-academic-borderSubtle">
                <div className="flex justify-between text-xs font-mono mb-1.5">
                  <span className="text-academic-graphite">Progress</span>
                  <span className="font-bold text-academic-ink">{enr.progress_percentage}%</span>
                </div>
                <div className="w-full bg-academic-ivory h-2 rounded-full overflow-hidden border border-academic-borderSubtle mb-4">
                  <div className="bg-academic-forest h-full rounded-full" style={{ width: `${Math.max(5, enr.progress_percentage)}%` }} />
                </div>

                <button
                  onClick={() => navigate(`/courses/${enr.course_id}`)}
                  className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded shadow-academic-sm transition-all"
                >
                  <span>Enter Lecture Hall</span>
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
