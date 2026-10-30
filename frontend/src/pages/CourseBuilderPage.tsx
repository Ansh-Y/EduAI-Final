import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { api } from '../services/api';
import {
  BookOpen,
  ArrowLeft,
  CheckCircle2,
  Clock,
  Sparkles,
  RefreshCw,
  Eye,
  Send,
  Video,
  FileText,
  HelpCircle,
  AlertCircle
} from 'lucide-react';

export const CourseBuilderPage: React.FC = () => {
  const { courseId } = useParams<{ courseId: string }>();
  const [course, setCourse] = useState<any>(null);
  const [selectedSection, setSelectedSection] = useState<any>(null);
  const [sectionDetails, setSectionDetails] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [regenerating, setRegenerating] = useState<string | null>(null);
  const [publishMessage, setPublishMessage] = useState<string | null>(null);

  // Script editing fields
  const [scriptTitle, setScriptTitle] = useState('');
  const [scriptNarration, setScriptNarration] = useState('');
  const [scriptSummary, setScriptSummary] = useState('');
  const [savingScript, setSavingScript] = useState(false);

  const navigate = useNavigate();

  const loadCourse = async () => {
    if (!courseId) return;
    try {
      const data = await api.getCourseDetail(courseId);
      setCourse(data);
      if (data.sections && data.sections.length > 0) {
        const initialSec = data.sections[0];
        setSelectedSection(initialSec);
        loadSectionDetails(initialSec.id);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const loadSectionDetails = async (secId: string) => {
    try {
      const sData = await api.getSection(secId);
      setSectionDetails(sData);
      const scriptJson = sData.artifacts?.script?.content_json || {};
      setScriptTitle(sData.title || '');
      setScriptNarration(scriptJson.narration_script || '');
      setScriptSummary(scriptJson.summary || '');
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    loadCourse();
  }, [courseId]);

  const handleSelectSection = (sec: any) => {
    setSelectedSection(sec);
    loadSectionDetails(sec.id);
  };

  const handleSaveScript = async () => {
    if (!selectedSection) return;
    setSavingScript(true);
    try {
      const currentScript = sectionDetails?.artifacts?.script?.content_json || {};
      const updated = {
        ...currentScript,
        title: scriptTitle,
        narration_script: scriptNarration,
        summary: scriptSummary,
      };
      await api.updateScript(selectedSection.id, updated);
      alert('Section script updated successfully. You may now regenerate videos or notes.');
      loadSectionDetails(selectedSection.id);
      loadCourse();
    } catch (e: any) {
      alert(e.message || 'Failed to update script');
    } finally {
      setSavingScript(false);
    }
  };

  const handleRegenerate = async (artifactType: string) => {
    if (!selectedSection) return;
    setRegenerating(artifactType);
    try {
      await api.regenerateArtifact(selectedSection.id, artifactType);
      alert(`${artifactType.toUpperCase()} regenerated successfully!`);
      loadSectionDetails(selectedSection.id);
    } catch (e: any) {
      alert(e.message || 'Regeneration failed');
    } finally {
      setRegenerating(null);
    }
  };

  const handlePublish = async () => {
    if (!courseId) return;
    try {
      const res = await api.publishCourse(courseId);
      setPublishMessage(res.message);
      loadCourse();
    } catch (e: any) {
      alert(e.message || 'Publication failed');
    }
  };

  if (loading) {
    return <div className="py-12 text-center text-sm text-academic-graphite font-serif">Loading course workspace...</div>;
  }

  if (!course) {
    return <div className="py-12 text-center text-sm text-red-500">Course not found.</div>;
  }

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div>
        <Link to="/teacher/courses" className="inline-flex items-center gap-2 text-xs text-academic-graphite hover:text-academic-ink mb-3">
          <ArrowLeft className="w-3.5 h-3.5" /> Back to Course Library
        </Link>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-academic-border pb-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-[10px] font-mono uppercase px-2 py-0.5 bg-academic-ivory border border-academic-border rounded font-semibold text-academic-forest">
                {course.academic_level}
              </span>
              <span className="text-[10px] font-mono uppercase px-2 py-0.5 bg-academic-ivory border border-academic-border rounded text-academic-graphite">
                Status: {course.is_published ? 'Published' : course.approval_status}
              </span>
            </div>
            <h1 className="font-editorial text-2xl font-bold text-academic-ink mt-1">
              {course.title} — Course Builder
            </h1>
          </div>

          <div className="flex items-center gap-3">
            <Link
              to={`/courses/${course.id}`}
              className="inline-flex items-center gap-1.5 px-3 py-2 bg-academic-paper border border-academic-border rounded text-xs font-semibold text-academic-ink hover:border-academic-forest transition-all"
            >
              <Eye className="w-3.5 h-3.5" /> Student Preview
            </Link>
            <button
              onClick={handlePublish}
              className="inline-flex items-center gap-1.5 px-4 py-2 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded shadow-academic-sm transition-all"
            >
              <Send className="w-3.5 h-3.5" /> {course.is_published ? 'Published' : 'Submit for Academic Approval'}
            </button>
          </div>
        </div>
      </div>

      {publishMessage && (
        <div className="p-4 bg-academic-sage/40 border border-academic-forest text-academic-forest rounded text-xs font-medium flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4" /> {publishMessage}
        </div>
      )}

      {/* Grid: Left Section Selector, Right Section Editor & Artifact Status */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Sections List */}
        <div className="space-y-3">
          <h3 className="font-editorial text-lg font-bold text-academic-ink">
            Curriculum Sections ({course.sections?.length || 0})
          </h3>
          <div className="space-y-2">
            {course.sections?.map((sec: any) => (
              <div
                key={sec.id}
                onClick={() => handleSelectSection(sec)}
                className={`p-3.5 rounded-lg border text-xs cursor-pointer transition-all ${
                  selectedSection?.id === sec.id
                    ? 'bg-academic-paper border-academic-forest shadow-academic-sm'
                    : 'bg-academic-ivory border-academic-borderSubtle hover:bg-academic-paper'
                }`}
              >
                <div className="flex items-center justify-between text-[10px] font-mono text-academic-muted mb-1">
                  <span>MODULE 0{sec.section_number}</span>
                  <span>Bloom's: {sec.bloom_level}</span>
                </div>
                <h4 className="font-bold text-academic-ink">{sec.title}</h4>
                <p className="text-[11px] text-academic-graphite mt-1">Exam Weight: {sec.exam_importance}/10</p>
              </div>
            ))}
          </div>
        </div>

        {/* Right Column: Section Script Editor & 6-Artifact Regeneration Controls */}
        <div className="lg:col-span-2 space-y-6">
          {selectedSection && sectionDetails ? (
            <>
              {/* 6-Artifact Status & Regeneration Bar */}
              <div className="p-5 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm space-y-4">
                <div className="flex items-center justify-between">
                  <h4 className="font-editorial text-base font-bold text-academic-ink">
                    Generated Learning Artifacts (Module 0{selectedSection.section_number})
                  </h4>
                  <span className="text-[10px] font-mono uppercase text-academic-forest font-semibold">Verified</span>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
                  {/* Artifact 1: Script */}
                  <div className="p-3 bg-academic-ivory border border-academic-borderSubtle rounded space-y-1">
                    <span className="text-[10px] font-mono uppercase text-academic-muted block">Artifact 1</span>
                    <p className="font-bold text-academic-ink flex items-center gap-1">
                      <FileText className="w-3.5 h-3.5 text-academic-forest" /> Section Script
                    </p>
                    <span className="text-[10px] text-academic-forest font-mono">Status: Completed</span>
                  </div>

                  {/* Artifact 2: Main Video */}
                  <div className="p-3 bg-academic-ivory border border-academic-borderSubtle rounded space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-mono uppercase text-academic-muted block">Artifact 2</span>
                      <button
                        onClick={() => handleRegenerate('main_video')}
                        disabled={regenerating === 'main_video'}
                        className="text-[10px] font-mono text-academic-forest hover:underline"
                      >
                        {regenerating === 'main_video' ? 'Rendering...' : 'Regen'}
                      </button>
                    </div>
                    <p className="font-bold text-academic-ink flex items-center gap-1">
                      <Video className="w-3.5 h-3.5 text-academic-forest" /> Main Video
                    </p>
                    <span className="text-[10px] text-academic-forest font-mono">Status: Ready (MP4)</span>
                  </div>

                  {/* Artifact 3: Summary Video */}
                  <div className="p-3 bg-academic-ivory border border-academic-borderSubtle rounded space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-mono uppercase text-academic-muted block">Artifact 3</span>
                      <button
                        onClick={() => handleRegenerate('summary_video')}
                        disabled={regenerating === 'summary_video'}
                        className="text-[10px] font-mono text-academic-forest hover:underline"
                      >
                        {regenerating === 'summary_video' ? 'Rendering...' : 'Regen'}
                      </button>
                    </div>
                    <p className="font-bold text-academic-ink flex items-center gap-1">
                      <Clock className="w-3.5 h-3.5 text-academic-orange" /> Summary Video
                    </p>
                    <span className="text-[10px] text-academic-forest font-mono">Status: Ready (MP4)</span>
                  </div>

                  {/* Artifact 4: Smart Notes PDF */}
                  <div className="p-3 bg-academic-ivory border border-academic-borderSubtle rounded space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-mono uppercase text-academic-muted block">Artifact 4</span>
                      <button
                        onClick={() => handleRegenerate('notes_pdf')}
                        disabled={regenerating === 'notes_pdf'}
                        className="text-[10px] font-mono text-academic-forest hover:underline"
                      >
                        {regenerating === 'notes_pdf' ? 'Compiling...' : 'Regen'}
                      </button>
                    </div>
                    <p className="font-bold text-academic-ink flex items-center gap-1">
                      <FileText className="w-3.5 h-3.5 text-academic-forest" /> Smart Notes (PDF)
                    </p>
                    <span className="text-[10px] text-academic-forest font-mono">ReportLab Formatted</span>
                  </div>

                  {/* Artifact 5: Smart Notes DOCX */}
                  <div className="p-3 bg-academic-ivory border border-academic-borderSubtle rounded space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-mono uppercase text-academic-muted block">Artifact 5</span>
                      <button
                        onClick={() => handleRegenerate('notes_docx')}
                        disabled={regenerating === 'notes_docx'}
                        className="text-[10px] font-mono text-academic-forest hover:underline"
                      >
                        {regenerating === 'notes_docx' ? 'Compiling...' : 'Regen'}
                      </button>
                    </div>
                    <p className="font-bold text-academic-ink flex items-center gap-1">
                      <FileText className="w-3.5 h-3.5 text-academic-orange" /> Study Word (DOCX)
                    </p>
                    <span className="text-[10px] text-academic-forest font-mono">python-docx Formatted</span>
                  </div>

                  {/* Artifact 6: Quiz */}
                  <div className="p-3 bg-academic-ivory border border-academic-borderSubtle rounded space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-mono uppercase text-academic-muted block">Artifact 6</span>
                      <button
                        onClick={() => handleRegenerate('quiz')}
                        disabled={regenerating === 'quiz'}
                        className="text-[10px] font-mono text-academic-forest hover:underline"
                      >
                        {regenerating === 'quiz' ? 'Generating...' : 'Regen'}
                      </button>
                    </div>
                    <p className="font-bold text-academic-ink flex items-center gap-1">
                      <HelpCircle className="w-3.5 h-3.5 text-academic-orange" /> Section Quiz
                    </p>
                    <span className="text-[10px] text-academic-forest font-mono">4 Question Types</span>
                  </div>
                </div>
              </div>

              {/* Script Editor Form */}
              <div className="p-6 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm space-y-5">
                <div className="flex items-center justify-between">
                  <h4 className="font-editorial text-lg font-bold text-academic-ink">
                    Edit Lecture Script (Artifact 1)
                  </h4>
                  <button
                    onClick={handleSaveScript}
                    disabled={savingScript}
                    className="px-4 py-2 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded shadow-academic-sm disabled:opacity-50"
                  >
                    {savingScript ? 'Saving...' : 'Save Script Updates'}
                  </button>
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase font-mono tracking-wider text-academic-ink">
                    Section Title
                  </label>
                  <input
                    type="text"
                    value={scriptTitle}
                    onChange={(e) => setScriptTitle(e.target.value)}
                    className="mt-1 block w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-xs font-semibold text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase font-mono tracking-wider text-academic-ink">
                    Lecture Narration Script (Verbatim Video Audio)
                  </label>
                  <textarea
                    rows={8}
                    value={scriptNarration}
                    onChange={(e) => setScriptNarration(e.target.value)}
                    className="mt-1 block w-full px-3 py-2.5 bg-academic-ivory border border-academic-border rounded text-xs text-academic-ink font-serif leading-relaxed focus:outline-none focus:ring-1 focus:ring-academic-forest"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase font-mono tracking-wider text-academic-ink">
                    Executive Summary Script (Recap Video)
                  </label>
                  <textarea
                    rows={3}
                    value={scriptSummary}
                    onChange={(e) => setScriptSummary(e.target.value)}
                    className="mt-1 block w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-xs text-academic-ink font-serif leading-relaxed focus:outline-none focus:ring-1 focus:ring-academic-forest"
                  />
                </div>
              </div>
            </>
          ) : (
            <div className="p-12 text-center text-xs text-academic-graphite bg-academic-paper border border-academic-border rounded-lg">
              Select a curriculum section from the left column to view artifacts and edit scripts.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
