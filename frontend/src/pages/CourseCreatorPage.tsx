import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../services/api';
import { Sparkles, UploadCloud, CheckCircle2, ArrowRight, Loader2, BookOpen, Plus, X, AlertCircle, Send } from 'lucide-react';

export const CourseCreatorPage: React.FC = () => {
  const [title, setTitle] = useState('');
  const [domain, setDomain] = useState('Computer Science & Engineering');
  const [targetAudience, setTargetAudience] = useState('Undergraduate Engineering Students');
  const [level, setLevel] = useState('Undergraduate');
  const [semesterYear, setSemesterYear] = useState('Semester 4 / Year 2');
  const [sectionsCount, setSectionsCount] = useState(3);
  const [durationHours, setDurationHours] = useState(6);
  const [difficulty, setDifficulty] = useState('Intermediate');
  const [teachingStyle, setTeachingStyle] = useState('Rigorous, Applied & Step-by-Step');
  const [assessmentPrefs, setAssessmentPrefs] = useState('MCQ, True/False, Fill-in-Blank, Short Answer');
  const [objectivesText, setObjectivesText] = useState('');
  const [topicInput, setTopicInput] = useState('');
  const [topicsList, setTopicsList] = useState<string[]>([]);
  const [prompt, setPrompt] = useState('');
  const [additionalInstructions, setAdditionalInstructions] = useState('');
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [jobId, setJobId] = useState<string | null>(null);
  const [courseId, setCourseId] = useState<string | null>(null);
  const [jobStatus, setJobStatus] = useState<any>(null);
  const [publishOnFinish, setPublishOnFinish] = useState(false);
  const [publishedLive, setPublishedLive] = useState(false);
  const [publishingNow, setPublishingNow] = useState(false);
  const pollRef = useRef<number | null>(null);

  const navigate = useNavigate();

  useEffect(() => {
    return () => {
      if (pollRef.current) {
        window.clearInterval(pollRef.current);
      }
    };
  }, []);

  const handleLoadTemplate = () => {
    setTitle('Database Management Systems & Transaction Design');
    setDomain('Computer Science & Databases');
    setTargetAudience('B.Tech CSE Semester 4');
    setLevel('Undergraduate');
    setSemesterYear('Semester 4');
    setSectionsCount(3);
    setDurationHours(8);
    setDifficulty('Intermediate');
    setTeachingStyle('Formal Theory + SQL Walkthroughs & Worked Examples');
    setObjectivesText(
      'Normalize relational schemas cleanly from 1NF through 3NF and BCNF\nAnalyze B+ tree index performance and query execution costs\nEvaluate ACID transaction isolation levels and concurrency schedules'
    );
    setTopicsList(['Relational Model & Keys', 'Normalization (1NF-3NF, BCNF)', 'B+ Tree Indexing', 'ACID & Two-Phase Locking']);
    setPrompt(
      'Design a complete university Database Management Systems course covering relational schema design, functional dependencies and normalization (1NF, 2NF, 3NF, BCNF), storage indexing structures, and transaction concurrency control with worked SQL examples.'
    );
    setAdditionalInstructions('Include concrete SQL snippets, step-by-step decomposition examples, and university exam questions.');
  };

  const addTopic = () => {
    const clean = topicInput.trim();
    if (clean && !topicsList.includes(clean)) {
      setTopicsList([...topicsList, clean]);
      setTopicInput('');
    }
  };

  const removeTopic = (topic: string) => {
    setTopicsList(topicsList.filter((t) => t !== topic));
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (title.trim().length < 3) {
      setError('Course title must be at least 3 characters.');
      return;
    }
    if (prompt.trim().length < 10) {
      setError('Curricular prompt must be at least 10 characters.');
      return;
    }

    setLoading(true);
    try {
      const learningObjectives = objectivesText
        .split('\n')
        .map((s) => s.trim())
        .filter(Boolean);

      const job = await api.generateCourse({
        title: title.trim(),
        prompt: prompt.trim(),
        subject_domain: domain.trim(),
        target_audience: targetAudience.trim(),
        academic_level: level,
        semester_or_year: semesterYear.trim(),
        number_of_sections: sectionsCount,
        course_duration_hours: durationHours,
        preferred_teaching_style: teachingStyle.trim(),
        difficulty_preference: difficulty,
        assessment_preferences: assessmentPrefs.trim(),
        learning_objectives: learningObjectives.length > 0 ? learningObjectives : undefined,
        topics_list: topicsList.length > 0 ? topicsList : undefined,
        additional_instructions: additionalInstructions.trim() || undefined,
      });

      setJobId(job.id);
      setCourseId(job.course_id);
      setJobStatus(job);

      if (uploadedFile && job.course_id) {
        const formData = new FormData();
        formData.append('file', uploadedFile);
        await api.uploadMaterials(job.course_id, formData).catch(console.error);
      }

      if (job.status === 'completed') {
        setLoading(false);
        if (publishOnFinish && job.course_id) {
          await api.publishCourse(job.course_id, true).catch(() => {});
          setPublishedLive(true);
        }
        return;
      }

      let failedPolls = 0;
      if (pollRef.current) window.clearInterval(pollRef.current);
      pollRef.current = window.setInterval(async () => {
        try {
          const updated = await api.getGenerationJob(job.id);
          failedPolls = 0;
          setJobStatus(updated);
          if (updated.status === 'completed' || updated.status === 'failed' || updated.status === 'completed_with_warnings') {
            if (pollRef.current) {
              window.clearInterval(pollRef.current);
              pollRef.current = null;
            }
            setLoading(false);
            if (updated.status !== 'failed' && publishOnFinish && job.course_id) {
              await api.publishCourse(job.course_id, true).catch(() => {});
              setPublishedLive(true);
            }
          }
        } catch (err: any) {
          failedPolls += 1;
          if (failedPolls >= 5) {
            if (pollRef.current) {
              window.clearInterval(pollRef.current);
              pollRef.current = null;
            }
            setError(err?.message || 'Lost connection while tracking generation progress. Check Course Library.');
            setLoading(false);
          }
        }
      }, 2500);
    } catch (err: any) {
      setError(err.message || 'Course generation request failed');
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-academic-border pb-6">
        <div>
          <span className="text-[10px] font-mono uppercase tracking-widest text-academic-forest font-semibold">
            AI Automated Curriculum Pipeline
          </span>
          <h1 className="font-editorial text-3xl font-bold text-academic-ink mt-1">
            AI Course Synthesis Studio
          </h1>
          <p className="text-sm text-academic-graphite mt-1 font-serif italic">
            Specify your syllabus framework, topics, and pedagogical objectives to synthesize full university chapters, multi-scene videos, PDF/DOCX notes, and quizzes.
          </p>
        </div>

        {!jobId && (
          <button
            type="button"
            onClick={handleLoadTemplate}
            className="px-3.5 py-2 text-xs font-mono border border-academic-border bg-academic-paper hover:border-academic-forest text-academic-forest rounded-md transition-colors self-start shrink-0"
          >
            Load Sample DBMS Syllabus
          </button>
        )}
      </div>

      {!jobId ? (
        <form onSubmit={handleGenerate} className="space-y-6 bg-academic-paper p-6 sm:p-8 border border-academic-border rounded-lg shadow-academic-sm">
          {error && (
            <div className="p-3 rounded-md bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 text-xs text-red-700 dark:text-red-300 flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* Row 1: Core Identity */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="sm:col-span-2">
              <label className="block text-xs font-mono font-semibold uppercase tracking-wider text-academic-ink mb-1.5">
                Course Title *
              </label>
              <input
                type="text"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Operating Systems & Concurrency Design"
                className="w-full px-3.5 py-2.5 bg-academic-ivory border border-academic-border rounded-md text-sm text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
              />
            </div>

            <div>
              <label className="block text-xs font-mono font-semibold uppercase tracking-wider text-academic-ink mb-1.5">
                Subject Domain
              </label>
              <input
                type="text"
                required
                value={domain}
                onChange={(e) => setDomain(e.target.value)}
                className="w-full px-3.5 py-2.5 bg-academic-ivory border border-academic-border rounded-md text-sm text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
              />
            </div>

            <div>
              <label className="block text-xs font-mono font-semibold uppercase tracking-wider text-academic-ink mb-1.5">
                Target Audience
              </label>
              <input
                type="text"
                value={targetAudience}
                onChange={(e) => setTargetAudience(e.target.value)}
                className="w-full px-3.5 py-2.5 bg-academic-ivory border border-academic-border rounded-md text-sm text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
              />
            </div>
          </div>

          {/* Row 2: Academic Depth & Sizing */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-mono font-semibold uppercase tracking-wider text-academic-ink mb-1.5">
                Academic Level
              </label>
              <select
                value={level}
                onChange={(e) => setLevel(e.target.value)}
                className="w-full px-3.5 py-2.5 bg-academic-ivory border border-academic-border rounded-md text-sm text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
              >
                <option value="Undergraduate">Undergraduate</option>
                <option value="Postgraduate / MS">Postgraduate / MS</option>
                <option value="Doctoral / Research">Doctoral / Research</option>
                <option value="Honors & Competitive">Honors &amp; Competitive</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-mono font-semibold uppercase tracking-wider text-academic-ink mb-1.5">
                Semester / Year
              </label>
              <input
                type="text"
                value={semesterYear}
                onChange={(e) => setSemesterYear(e.target.value)}
                className="w-full px-3.5 py-2.5 bg-academic-ivory border border-academic-border rounded-md text-sm text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
              />
            </div>

            <div>
              <label className="block text-xs font-mono font-semibold uppercase tracking-wider text-academic-ink mb-1.5">
                Difficulty Preference
              </label>
              <select
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value)}
                className="w-full px-3.5 py-2.5 bg-academic-ivory border border-academic-border rounded-md text-sm text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
              >
                <option value="Foundational">Foundational</option>
                <option value="Intermediate">Intermediate</option>
                <option value="Advanced">Advanced / Rigorous</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-mono font-semibold uppercase tracking-wider text-academic-ink mb-1.5">
                Number of Chapters (1-12)
              </label>
              <input
                type="number"
                min={1}
                max={12}
                value={sectionsCount}
                onChange={(e) => {
                  const val = Math.min(12, Math.max(1, parseInt(e.target.value || '3', 10)));
                  setSectionsCount(val);
                  setDurationHours(val * 2);
                }}
                className="w-full px-3.5 py-2.5 bg-academic-ivory border border-academic-border rounded-md text-sm text-academic-ink font-mono focus:outline-none focus:ring-1 focus:ring-academic-forest"
              />
            </div>

            <div>
              <label className="block text-xs font-mono font-semibold uppercase tracking-wider text-academic-ink mb-1.5">
                Estimated Duration (Hrs)
              </label>
              <input
                type="number"
                min={1}
                step={0.5}
                value={durationHours}
                onChange={(e) => setDurationHours(parseFloat(e.target.value || '6'))}
                className="w-full px-3.5 py-2.5 bg-academic-ivory border border-academic-border rounded-md text-sm text-academic-ink font-mono focus:outline-none focus:ring-1 focus:ring-academic-forest"
              />
            </div>

            <div>
              <label className="block text-xs font-mono font-semibold uppercase tracking-wider text-academic-ink mb-1.5">
                Assessment Style
              </label>
              <input
                type="text"
                value={assessmentPrefs}
                onChange={(e) => setAssessmentPrefs(e.target.value)}
                className="w-full px-3.5 py-2.5 bg-academic-ivory border border-academic-border rounded-md text-sm text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
              />
            </div>
          </div>

          {/* Row 3: Topics Pills */}
          <div>
            <label className="block text-xs font-mono font-semibold uppercase tracking-wider text-academic-ink mb-1.5">
              Topics / Chapter Focus Tags (Optional)
            </label>
            <div className="flex gap-2">
              <input
                type="text"
                value={topicInput}
                onChange={(e) => setTopicInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault();
                    addTopic();
                  }
                }}
                placeholder="Type a topic and press Add (e.g., B+ Tree Indexing)"
                className="flex-1 px-3.5 py-2 bg-academic-ivory border border-academic-border rounded-md text-sm text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
              />
              <button
                type="button"
                onClick={addTopic}
                className="px-4 py-2 bg-academic-ivory border border-academic-border hover:border-academic-forest text-xs font-mono font-semibold text-academic-forest rounded-md inline-flex items-center gap-1"
              >
                <Plus className="w-3.5 h-3.5" /> Add Topic
              </button>
            </div>
            {topicsList.length > 0 && (
              <div className="flex flex-wrap gap-2 mt-2.5">
                {topicsList.map((tp) => (
                  <span
                    key={tp}
                    className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-academic-sage/40 border border-academic-border text-xs text-academic-forest font-medium"
                  >
                    {tp}
                    <button type="button" onClick={() => removeTopic(tp)} className="hover:text-red-600">
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </span>
                ))}
              </div>
            )}
          </div>

          {/* Row 4: Teaching Style & Objectives */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-mono font-semibold uppercase tracking-wider text-academic-ink mb-1.5">
                Teaching Style
              </label>
              <input
                type="text"
                value={teachingStyle}
                onChange={(e) => setTeachingStyle(e.target.value)}
                className="w-full px-3.5 py-2.5 bg-academic-ivory border border-academic-border rounded-md text-sm text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
              />
            </div>

            <div>
              <label className="block text-xs font-mono font-semibold uppercase tracking-wider text-academic-ink mb-1.5">
                Additional Instructions (Optional)
              </label>
              <input
                type="text"
                value={additionalInstructions}
                onChange={(e) => setAdditionalInstructions(e.target.value)}
                placeholder="e.g., Include SQL examples and complexity proofs"
                className="w-full px-3.5 py-2.5 bg-academic-ivory border border-academic-border rounded-md text-sm text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-mono font-semibold uppercase tracking-wider text-academic-ink mb-1.5">
              Learning Objectives (One per line, optional)
            </label>
            <textarea
              rows={3}
              value={objectivesText}
              onChange={(e) => setObjectivesText(e.target.value)}
              placeholder="Explain core theoretical invariants&#10;Implement efficient algorithms and data structures"
              className="w-full px-3.5 py-2 bg-academic-ivory border border-academic-border rounded-md text-sm text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
            />
          </div>

          <div>
            <div className="flex justify-between items-center mb-1.5">
              <label className="block text-xs font-mono font-semibold uppercase tracking-wider text-academic-ink">
                Detailed Curricular Prompt *
              </label>
              <span className="text-[10px] font-mono text-academic-muted">Minimum 10 characters</span>
            </div>
            <textarea
              required
              rows={4}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Describe the scope, theoretical rigor, core frameworks, algorithms, code examples, and exam expectations for this course..."
              className="w-full px-3.5 py-2.5 bg-academic-ivory border border-academic-border rounded-md text-sm text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
            />
          </div>

          <div>
            <label className="block text-xs font-mono font-semibold uppercase tracking-wider text-academic-ink mb-1.5">
              Upload Reference Materials (Optional PDF / TXT / MD)
            </label>
            <div className="border-2 border-dashed border-academic-border rounded-lg p-5 text-center bg-academic-ivory">
              <UploadCloud className="w-7 h-7 text-academic-muted mx-auto mb-1.5" />
              <input
                type="file"
                accept=".pdf,.txt,.md"
                onChange={(e) => setUploadedFile(e.target.files?.[0] || null)}
                className="text-xs text-academic-graphite file:mr-4 file:py-1.5 file:px-4 file:rounded file:border-0 file:text-xs file:font-semibold file:bg-academic-forest file:text-white hover:file:bg-academic-forestHover cursor-pointer"
              />
              {uploadedFile && (
                <p className="text-xs text-academic-forest mt-2 font-mono font-semibold">
                  Selected: {uploadedFile.name} ({(uploadedFile.size / 1024).toFixed(1)} KB)
                </p>
              )}
            </div>
          </div>

          <label className="flex items-center gap-2.5 text-xs text-academic-ink cursor-pointer p-3 rounded-md bg-academic-ivory border border-academic-borderSubtle">
            <input
              type="checkbox"
              checked={publishOnFinish}
              onChange={(e) => setPublishOnFinish(e.target.checked)}
            />
            <span>Publish course directly to students automatically after AI generation completes</span>
          </label>

          <div className="pt-2 flex justify-end">
            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center gap-2 px-6 py-3 bg-academic-forest hover:bg-academic-forestHover text-white font-semibold text-sm rounded-md shadow-academic-sm transition-all disabled:opacity-50"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
              <span>{loading ? 'Initiating Synthesis Pipeline...' : 'Synthesize Course Chapters & Media'}</span>
            </button>
          </div>
        </form>
      ) : (
        <div className="bg-academic-paper p-8 border border-academic-border rounded-lg shadow-academic-lg space-y-6">
          <div className="flex items-center justify-between border-b border-academic-borderSubtle pb-4">
            <div className="flex items-center gap-3">
              {jobStatus?.status === 'completed' ? (
                <CheckCircle2 className="w-7 h-7 text-emerald-600" />
              ) : jobStatus?.status === 'failed' ? (
                <AlertCircle className="w-7 h-7 text-red-600" />
              ) : (
                <Loader2 className="w-7 h-7 text-academic-forest animate-spin" />
              )}
              <div>
                <span className="text-[10px] font-mono uppercase tracking-wider text-academic-muted block">
                  Job ID: {jobId.slice(0, 8)}...
                </span>
                <h2 className="font-editorial text-xl font-bold text-academic-ink">{title}</h2>
              </div>
            </div>
            <span className="font-mono text-2xl font-bold text-academic-forest">
              {jobStatus?.progress_percent || 10}%
            </span>
          </div>

          <div className="w-full h-3 bg-academic-ivory rounded-full overflow-hidden border border-academic-borderSubtle">
            <div
              className="h-full bg-academic-forest transition-all duration-500 rounded-full"
              style={{ width: `${jobStatus?.progress_percent || 10}%` }}
            />
          </div>

          <div className="p-4 bg-academic-ivory border border-academic-borderSubtle rounded-md space-y-1">
            <span className="text-[10px] font-mono uppercase text-academic-muted block">Current Pipeline Stage</span>
            <p className="text-sm font-medium text-academic-ink">
              {jobStatus?.current_task || 'Synthesizing outline & deep chapter content...'}
            </p>
            {jobStatus?.error_details && (
              <p className="text-xs text-amber-700 dark:text-amber-300 mt-1">
                Notice: {jobStatus.error_details}
              </p>
            )}
          </div>

          {courseId && (
            <div className="flex flex-wrap items-center justify-end gap-3 pt-2">
              {jobStatus?.status === 'completed' && !publishedLive && (
                <button
                  type="button"
                  disabled={publishingNow}
                  onClick={async () => {
                    setPublishingNow(true);
                    try {
                      await api.publishCourse(courseId, true);
                      setPublishedLive(true);
                    } catch (e: any) {
                      setError(e.message || 'Publish failed');
                    } finally {
                      setPublishingNow(false);
                    }
                  }}
                  className="inline-flex items-center gap-1.5 px-5 py-2.5 bg-academic-orange hover:opacity-90 text-white text-xs font-semibold rounded transition-colors disabled:opacity-50"
                >
                  <Send className="w-4 h-4" />
                  <span>{publishingNow ? 'Publishing...' : 'Publish Directly to Students'}</span>
                </button>
              )}
              {publishedLive && (
                <span className="inline-flex items-center gap-1.5 px-3 py-2 rounded bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-xs font-semibold text-emerald-700 dark:text-emerald-300">
                  <CheckCircle2 className="w-4 h-4" /> Published Live to Students
                </span>
              )}
              <button
                onClick={() => navigate(`/teacher/courses/${courseId}/builder`)}
                className="inline-flex items-center gap-1.5 px-5 py-2.5 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded transition-colors"
              >
                <BookOpen className="w-4 h-4" />
                <span>Open Course Builder Studio</span>
                <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
