import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { api } from '../services/api';
import {
  ArrowLeft,
  ArrowUp,
  ArrowDown,
  CheckCircle2,
  Clock,
  Sparkles,
  RefreshCw,
  Eye,
  Send,
  Video,
  FileText,
  HelpCircle,
  AlertCircle,
  Plus,
  Trash2,
  Settings,
  Save,
  BookOpen,
} from 'lucide-react';

export const CourseBuilderPage: React.FC = () => {
  const { courseId } = useParams<{ courseId: string }>();
  const navigate = useNavigate();

  const [course, setCourse] = useState<any>(null);
  const [selectedSection, setSelectedSection] = useState<any>(null);
  const [sectionDetails, setSectionDetails] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [regenerating, setRegenerating] = useState<string | null>(null);
  const [publishing, setPublishing] = useState(false);
  const [banner, setBanner] = useState<{ type: 'success' | 'error'; msg: string } | null>(null);
  const [confirmModal, setConfirmModal] = useState<{
    title: string;
    message: string;
    confirmLabel: string;
    danger?: boolean;
    onConfirm: () => Promise<void> | void;
  } | null>(null);

  // Course metadata editing panel
  const [editingCourse, setEditingCourse] = useState(false);
  const [courseForm, setCourseForm] = useState<any>({});
  const [savingCourse, setSavingCourse] = useState(false);

  // Add Chapter Modal state
  const [showAddModal, setShowAddModal] = useState(false);
  const [newChapterTitle, setNewChapterTitle] = useState('');
  const [newChapterModule, setNewChapterModule] = useState('');
  const [newChapterAi, setNewChapterAi] = useState(true);
  const [creatingChapter, setCreatingChapter] = useState(false);

  // Rich Chapter Editor State
  const [editData, setEditData] = useState<any>({
    title: '',
    module_title: '',
    duration_minutes: 20,
    bloom_level: 'Analyze',
    exam_importance: 8,
    introduction: '',
    learning_objectives: [],
    lessons: [],
    important_points: [],
    practical_applications: [],
    summary: '',
    short_summary: '',
    narration_script: '',
    references: [],
  });
  const [savingChapter, setSavingChapter] = useState(false);

  const loadSectionDetails = async (secId: string) => {
    try {
      const sData = await api.getSection(secId);
      setSectionDetails(sData);
      const script = sData.artifacts?.script?.content_json || {};
      setEditData({
        title: sData.title || script.title || '',
        module_title: sData.module_title || script.module_title || '',
        duration_minutes: sData.duration_minutes || script.duration_minutes || 20,
        bloom_level: sData.bloom_level || script.bloom_level || 'Analyze',
        exam_importance: sData.exam_importance || script.exam_importance || 8,
        introduction: script.introduction || '',
        learning_objectives: script.learning_objectives || [],
        lessons: script.lessons || [],
        concepts: script.concepts || [],
        important_points: script.important_points || [],
        practical_applications: script.practical_applications || [],
        summary: script.summary || '',
        short_summary: script.short_summary || '',
        narration_script: script.narration_script || '',
        references: script.references || [],
        practice_questions: script.practice_questions || [],
        exam_important_topics: script.exam_important_topics || [],
      });
    } catch (e) {
      console.error(e);
    }
  };

  const loadCourse = async (keepSectionId?: string) => {
    if (!courseId) return;
    try {
      const data = await api.getCourseDetail(courseId);
      setCourse(data);
      setCourseForm({
        title: data.title || '',
        description: data.description || '',
        subject_domain: data.subject_domain || '',
        academic_level: data.academic_level || 'Undergraduate',
        semester_or_year: data.semester_or_year || 'Semester 1',
        teaching_style: data.teaching_style || '',
        duration_hours: data.duration_hours || 6,
        difficulty_preference: data.difficulty_preference || 'Intermediate',
        additional_instructions: data.additional_instructions || '',
      });
      const sections = data.sections || [];
      if (sections.length > 0) {
        const target = (keepSectionId && sections.find((s: any) => s.id === keepSectionId)) || sections[0];
        setSelectedSection(target);
        await loadSectionDetails(target.id);
      } else {
        setSelectedSection(null);
        setSectionDetails(null);
      }
    } catch (e: any) {
      setBanner({ type: 'error', msg: e.message || 'Failed to load course' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCourse();
  }, [courseId]);

  useEffect(() => {
    const stillGenerating =
      course &&
      ((course.sections || []).length === 0 ||
        (course.sections || []).some((s: any) => s.generation_status === 'generating'));
    if (!stillGenerating) return;
    const timer = window.setInterval(() => {
      loadCourse(selectedSection?.id);
    }, 4000);
    return () => window.clearInterval(timer);
  }, [course, selectedSection?.id]);

  const handleSaveCourseSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!courseId) return;
    setSavingCourse(true);
    try {
      await api.updateCourse(courseId, courseForm);
      setEditingCourse(false);
      setBanner({ type: 'success', msg: 'Course settings updated successfully.' });
      await loadCourse(selectedSection?.id);
    } catch (err: any) {
      setBanner({ type: 'error', msg: err.message || 'Failed to save course settings' });
    } finally {
      setSavingCourse(false);
    }
  };

  const handleSaveChapter = async () => {
    if (!selectedSection) return;
    setSavingChapter(true);
    setBanner(null);
    try {
      const res = await api.updateScript(selectedSection.id, editData);
      setBanner({
        type: 'success',
        msg: `Chapter content saved cleanly (${res.word_count || 0} words indexed).`,
      });
      await loadCourse(selectedSection.id);
    } catch (err: any) {
      setBanner({ type: 'error', msg: err.message || 'Failed to save chapter changes' });
    } finally {
      setSavingChapter(false);
    }
  };

  const handleRegenerateChapter = () => {
    if (!selectedSection) return;
    setConfirmModal({
      title: `Regenerate Chapter ${selectedSection.section_number}?`,
      message: course?.is_published
        ? `This will re-synthesize "${selectedSection.title}" content, notes, and videos while preserving existing student quiz scores and progress.`
        : `Re-synthesize "${selectedSection.title}" content, notes, videos, and quiz via AI? Any unsaved manual edits in this chapter will be replaced.`,
      confirmLabel: 'Regenerate Chapter',
      danger: false,
      onConfirm: async () => {
        setConfirmModal(null);
        setRegenerating('full_chapter');
        setBanner(null);
        try {
          const res = await api.regenerateChapter(selectedSection.id);
          setBanner({
            type: 'success',
            msg: `Chapter re-synthesized cleanly (${res.word_count} words) with updated videos, notes, and quiz.`,
          });
          await loadCourse(selectedSection.id);
        } catch (err: any) {
          setBanner({ type: 'error', msg: err.message || 'Chapter regeneration failed' });
        } finally {
          setRegenerating(null);
        }
      },
    });
  };

  const executeRegenerateArtifact = async (type: string) => {
    if (!selectedSection) return;
    setRegenerating(type);
    setBanner(null);
    try {
      await api.regenerateArtifact(selectedSection.id, type);
      setBanner({ type: 'success', msg: `${type.replace('_', ' ')} regenerated successfully.` });
      await loadCourse(selectedSection.id);
    } catch (err: any) {
      setBanner({ type: 'error', msg: err.message || 'Artifact regeneration failed' });
    } finally {
      setRegenerating(null);
    }
  };

  const handleRegenerateArtifact = (type: string) => {
    if (!selectedSection) return;
    if (type === 'quiz' && course?.is_published) {
      setConfirmModal({
        title: 'Regenerate Quiz Questions?',
        message: 'Existing student quiz scores and history remain intact, while questions are updated for future attempts.',
        confirmLabel: 'Refresh Quiz',
        danger: false,
        onConfirm: async () => {
          setConfirmModal(null);
          await executeRegenerateArtifact(type);
        },
      });
      return;
    }
    executeRegenerateArtifact(type);
  };

  const handleAddChapter = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!courseId || !newChapterTitle.trim()) return;
    setCreatingChapter(true);
    setBanner(null);
    try {
      const res = await api.createSection(courseId, {
        title: newChapterTitle.trim(),
        module_title: newChapterModule.trim() || undefined,
        generate_ai_content: newChapterAi,
      });
      setShowAddModal(false);
      setNewChapterTitle('');
      setNewChapterModule('');
      setBanner({ type: 'success', msg: `Chapter "${res.section.title}" created.` });
      await loadCourse(res.section.id);
    } catch (err: any) {
      setBanner({ type: 'error', msg: err.message || 'Failed to create chapter' });
    } finally {
      setCreatingChapter(false);
    }
  };

  const handleDeleteChapter = (sec: any) => {
    setConfirmModal({
      title: `Delete Chapter ${sec.section_number}?`,
      message: `Are you sure you want to permanently remove "${sec.title}" and all of its media, notes, and quiz items?`,
      confirmLabel: 'Delete Chapter',
      danger: true,
      onConfirm: async () => {
        setConfirmModal(null);
        try {
          await api.deleteSection(sec.id);
          setBanner({ type: 'success', msg: `Deleted chapter "${sec.title}".` });
          await loadCourse();
        } catch (err: any) {
          setBanner({ type: 'error', msg: err.message || 'Failed to delete chapter' });
        }
      },
    });
  };

  const handleDeleteCourse = () => {
    if (!course) return;
    setConfirmModal({
      title: `Delete Course "${course.title}"?`,
      message: 'This removes the entire course, all chapters, notes, videos, and quizzes. This action cannot be undone.',
      confirmLabel: 'Delete Course Permanently',
      danger: true,
      onConfirm: async () => {
        setConfirmModal(null);
        try {
          await api.deleteCourse(course.id);
          navigate('/teacher/dashboard');
        } catch (err: any) {
          setBanner({ type: 'error', msg: err.message || 'Failed to delete course' });
        }
      },
    });
  };

  const handleReorder = async (idx: number, direction: -1 | 1) => {
    if (!course?.sections || !courseId) return;
    const list = [...course.sections];
    const targetIdx = idx + direction;
    if (targetIdx < 0 || targetIdx >= list.length) return;
    const [moved] = list.splice(idx, 1);
    list.splice(targetIdx, 0, moved);
    const orderedIds = list.map((s) => s.id);
    try {
      await api.reorderSections(courseId, orderedIds);
      await loadCourse(selectedSection?.id);
    } catch (err: any) {
      setBanner({ type: 'error', msg: err.message || 'Reorder failed' });
    }
  };

  const handleRetryFailed = async () => {
    if (!courseId) return;
    setRegenerating('retry_failed');
    try {
      const res = await api.retryFailedChapters(courseId);
      setBanner({ type: 'success', msg: `Retried ${res.retried_count} failed chapter(s).` });
      await loadCourse(selectedSection?.id);
    } catch (err: any) {
      setBanner({ type: 'error', msg: err.message || 'Retry failed' });
    } finally {
      setRegenerating(null);
    }
  };

  const handlePublishDirect = async () => {
    if (!courseId) return;
    setPublishing(true);
    setBanner(null);
    try {
      const res = await api.publishCourse(courseId, true);
      setBanner({ type: 'success', msg: res.message || 'Course published live to students.' });
      await loadCourse(selectedSection?.id);
    } catch (err: any) {
      setBanner({ type: 'error', msg: err.message || 'Publish action failed' });
    } finally {
      setPublishing(false);
    }
  };

  const handleSubmitHodReview = async () => {
    if (!courseId) return;
    setPublishing(true);
    setBanner(null);
    try {
      const res = await api.publishCourse(courseId, false);
      setBanner({ type: 'success', msg: res.message || 'Submitted for HOD review.' });
      await loadCourse(selectedSection?.id);
    } catch (err: any) {
      setBanner({ type: 'error', msg: err.message || 'Submission failed' });
    } finally {
      setPublishing(false);
    }
  };

  const handlePublishUpdates = async () => {
    if (!courseId) return;
    setPublishing(true);
    setBanner(null);
    try {
      const res = await api.publishCourseUpdates(courseId);
      setBanner({ type: 'success', msg: res.message || 'Course updates synced cleanly to students.' });
      await loadCourse(selectedSection?.id);
    } catch (err: any) {
      setBanner({ type: 'error', msg: err.message || 'Publish updates failed' });
    } finally {
      setPublishing(false);
    }
  };

  const updateLessonField = (lIdx: number, field: string, value: any) => {
    const next = [...(editData.lessons || [])];
    next[lIdx] = { ...next[lIdx], [field]: value };
    setEditData({ ...editData, lessons: next });
  };

  const updateTopicField = (lIdx: number, tIdx: number, field: string, value: any) => {
    const next = [...(editData.lessons || [])];
    const topics = [...(next[lIdx].topics || [])];
    topics[tIdx] = { ...topics[tIdx], [field]: value };
    next[lIdx] = { ...next[lIdx], topics };
    setEditData({ ...editData, lessons: next });
  };

  const addLessonToChapter = () => {
    const next = [...(editData.lessons || [])];
    const num = next.length + 1;
    next.push({
      lesson_number: num,
      lesson_title: `Lesson ${num}: New Conceptual Unit`,
      lesson_overview: '',
      topics: [
        {
          topic_title: 'New Core Topic',
          definition: '',
          detailed_explanation: '',
          step_by_step: ['Step 1: Define assumptions'],
          technical_detail: '',
          worked_example: '',
          practical_application: '',
        },
      ],
    });
    setEditData({ ...editData, lessons: next });
  };

  const addTopicToLesson = (lIdx: number) => {
    const next = [...(editData.lessons || [])];
    const topics = [...(next[lIdx].topics || [])];
    topics.push({
      topic_title: `Topic ${lIdx + 1}.${topics.length + 1}`,
      definition: '',
      detailed_explanation: '',
      step_by_step: [],
      technical_detail: '',
      worked_example: '',
      practical_application: '',
    });
    next[lIdx] = { ...next[lIdx], topics };
    setEditData({ ...editData, lessons: next });
  };

  if (loading || !course) {
    return (
      <div className="py-12 text-center text-sm font-serif text-academic-graphite">
        Loading course architect workbench...
      </div>
    );
  }

  const artifacts = sectionDetails?.artifacts || {};
  const failedSections = (course.sections || []).filter((s: any) => s.generation_status === 'failed');

  return (
    <div className="space-y-6">
      {/* Top Action Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 border-b border-academic-border pb-5">
        <div>
          <Link
            to="/teacher/dashboard"
            className="inline-flex items-center gap-1.5 text-xs font-mono text-academic-forest hover:underline mb-2"
          >
            <ArrowLeft className="w-3.5 h-3.5" /> Back to Teaching Workbench
          </Link>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="font-editorial text-2xl sm:text-3xl font-bold text-academic-ink">{course.title}</h1>
            <span
              className={`px-2.5 py-0.5 text-[10px] font-mono uppercase rounded border font-semibold ${
                course.is_published
                  ? 'border-emerald-300 dark:border-emerald-700 bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300'
                  : 'border-academic-border bg-academic-paper text-academic-graphite'
              }`}
            >
              {course.is_published ? 'Published • Live' : course.approval_status === 'pending_approval' ? 'Pending HOD Review' : course.approval_status}
            </span>
            {course.is_published && course.has_unpublished_changes && (
              <span className="px-2.5 py-0.5 text-[10px] font-mono uppercase rounded border border-amber-300 dark:border-amber-700 bg-amber-50 dark:bg-amber-950/40 text-amber-800 dark:text-amber-300 font-semibold">
                Edited • Pending Sync
              </span>
            )}
          </div>
          <p className="text-xs text-academic-graphite mt-1">
            {course.subject_domain} • {course.academic_level} • {course.semester_or_year || 'Semester 1'} •{' '}
            {(course.sections || []).length} Chapters • {course.enrolled_count || 0} Enrolled Students
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setEditingCourse(!editingCourse)}
            className="inline-flex items-center gap-1.5 px-3 py-2 border border-academic-border bg-academic-paper hover:border-academic-forest text-academic-ink text-xs font-medium rounded transition-colors"
          >
            <Settings className="w-4 h-4" /> Edit Course Details
          </button>

          <button
            type="button"
            onClick={() => navigate(`/courses/${course.id}`)}
            className="inline-flex items-center gap-1.5 px-3 py-2 border border-academic-border bg-academic-paper hover:border-academic-forest text-academic-ink text-xs font-medium rounded transition-colors"
          >
            <Eye className="w-4 h-4" /> Student Preview
          </button>

          <button
            type="button"
            onClick={handleDeleteCourse}
            className="inline-flex items-center gap-1.5 px-3 py-2 border border-red-200 dark:border-red-800 bg-academic-paper hover:bg-red-50 dark:hover:bg-red-950/40 text-red-700 dark:text-red-300 text-xs font-medium rounded transition-colors"
          >
            <Trash2 className="w-3.5 h-3.5" /> Delete
          </button>

          {!course.is_published ? (
            <>
              <button
                type="button"
                onClick={handleSubmitHodReview}
                disabled={publishing || course.approval_status === 'pending_approval'}
                className="inline-flex items-center gap-1.5 px-3 py-2 border border-academic-border bg-academic-paper hover:border-academic-forest text-academic-ink text-xs font-medium rounded transition-colors disabled:opacity-50"
              >
                <span>{course.approval_status === 'pending_approval' ? 'Pending HOD Approval' : 'Submit to HOD'}</span>
              </button>
              <button
                type="button"
                onClick={handlePublishDirect}
                disabled={publishing}
                className="inline-flex items-center gap-1.5 px-4 py-2 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded shadow-academic-sm transition-colors disabled:opacity-50"
              >
                <Send className="w-4 h-4" />
                <span>{publishing ? 'Publishing...' : 'Publish to Students'}</span>
              </button>
            </>
          ) : (
            <button
              type="button"
              onClick={handlePublishUpdates}
              disabled={publishing}
              className={`inline-flex items-center gap-1.5 px-4 py-2 text-white text-xs font-semibold rounded shadow-academic-sm transition-colors disabled:opacity-50 ${
                course.has_unpublished_changes
                  ? 'bg-academic-orange hover:opacity-90'
                  : 'bg-academic-forest hover:bg-academic-forestHover'
              }`}
            >
              <Send className="w-4 h-4" />
              <span>
                {publishing
                  ? 'Syncing Updates...'
                  : course.has_unpublished_changes
                  ? 'Publish Updates to Students'
                  : 'Published & Synced'}
              </span>
            </button>
          )}
        </div>
      </div>

      {course.is_published && (
        <div className="px-4 py-2.5 rounded-lg border border-emerald-200 dark:border-emerald-800/50 bg-emerald-50/50 dark:bg-emerald-950/20 text-xs text-academic-ink flex flex-wrap items-center justify-between gap-2">
          <span>
            <strong className="text-academic-forest">Live Course Editing Enabled:</strong> Changes to chapters, notes, videos, and quizzes save directly while keeping existing student progress and quiz attempts safe.
          </span>
          {course.has_unpublished_changes && (
            <span className="font-mono text-[11px] font-semibold text-academic-orange">
              Unsynced edits waiting — click &ldquo;Publish Updates to Students&rdquo; when finished.
            </span>
          )}
        </div>
      )}

      {banner && (
        <div
          className={`p-3.5 rounded-lg border text-xs flex items-center justify-between ${
            banner.type === 'success'
              ? 'bg-emerald-50 dark:bg-emerald-950/40 border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-200'
              : 'bg-red-50 dark:bg-red-950/40 border-red-200 dark:border-red-800 text-red-700 dark:text-red-300'
          }`}
        >
          <span>{banner.msg}</span>
          <button onClick={() => setBanner(null)} className="underline ml-4">
            Dismiss
          </button>
        </div>
      )}

      {failedSections.length > 0 && (
        <div className="p-4 rounded-lg bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 flex items-center justify-between gap-4">
          <span className="text-xs text-amber-800 dark:text-amber-200">
            <strong>{failedSections.length} chapter(s)</strong> experienced synthesis issues. You can retry only the incomplete chapters without affecting completed ones.
          </span>
          <button
            onClick={handleRetryFailed}
            disabled={regenerating === 'retry_failed'}
            className="px-3.5 py-1.5 bg-amber-600 hover:bg-amber-700 text-white text-xs font-semibold rounded shrink-0"
          >
            {regenerating === 'retry_failed' ? 'Retrying...' : 'Retry Failed Chapters'}
          </button>
        </div>
      )}

      {/* Course Metadata Edit Panel */}
      {editingCourse && (
        <form
          onSubmit={handleSaveCourseSettings}
          className="p-6 bg-academic-paper border border-academic-forest rounded-lg space-y-4 shadow-academic-sm"
        >
          <div className="flex items-center justify-between">
            <h3 className="font-editorial text-lg font-bold text-academic-ink">Edit Course Settings</h3>
            <button type="button" onClick={() => setEditingCourse(false)} className="text-xs text-academic-graphite hover:underline">
              Cancel
            </button>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="sm:col-span-2">
              <label className="block text-[11px] font-mono uppercase text-academic-muted mb-1">Course Title</label>
              <input
                type="text"
                required
                value={courseForm.title}
                onChange={(e) => setCourseForm({ ...courseForm, title: e.target.value })}
                className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-sm text-academic-ink"
              />
            </div>
            <div>
              <label className="block text-[11px] font-mono uppercase text-academic-muted mb-1">Semester / Year</label>
              <input
                type="text"
                value={courseForm.semester_or_year}
                onChange={(e) => setCourseForm({ ...courseForm, semester_or_year: e.target.value })}
                className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-sm text-academic-ink"
              />
            </div>
            <div>
              <label className="block text-[11px] font-mono uppercase text-academic-muted mb-1">Subject Domain</label>
              <input
                type="text"
                value={courseForm.subject_domain}
                onChange={(e) => setCourseForm({ ...courseForm, subject_domain: e.target.value })}
                className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-sm text-academic-ink"
              />
            </div>
            <div>
              <label className="block text-[11px] font-mono uppercase text-academic-muted mb-1">Difficulty</label>
              <select
                value={courseForm.difficulty_preference}
                onChange={(e) => setCourseForm({ ...courseForm, difficulty_preference: e.target.value })}
                className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-sm text-academic-ink"
              >
                <option value="Foundational">Foundational</option>
                <option value="Intermediate">Intermediate</option>
                <option value="Advanced">Advanced</option>
              </select>
            </div>
            <div>
              <label className="block text-[11px] font-mono uppercase text-academic-muted mb-1">Duration (Hrs)</label>
              <input
                type="number"
                step={0.5}
                value={courseForm.duration_hours}
                onChange={(e) => setCourseForm({ ...courseForm, duration_hours: parseFloat(e.target.value || '6') })}
                className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-sm text-academic-ink"
              />
            </div>
            <div className="sm:col-span-3">
              <label className="block text-[11px] font-mono uppercase text-academic-muted mb-1">Description</label>
              <textarea
                rows={3}
                value={courseForm.description}
                onChange={(e) => setCourseForm({ ...courseForm, description: e.target.value })}
                className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-sm text-academic-ink"
              />
            </div>
          </div>
          <div className="flex justify-end">
            <button
              type="submit"
              disabled={savingCourse}
              className="px-4 py-2 bg-academic-forest text-white text-xs font-semibold rounded hover:bg-academic-forestHover"
            >
              {savingCourse ? 'Saving...' : 'Save Course Settings'}
            </button>
          </div>
        </form>
      )}

      {/* Main Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Sidebar: Modules & Chapters with Reorder + Add + Delete */}
        <div className="lg:col-span-4 space-y-3">
          <div className="flex items-center justify-between px-1">
            <h3 className="text-xs font-mono font-bold uppercase tracking-wider text-academic-muted">
              Modules &amp; Chapters
            </h3>
            <button
              type="button"
              onClick={() => setShowAddModal(true)}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-academic-forest text-white text-[11px] font-semibold hover:bg-academic-forestHover"
            >
              <Plus className="w-3.5 h-3.5" /> Add Chapter
            </button>
          </div>

          <div className="space-y-2">
            {(course.sections || []).map((sec: any, idx: number) => {
              const isSelected = selectedSection?.id === sec.id;
              return (
                <div
                  key={sec.id}
                  onClick={() => {
                    setSelectedSection(sec);
                    loadSectionDetails(sec.id);
                  }}
                  className={`p-3.5 rounded-lg border cursor-pointer transition-all ${
                    isSelected
                      ? 'bg-academic-paper border-academic-forest ring-1 ring-academic-forest shadow-academic-sm'
                      : 'bg-academic-paper border-academic-border hover:border-academic-forest/50'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-1.5 mb-1">
                        <span className="text-[10px] font-mono uppercase text-academic-forest font-bold">
                          Ch {sec.section_number}
                        </span>
                        {sec.module_title && (
                          <span className="text-[10px] font-mono text-academic-muted truncate max-w-[140px]">
                            • {sec.module_title}
                          </span>
                        )}
                      </div>
                      <h4 className="font-medium text-sm text-academic-ink leading-snug">{sec.title}</h4>
                      <div className="flex items-center gap-2 mt-1.5 text-[10px] font-mono text-academic-graphite">
                        <span>{sec.word_count || 0} words</span>
                        <span>• {sec.bloom_level}</span>
                        {sec.generation_status === 'failed' && (
                          <span className="text-red-600 font-bold">FAILED</span>
                        )}
                      </div>
                    </div>

                    <div
                      className="flex flex-col items-center gap-1 shrink-0"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <button
                        type="button"
                        disabled={idx === 0}
                        onClick={() => handleReorder(idx, -1)}
                        title="Move chapter up"
                        className="p-1 rounded hover:bg-academic-ivory text-academic-graphite disabled:opacity-30"
                      >
                        <ArrowUp className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        disabled={idx === (course.sections || []).length - 1}
                        onClick={() => handleReorder(idx, 1)}
                        title="Move chapter down"
                        className="p-1 rounded hover:bg-academic-ivory text-academic-graphite disabled:opacity-30"
                      >
                        <ArrowDown className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteChapter(sec)}
                        title="Delete chapter"
                        className="p-1 rounded hover:bg-red-50 text-red-600"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right Editor Pane */}
        <div className="lg:col-span-8 space-y-6">
          {selectedSection ? (
            <>
              {/* 6-Artifact Action Strip */}
              <div className="p-5 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="font-editorial text-lg font-bold text-academic-ink">
                      Chapter Media, Notes &amp; Quiz Artifacts
                    </h3>
                    <p className="text-xs text-academic-graphite">
                      Regenerate this entire chapter with AI or refresh individual PDF, DOCX, Video, or Quiz outputs after edits.
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={handleRegenerateChapter}
                    disabled={regenerating === 'full_chapter'}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-academic-orange hover:opacity-90 text-white text-xs font-semibold rounded transition-all disabled:opacity-50"
                  >
                    <Sparkles className={`w-3.5 h-3.5 ${regenerating === 'full_chapter' ? 'animate-spin' : ''}`} />
                    {regenerating === 'full_chapter' ? 'Re-Synthesizing Chapter...' : 'Regenerate Entire Chapter'}
                  </button>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5">
                  {[
                    { key: 'notes_pdf', label: 'PDF Notes', icon: FileText },
                    { key: 'notes_docx', label: 'Word DOCX', icon: BookOpen },
                    { key: 'main_video', label: 'Main Video', icon: Video },
                    { key: 'summary_video', label: 'Summary Vid', icon: Clock },
                    { key: 'quiz', label: '8-Q Quiz', icon: HelpCircle },
                  ].map((item) => {
                    const art = artifacts[item.key];
                    const ok = art?.status === 'completed';
                    const Icon = item.icon;
                    return (
                      <div
                        key={item.key}
                        className="p-3 rounded border border-academic-border bg-academic-ivory space-y-2"
                      >
                        <div className="flex items-center justify-between">
                          <Icon className="w-4 h-4 text-academic-forest" />
                          {ok ? (
                            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                          ) : (
                            <AlertCircle className="w-3.5 h-3.5 text-amber-500" />
                          )}
                        </div>
                        <p className="text-[11px] font-semibold text-academic-ink">{item.label}</p>
                        <button
                          type="button"
                          onClick={() => handleRegenerateArtifact(item.key)}
                          disabled={regenerating === item.key}
                          className="w-full py-1 px-2 text-[10px] font-mono bg-academic-paper border border-academic-border hover:border-academic-forest rounded inline-flex items-center justify-center gap-1"
                        >
                          <RefreshCw className={`w-3 h-3 ${regenerating === item.key ? 'animate-spin' : ''}`} />
                          {regenerating === item.key ? 'Running' : 'Refresh'}
                        </button>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Hierarchical Chapter Editor */}
              <div className="p-6 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm space-y-5">
                <div className="flex items-center justify-between border-b border-academic-borderSubtle pb-3">
                  <div>
                    <h3 className="font-editorial text-xl font-bold text-academic-ink">
                      Chapter {selectedSection.section_number} Curriculum Editor
                    </h3>
                    <p className="text-xs font-mono text-academic-muted">
                      Word Count: {selectedSection.word_count || 0} words
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={handleSaveChapter}
                    disabled={savingChapter}
                    className="inline-flex items-center gap-1.5 px-4 py-2 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded transition-colors disabled:opacity-50"
                  >
                    <Save className="w-4 h-4" />
                    {savingChapter ? 'Saving...' : 'Save Chapter Changes'}
                  </button>
                </div>

                {/* Metadata row */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-[11px] font-mono uppercase text-academic-muted mb-1">
                      Module Title
                    </label>
                    <input
                      type="text"
                      value={editData.module_title || ''}
                      onChange={(e) => setEditData({ ...editData, module_title: e.target.value })}
                      className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-sm text-academic-ink"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] font-mono uppercase text-academic-muted mb-1">
                      Chapter Title
                    </label>
                    <input
                      type="text"
                      value={editData.title || ''}
                      onChange={(e) => setEditData({ ...editData, title: e.target.value })}
                      className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-sm text-academic-ink"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] font-mono uppercase text-academic-muted mb-1">
                      Bloom Level
                    </label>
                    <select
                      value={editData.bloom_level || 'Analyze'}
                      onChange={(e) => setEditData({ ...editData, bloom_level: e.target.value })}
                      className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-sm text-academic-ink"
                    >
                      {['Remember', 'Understand', 'Apply', 'Analyze', 'Evaluate', 'Create'].map((b) => (
                        <option key={b} value={b}>
                          {b}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block text-[11px] font-mono uppercase text-academic-muted mb-1">
                        Minutes
                      </label>
                      <input
                        type="number"
                        value={editData.duration_minutes || 20}
                        onChange={(e) => setEditData({ ...editData, duration_minutes: parseInt(e.target.value || '20', 10) })}
                        className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-sm font-mono text-academic-ink"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] font-mono uppercase text-academic-muted mb-1">
                        Exam Importance (1-10)
                      </label>
                      <input
                        type="number"
                        min={1}
                        max={10}
                        value={editData.exam_importance || 8}
                        onChange={(e) => setEditData({ ...editData, exam_importance: parseInt(e.target.value || '8', 10) })}
                        className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-sm font-mono text-academic-ink"
                      />
                    </div>
                  </div>
                </div>

                {/* Introduction & Learning Objectives */}
                <div>
                  <label className="block text-[11px] font-mono uppercase text-academic-muted mb-1">
                    Chapter Introduction
                  </label>
                  <textarea
                    rows={3}
                    value={editData.introduction || ''}
                    onChange={(e) => setEditData({ ...editData, introduction: e.target.value })}
                    className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-sm text-academic-ink"
                  />
                </div>

                <div>
                  <label className="block text-[11px] font-mono uppercase text-academic-muted mb-1">
                    Learning Objectives (One per line)
                  </label>
                  <textarea
                    rows={3}
                    value={(editData.learning_objectives || []).join('\n')}
                    onChange={(e) =>
                      setEditData({
                        ...editData,
                        learning_objectives: e.target.value.split('\n').filter((x) => x.trim().length > 0),
                      })
                    }
                    className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-sm text-academic-ink"
                  />
                </div>

                {/* Structured Lessons & Topics Editor */}
                <div className="space-y-4 pt-2 border-t border-academic-borderSubtle">
                  <div className="flex items-center justify-between">
                    <h4 className="font-editorial text-base font-bold text-academic-ink">
                      Lessons &amp; Topics ({(editData.lessons || []).length})
                    </h4>
                    <button
                      type="button"
                      onClick={addLessonToChapter}
                      className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-mono border border-academic-border hover:border-academic-forest text-academic-forest rounded"
                    >
                      <Plus className="w-3.5 h-3.5" /> Add Lesson
                    </button>
                  </div>

                  {(editData.lessons || []).map((lsn: any, lIdx: number) => (
                    <div
                      key={lIdx}
                      className="p-4 rounded-lg bg-academic-ivory border border-academic-border space-y-3"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <input
                          type="text"
                          value={lsn.lesson_title || ''}
                          onChange={(e) => updateLessonField(lIdx, 'lesson_title', e.target.value)}
                          className="flex-1 px-3 py-1.5 bg-academic-paper border border-academic-border rounded text-sm font-semibold text-academic-ink"
                          placeholder="Lesson Title"
                        />
                        <button
                          type="button"
                          onClick={() => addTopicToLesson(lIdx)}
                          className="px-2.5 py-1.5 text-[11px] font-mono border border-academic-border bg-academic-paper hover:border-academic-forest text-academic-forest rounded shrink-0"
                        >
                          + Add Topic
                        </button>
                      </div>

                      <textarea
                        rows={2}
                        value={lsn.lesson_overview || ''}
                        onChange={(e) => updateLessonField(lIdx, 'lesson_overview', e.target.value)}
                        placeholder="Lesson overview..."
                        className="w-full px-3 py-1.5 bg-academic-paper border border-academic-border rounded text-xs text-academic-ink"
                      />

                      <div className="space-y-3 pl-3 border-l-2 border-academic-forest/40">
                        {(lsn.topics || []).map((tp: any, tIdx: number) => (
                          <div
                            key={tIdx}
                            className="p-3 rounded bg-academic-paper border border-academic-borderSubtle space-y-2.5"
                          >
                            <div className="flex items-center justify-between gap-2">
                              <input
                                type="text"
                                value={tp.topic_title || ''}
                                onChange={(e) => updateTopicField(lIdx, tIdx, 'topic_title', e.target.value)}
                                className="flex-1 px-2.5 py-1 bg-academic-ivory border border-academic-border rounded text-xs font-semibold text-academic-ink"
                                placeholder="Topic Title"
                              />
                              <button
                                type="button"
                                onClick={() => {
                                  const next = [...editData.lessons];
                                  next[lIdx] = {
                                    ...next[lIdx],
                                    topics: next[lIdx].topics.filter((_: any, i: number) => i !== tIdx),
                                  };
                                  setEditData({ ...editData, lessons: next });
                                }}
                                className="text-[11px] text-red-600 hover:underline"
                              >
                                Remove
                              </button>
                            </div>

                            <input
                              type="text"
                              value={tp.definition || ''}
                              onChange={(e) => updateTopicField(lIdx, tIdx, 'definition', e.target.value)}
                              placeholder="Formal definition..."
                              className="w-full px-2.5 py-1.5 bg-academic-ivory border border-academic-border rounded text-xs text-academic-ink"
                            />

                            <textarea
                              rows={3}
                              value={tp.detailed_explanation || ''}
                              onChange={(e) => updateTopicField(lIdx, tIdx, 'detailed_explanation', e.target.value)}
                              placeholder="Detailed explanation..."
                              className="w-full px-2.5 py-1.5 bg-academic-ivory border border-academic-border rounded text-xs text-academic-ink"
                            />

                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                              <textarea
                                rows={2}
                                value={tp.technical_detail || tp.formula || tp.code_example || ''}
                                onChange={(e) => updateTopicField(lIdx, tIdx, 'technical_detail', e.target.value)}
                                placeholder="Code snippet, algorithm, or formula..."
                                className="w-full px-2.5 py-1.5 bg-academic-ivory border border-academic-border rounded text-xs font-code text-academic-ink"
                              />
                              <textarea
                                rows={2}
                                value={tp.worked_example || ''}
                                onChange={(e) => updateTopicField(lIdx, tIdx, 'worked_example', e.target.value)}
                                placeholder="Worked example..."
                                className="w-full px-2.5 py-1.5 bg-academic-ivory border border-academic-border rounded text-xs text-academic-ink"
                              />
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>

                {/* Summary, Important Points & Lecture Script */}
                <div>
                  <label className="block text-[11px] font-mono uppercase text-academic-muted mb-1">
                    Chapter Summary
                  </label>
                  <textarea
                    rows={3}
                    value={editData.summary || ''}
                    onChange={(e) => setEditData({ ...editData, summary: e.target.value })}
                    className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-sm text-academic-ink"
                  />
                </div>

                <div>
                  <label className="block text-[11px] font-mono uppercase text-academic-muted mb-1">
                    Spoken Video Lecture Narration Script
                  </label>
                  <textarea
                    rows={4}
                    value={editData.narration_script || ''}
                    onChange={(e) => setEditData({ ...editData, narration_script: e.target.value })}
                    className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-sm text-academic-ink"
                  />
                </div>

                <div className="flex justify-end pt-2">
                  <button
                    type="button"
                    onClick={handleSaveChapter}
                    disabled={savingChapter}
                    className="inline-flex items-center gap-1.5 px-5 py-2.5 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded shadow-academic-sm disabled:opacity-50"
                  >
                    <Save className="w-4 h-4" />
                    {savingChapter ? 'Saving Chapter...' : 'Save Chapter Changes'}
                  </button>
                </div>
              </div>
            </>
          ) : (
            <div className="p-10 bg-academic-paper border border-academic-border rounded-lg text-center text-sm text-academic-graphite">
              Select a chapter from the left panel or click &ldquo;Add Chapter&rdquo; to begin building content.
            </div>
          )}
        </div>
      </div>

      {/* Add Chapter Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <form
            onSubmit={handleAddChapter}
            className="bg-academic-paper border border-academic-border rounded-xl max-w-md w-full p-6 space-y-4 shadow-2xl"
          >
            <h3 className="font-editorial text-xl font-bold text-academic-ink">Add New Chapter</h3>
            <div>
              <label className="block text-xs font-mono uppercase text-academic-muted mb-1">Chapter Title *</label>
              <input
                type="text"
                required
                value={newChapterTitle}
                onChange={(e) => setNewChapterTitle(e.target.value)}
                placeholder="e.g., Transaction Recovery & Write-Ahead Logging"
                className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-sm text-academic-ink"
              />
            </div>
            <div>
              <label className="block text-xs font-mono uppercase text-academic-muted mb-1">Module Title (Optional)</label>
              <input
                type="text"
                value={newChapterModule}
                onChange={(e) => setNewChapterModule(e.target.value)}
                placeholder="e.g., Module 3: Storage & Recovery"
                className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-sm text-academic-ink"
              />
            </div>
            <label className="flex items-center gap-2 text-xs text-academic-ink cursor-pointer">
              <input
                type="checkbox"
                checked={newChapterAi}
                onChange={(e) => setNewChapterAi(e.target.checked)}
              />
              <span>Automatically generate detailed lessons, notes, video, and quiz via AI</span>
            </label>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setShowAddModal(false)}
                className="px-4 py-2 text-xs border border-academic-border rounded text-academic-graphite"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={creatingChapter}
                className="px-4 py-2 text-xs font-semibold bg-academic-forest text-white rounded hover:bg-academic-forestHover disabled:opacity-50"
              >
                {creatingChapter ? 'Creating Chapter...' : 'Create Chapter'}
              </button>
            </div>
          </form>
        </div>
      )}
      {/* Confirmation Modal for Destructive or Overwrite Actions */}
      {confirmModal && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-academic-paper border border-academic-border rounded-xl max-w-md w-full p-6 space-y-4 shadow-2xl">
            <h3 className="font-editorial text-xl font-bold text-academic-ink">{confirmModal.title}</h3>
            <p className="text-xs text-academic-graphite leading-relaxed">{confirmModal.message}</p>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setConfirmModal(null)}
                className="px-4 py-2 text-xs border border-academic-border rounded text-academic-graphite hover:text-academic-ink"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={confirmModal.onConfirm}
                className={`px-4 py-2 text-xs font-semibold text-white rounded ${
                  confirmModal.danger
                    ? 'bg-red-600 hover:bg-red-700'
                    : 'bg-academic-forest hover:bg-academic-forestHover'
                }`}
              >
                {confirmModal.confirmLabel}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
