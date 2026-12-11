import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { api } from '../services/api';
import {
  BookOpen,
  Lock,
  Unlock,
  CheckCircle2,
  Clock,
  Award,
  ArrowRight,
  ArrowLeft,
  Video,
  FileText,
  HelpCircle,
  Sparkles
} from 'lucide-react';

export const StudentCourseView: React.FC = () => {
  const { courseId } = useParams<{ courseId: string }>();
  const [course, setCourse] = useState<any>(null);
  const [progress, setProgress] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  const loadData = async () => {
    if (!courseId) return;
    try {
      const courseData = await api.getCourseDetail(courseId);
      setCourse(courseData);
      if (courseData?.is_published) {
        await api.enrollCourse(courseId).catch(() => {});
      }
      const progressData = await api.getStudentCourseProgress(courseId);
      setProgress(progressData);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [courseId]);

  if (loading) {
    return <div className="py-12 text-center text-sm text-academic-graphite font-serif">Loading syllabus...</div>;
  }

  if (!course) {
    return <div className="py-12 text-center text-sm text-red-500">Course not found.</div>;
  }

  return (
    <div className="space-y-8">
      <div>
        <Link to="/courses" className="inline-flex items-center gap-2 text-xs text-academic-graphite hover:text-academic-ink mb-4">
          <ArrowLeft className="w-3.5 h-3.5" /> Back to My Courses
        </Link>
        <div className="flex flex-col md:flex-row md:items-start justify-between gap-4 border-b border-academic-border pb-6">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="text-[10px] font-mono uppercase px-2 py-0.5 bg-academic-ivory border border-academic-border rounded font-semibold text-academic-forest">
                {course.academic_level}
              </span>
              <span className="text-[10px] font-mono uppercase px-2 py-0.5 bg-academic-ivory border border-academic-border rounded text-academic-graphite">
                {course.subject_domain}
              </span>
            </div>
            <h1 className="font-editorial text-3xl font-bold text-academic-ink">
              {course.title}
            </h1>
            <p className="text-xs text-academic-graphite mt-2 max-w-3xl leading-relaxed">
              {course.description}
            </p>
          </div>

          <div className="p-4 bg-academic-paper border border-academic-border rounded-lg text-xs space-y-1.5 shrink-0 min-w-[200px]">
            <p className="text-academic-graphite">Faculty Lead:</p>
            <p className="font-bold text-academic-ink">{course.teacher_name}</p>
            <p className="text-[10px] text-academic-muted font-mono">{course.language} • {course.duration_hours} Credit Hours</p>
          </div>
        </div>
      </div>

      {/* Unlocking Rules Infobox */}
      <div className="p-4 bg-academic-paper border border-academic-border rounded-lg flex items-center justify-between text-xs">
        <div className="flex items-center gap-2">
          <Lock className="w-4 h-4 text-academic-orange" />
          <span className="text-academic-graphite">
            <strong className="text-academic-ink">Academic Progression Rules:</strong> Complete at least 80% of each chapter lecture and pass the section assessment to unlock subsequent modules.
          </span>
        </div>
      </div>

      {/* Sections List */}
      <div className="space-y-4">
        <h3 className="font-editorial text-xl font-bold text-academic-ink">
          Curriculum Modules & Laboratory Work
        </h3>

        <div className="space-y-3">
          {course.sections?.map((sec: any) => {
            const secProg = progress?.[sec.id] || progress?.sections?.[sec.id];
            const isUnlocked = secProg?.is_unlocked ?? (sec.section_number === 1);
            const isVideoDone = secProg?.is_video_completed ?? false;
            const isQuizPassed = secProg?.is_quiz_passed ?? false;
            const watchPct = secProg?.video_watch_percentage ?? 0;

            return (
              <div
                key={sec.id}
                className={`p-5 rounded-lg border transition-all ${
                  isUnlocked
                    ? 'bg-academic-paper border-academic-border shadow-academic-sm hover:border-academic-forest'
                    : 'bg-academic-ivory/50 border-academic-borderSubtle opacity-60'
                }`}
              >
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                  <div className="flex items-start gap-4">
                    <div className={`w-8 h-8 rounded flex items-center justify-center font-mono text-xs font-bold shrink-0 ${
                      isVideoDone && isQuizPassed ? 'bg-academic-forest text-white' : (isUnlocked ? 'bg-academic-ivory text-academic-ink border border-academic-border' : 'bg-academic-border text-academic-muted')
                    }`}>
                      {isVideoDone && isQuizPassed ? <CheckCircle2 className="w-4 h-4" /> : `0${sec.section_number}`}
                    </div>

                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        {sec.module_title && (
                          <span className="text-[10px] font-mono px-1.5 py-0.5 bg-academic-ivory border border-academic-border rounded text-academic-forest font-semibold">
                            {sec.module_title}
                          </span>
                        )}
                        <span className="text-[10px] font-mono text-academic-muted uppercase">
                          Bloom&apos;s: {sec.bloom_level} • Exam Weight: {sec.exam_importance}/10 {sec.word_count ? `• ${sec.word_count} words` : ''}
                        </span>
                      </div>
                      <h4 className="font-editorial text-lg font-bold text-academic-ink mt-0.5">
                        {sec.title}
                      </h4>

                      {/* Mini checklist */}
                      <div className="flex items-center gap-4 mt-2 text-[11px] font-mono">
                        <span className={`flex items-center gap-1 ${isVideoDone ? 'text-academic-forest font-semibold' : 'text-academic-graphite'}`}>
                          <Video className="w-3.5 h-3.5" /> Video: {watchPct}%
                        </span>
                        <span className={`flex items-center gap-1 ${isQuizPassed ? 'text-academic-forest font-semibold' : 'text-academic-graphite'}`}>
                          <HelpCircle className="w-3.5 h-3.5" /> Quiz: {isQuizPassed ? 'Passed' : 'Pending'}
                        </span>
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-3 self-end sm:self-auto">
                    {isUnlocked ? (
                      <button
                        onClick={() => navigate(`/courses/${course.id}/sections/${sec.id}`)}
                        className="inline-flex items-center gap-1.5 px-4 py-2 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded shadow-academic-sm transition-all"
                      >
                        <span>Launch Module</span>
                        <ArrowRight className="w-3.5 h-3.5" />
                      </button>
                    ) : (
                      <div className="flex items-center gap-1.5 px-3 py-1.5 bg-academic-ivory border border-academic-border rounded text-[11px] font-mono text-academic-muted">
                        <Lock className="w-3.5 h-3.5" /> Module Locked
                      </div>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
