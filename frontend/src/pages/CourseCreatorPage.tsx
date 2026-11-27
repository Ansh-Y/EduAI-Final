import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../services/api';
import { Sparkles, UploadCloud, CheckCircle2, ArrowRight, Loader2, BookOpen } from 'lucide-react';

export const CourseCreatorPage: React.FC = () => {
  const [title, setTitle] = useState('Introduction to Quantum Information Science');
  const [prompt, setPrompt] = useState(
    'Create an undergraduate course on Quantum Information Science. Include qubits, superposition, quantum gates, entanglement, and the Deutsch-Jozsa algorithm. Use rigorous linear algebra notation, Dirac bra-ket formalism, and university examination-level problem sets.'
  );
  const [domain, setDomain] = useState('Physics & Computer Science');
  const [level, setLevel] = useState('Undergraduate');
  const [sectionsCount, setSectionsCount] = useState(3);
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);

  const [loading, setLoading] = useState(false);
  const [jobId, setJobId] = useState<string | null>(null);
  const [courseId, setCourseId] = useState<string | null>(null);
  const [jobStatus, setJobStatus] = useState<any>(null);

  const navigate = useNavigate();

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);

    try {
      const job = await api.generateCourse({
        title,
        prompt,
        subject_domain: domain,
        academic_level: level,
        number_of_sections: sectionsCount,
        course_duration_hours: sectionsCount * 2.0,
      });

      setJobId(job.id);
      setCourseId(job.course_id);
      setJobStatus(job);

      // If user uploaded a reference PDF, upload it to course
      if (uploadedFile && job.course_id) {
        const formData = new FormData();
        formData.append('file', uploadedFile);
        await api.uploadMaterials(job.course_id, formData).catch(console.error);
      }

      if (job.status === 'completed') {
        setTimeout(() => {
          navigate(`/teacher/courses/${job.course_id}/builder`);
        }, 900);
        return;
      }

      // Start Polling Job Status when running async locally
      const pollInterval = setInterval(async () => {
        try {
          const updated = await api.getGenerationJob(job.id);
          setJobStatus(updated);

          if (updated.status === 'completed') {
            clearInterval(pollInterval);
            setTimeout(() => {
              navigate(`/teacher/courses/${job.course_id}/builder`);
            }, 1200);
          } else if (updated.status === 'failed') {
            clearInterval(pollInterval);
            setLoading(false);
          }
        } catch {
          // Ignore transient poll error
        }
      }, 1500);
    } catch (e: any) {
      alert(e.message || 'Failed to initiate course generation');
      setLoading(false);
    }
  };

  return (
    <div className="space-y-8 max-w-4xl mx-auto">
      <div>
        <span className="text-[10px] font-mono uppercase tracking-widest text-academic-forest font-semibold">
          AI Curricular Synthesis Engine
        </span>
        <h1 className="font-editorial text-3xl font-bold text-academic-ink mt-1">
          Generate Full Academic Course
        </h1>
        <p className="text-sm text-academic-graphite mt-1 font-serif italic">
          Input your pedagogical requirements or syllabus. The engine automatically synthesizes lecture scripts, slide video lectures, ReportLab notes, Word DOCX, and Bloom's taxonomy assessments.
        </p>
      </div>

      <form onSubmit={handleGenerate} className="bg-academic-paper p-6 lg:p-8 border border-academic-border rounded-lg shadow-academic-md space-y-6">
        <div>
          <label className="block text-xs font-semibold uppercase font-mono tracking-wider text-academic-ink">
            Course Title
          </label>
          <input
            type="text"
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="mt-1 block w-full px-3 py-2.5 bg-academic-ivory border border-academic-border rounded-md text-sm font-semibold text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
            placeholder="e.g. Distributed Consensus & Fault-Tolerant Computing"
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold uppercase font-mono tracking-wider text-academic-ink">
              Subject Domain
            </label>
            <input
              type="text"
              required
              value={domain}
              onChange={(e) => setDomain(e.target.value)}
              className="mt-1 block w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded-md text-xs text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase font-mono tracking-wider text-academic-ink">
              Academic Level
            </label>
            <select
              value={level}
              onChange={(e) => setLevel(e.target.value)}
              className="mt-1 block w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded-md text-xs text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
            >
              <option value="Undergraduate">Undergraduate</option>
              <option value="Postgraduate">Postgraduate</option>
              <option value="Doctoral Seminar">Doctoral Seminar</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase font-mono tracking-wider text-academic-ink">
              Number of Modules (1–10)
            </label>
            <input
              type="number"
              min={1}
              max={10}
              value={sectionsCount}
              onChange={(e) => setSectionsCount(parseInt(e.target.value) || 3)}
              className="mt-1 block w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded-md text-xs text-academic-ink font-mono focus:outline-none focus:ring-1 focus:ring-academic-forest"
            />
          </div>
        </div>

        {/* Prompt Editor */}
        <div>
          <div className="flex items-center justify-between mb-1">
            <label className="block text-xs font-semibold uppercase font-mono tracking-wider text-academic-ink">
              Curricular Prompt & Pedagogical Objectives
            </label>
            <span className="text-[10px] text-academic-muted font-mono">Minimum 10 characters</span>
          </div>
          <textarea
            rows={5}
            required
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            className="w-full px-3 py-2.5 bg-academic-ivory border border-academic-border rounded-md text-xs text-academic-ink leading-relaxed font-serif focus:outline-none focus:ring-1 focus:ring-academic-forest"
            placeholder="Describe the topics, mathematical rigor, algorithms, and practical examples required..."
          />
        </div>

        {/* Upload Reference Material (PDF, DOCX) */}
        <div>
          <label className="block text-xs font-semibold uppercase font-mono tracking-wider text-academic-ink mb-1">
            Upload Reference Materials (Optional PDF or Text Notes)
          </label>
          <div className="border-2 border-dashed border-academic-border rounded-lg p-5 text-center bg-academic-ivory/50 hover:bg-academic-ivory transition-colors">
            <UploadCloud className="w-8 h-8 text-academic-forest mx-auto mb-2 opacity-60" />
            <input
              type="file"
              accept=".pdf,.txt"
              onChange={(e) => {
                if (e.target.files && e.target.files[0]) {
                  setUploadedFile(e.target.files[0]);
                }
              }}
              className="text-xs text-academic-graphite file:mr-4 file:py-1.5 file:px-3 file:rounded file:border-0 file:text-xs file:font-semibold file:bg-academic-forest file:text-white hover:file:bg-academic-forestHover"
            />
            {uploadedFile && (
              <p className="mt-2 text-xs font-mono text-academic-forest">
                Selected: {uploadedFile.name} ({(uploadedFile.size / 1024).toFixed(1)} KB)
              </p>
            )}
          </div>
        </div>

        <div className="pt-2 flex justify-end">
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 px-6 py-3 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded-md shadow-academic-sm transition-all disabled:opacity-50"
          >
            <Sparkles className="w-4 h-4 text-academic-orange" />
            <span>Initiate 6-Artifact Course Pipeline</span>
          </button>
        </div>
      </form>

      {/* Real-time 6-Artifact Generation Pipeline Modal */}
      {jobStatus && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
          <div className="bg-academic-paper border border-academic-border rounded-lg shadow-academic-lg max-w-lg w-full p-6 space-y-6">
            <div className="text-center">
              <div className="w-12 h-12 rounded bg-academic-forest text-white font-editorial text-2xl font-bold flex items-center justify-center mx-auto mb-3 shadow-academic-md">
                E
              </div>
              <h3 className="font-editorial text-xl font-bold text-academic-ink">
                Generating University Course
              </h3>
              <p className="text-xs text-academic-graphite font-serif italic mt-0.5">
                Executing 6-Artifact Academic Synthesis
              </p>
            </div>

            {/* Progress Bar */}
            <div className="space-y-1.5">
              <div className="flex justify-between text-xs font-mono">
                <span className="text-academic-graphite">Progress</span>
                <span className="font-bold text-academic-forest">{jobStatus.progress_percent}%</span>
              </div>
              <div className="w-full bg-academic-ivory h-2.5 rounded-full overflow-hidden border border-academic-borderSubtle">
                <div
                  className="bg-academic-forest h-full rounded-full transition-all duration-300"
                  style={{ width: `${jobStatus.progress_percent}%` }}
                />
              </div>
            </div>

            {/* Current Active Task */}
            <div className="p-3 bg-academic-ivory border border-academic-border rounded flex items-center gap-3 text-xs">
              {jobStatus.status === 'completed' ? (
                <CheckCircle2 className="w-5 h-5 text-academic-forest shrink-0" />
              ) : (
                <Loader2 className="w-5 h-5 text-academic-orange animate-spin shrink-0" />
              )}
              <div className="truncate">
                <span className="text-[10px] font-mono text-academic-muted uppercase block">Active Pipeline Stage</span>
                <span className="font-semibold text-academic-ink truncate">{jobStatus.current_task}</span>
              </div>
            </div>

            {/* 6-Artifact Pipeline Checklist */}
            <div className="space-y-2 text-xs font-mono">
              <div className="flex items-center justify-between text-academic-graphite">
                <span>1. Curricular Scripts & Bloom's Taxonomy</span>
                <span className={jobStatus.progress_percent >= 30 ? 'text-academic-forest font-bold' : 'text-academic-muted'}>
                  {jobStatus.progress_percent >= 30 ? 'DONE' : 'PENDING'}
                </span>
              </div>
              <div className="flex items-center justify-between text-academic-graphite">
                <span>2. ReportLab Smart Notes PDF</span>
                <span className={jobStatus.progress_percent >= 45 ? 'text-academic-forest font-bold' : 'text-academic-muted'}>
                  {jobStatus.progress_percent >= 45 ? 'DONE' : 'PENDING'}
                </span>
              </div>
              <div className="flex items-center justify-between text-academic-graphite">
                <span>3. python-docx Study Document</span>
                <span className={jobStatus.progress_percent >= 55 ? 'text-academic-forest font-bold' : 'text-academic-muted'}>
                  {jobStatus.progress_percent >= 55 ? 'DONE' : 'PENDING'}
                </span>
              </div>
              <div className="flex items-center justify-between text-academic-graphite">
                <span>4. Examination Assessment Quiz</span>
                <span className={jobStatus.progress_percent >= 70 ? 'text-academic-forest font-bold' : 'text-academic-muted'}>
                  {jobStatus.progress_percent >= 70 ? 'DONE' : 'PENDING'}
                </span>
              </div>
              <div className="flex items-center justify-between text-academic-graphite">
                <span>5. Main Lecture Video & Audio Synthesis</span>
                <span className={jobStatus.progress_percent >= 85 ? 'text-academic-forest font-bold' : 'text-academic-muted'}>
                  {jobStatus.progress_percent >= 85 ? 'DONE' : 'PENDING'}
                </span>
              </div>
              <div className="flex items-center justify-between text-academic-graphite">
                <span>6. Executive Summary Video & Subtitles</span>
                <span className={jobStatus.progress_percent >= 100 ? 'text-academic-forest font-bold' : 'text-academic-muted'}>
                  {jobStatus.progress_percent >= 100 ? 'DONE' : 'PENDING'}
                </span>
              </div>
            </div>

            {jobStatus.status === 'completed' && (
              <p className="text-center text-xs text-academic-forest font-semibold animate-pulse">
                Artifacts finalized! Redirecting to Course Builder...
              </p>
            )}

            {jobStatus.status === 'failed' && (
              <div className="p-3 bg-red-50 text-red-700 text-xs rounded border border-red-200">
                Generation error: {jobStatus.error_details || 'Unexpected pipeline failure.'}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
