import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { api, resolveApiUrl } from '../services/api';
import { AcademicMarkdown } from '../components/common/AcademicMarkdown';
import { AdaptiveRemediationModal } from '../components/common/AdaptiveRemediationModal';
import {
  Video,
  FileText,
  HelpCircle,
  MessageSquare,
  Sparkles,
  Download,
  ArrowLeft,
  CheckCircle2,
  AlertCircle,
  Play,
  Pause,
  Volume2,
  VolumeX,
  Maximize2,
  Clock,
  Layers,
  ChevronRight,
  ChevronLeft,
  Send,
  RotateCcw,
  Copy,
  Check,
  Trash2,
  Plus,
  BookOpen,
  Lightbulb,
  Captions,
} from 'lucide-react';

function formatClock(sec: number): string {
  const s = Math.max(0, Math.floor(sec || 0));
  const mins = Math.floor(s / 60);
  const rem = s % 60;
  return `${mins}:${String(rem).padStart(2, '0')}`;
}

export const SectionLearningPortal: React.FC = () => {
  const { courseId, sectionId } = useParams<{ courseId: string; sectionId: string }>();
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState<'main_video' | 'summary_video' | 'notes' | 'quiz' | 'ask'>('main_video');
  const [course, setCourse] = useState<any>(null);
  const [section, setSection] = useState<any>(null);
  const [sectionProgress, setSectionProgress] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  // Video & Interactive Scene Player State
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const playerContainerRef = useRef<HTMLDivElement | null>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [playbackSpeed, setPlaybackSpeed] = useState<number>(1.0);
  const [volume, setVolume] = useState<number>(1.0);
  const [muted, setMuted] = useState(false);
  const [watchPercentage, setWatchPercentage] = useState<number>(0);
  const [videoDuration, setVideoDuration] = useState<number>(180);
  const [currentTime, setCurrentTime] = useState<number>(0);
  const [subtitlesEnabled, setSubtitlesEnabled] = useState(true);
  const [interactiveMode, setInteractiveMode] = useState(false);
  const [activeSceneIdx, setActiveSceneIdx] = useState(0);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [progressSavedMsg, setProgressSavedMsg] = useState<string | null>(null);

  const currentTimeRef = useRef(0);
  const durationRef = useRef(180);

  // Practice hints reveal map
  const [revealedHints, setRevealedHints] = useState<{ [idx: number]: boolean }>({});

  // Quiz State
  const [quiz, setQuiz] = useState<any>(null);
  const [quizAnswers, setQuizAnswers] = useState<{ [key: string]: string }>({});
  const [quizResult, setQuizResult] = useState<any>(null);
  const [submittingQuiz, setSubmittingQuiz] = useState(false);
  const [confirmSubmit, setConfirmSubmit] = useState(false);
  const [remainingSeconds, setRemainingSeconds] = useState<number>(900);
  const [remediationTarget, setRemediationTarget] = useState<{ concept: string; sectionId: string } | null>(null);

  // Chat / AI Tutor State
  const [conversations, setConversations] = useState<any[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [lessonScope, setLessonScope] = useState<string>('');
  const [chatMessages, setChatMessages] = useState<
    Array<{
      id?: string;
      role: 'user' | 'assistant';
      content: string;
      sources?: any[];
      provider?: string;
      model?: string;
      retrieval_mode?: string;
      error?: string;
    }>
  >([]);
  const [chatInput, setChatInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);
  const [copiedMsgIdx, setCopiedMsgIdx] = useState<number | null>(null);
  const chatEndRef = useRef<HTMLDivElement | null>(null);

  const loadAll = async () => {
    if (!courseId || !sectionId) return;
    setLoading(true);
    try {
      const [cData, sData, progMap] = await Promise.all([
        api.getCourseDetail(courseId),
        api.getSection(sectionId),
        api.getStudentCourseProgress(courseId).catch(() => ({})),
      ]);
      setCourse(cData);
      setSection(sData);
      const secProg = (progMap as any)?.[sectionId] || null;
      setSectionProgress(secProg);
      if (secProg?.video_watch_percentage) {
        setWatchPercentage(secProg.video_watch_percentage);
      }

      // Check video URL vs interactive scene fallback
      const mainArt = sData?.artifacts?.main_video;
      if (!mainArt?.file_url) {
        setInteractiveMode(true);
      }

      // Load quiz
      try {
        const qData = await api.getQuiz(sectionId);
        setQuiz(qData);
        setRemainingSeconds((qData.time_limit_minutes || 15) * 60);
        const savedDraft = localStorage.getItem(`eduai_quiz_draft_${qData.id}`);
        if (savedDraft) {
          try {
            setQuizAnswers(JSON.parse(savedDraft));
          } catch {}
        }
      } catch {
        setQuiz(null);
      }

      // Load persisted conversations for this course
      try {
        const convList = await api.listChatConversations(courseId);
        setConversations(convList || []);
        if (convList && convList.length > 0) {
          const first = convList[0];
          setActiveConversationId(first.id);
          const msgData = await api.getChatMessages(first.id);
          setChatMessages(msgData.messages || []);
        } else {
          setChatMessages([]);
        }
      } catch {
        setConversations([]);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
      setActiveSceneIdx(0);
      setQuizResult(null);
      setConfirmSubmit(false);
    }
  };

  useEffect(() => {
    loadAll();
    return () => {
      if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    };
  }, [courseId, sectionId]);

  // Quiz countdown timer when quiz tab open and unsubmitted
  useEffect(() => {
    if (activeTab !== 'quiz' || !quiz || quizResult || remainingSeconds <= 0) return;
    const timer = setInterval(() => {
      setRemainingSeconds((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [activeTab, quiz, quizResult, remainingSeconds > 0]);

  // Quiz autosave
  useEffect(() => {
    if (quiz?.id && !quizResult) {
      localStorage.setItem(`eduai_quiz_draft_${quiz.id}`, JSON.stringify(quizAnswers));
    }
  }, [quizAnswers, quiz?.id, quizResult]);

  // Video heartbeat tracker
  useEffect(() => {
    if (!sectionId || (activeTab !== 'main_video' && activeTab !== 'summary_video')) return;
    const interval = setInterval(() => {
      if (isPlaying || isSpeaking) {
        api
          .updateVideoProgress({
            section_id: sectionId,
            watched_seconds: Math.max(currentTimeRef.current, durationRef.current * (watchPercentage / 100)),
            duration_seconds: Math.max(10, durationRef.current),
          })
          .then((res) => {
            if (res?.watch_percentage !== undefined) {
              setWatchPercentage(res.watch_percentage);
            }
          })
          .catch(() => {});
      }
    }, 8000);
    return () => clearInterval(interval);
  }, [sectionId, activeTab, isPlaying, isSpeaking]);

  const activeArt = activeTab === 'summary_video' ? section?.artifacts?.summary_video : section?.artifacts?.main_video;
  const mediaVersion = activeArt?.updated_at ? `?v=${encodeURIComponent(String(activeArt.updated_at))}` : '';
  const videoUrl = activeArt?.file_url ? `${resolveApiUrl(activeArt.file_url)}${mediaVersion}` : null;
  const vttUrl = activeArt?.content_json?.vtt_url ? `${resolveApiUrl(activeArt.content_json.vtt_url)}${mediaVersion}` : null;
  const scenes: any[] = activeArt?.content_json?.scenes || [];
  const scriptData = section?.artifacts?.script?.content_json || {};

  // Keep HTML5 track caption mode synced with CC button
  useEffect(() => {
    const vid = videoRef.current;
    if (vid && vid.textTracks && vid.textTracks.length > 0) {
      vid.textTracks[0].mode = subtitlesEnabled ? 'showing' : 'hidden';
    }
  }, [subtitlesEnabled, videoUrl]);

  // Sync active scene highlight while MP4 plays
  useEffect(() => {
    if (!scenes.length || interactiveMode) return;
    const matchIdx = scenes.findIndex(
      (sc) => currentTime >= Number(sc.start_sec || 0) && currentTime <= Number(sc.end_sec || 99999)
    );
    if (matchIdx !== -1 && matchIdx !== activeSceneIdx) {
      setActiveSceneIdx(matchIdx);
    }
  }, [currentTime, scenes, interactiveMode]);

  const saveExplicitProgress = async (pctSeconds?: number, totalDur?: number) => {
    if (!sectionId) return;
    const d = Math.max(10, totalDur || durationRef.current || 120);
    const w = pctSeconds ?? d;
    try {
      const res = await api.updateVideoProgress({
        section_id: sectionId,
        watched_seconds: w,
        duration_seconds: d,
      });
      setWatchPercentage(res.watch_percentage);
      setProgressSavedMsg(`Progress saved (${res.watch_percentage}%)`);
      setTimeout(() => setProgressSavedMsg(null), 3500);
    } catch (e: any) {
      setProgressSavedMsg(e.message || 'Progress save failed');
    }
  };

  const handlePlayPauseVideo = () => {
    const vid = videoRef.current;
    if (!vid) return;
    if (vid.paused) {
      vid.play().catch(() => setInteractiveMode(true));
      setIsPlaying(true);
    } else {
      vid.pause();
      setIsPlaying(false);
    }
  };

  const handleSeek = (sec: number) => {
    if (videoRef.current && !interactiveMode) {
      videoRef.current.currentTime = sec;
      setCurrentTime(sec);
      currentTimeRef.current = sec;
    }
  };

  const handleSceneClick = (idx: number) => {
    setActiveSceneIdx(idx);
    const sc = scenes[idx];
    if (!sc) return;
    if (interactiveMode) {
      if (isSpeaking && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        speakScene(idx);
      }
      const total = Math.max(1, scenes.length);
      const dur = Math.max(20, Number(activeArt?.content_json?.duration_sec || total * 15));
      saveExplicitProgress(((idx + 1) / total) * dur, dur);
    } else if (videoRef.current) {
      handleSeek(Number(sc.start_sec || 0));
    }
  };

  const speakScene = (idx: number) => {
    if (!('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const sc = scenes[idx];
    const text = sc?.narration || scriptData.narration_script || section?.title || '';
    const utter = new SpeechSynthesisUtterance(text);
    utter.rate = playbackSpeed;
    utter.volume = muted ? 0 : volume;
    utter.onstart = () => setIsSpeaking(true);
    utter.onend = () => {
      setIsSpeaking(false);
      if (idx + 1 < scenes.length) {
        setActiveSceneIdx(idx + 1);
        const total = Math.max(1, scenes.length);
        const dur = Math.max(20, Number(activeArt?.content_json?.duration_sec || total * 15));
        saveExplicitProgress(((idx + 2) / total) * dur, dur);
      }
    };
    window.speechSynthesis.speak(utter);
  };

  const toggleFullscreen = () => {
    const el = playerContainerRef.current;
    if (!el) return;
    if (document.fullscreenElement) {
      document.exitFullscreen().catch(() => {});
    } else {
      el.requestFullscreen().catch(() => {});
    }
  };

  // Toggle Subtitle tracks properly
  useEffect(() => {
    const vid = videoRef.current;
    if (!vid || !vid.textTracks || vid.textTracks.length === 0) return;
    for (let i = 0; i < vid.textTracks.length; i++) {
      vid.textTracks[i].mode = subtitlesEnabled ? 'showing' : 'hidden';
    }
  }, [subtitlesEnabled, videoUrl, activeTab]);

  const handleSubmitQuiz = async () => {
    if (!quiz) return;
    setConfirmSubmit(false);
    setSubmittingQuiz(true);
    try {
      const answersPayload = (quiz.questions || []).map((q: any) => ({
        question_id: q.id,
        student_answer: quizAnswers[q.id] || '',
      }));
      const res = await api.submitQuiz(quiz.id, {
        quiz_id: quiz.id,
        answers: answersPayload,
      });
      setQuizResult(res);
      localStorage.removeItem(`eduai_quiz_draft_${quiz.id}`);
    } catch (e: any) {
      alert(e.message || 'Quiz submission failed');
    } finally {
      setSubmittingQuiz(false);
    }
  };

  const selectConversation = async (convId: string) => {
    setActiveConversationId(convId);
    try {
      const res = await api.getChatMessages(convId);
      setChatMessages(res.messages || []);
    } catch {}
  };

  const handleNewConversation = () => {
    setActiveConversationId(null);
    setChatMessages([]);
  };

  const handleDeleteConversation = async (convId: string) => {
    try {
      await api.deleteChatConversation(convId);
      const remaining = conversations.filter((c) => c.id !== convId);
      setConversations(remaining);
      if (activeConversationId === convId) {
        if (remaining.length > 0) {
          await selectConversation(remaining[0].id);
        } else {
          handleNewConversation();
        }
      }
    } catch (e) {
      console.error(e);
    }
  };

  const sendChatMessage = async (overrideMsg?: string) => {
    const promptText = (overrideMsg ?? chatInput).trim();
    if (!promptText || !courseId || chatLoading) return;

    if (!overrideMsg) setChatInput('');
    const nextUserMsg = { role: 'user' as const, content: promptText };
    setChatMessages((prev) => [...prev, nextUserMsg]);
    setChatLoading(true);
    setTimeout(() => chatEndRef.current?.scrollIntoView({ behavior: 'smooth' }), 50);

    try {
      const res = await api.askChat({
        course_id: courseId,
        section_id: sectionId,
        conversation_id: activeConversationId,
        lesson_title: lessonScope || undefined,
        message: promptText,
        history: chatMessages.slice(-8).map((m) => ({ role: m.role, content: m.content })),
      });
      if (res.conversation_id && res.conversation_id !== activeConversationId) {
        setActiveConversationId(res.conversation_id);
        api.listChatConversations(courseId).then(setConversations).catch(() => {});
      }
      setChatMessages((prev) => [
        ...prev,
        {
          id: res.message_id,
          role: 'assistant',
          content: res.reply,
          sources: res.sources,
          provider: res.provider,
          model: res.model,
          retrieval_mode: res.retrieval_mode,
          error: res.error,
        },
      ]);
    } catch (e: any) {
      setChatMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `Request failed: ${e.message || 'Unable to reach AI Tutor.'}`,
          error: e.message || 'Request failed',
        },
      ]);
    } finally {
      setChatLoading(false);
      setTimeout(() => chatEndRef.current?.scrollIntoView({ behavior: 'smooth' }), 80);
    }
  };

  if (loading || !section) {
    return (
      <div className="py-12 text-center text-sm font-serif text-academic-graphite">
        Loading chapter learning workspace...
      </div>
    );
  }

  const pdfArt = section.artifacts?.notes_pdf;
  const docxArt = section.artifacts?.notes_docx;
  const pdfUrl = pdfArt?.file_url ? `${resolveApiUrl(pdfArt.file_url)}?v=${encodeURIComponent(String(pdfArt.updated_at || ''))}` : null;
  const docxUrl = docxArt?.file_url ? `${resolveApiUrl(docxArt.file_url)}?v=${encodeURIComponent(String(docxArt.updated_at || ''))}` : null;
  const lessons: any[] = scriptData.lessons || [];
  const concepts: any[] = scriptData.concepts || [];
  const currentScene = scenes[activeSceneIdx] || null;

  const courseSections: any[] = course?.sections || [];
  const curIdx = courseSections.findIndex((s) => s.id === section.id);
  const prevSec = curIdx > 0 ? courseSections[curIdx - 1] : null;
  const nextSec = curIdx !== -1 && curIdx + 1 < courseSections.length ? courseSections[curIdx + 1] : null;

  const answeredCount = Object.values(quizAnswers).filter((v) => v && v.trim().length > 0).length;
  const totalQCount = quiz?.questions?.length || 0;

  return (
    <div className="space-y-6">
      {/* Top Breadcrumb & Chapter Navigation */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 border-b border-academic-border pb-4">
        <div>
          <Link
            to={`/courses/${courseId}`}
            className="inline-flex items-center gap-1.5 text-xs font-mono text-academic-forest hover:underline mb-1.5"
          >
            <ArrowLeft className="w-3.5 h-3.5" /> Back to {course?.title || 'Course Syllabus'}
          </Link>
          <div className="flex flex-wrap items-center gap-2">
            {section.module_title && (
              <span className="px-2 py-0.5 rounded bg-academic-ivory border border-academic-border text-[10px] font-mono uppercase text-academic-forest font-semibold">
                {section.module_title}
              </span>
            )}
            <span className="text-[11px] font-mono text-academic-muted">
              Chapter {section.section_number} • Bloom: {section.bloom_level}
            </span>
            {watchPercentage >= 80 && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200 text-[10px] font-mono font-semibold">
                <CheckCircle2 className="w-3 h-3" /> Video Watched ({watchPercentage}%)
              </span>
            )}
          </div>
          <h1 className="font-editorial text-2xl sm:text-3xl font-bold text-academic-ink mt-1">
            {section.title}
          </h1>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          {prevSec && (
            <button
              onClick={() => navigate(`/courses/${courseId}/sections/${prevSec.id}`)}
              className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-mono border border-academic-border bg-academic-paper hover:border-academic-forest rounded text-academic-ink"
            >
              <ChevronLeft className="w-3.5 h-3.5" /> Prev Ch
            </button>
          )}
          {nextSec && (
            <button
              onClick={() => navigate(`/courses/${courseId}/sections/${nextSec.id}`)}
              className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-mono border border-academic-border bg-academic-paper hover:border-academic-forest rounded text-academic-ink"
            >
              Next Ch <ChevronRight className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      </div>

      {/* Mode Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-academic-border pb-3">
        {[
          { id: 'main_video', label: 'Lesson Video', icon: Video },
          { id: 'summary_video', label: 'Quick Summary', icon: Clock },
          { id: 'notes', label: 'Chapter Notes & Lessons', icon: BookOpen },
          { id: 'quiz', label: `Quiz Assessment${totalQCount ? ` (${totalQCount})` : ''}`, icon: HelpCircle },
          { id: 'ask', label: 'AI Course Tutor', icon: MessageSquare },
        ].map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold transition-all ${
                active
                  ? 'bg-academic-forest text-white shadow-academic-sm'
                  : 'bg-academic-paper border border-academic-border text-academic-graphite hover:border-academic-forest hover:text-academic-ink'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* TAB 1 & 2: MULTI-SCENE VIDEO + INTERACTIVE SLIDE PLAYER */}
      {(activeTab === 'main_video' || activeTab === 'summary_video') && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-8 space-y-4">
            <div
              ref={playerContainerRef}
              className="bg-academic-paper border border-academic-border rounded-xl overflow-hidden shadow-academic-sm"
            >
              {/* Player Header Bar */}
              <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 bg-academic-ivory border-b border-academic-borderSubtle text-xs">
                <div className="flex items-center gap-2 font-mono text-academic-ink">
                  <Video className="w-4 h-4 text-academic-forest" />
                  <span className="font-semibold">
                    {activeTab === 'summary_video' ? 'Concise Summary Briefing' : 'Multi-Scene Lesson Lecture'}
                  </span>
                  {scenes.length > 0 && (
                    <span className="px-2 py-0.5 rounded bg-academic-paper border border-academic-border text-[10px]">
                      {scenes.length} Scenes
                    </span>
                  )}
                </div>
                {videoUrl && (
                  <button
                    type="button"
                    onClick={() => {
                      if ('speechSynthesis' in window) window.speechSynthesis.cancel();
                      setIsSpeaking(false);
                      setInteractiveMode(!interactiveMode);
                    }}
                    className="px-2.5 py-1 text-[11px] font-mono border border-academic-border bg-academic-paper hover:border-academic-forest rounded text-academic-forest"
                  >
                    {interactiveMode ? 'Switch to MP4 Video Player' : 'Switch to Interactive Slide Mode'}
                  </button>
                )}
              </div>

              {/* Player Canvas */}
              {!interactiveMode && videoUrl ? (
                <div className="bg-black relative">
                  <video
                    ref={videoRef}
                    key={videoUrl}
                    src={videoUrl}
                    className="w-full aspect-video max-h-[480px]"
                    onLoadedMetadata={(e) => {
                      const vid = e.currentTarget;
                      setVideoDuration(vid.duration || 180);
                      durationRef.current = vid.duration || 180;
                      vid.playbackRate = playbackSpeed;
                      vid.volume = volume;
                    }}
                    onTimeUpdate={(e) => {
                      const vid = e.currentTarget;
                      setCurrentTime(vid.currentTime);
                      currentTimeRef.current = vid.currentTime;
                      const pct = Math.min(100, Math.round((vid.currentTime / Math.max(1, vid.duration || 180)) * 100));
                      if (pct > watchPercentage) setWatchPercentage(pct);
                    }}
                    onPlay={() => setIsPlaying(true)}
                    onPause={() => setIsPlaying(false)}
                    onEnded={() => {
                      setIsPlaying(false);
                      saveExplicitProgress(durationRef.current, durationRef.current);
                    }}
                    onError={() => setInteractiveMode(true)}
                    crossOrigin="anonymous"
                  >
                    {vttUrl && <track kind="subtitles" src={vttUrl} srcLang="en" label="English Captions" default />}
                  </video>

                  {/* Custom Video Control Deck */}
                  <div className="bg-[#181E1B] text-white px-4 py-3 space-y-2">
                    <input
                      type="range"
                      min={0}
                      max={Math.max(1, videoDuration)}
                      step={0.5}
                      value={currentTime}
                      onChange={(e) => handleSeek(parseFloat(e.target.value))}
                      className="w-full accent-[#245B49] cursor-pointer h-1.5"
                    />
                    <div className="flex flex-wrap items-center justify-between gap-3 text-xs font-mono">
                      <div className="flex items-center gap-3">
                        <button
                          type="button"
                          onClick={handlePlayPauseVideo}
                          className="p-1.5 rounded bg-[#245B49] hover:bg-[#1b4537] text-white"
                          title={isPlaying ? 'Pause' : 'Play'}
                        >
                          {isPlaying ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
                        </button>
                        <span>
                          {formatClock(currentTime)} / {formatClock(videoDuration)}
                        </span>
                      </div>

                      <div className="flex items-center gap-3">
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => {
                              const nextM = !muted;
                              setMuted(nextM);
                              if (videoRef.current) videoRef.current.muted = nextM;
                            }}
                            title="Mute / Unmute"
                          >
                            {muted || volume === 0 ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
                          </button>
                          <input
                            type="range"
                            min={0}
                            max={1}
                            step={0.05}
                            value={muted ? 0 : volume}
                            onChange={(e) => {
                              const v = parseFloat(e.target.value);
                              setVolume(v);
                              setMuted(v === 0);
                              if (videoRef.current) {
                                videoRef.current.volume = v;
                                videoRef.current.muted = v === 0;
                              }
                            }}
                            className="w-16 accent-[#91B99D]"
                          />
                        </div>

                        <select
                          value={playbackSpeed}
                          onChange={(e) => {
                            const rate = parseFloat(e.target.value);
                            setPlaybackSpeed(rate);
                            if (videoRef.current) videoRef.current.playbackRate = rate;
                          }}
                          className="bg-[#252E29] text-white px-2 py-1 rounded border border-white/15 text-xs"
                        >
                          {[0.75, 1, 1.25, 1.5, 2].map((r) => (
                            <option key={r} value={r}>
                              {r}x
                            </option>
                          ))}
                        </select>

                        {vttUrl && (
                          <button
                            type="button"
                            onClick={() => setSubtitlesEnabled(!subtitlesEnabled)}
                            className={`px-2 py-1 rounded border text-[11px] inline-flex items-center gap-1 ${
                              subtitlesEnabled
                                ? 'bg-[#245B49] border-[#91B99D] text-white'
                                : 'bg-transparent border-white/20 text-neutral-300'
                            }`}
                          >
                            <Captions className="w-3.5 h-3.5" /> CC
                          </button>
                        )}

                        <button type="button" onClick={toggleFullscreen} title="Fullscreen">
                          <Maximize2 className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              ) : (
                /* Interactive Multi-Scene Slide + Browser Narration Player */
                <div className="p-6 bg-academic-ivory space-y-5">
                  <div className="flex items-center justify-between text-xs font-mono text-academic-forest">
                    <span>
                      INTERACTIVE MULTI-SCENE SLIDE {scenes.length ? activeSceneIdx + 1 : 1} /{' '}
                      {Math.max(1, scenes.length)}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-academic-paper border border-academic-border">
                      {currentScene?.visual_type || 'Lecture'}
                    </span>
                  </div>

                  {currentScene?.slide_url ? (
                    <div className="rounded-lg overflow-hidden border border-academic-border bg-white shadow-academic-sm">
                      <img
                        src={resolveApiUrl(currentScene.slide_url)}
                        alt={currentScene.title}
                        className="w-full h-auto object-contain"
                      />
                    </div>
                  ) : (
                    <div className="p-6 rounded-xl bg-academic-paper border border-academic-border space-y-4 min-h-[260px]">
                      <div>
                        <span className="text-[10px] font-mono uppercase text-academic-orange font-bold">
                          {currentScene?.subtitle || section.title}
                        </span>
                        <h3 className="font-editorial text-2xl font-bold text-academic-ink mt-1">
                          {currentScene?.title || section.title}
                        </h3>
                      </div>
                      <ul className="space-y-2 text-sm text-academic-ink list-disc pl-5">
                        {(currentScene?.bullets || [scriptData.short_summary || scriptData.summary || section.title]).map(
                          (b: string, i: number) => (
                            <li key={i}>{b}</li>
                          )
                        )}
                      </ul>
                    </div>
                  )}

                  {currentScene?.narration && (
                    <div className="p-3.5 rounded-lg bg-academic-paper border border-academic-borderSubtle text-xs text-academic-graphite leading-relaxed">
                      <strong className="text-academic-forest font-mono uppercase text-[10px] mr-2">Narration:</strong>
                      {currentScene.narration}
                    </div>
                  )}

                  <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        disabled={activeSceneIdx === 0}
                        onClick={() => handleSceneClick(activeSceneIdx - 1)}
                        className="px-3 py-1.5 text-xs font-mono border border-academic-border bg-academic-paper rounded disabled:opacity-40"
                      >
                        Prev Scene
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          if (isSpeaking) {
                            window.speechSynthesis?.cancel();
                            setIsSpeaking(false);
                          } else {
                            speakScene(activeSceneIdx);
                          }
                        }}
                        className="inline-flex items-center gap-1.5 px-4 py-1.5 bg-academic-forest text-white text-xs font-semibold rounded"
                      >
                        {isSpeaking ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
                        {isSpeaking ? 'Stop Audio' : 'Narrate Scene'}
                      </button>
                      <button
                        type="button"
                        disabled={activeSceneIdx >= scenes.length - 1}
                        onClick={() => handleSceneClick(activeSceneIdx + 1)}
                        className="px-3 py-1.5 text-xs font-mono border border-academic-border bg-academic-paper rounded disabled:opacity-40"
                      >
                        Next Scene
                      </button>
                    </div>

                    <select
                      value={playbackSpeed}
                      onChange={(e) => setPlaybackSpeed(parseFloat(e.target.value))}
                      className="px-2.5 py-1.5 text-xs font-mono border border-academic-border bg-academic-paper rounded"
                    >
                      {[0.75, 1, 1.25, 1.5].map((r) => (
                        <option key={r} value={r}>
                          Speed: {r}x
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              )}

              {/* Bottom Watch Progress Strip */}
              <div className="px-4 py-3 bg-academic-ivory border-t border-academic-borderSubtle flex flex-wrap items-center justify-between gap-3 text-xs">
                <div className="flex items-center gap-3">
                  <span className="font-mono text-academic-graphite">
                    Lecture Watch Progress: <strong className="text-academic-forest">{watchPercentage}%</strong>
                  </span>
                  {progressSavedMsg && <span className="text-emerald-700 font-mono">{progressSavedMsg}</span>}
                </div>
                <button
                  type="button"
                  onClick={() => saveExplicitProgress(durationRef.current, durationRef.current)}
                  className="px-3 py-1.5 text-[11px] font-mono bg-academic-paper border border-academic-border hover:border-academic-forest rounded text-academic-forest font-semibold"
                >
                  Save &amp; Mark Lecture Complete
                </button>
              </div>
            </div>
          </div>

          {/* Right Sidebar: Scene Index / Jump Timeline */}
          <div className="lg:col-span-4 space-y-3">
            <h3 className="text-xs font-mono uppercase tracking-wider font-bold text-academic-muted flex items-center gap-1.5">
              <Layers className="w-3.5 h-3.5 text-academic-forest" /> Lecture Scene Chapters ({scenes.length || 1})
            </h3>
            <div className="space-y-2 max-h-[540px] overflow-y-auto pr-1">
              {scenes.length > 0 ? (
                scenes.map((sc, idx) => {
                  const isCurr = idx === activeSceneIdx;
                  return (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => handleSceneClick(idx)}
                      className={`w-full text-left p-3 rounded-lg border transition-all ${
                        isCurr
                          ? 'bg-academic-paper border-academic-forest ring-1 ring-academic-forest'
                          : 'bg-academic-paper border-academic-border hover:border-academic-forest/50'
                      }`}
                    >
                      <div className="flex items-center justify-between text-[10px] font-mono text-academic-muted mb-1">
                        <span className="text-academic-forest font-bold">
                          SCENE {sc.scene_number || idx + 1} • {sc.visual_type?.toUpperCase()}
                        </span>
                        <span>{formatClock(sc.start_sec || 0)}</span>
                      </div>
                      <p className="text-xs font-semibold text-academic-ink line-clamp-2">{sc.title}</p>
                    </button>
                  );
                })
              ) : (
                <div className="p-4 rounded-lg bg-academic-paper border border-academic-border text-xs text-academic-graphite">
                  {scriptData.summary || 'Complete chapter overview available inside the Chapter Notes tab.'}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: STRUCTURED CHAPTER NOTES & HIERARCHICAL LESSON READER */}
      {activeTab === 'notes' && (
        <div className="space-y-6">
          {/* Export Action Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 p-4 bg-academic-paper border border-academic-border rounded-lg">
            <div>
              <h3 className="font-editorial text-lg font-bold text-academic-ink">
                Comprehensive University Chapter Study Guide
              </h3>
              <p className="text-xs font-mono text-academic-muted">
                {section.word_count || scriptData.word_count || 0} Words • {lessons.length || concepts.length} Structured Units
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {pdfUrl && (
                <a
                  href={pdfUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded"
                >
                  <Download className="w-3.5 h-3.5" /> Download PDF Notes
                </a>
              )}
              {docxUrl && (
                <a
                  href={docxUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 border border-academic-border bg-academic-ivory hover:border-academic-forest text-academic-ink text-xs font-semibold rounded"
                >
                  <FileText className="w-3.5 h-3.5" /> Download DOCX
                </a>
              )}
            </div>
          </div>

          {/* Learning Objectives & Introduction */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-8 space-y-6">
              {scriptData.introduction && (
                <div className="p-6 bg-academic-paper border border-academic-border rounded-lg space-y-2">
                  <h4 className="text-xs font-mono uppercase tracking-wider text-academic-forest font-bold">
                    Chapter Introduction &amp; Scope
                  </h4>
                  <AcademicMarkdown content={scriptData.introduction} />
                </div>
              )}

              {/* Hierarchical Lessons -> Topics */}
              {lessons.length > 0 ? (
                lessons.map((lsn, lIdx) => (
                  <div
                    key={lIdx}
                    className="p-6 bg-academic-paper border border-academic-border rounded-xl space-y-5 shadow-academic-sm"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2 border-b border-academic-borderSubtle pb-3">
                      <div>
                        <span className="text-[10px] font-mono uppercase text-academic-orange font-bold">
                          Lesson {lsn.lesson_number || lIdx + 1}
                        </span>
                        <h4 className="font-editorial text-xl font-bold text-academic-ink mt-0.5">
                          {lsn.lesson_title}
                        </h4>
                        {lsn.lesson_overview && (
                          <p className="text-xs text-academic-graphite mt-1">{lsn.lesson_overview}</p>
                        )}
                      </div>
                      <button
                        type="button"
                        onClick={() => {
                          setLessonScope(lsn.lesson_title);
                          setActiveTab('ask');
                        }}
                        className="inline-flex items-center gap-1 px-2.5 py-1 text-[11px] font-mono border border-academic-border bg-academic-ivory hover:border-academic-forest text-academic-forest rounded"
                      >
                        <MessageSquare className="w-3 h-3" /> Ask AI Tutor About This Lesson
                      </button>
                    </div>

                    <div className="space-y-5">
                      {(lsn.topics || []).map((tp: any, tIdx: number) => (
                        <div key={tIdx} className="space-y-3 pl-4 border-l-2 border-academic-forest/50">
                          <h5 className="font-editorial text-lg font-semibold text-academic-ink">
                            {lIdx + 1}.{tIdx + 1} {tp.topic_title}
                          </h5>

                          {tp.definition && (
                            <div className="p-3.5 rounded-lg bg-academic-sage/35 border border-academic-forest/20 text-xs text-academic-ink">
                              <strong className="font-mono uppercase text-academic-forest mr-1.5">Definition:</strong>
                              {tp.definition}
                            </div>
                          )}

                          {tp.detailed_explanation && <AcademicMarkdown content={tp.detailed_explanation} />}

                          {Array.isArray(tp.step_by_step) && tp.step_by_step.length > 0 && (
                            <div className="p-3.5 rounded-lg bg-academic-ivory border border-academic-borderSubtle space-y-1.5">
                              <span className="text-[10px] font-mono uppercase text-academic-muted font-bold block">
                                Step-by-Step Analysis
                              </span>
                              <ol className="list-decimal pl-5 space-y-1 text-xs text-academic-ink">
                                {tp.step_by_step.map((step: string, si: number) => (
                                  <li key={si}>{step}</li>
                                ))}
                              </ol>
                            </div>
                          )}

                          {(tp.technical_detail || tp.formula || tp.code_example) && (
                            <div className="p-3.5 rounded-lg bg-[#1B221F] text-[#E6ECE7] font-code text-xs overflow-x-auto whitespace-pre-wrap">
                              {tp.technical_detail || tp.formula || tp.code_example}
                            </div>
                          )}

                          {tp.worked_example && (
                            <div className="p-3.5 rounded-lg bg-amber-50/70 dark:bg-amber-950/25 border border-amber-200 dark:border-amber-800 text-xs text-academic-ink">
                              <strong className="font-mono uppercase text-academic-orange block mb-1">
                                Worked Example
                              </strong>
                              <AcademicMarkdown content={tp.worked_example} />
                            </div>
                          )}

                          {tp.practical_application && (
                            <p className="text-xs text-academic-graphite">
                              <strong className="text-academic-ink">Practical Application:</strong> {tp.practical_application}
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                ))
              ) : (
                concepts.map((c, idx) => (
                  <div key={idx} className="p-5 bg-academic-paper border border-academic-border rounded-lg space-y-2">
                    <h4 className="font-editorial text-lg font-bold text-academic-ink">{c.title}</h4>
                    {c.definition && (
                      <div className="p-3 rounded bg-academic-ivory border border-academic-border text-xs">
                        <strong>Definition:</strong> {c.definition}
                      </div>
                    )}
                    <AcademicMarkdown content={c.detailed_explanation || c.explanation} />
                    {(c.formula || c.code_example) && (
                      <pre className="p-3 rounded bg-[#1B221F] text-[#E6ECE7] font-code text-xs overflow-x-auto">
                        {c.formula || c.code_example}
                      </pre>
                    )}
                    {c.practical_example && (
                      <p className="text-xs text-academic-graphite">
                        <strong>Worked Example:</strong> {c.practical_example}
                      </p>
                    )}
                  </div>
                ))
              )}

              {/* Practice Questions with Self-Check Hints */}
              {Array.isArray(scriptData.practice_questions) && scriptData.practice_questions.length > 0 && (
                <div className="p-6 bg-academic-paper border border-academic-border rounded-lg space-y-4">
                  <h4 className="font-editorial text-lg font-bold text-academic-ink flex items-center gap-2">
                    <Lightbulb className="w-4 h-4 text-academic-orange" /> Self-Check Practice Questions
                  </h4>
                  <div className="space-y-3">
                    {scriptData.practice_questions.map((pq: any, i: number) => (
                      <div key={i} className="p-4 rounded-lg bg-academic-ivory border border-academic-borderSubtle space-y-2">
                        <p className="text-sm font-medium text-academic-ink">
                          Q{i + 1}. {typeof pq === 'string' ? pq : pq.question}
                        </p>
                        {typeof pq === 'object' && (pq.hint || pq.answer_outline) && (
                          <div>
                            <button
                              type="button"
                              onClick={() => setRevealedHints((prev) => ({ ...prev, [i]: !prev[i] }))}
                              className="text-xs font-mono text-academic-forest hover:underline"
                            >
                              {revealedHints[i] ? 'Hide Hint & Answer Outline' : 'Show Hint & Answer Outline'}
                            </button>
                            {revealedHints[i] && (
                              <div className="mt-2 p-3 rounded bg-academic-paper border border-academic-border text-xs space-y-1 text-academic-graphite">
                                {pq.hint && (
                                  <p>
                                    <strong>Hint:</strong> {pq.hint}
                                  </p>
                                )}
                                {pq.answer_outline && (
                                  <p>
                                    <strong>Answer Outline:</strong> {pq.answer_outline}
                                  </p>
                                )}
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Right Column: Objectives, Key Takeaways, Summary, References */}
            <div className="lg:col-span-4 space-y-4">
              {Array.isArray(scriptData.learning_objectives) && scriptData.learning_objectives.length > 0 && (
                <div className="p-5 bg-academic-paper border border-academic-border rounded-lg space-y-2">
                  <h4 className="text-xs font-mono uppercase tracking-wider text-academic-forest font-bold">
                    Learning Objectives
                  </h4>
                  <ul className="list-disc pl-4 space-y-1.5 text-xs text-academic-ink">
                    {scriptData.learning_objectives.map((o: string, i: number) => (
                      <li key={i}>{o}</li>
                    ))}
                  </ul>
                </div>
              )}

              {Array.isArray(scriptData.important_points) && scriptData.important_points.length > 0 && (
                <div className="p-5 bg-academic-paper border border-academic-border rounded-lg space-y-2">
                  <h4 className="text-xs font-mono uppercase tracking-wider text-academic-orange font-bold">
                    High-Yield Exam Takeaways
                  </h4>
                  <ul className="list-disc pl-4 space-y-1.5 text-xs text-academic-graphite">
                    {scriptData.important_points.map((pt: string, i: number) => (
                      <li key={i}>{pt}</li>
                    ))}
                  </ul>
                </div>
              )}

              {scriptData.summary && (
                <div className="p-5 bg-academic-paper border border-academic-border rounded-lg space-y-2">
                  <h4 className="text-xs font-mono uppercase tracking-wider text-academic-ink font-bold">
                    Chapter Summary
                  </h4>
                  <p className="text-xs text-academic-graphite leading-relaxed">{scriptData.summary}</p>
                </div>
              )}

              {Array.isArray(scriptData.references) && scriptData.references.length > 0 && (
                <div className="p-5 bg-academic-paper border border-academic-border rounded-lg space-y-2">
                  <h4 className="text-xs font-mono uppercase tracking-wider text-academic-muted font-bold">
                    Academic References
                  </h4>
                  <ol className="list-decimal pl-4 space-y-1 text-[11px] text-academic-graphite">
                    {scriptData.references.map((r: string, i: number) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ol>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 4: QUIZ ASSESSMENT WITH NAVIGATOR, TIMER, AUTOSAVE & REMEDIATION */}
      {activeTab === 'quiz' && (
        <div className="space-y-6">
          {!quiz ? (
            <div className="p-8 bg-academic-paper border border-academic-border rounded-lg text-center text-sm text-academic-graphite">
              No assessment quiz has been published for this chapter yet.
            </div>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
              {/* Main Quiz Area */}
              <div className="lg:col-span-8 space-y-5">
                <div className="p-5 bg-academic-paper border border-academic-border rounded-lg flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h3 className="font-editorial text-xl font-bold text-academic-ink">{quiz.title}</h3>
                    <p className="text-xs font-mono text-academic-muted mt-0.5">
                      Pass Mark: {quiz.pass_percentage}% • {totalQCount} Questions • Draft Autosaved Locally
                    </p>
                  </div>
                  {!quizResult && (
                    <div
                      className={`px-3 py-1.5 rounded font-mono text-xs font-bold border ${
                        remainingSeconds < 120
                          ? 'bg-red-50 text-red-700 border-red-200 animate-pulse'
                          : 'bg-academic-ivory text-academic-forest border-academic-border'
                      }`}
                    >
                      Time Left: {formatClock(remainingSeconds)}
                    </div>
                  )}
                </div>

                {/* Results Banner */}
                {quizResult && (
                  <div
                    className={`p-6 rounded-xl border space-y-4 ${
                      quizResult.passed
                        ? 'bg-emerald-50/70 dark:bg-emerald-950/30 border-emerald-200 dark:border-emerald-800'
                        : 'bg-amber-50/80 dark:bg-amber-950/30 border-amber-200 dark:border-amber-800'
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div className="flex items-center gap-2.5">
                        {quizResult.passed ? (
                          <CheckCircle2 className="w-6 h-6 text-emerald-600" />
                        ) : (
                          <AlertCircle className="w-6 h-6 text-academic-orange" />
                        )}
                        <div>
                          <h4 className="font-editorial text-xl font-bold text-academic-ink">
                            Score: {quizResult.score}% ({quizResult.passed ? 'PASSED' : 'NEEDS REVIEW'})
                          </h4>
                          <p className="text-xs text-academic-graphite mt-0.5">{quizResult.feedback_message}</p>
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => {
                          setQuizResult(null);
                          setQuizAnswers({});
                          setRemainingSeconds((quiz.time_limit_minutes || 15) * 60);
                        }}
                        className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-mono bg-academic-paper border border-academic-border hover:border-academic-forest rounded text-academic-ink"
                      >
                        <RotateCcw className="w-3.5 h-3.5" /> Retake Assessment
                      </button>
                    </div>

                    {/* Weak Concepts Remediation Trigger */}
                    {Array.isArray(quizResult.weak_concepts) && quizResult.weak_concepts.length > 0 && (
                      <div className="p-4 rounded-lg bg-academic-paper border border-academic-border space-y-2.5">
                        <div className="flex items-center gap-2 text-xs font-semibold text-academic-orange">
                          <Sparkles className="w-4 h-4" />
                          <span>
                            Weak Concepts Detected (&lt; 50% mastery) — Launch Personalized Adaptive Remediation:
                          </span>
                        </div>
                        <div className="flex flex-wrap gap-2">
                          {quizResult.weak_concepts.map((tag: string) => (
                            <button
                              key={tag}
                              type="button"
                              onClick={() => setRemediationTarget({ concept: tag, sectionId: section.id })}
                              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold transition-colors"
                            >
                              <Sparkles className="w-3.5 h-3.5" /> Remediate: {tag.replace(/_/g, ' ')}
                            </button>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {/* Questions List */}
                <div className="space-y-4">
                  {(quiz.questions || []).map((q: any, idx: number) => {
                    const resRow = quizResult?.question_results?.find((r: any) => r.question_id === q.id);
                    return (
                      <div
                        key={q.id}
                        id={`quiz-q-${idx}`}
                        className="p-5 bg-academic-paper border border-academic-border rounded-lg space-y-3"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2 text-[10px] font-mono text-academic-muted">
                          <span className="uppercase">
                            Q{idx + 1} • {q.question_type.replace('_', ' ')} • {q.difficulty || 'medium'} •{' '}
                            {q.marks || 1} mark{(q.marks || 1) > 1 ? 's' : ''}
                          </span>
                          <span className="px-2 py-0.5 rounded bg-academic-ivory border border-academic-border text-academic-forest">
                            {q.concept_tag || 'core'} • {q.bloom_level}
                          </span>
                        </div>

                        <p className="text-sm font-medium text-academic-ink">{q.question_text}</p>

                        {(q.question_type === 'mcq' || q.question_type === 'true_false') && (
                          <div className="space-y-2">
                            {(q.options || (q.question_type === 'true_false' ? ['True', 'False'] : [])).map(
                              (opt: string, oIdx: number) => {
                                const selected = quizAnswers[q.id] === opt;
                                return (
                                  <label
                                    key={oIdx}
                                    className={`flex items-center gap-2.5 p-2.5 rounded border text-xs cursor-pointer transition-all ${
                                      selected
                                        ? 'bg-academic-forest/10 border-academic-forest text-academic-ink font-medium'
                                        : 'bg-academic-ivory border-academic-borderSubtle text-academic-graphite hover:border-academic-border'
                                    }`}
                                  >
                                    <input
                                      type="radio"
                                      name={`q-${q.id}`}
                                      value={opt}
                                      checked={selected}
                                      disabled={!!quizResult}
                                      onChange={() => setQuizAnswers((prev) => ({ ...prev, [q.id]: opt }))}
                                    />
                                    <span>{opt}</span>
                                  </label>
                                );
                              }
                            )}
                          </div>
                        )}

                        {q.question_type === 'fill_blank' && (
                          <input
                            type="text"
                            disabled={!!quizResult}
                            value={quizAnswers[q.id] || ''}
                            onChange={(e) => setQuizAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))}
                            placeholder="Type the exact missing term or phrase..."
                            className="w-full px-3.5 py-2 bg-academic-ivory border border-academic-border rounded text-sm text-academic-ink"
                          />
                        )}

                        {q.question_type === 'short_answer' && (
                          <textarea
                            rows={3}
                            disabled={!!quizResult}
                            value={quizAnswers[q.id] || ''}
                            onChange={(e) => setQuizAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))}
                            placeholder="Write a concise, rigorous explanation referencing core mechanisms..."
                            className="w-full px-3.5 py-2 bg-academic-ivory border border-academic-border rounded text-sm text-academic-ink"
                          />
                        )}

                        {resRow && (
                          <div
                            className={`p-3.5 rounded-lg border text-xs space-y-1.5 ${
                              resRow.is_correct
                                ? 'bg-emerald-50/60 dark:bg-emerald-950/20 border-emerald-200 dark:border-emerald-800 text-emerald-900 dark:text-emerald-200'
                                : 'bg-red-50/60 dark:bg-red-950/20 border-red-200 dark:border-red-800 text-red-900 dark:text-red-200'
                            }`}
                          >
                            <div className="flex items-center justify-between font-mono font-semibold">
                              <span>{resRow.is_correct ? 'CORRECT' : 'INCORRECT'}</span>
                              <span>+{resRow.marks_awarded ?? resRow.points_awarded} pts</span>
                            </div>
                            {!resRow.is_correct && resRow.correct_answer && (
                              <p>
                                <strong>Expected:</strong> {resRow.correct_answer}
                              </p>
                            )}
                            {resRow.explanation && <p>{resRow.explanation}</p>}
                            {resRow.video_timestamp_sec > 0 && (
                              <button
                                type="button"
                                onClick={() => {
                                  setActiveTab('main_video');
                                  setTimeout(() => handleSeek(resRow.video_timestamp_sec), 250);
                                }}
                                className="text-academic-forest underline font-mono text-[11px]"
                              >
                                Jump to lecture timestamp ({formatClock(resRow.video_timestamp_sec)})
                              </button>
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>

                {!quizResult && (
                  <div className="flex justify-end pt-2">
                    <button
                      type="button"
                      onClick={() => setConfirmSubmit(true)}
                      disabled={submittingQuiz}
                      className="px-6 py-3 bg-academic-forest hover:bg-academic-forestHover text-white text-sm font-semibold rounded-lg shadow-academic-sm"
                    >
                      {submittingQuiz ? 'Evaluating Responses...' : 'Review & Submit Quiz'}
                    </button>
                  </div>
                )}
              </div>

              {/* Right Navigator Card */}
              <div className="lg:col-span-4 space-y-4 sticky top-4">
                <div className="p-5 bg-academic-paper border border-academic-border rounded-lg space-y-4">
                  <div className="flex items-center justify-between">
                    <h4 className="text-xs font-mono uppercase tracking-wider font-bold text-academic-muted">
                      Question Navigator
                    </h4>
                    <span className="text-xs font-mono text-academic-forest font-bold">
                      {answeredCount}/{totalQCount} Answered
                    </span>
                  </div>
                  <div className="grid grid-cols-5 gap-2">
                    {(quiz.questions || []).map((q: any, idx: number) => {
                      const answered = Boolean(quizAnswers[q.id] && quizAnswers[q.id].trim().length > 0);
                      const resRow = quizResult?.question_results?.find((r: any) => r.question_id === q.id);
                      let cls = 'bg-academic-ivory border-academic-border text-academic-graphite';
                      if (resRow) {
                        cls = resRow.is_correct
                          ? 'bg-emerald-600 border-emerald-600 text-white'
                          : 'bg-red-600 border-red-600 text-white';
                      } else if (answered) {
                        cls = 'bg-academic-forest border-academic-forest text-white';
                      }
                      return (
                        <button
                          key={q.id}
                          type="button"
                          onClick={() => document.getElementById(`quiz-q-${idx}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' })}
                          className={`py-2 rounded border text-xs font-mono font-bold transition-all ${cls}`}
                        >
                          {idx + 1}
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Submit Confirmation Dialog */}
          {confirmSubmit && (
            <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
              <div className="bg-academic-paper border border-academic-border rounded-xl max-w-md w-full p-6 space-y-4 shadow-2xl">
                <h4 className="font-editorial text-xl font-bold text-academic-ink">Submit Quiz Assessment?</h4>
                <p className="text-xs text-academic-graphite leading-relaxed">
                  You have answered <strong>{answeredCount}</strong> of <strong>{totalQCount}</strong> questions.
                  {answeredCount < totalQCount &&
                    ' Unanswered questions will receive zero marks. Blank fill-in-the-blank questions do not award credit.'}
                </p>
                <div className="flex justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setConfirmSubmit(false)}
                    className="px-4 py-2 text-xs border border-academic-border rounded text-academic-graphite"
                  >
                    Continue Editing
                  </button>
                  <button
                    type="button"
                    onClick={handleSubmitQuiz}
                    className="px-4 py-2 text-xs font-semibold bg-academic-forest text-white rounded hover:bg-academic-forestHover"
                  >
                    Confirm &amp; Grade Quiz
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 5: PERSISTENT MULTI-TURN COURSE RAG AI TUTOR */}
      {activeTab === 'ask' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          {/* Conversation Sessions Sidebar */}
          <div className="lg:col-span-4 space-y-3 bg-academic-paper border border-academic-border rounded-xl p-4">
            <div className="flex items-center justify-between">
              <h4 className="text-xs font-mono uppercase tracking-wider font-bold text-academic-muted">
                Tutor Sessions ({conversations.length})
              </h4>
              <button
                type="button"
                onClick={handleNewConversation}
                className="inline-flex items-center gap-1 px-2.5 py-1 bg-academic-forest text-white text-[11px] font-semibold rounded hover:bg-academic-forestHover"
              >
                <Plus className="w-3.5 h-3.5" /> New Chat
              </button>
            </div>

            {lessonScope && (
              <div className="p-2.5 rounded bg-academic-ivory border border-academic-border text-[11px] flex items-center justify-between">
                <span className="text-academic-forest truncate">Lesson Focus: {lessonScope}</span>
                <button type="button" onClick={() => setLessonScope('')} className="text-academic-muted hover:text-red-600 ml-2">
                  Clear
                </button>
              </div>
            )}

            <div className="space-y-1.5 max-h-[420px] overflow-y-auto">
              {conversations.length === 0 ? (
                <p className="text-xs text-academic-graphite py-4 text-center">
                  No saved conversations yet. Ask your first question below!
                </p>
              ) : (
                conversations.map((conv) => (
                  <div
                    key={conv.id}
                    className={`flex items-center justify-between gap-2 p-2.5 rounded-lg border text-xs cursor-pointer ${
                      activeConversationId === conv.id
                        ? 'bg-academic-ivory border-academic-forest font-semibold text-academic-ink'
                        : 'bg-academic-paper border-academic-borderSubtle text-academic-graphite hover:border-academic-border'
                    }`}
                    onClick={() => selectConversation(conv.id)}
                  >
                    <span className="truncate flex-1">{conv.title}</span>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleDeleteConversation(conv.id);
                      }}
                      title="Delete conversation"
                      className="text-academic-muted hover:text-red-600 p-1"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Chat Thread Workspace */}
          <div className="lg:col-span-8 bg-academic-paper border border-academic-border rounded-xl flex flex-col h-[600px] overflow-hidden shadow-academic-sm">
            <div className="px-5 py-3 border-b border-academic-border bg-academic-ivory flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-academic-forest" />
                <span className="text-xs font-semibold text-academic-ink">
                  EduAI Course Tutor — Grounded in {course?.title} &gt; Ch {section.section_number}
                </span>
              </div>
              {chatMessages.length > 0 && activeConversationId && (
                <button
                  type="button"
                  onClick={() => handleDeleteConversation(activeConversationId)}
                  className="text-[11px] font-mono text-red-600 hover:underline"
                >
                  Clear Chat
                </button>
              )}
            </div>

            <div className="flex-1 overflow-y-auto p-5 space-y-4">
              {chatMessages.length === 0 ? (
                <div className="py-8 text-center space-y-4">
                  <p className="text-sm font-serif text-academic-graphite max-w-md mx-auto">
                    Ask any conceptual question, request step-by-step worked examples, compare formulas, or ask follow-up clarifications on <strong>{section.title}</strong>.
                  </p>
                  <div className="flex flex-wrap justify-center gap-2">
                    {[
                      `Summarize the key principles in ${section.title}`,
                      `Walk me through a concrete worked example for ${section.title}`,
                      `What are the most common exam mistakes in ${section.title}?`,
                    ].map((q) => (
                      <button
                        key={q}
                        type="button"
                        onClick={() => sendChatMessage(q)}
                        className="px-3 py-1.5 text-xs border border-academic-border bg-academic-ivory hover:border-academic-forest rounded-full text-academic-ink"
                      >
                        {q}
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                chatMessages.map((msg, idx) => (
                  <div
                    key={idx}
                    className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
                  >
                    <div
                      className={`max-w-[88%] min-w-0 overflow-hidden break-words rounded-xl p-4 ${
                        msg.role === 'user'
                          ? 'bg-academic-forest text-white text-sm'
                          : 'bg-academic-ivory border border-academic-border text-academic-ink'
                      }`}
                    >
                      {msg.role === 'user' ? (
                        <p className="whitespace-pre-wrap">{msg.content}</p>
                      ) : (
                        <div className="space-y-3">
                          {msg.error && (
                            <div className="p-2 rounded bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 text-[11px] text-amber-800 dark:text-amber-200">
                              AI Connection Warning: {msg.error}
                            </div>
                          )}
                          <AcademicMarkdown content={msg.content} />

                          <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-academic-borderSubtle text-[10px] font-mono text-academic-muted">
                            <div className="flex flex-wrap gap-1.5">
                              {msg.retrieval_mode && (
                                <span className="px-1.5 py-0.5 rounded bg-academic-paper border border-academic-border">
                                  Retrieval: {msg.retrieval_mode}
                                </span>
                              )}
                              {msg.provider && (
                                <span className="px-1.5 py-0.5 rounded bg-academic-paper border border-academic-border">
                                  Model: {msg.provider}/{msg.model}
                                </span>
                              )}
                            </div>
                            <div className="flex items-center gap-2">
                              <button
                                type="button"
                                onClick={() => {
                                  navigator.clipboard.writeText(msg.content);
                                  setCopiedMsgIdx(idx);
                                  setTimeout(() => setCopiedMsgIdx(null), 1500);
                                }}
                                className="inline-flex items-center gap-1 hover:text-academic-forest"
                              >
                                {copiedMsgIdx === idx ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />}
                                {copiedMsgIdx === idx ? 'Copied' : 'Copy'}
                              </button>
                              {idx === chatMessages.length - 1 && idx > 0 && (
                                <button
                                  type="button"
                                  onClick={() => {
                                    const lastUser = [...chatMessages].reverse().find((m) => m.role === 'user');
                                    if (lastUser) sendChatMessage(lastUser.content);
                                  }}
                                  className="inline-flex items-center gap-1 hover:text-academic-forest"
                                >
                                  <RotateCcw className="w-3 h-3" /> Retry
                                </button>
                              )}
                            </div>
                          </div>

                          {Array.isArray(msg.sources) && msg.sources.length > 0 && (
                            <div className="flex flex-wrap gap-1.5 pt-1">
                              {msg.sources.slice(0, 3).map((src: any, si: number) => (
                                <span
                                  key={si}
                                  className="px-2 py-0.5 rounded bg-academic-paper border border-academic-border text-[10px] font-mono text-academic-forest"
                                >
                                  Source: {src.title || src.type}
                                </span>
                              ))}
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                ))
              )}

              {chatLoading && (
                <div className="text-xs font-mono text-academic-forest animate-pulse">
                  Retrieving course notes &amp; synthesizing academic response...
                </div>
              )}
              <div ref={chatEndRef} />
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                sendChatMessage();
              }}
              className="p-3 border-t border-academic-border bg-academic-ivory flex gap-2"
            >
              <input
                type="text"
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                placeholder="Ask a doubt or follow-up question grounded in this chapter..."
                className="flex-1 px-3.5 py-2 bg-academic-paper border border-academic-border rounded-lg text-sm text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
              />
              <button
                type="submit"
                disabled={chatLoading || !chatInput.trim()}
                className="px-4 py-2 bg-academic-forest hover:bg-academic-forestHover text-white rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 disabled:opacity-50"
              >
                <Send className="w-4 h-4" /> Send
              </button>
            </form>
          </div>
        </div>
      )}

      {/* Adaptive Remediation Modal triggered from Quiz Weak Concepts */}
      {remediationTarget && (
        <AdaptiveRemediationModal
          conceptTag={remediationTarget.concept}
          sectionId={remediationTarget.sectionId}
          onClose={() => setRemediationTarget(null)}
          onJumpToTimestamp={(sec) => {
            setActiveTab('main_video');
            setTimeout(() => handleSeek(sec), 250);
          }}
        />
      )}
    </div>
  );
};
