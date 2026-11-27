import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { api } from '../services/api';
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
  Clock,
  Layers,
  ChevronRight,
  Send,
  RotateCcw
} from 'lucide-react';

export const SectionLearningPortal: React.FC = () => {
  const { courseId, sectionId } = useParams<{ courseId: string; sectionId: string }>();
  const [activeTab, setActiveTab] = useState<'main_video' | 'summary_video' | 'notes' | 'quiz' | 'ask'>('main_video');
  const [course, setCourse] = useState<any>(null);
  const [section, setSection] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  // Video State
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [playbackSpeed, setPlaybackSpeed] = useState<number>(1.0);
  const [watchPercentage, setWatchPercentage] = useState<number>(0);
  const [videoDuration, setVideoDuration] = useState<number>(600);
  const [currentTime, setCurrentTime] = useState<number>(0);
  const [subtitlesEnabled, setSubtitlesEnabled] = useState(true);
  const [mainVideoError, setMainVideoError] = useState(false);
  const [summaryVideoError, setSummaryVideoError] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [progressSavedMsg, setProgressSavedMsg] = useState<string | null>(null);

  const currentTimeRef = useRef(0);
  const durationRef = useRef(600);
  const watchPctRef = useRef(0);

  // Quiz State
  const [quiz, setQuiz] = useState<any>(null);
  const [quizAnswers, setQuizAnswers] = useState<{ [key: string]: string }>({});
  const [quizSubmitted, setQuizSubmitted] = useState(false);
  const [quizResult, setQuizResult] = useState<any>(null);
  const [submittingQuiz, setSubmittingQuiz] = useState(false);

  // Chat / Ask Anything State
  const [chatMessages, setChatMessages] = useState<Array<{ role: 'user' | 'assistant'; content: string; sources?: any[] }>>([
    {
      role: 'assistant',
      content: 'Welcome to the Section Learning Assistant! I am grounded in your official lecture scripts and uploaded course notes. Ask me to clarify theorems, mathematical proofs, or examination questions.'
    }
  ]);
  const [chatInput, setChatInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);

  const navigate = useNavigate();

  // Load existing progress + Course and Section Data
  useEffect(() => {
    const fetchData = async () => {
      if (!courseId || !sectionId) return;
      setMainVideoError(false);
      setSummaryVideoError(false);
      try {
        const [cData, sData, pData] = await Promise.all([
          api.getCourseDetail(courseId),
          api.getSection(sectionId),
          api.getStudentCourseProgress(courseId).catch(() => null),
        ]);
        setCourse(cData);
        setSection(sData);

        const secProg = pData?.sections?.[sectionId];
        if (secProg) {
          const pct = Math.round(secProg.video_watch_percentage || 0);
          setWatchPercentage(pct);
          watchPctRef.current = pct;
          setCurrentTime(secProg.video_watched_seconds || 0);
          currentTimeRef.current = secProg.video_watched_seconds || 0;
          setVideoDuration(secProg.video_duration_seconds || 600);
          durationRef.current = secProg.video_duration_seconds || 600;
        }

        // Fetch Quiz if available
        try {
          const qData = await api.getQuiz(sData.id);
          setQuiz(qData);
        } catch {
          // If section has no quiz
        }
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
    return () => {
      if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, [courseId, sectionId]);

  const syncProgressToServer = async (watchedSec?: number, durSec?: number) => {
    if (!sectionId) return;
    const w = watchedSec ?? currentTimeRef.current;
    const d = durSec ?? (durationRef.current || 600);
    if (w <= 0) return;
    try {
      await api.updateVideoProgress({
        section_id: sectionId,
        watched_seconds: w,
        duration_seconds: d,
      });
    } catch {
      // Silently handle transient progress error
    }
  };

  // Video Progress Tracker
  const handleTimeUpdate = () => {
    if (!videoRef.current) return;
    const curr = videoRef.current.currentTime;
    const dur = videoRef.current.duration || 600;
    currentTimeRef.current = curr;
    durationRef.current = dur;
    setCurrentTime(curr);
    setVideoDuration(dur);
    const pct = Math.min(100, Math.round((curr / dur) * 100));
    if (pct > watchPctRef.current) {
      const crossed80 = watchPctRef.current < 80 && pct >= 80;
      watchPctRef.current = pct;
      setWatchPercentage(pct);
      if (crossed80) {
        syncProgressToServer(curr, dur);
      }
    }
  };

  // Sync Video Progress to Backend every 5s cleanly without resetting on every frame
  useEffect(() => {
    if (!sectionId) return;
    const interval = setInterval(() => {
      if (watchPctRef.current > 0) {
        syncProgressToServer();
      }
    }, 5000);
    return () => {
      clearInterval(interval);
      if (watchPctRef.current > 0) {
        syncProgressToServer();
      }
    };
  }, [sectionId]);

  const handleToggleSpeech = (text: string) => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    if (isSpeaking) {
      window.speechSynthesis.cancel();
      setIsSpeaking(false);
      return;
    }
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.rate = playbackSpeed;
    utter.onend = () => setIsSpeaking(false);
    utter.onerror = () => setIsSpeaking(false);
    setIsSpeaking(true);
    window.speechSynthesis.speak(utter);
  };

  const handleMarkLectureStudied = async () => {
    if (!sectionId) return;
    const dur = durationRef.current || 600;
    const targetWatched = Math.max(currentTimeRef.current, dur * 0.85);
    currentTimeRef.current = targetWatched;
    watchPctRef.current = 85;
    setCurrentTime(targetWatched);
    setWatchPercentage(85);
    await syncProgressToServer(targetWatched, dur);
    setProgressSavedMsg('Lecture engagement recorded (85%). Section video requirement satisfied!');
    setTimeout(() => setProgressSavedMsg(null), 5000);
  };

  const handleSpeedChange = (speed: number) => {
    setPlaybackSpeed(speed);
    if (videoRef.current) {
      videoRef.current.playbackRate = speed;
    }
  };

  // Submit Quiz
  const handleSubmitQuiz = async () => {
    if (!quiz) return;
    setSubmittingQuiz(true);
    try {
      const answersPayload = quiz.questions.map((q: any) => ({
        question_id: q.id,
        student_answer: quizAnswers[q.id] || '',
      }));
      const res = await api.submitQuiz(quiz.id, {
        quiz_id: quiz.id,
        answers: answersPayload,
      });
      setQuizResult(res);
      setQuizSubmitted(true);
    } catch (e) {
      console.error('Quiz submission error:', e);
    } finally {
      setSubmittingQuiz(false);
    }
  };

  // Ask Chat RAG
  const handleSendChat = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!chatInput.trim() || chatLoading) return;

    const userText = chatInput.trim();
    setChatInput('');
    setChatMessages(prev => [...prev, { role: 'user', content: userText }]);
    setChatLoading(true);

    try {
      const history = chatMessages.map(m => ({ role: m.role, content: m.content }));
      const res = await api.askChat({
        course_id: courseId,
        section_id: sectionId,
        message: userText,
        history,
      });

      setChatMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: res.reply,
          sources: res.sources,
        }
      ]);
    } catch (e) {
      setChatMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: 'I apologize, but I encountered an error consulting the course transcripts. Please try again.',
        }
      ]);
    } finally {
      setChatLoading(false);
    }
  };

  if (loading) {
    return <div className="py-12 text-center text-sm text-academic-graphite font-serif">Loading learning environment...</div>;
  }

  const artifacts = section?.artifacts || {};
  const mainVideoUrl = artifacts.main_video?.file_url;
  const summaryVideoUrl = artifacts.summary_video?.file_url;
  const pdfUrl = artifacts.notes_pdf?.file_url;
  const docxUrl = artifacts.notes_docx?.file_url;
  const scriptData = artifacts.script?.content_json || {};

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div>
        <Link to={`/courses/${courseId}`} className="inline-flex items-center gap-2 text-xs text-academic-graphite hover:text-academic-ink mb-3">
          <ArrowLeft className="w-3.5 h-3.5" /> Back to Course Syllabus
        </Link>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-academic-border pb-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-[10px] font-mono uppercase px-2 py-0.5 bg-academic-ivory border border-academic-border rounded font-semibold text-academic-forest">
                Module 0{section?.section_number}
              </span>
              <span className="text-[10px] font-mono text-academic-muted">
                Bloom's: {section?.bloom_level} • Exam Importance: {section?.exam_importance}/10
              </span>
            </div>
            <h1 className="font-editorial text-2xl font-bold text-academic-ink mt-1">
              {section?.title}
            </h1>
          </div>

          <div className="flex items-center gap-3">
            <div className="text-right">
              <span className="text-[10px] font-mono uppercase text-academic-muted block">Video Completion</span>
              <span className={`text-xs font-mono font-bold ${watchPercentage >= 80 ? 'text-academic-forest' : 'text-academic-orange'}`}>
                {watchPercentage}% (Target: 80%)
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* 5 Main Learning Tabs */}
      <div className="flex border-b border-academic-border space-x-6 text-xs font-medium overflow-x-auto">
        <button
          onClick={() => setActiveTab('main_video')}
          className={`pb-3 font-semibold flex items-center gap-2 transition-all whitespace-nowrap ${
            activeTab === 'main_video'
              ? 'text-academic-forest border-b-2 border-academic-forest'
              : 'text-academic-graphite hover:text-academic-ink'
          }`}
        >
          <Video className="w-4 h-4" /> 1. Main Lecture
        </button>

        <button
          onClick={() => setActiveTab('summary_video')}
          className={`pb-3 font-semibold flex items-center gap-2 transition-all whitespace-nowrap ${
            activeTab === 'summary_video'
              ? 'text-academic-forest border-b-2 border-academic-forest'
              : 'text-academic-graphite hover:text-academic-ink'
          }`}
        >
          <Clock className="w-4 h-4 text-academic-orange" /> 2. Summary Video
        </button>

        <button
          onClick={() => setActiveTab('notes')}
          className={`pb-3 font-semibold flex items-center gap-2 transition-all whitespace-nowrap ${
            activeTab === 'notes'
              ? 'text-academic-forest border-b-2 border-academic-forest'
              : 'text-academic-graphite hover:text-academic-ink'
          }`}
        >
          <FileText className="w-4 h-4" /> 3. Smart Notes & Files
        </button>

        <button
          onClick={() => setActiveTab('quiz')}
          className={`pb-3 font-semibold flex items-center gap-2 transition-all whitespace-nowrap ${
            activeTab === 'quiz'
              ? 'text-academic-forest border-b-2 border-academic-forest'
              : 'text-academic-graphite hover:text-academic-ink'
          }`}
        >
          <HelpCircle className="w-4 h-4 text-academic-orange" /> 4. Section Quiz
        </button>

        <button
          onClick={() => setActiveTab('ask')}
          className={`pb-3 font-semibold flex items-center gap-2 transition-all whitespace-nowrap ${
            activeTab === 'ask'
              ? 'text-academic-forest border-b-2 border-academic-forest'
              : 'text-academic-graphite hover:text-academic-ink'
          }`}
        >
          <Sparkles className="w-4 h-4 text-academic-forest" /> 5. Ask Anything (AI RAG)
        </button>
      </div>

      {/* TAB 1: MAIN LECTURE VIDEO */}
      {activeTab === 'main_video' && (
        <div className="space-y-6">
          <div className="bg-academic-paper border border-academic-border rounded-lg overflow-hidden shadow-academic-md">
            {mainVideoUrl && !mainVideoError ? (
              <div className="relative aspect-video bg-black flex items-center justify-center">
                <video
                  ref={videoRef}
                  src={mainVideoUrl}
                  controls
                  onTimeUpdate={handleTimeUpdate}
                  onPlay={() => setIsPlaying(true)}
                  onPause={() => {
                    setIsPlaying(false);
                    syncProgressToServer();
                  }}
                  onError={() => setMainVideoError(true)}
                  className="w-full h-full object-contain"
                >
                  <track
                    kind="subtitles"
                    label="English"
                    srcLang="en"
                    default={subtitlesEnabled}
                    src={mainVideoUrl.replace('.mp4', '_subtitles.vtt')}
                  />
                  Your browser does not support the video tag.
                </video>
              </div>
            ) : (
              <div className="p-8 bg-academic-ivory space-y-5 border-b border-academic-border">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-academic-border">
                  <div>
                    <span className="text-[10px] font-mono uppercase text-academic-orange font-semibold">
                      Interactive Slide & Narration Lecture Mode
                    </span>
                    <h3 className="font-editorial text-2xl font-bold text-academic-ink mt-1">
                      {section?.title}
                    </h3>
                    <p className="text-[11px] text-academic-graphite mt-1">
                      MP4 video encoding requires FFmpeg (run locally or via GPU worker). Use the interactive lecture narration and slide reader below.
                    </p>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <button
                      onClick={() => handleToggleSpeech(scriptData.narration_script || section?.title || '')}
                      className="inline-flex items-center gap-1.5 px-3 py-2 bg-academic-paper border border-academic-border rounded text-xs font-semibold text-academic-ink hover:border-academic-forest transition-all"
                    >
                      <Volume2 className="w-4 h-4 text-academic-forest" />
                      <span>{isSpeaking ? 'Stop Audio' : 'Play Narration'}</span>
                    </button>
                    <button
                      onClick={handleMarkLectureStudied}
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded shadow-academic-sm transition-all"
                    >
                      <CheckCircle2 className="w-4 h-4" />
                      <span>{watchPercentage >= 80 ? 'Lecture Completed (≥80%)' : 'Complete Lecture Study'}</span>
                    </button>
                  </div>
                </div>

                {progressSavedMsg && (
                  <div className="p-3 bg-academic-sage/40 border border-academic-forest text-academic-forest rounded text-xs font-semibold">
                    {progressSavedMsg}
                  </div>
                )}

                <div className="p-5 bg-academic-paper border border-academic-border rounded-lg space-y-3">
                  <span className="text-[10px] font-mono uppercase text-academic-forest font-bold block">
                    Verbatim Lecture Narration
                  </span>
                  <p className="text-sm text-academic-ink font-serif leading-relaxed whitespace-pre-line">
                    {scriptData.narration_script || 'Lecture narration transcript is being prepared.'}
                  </p>
                </div>
              </div>
            )}

            {/* Video Controls & Speed Bar */}
            <div className="p-4 bg-academic-ivory border-t border-academic-border flex flex-wrap items-center justify-between gap-4 text-xs">
              <div className="flex items-center gap-2">
                <span className="font-mono text-academic-graphite text-[11px]">Playback Speed:</span>
                {[0.75, 1.0, 1.25, 1.5, 2.0].map((s) => (
                  <button
                    key={s}
                    onClick={() => handleSpeedChange(s)}
                    className={`px-2 py-1 rounded text-xs font-mono transition-all ${
                      playbackSpeed === s
                        ? 'bg-academic-forest text-white font-bold shadow-academic-sm'
                        : 'bg-academic-paper text-academic-graphite border border-academic-border hover:text-academic-ink'
                    }`}
                  >
                    {s}x
                  </button>
                ))}
              </div>

              <div className="flex items-center gap-3">
                <button
                  onClick={() => setSubtitlesEnabled(!subtitlesEnabled)}
                  className={`px-2.5 py-1 rounded text-xs font-mono border transition-all ${
                    subtitlesEnabled
                      ? 'bg-academic-paper border-academic-forest text-academic-forest font-semibold'
                      : 'bg-academic-paper border-academic-border text-academic-graphite'
                  }`}
                >
                  Subtitles: {subtitlesEnabled ? 'ON' : 'OFF'}
                </button>
                <span className="font-mono text-academic-muted text-[11px]">
                  {Math.floor(currentTime / 60)}:{('0' + Math.floor(currentTime % 60)).slice(-2)} / {Math.floor(videoDuration / 60)}:{('0' + Math.floor(videoDuration % 60)).slice(-2)}
                </span>
              </div>
            </div>
          </div>

          {/* Chapter Outline & Concepts */}
          <div className="p-6 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm">
            <h3 className="font-editorial text-lg font-bold text-academic-ink mb-4">
              Lecture Concepts & Chapter Markers
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {scriptData.concepts?.map((c: any, idx: number) => (
                <div key={idx} className="p-3 bg-academic-ivory border border-academic-borderSubtle rounded text-xs">
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-mono text-[10px] text-academic-forest font-semibold">Concept 0{idx + 1}</span>
                    <span className="font-mono text-[10px] text-academic-muted">Timestamp: {idx * 60}s</span>
                  </div>
                  <h4 className="font-bold text-academic-ink">{c.title}</h4>
                  <p className="text-academic-graphite mt-1 text-[11px] leading-relaxed">{c.definition}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: SUMMARY VIDEO */}
      {activeTab === 'summary_video' && (
        <div className="space-y-6">
          <div className="bg-academic-paper border border-academic-border rounded-lg overflow-hidden shadow-academic-md">
            {summaryVideoUrl && !summaryVideoError ? (
              <div className="relative aspect-video bg-black flex items-center justify-center">
                <video
                  src={summaryVideoUrl}
                  controls
                  onError={() => setSummaryVideoError(true)}
                  className="w-full h-full object-contain"
                >
                  Your browser does not support the video tag.
                </video>
              </div>
            ) : (
              <div className="p-8 bg-academic-ivory space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Clock className="w-5 h-5 text-academic-orange" />
                    <h3 className="font-editorial text-xl font-bold text-academic-ink">
                      Executive Recap & Chapter Cards
                    </h3>
                  </div>
                  <button
                    onClick={() => handleToggleSpeech(scriptData.summary || section?.title || '')}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-academic-paper border border-academic-border rounded text-xs font-semibold text-academic-ink hover:border-academic-forest"
                  >
                    <Volume2 className="w-3.5 h-3.5 text-academic-orange" />
                    <span>{isSpeaking ? 'Stop Recap Audio' : 'Listen to Recap'}</span>
                  </button>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  {(scriptData.learning_objectives || ['Core Principles', 'Mathematical Formulations', 'Exam Applications']).slice(0, 3).map((obj: string, i: number) => (
                    <div key={i} className="p-4 bg-academic-paper border border-academic-border rounded text-xs">
                      <span className="text-[10px] font-mono text-academic-orange font-bold uppercase block mb-1">
                        Key Takeaway 0{i + 1}
                      </span>
                      <p className="font-medium text-academic-ink leading-relaxed">{obj}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="p-6 bg-academic-paper border border-academic-border rounded-lg">
            <h3 className="font-editorial text-lg font-bold text-academic-ink mb-2">
              Key Takeaway Summary
            </h3>
            <p className="text-xs text-academic-graphite leading-relaxed whitespace-pre-line font-serif">
              {scriptData.summary || 'Summary recap of theoretical foundations and practical applications.'}
            </p>
          </div>
        </div>
      )}

      {/* TAB 3: SMART NOTES (PDF PREVIEW & DOCX DOWNLOAD) */}
      {activeTab === 'notes' && (
        <div className="space-y-6">
          <div className="p-4 bg-academic-paper border border-academic-border rounded-lg flex flex-wrap items-center justify-between gap-4">
            <div>
              <h3 className="font-editorial text-lg font-bold text-academic-ink">
                Verified Academic Notes (ReportLab & python-docx)
              </h3>
              <p className="text-xs text-academic-graphite mt-0.5">
                Formatted with university typography, headers, footers, definitions, formulas, and revision checklist.
              </p>
            </div>

            <div className="flex items-center gap-3">
              {pdfUrl && (
                <a
                  href={pdfUrl}
                  download
                  className="inline-flex items-center gap-1.5 px-3 py-2 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded shadow-academic-sm transition-all"
                >
                  <Download className="w-3.5 h-3.5" /> Download PDF Notes
                </a>
              )}
              {docxUrl && (
                <a
                  href={docxUrl}
                  download
                  className="inline-flex items-center gap-1.5 px-3 py-2 bg-academic-paper border border-academic-border text-academic-ink text-xs font-semibold rounded shadow-academic-sm hover:border-academic-forest transition-all"
                >
                  <Download className="w-3.5 h-3.5 text-academic-orange" /> Download DOCX Notes
                </a>
              )}
            </div>
          </div>

          {/* Structured Editorial Smart Notes Reader */}
          <div className="p-6 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm space-y-5">
            <div>
              <span className="text-[10px] font-mono uppercase text-academic-forest font-bold">
                Structured Academic Study Guide
              </span>
              <h4 className="font-editorial text-xl font-bold text-academic-ink mt-1">
                {section?.title}
              </h4>
            </div>

            {scriptData.learning_objectives && (
              <div className="space-y-1.5">
                <h5 className="text-xs font-mono uppercase font-bold text-academic-ink">Learning Objectives</h5>
                <ul className="list-disc pl-5 text-xs text-academic-graphite space-y-1">
                  {scriptData.learning_objectives.map((obj: string, i: number) => (
                    <li key={i}>{obj}</li>
                  ))}
                </ul>
              </div>
            )}

            {scriptData.concepts && scriptData.concepts.map((c: any, idx: number) => (
              <div key={idx} className="p-4 bg-academic-ivory border border-academic-borderSubtle rounded space-y-2 text-xs">
                <h5 className="font-editorial text-base font-bold text-academic-forest">{c.title}</h5>
                <p className="text-academic-ink"><strong>Definition:</strong> {c.definition}</p>
                <p className="text-academic-graphite leading-relaxed">{c.explanation}</p>
                {c.formula && (
                  <pre className="p-2.5 bg-academic-paper border border-academic-border rounded font-mono text-[11px] text-academic-orange overflow-x-auto">
                    {c.formula}
                  </pre>
                )}
                {c.code_example && (
                  <pre className="p-2.5 bg-academic-paper border border-academic-border rounded font-mono text-[11px] text-academic-ink overflow-x-auto">
                    {c.code_example}
                  </pre>
                )}
                {c.practical_example && (
                  <p className="text-[11px] text-academic-muted"><strong>Application:</strong> {c.practical_example}</p>
                )}
              </div>
            ))}
          </div>

          {/* In-Browser PDF Preview */}
          <div className="bg-academic-paper border border-academic-border rounded-lg overflow-hidden h-[650px] shadow-academic-sm">
            {pdfUrl ? (
              <iframe
                src={`${pdfUrl}?inline=true#toolbar=0`}
                title="Smart Notes PDF Preview"
                className="w-full h-full border-none"
              />
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-academic-graphite">
                PDF notes preview unavailable.
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 4: SECTION QUIZ */}
      {activeTab === 'quiz' && (
        <div className="space-y-6 max-w-3xl mx-auto">
          <div className="p-4 bg-academic-paper border border-academic-border rounded-lg flex items-center justify-between">
            <div>
              <h3 className="font-editorial text-xl font-bold text-academic-ink">
                Section Diagnostic Assessment
              </h3>
              <p className="text-xs text-academic-graphite mt-0.5">
                Passing requirement: 70% • Spans MCQ, True/False, Fill in blanks, and Short Answer.
              </p>
            </div>
            {quizSubmitted && (
              <button
                onClick={() => {
                  setQuizSubmitted(false);
                  setQuizResult(null);
                  setQuizAnswers({});
                }}
                className="inline-flex items-center gap-1 px-3 py-1.5 bg-academic-ivory border border-academic-border rounded text-xs text-academic-ink hover:text-academic-forest"
              >
                <RotateCcw className="w-3.5 h-3.5" /> Retry Quiz
              </button>
            )}
          </div>

          {/* Results Screen if submitted */}
          {quizSubmitted && quizResult && (
            <div className={`p-6 border rounded-lg shadow-academic-md space-y-4 ${quizResult.passed ? 'bg-academic-sage/30 border-academic-forest' : 'bg-red-50/60 dark:bg-red-950/20 border-red-300 dark:border-red-800'}`}>
              <div className="flex items-center gap-3">
                {quizResult.passed ? (
                  <CheckCircle2 className="w-8 h-8 text-academic-forest" />
                ) : (
                  <AlertCircle className="w-8 h-8 text-red-600" />
                )}
                <div>
                  <h4 className="font-editorial text-xl font-bold text-academic-ink">
                    Assessment {quizResult.passed ? 'Passed!' : 'Not Passed'}
                  </h4>
                  <p className="text-xs text-academic-graphite font-mono">
                    Your Score: {quizResult.score}% (Pass threshold: {quiz?.pass_percentage || 70}%)
                  </p>
                </div>
              </div>

              <p className="text-xs text-academic-ink leading-relaxed">{quizResult.feedback_message}</p>

              {quizResult.unlocked_next_section && (
                <div className="p-3 bg-academic-paper border border-academic-forest rounded text-xs text-academic-forest font-semibold flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4" /> Next Course Module Unlocked!
                </div>
              )}
            </div>
          )}

          {/* Questions List */}
          <div className="space-y-4">
            {quiz?.questions?.map((q: any, idx: number) => {
              const resultInfo = quizResult?.question_results?.find((r: any) => r.question_id === q.id);

              return (
                <div
                  key={q.id}
                  className={`p-5 bg-academic-paper border rounded-lg shadow-academic-sm ${
                    resultInfo ? (resultInfo.is_correct ? 'border-academic-forest' : 'border-red-300 dark:border-red-800') : 'border-academic-border'
                  }`}
                >
                  <div className="flex items-center justify-between text-[11px] font-mono text-academic-muted mb-2">
                    <span className="uppercase font-semibold text-academic-forest">
                      Question 0{idx + 1} • {q.question_type.toUpperCase()}
                    </span>
                    <span>Bloom's: {q.bloom_level} • Importance: {q.exam_importance}/10</span>
                  </div>

                  <p className="text-sm font-semibold text-academic-ink mb-4">
                    {q.question_text}
                  </p>

                  {/* MCQ & True/False Options */}
                  {(q.question_type === 'mcq' || q.question_type === 'true_false') && (
                    <div className="space-y-2">
                      {q.options?.map((opt: string) => (
                        <label
                          key={opt}
                          className={`flex items-center gap-3 p-2.5 rounded-md border text-xs cursor-pointer transition-colors ${
                            quizAnswers[q.id] === opt
                              ? 'bg-academic-ivory border-academic-forest text-academic-forest font-semibold'
                              : 'bg-academic-paper border-academic-borderSubtle text-academic-ink hover:bg-academic-ivory/50'
                          }`}
                        >
                          <input
                            type="radio"
                            name={`q_${q.id}`}
                            value={opt}
                            disabled={quizSubmitted}
                            checked={quizAnswers[q.id] === opt}
                            onChange={() => setQuizAnswers({ ...quizAnswers, [q.id]: opt })}
                            className="accent-academic-forest"
                          />
                          <span>{opt}</span>
                        </label>
                      ))}
                    </div>
                  )}

                  {/* Fill in the blanks */}
                  {q.question_type === 'fill_blank' && (
                    <input
                      type="text"
                      disabled={quizSubmitted}
                      value={quizAnswers[q.id] || ''}
                      onChange={(e) => setQuizAnswers({ ...quizAnswers, [q.id]: e.target.value })}
                      placeholder="Type your answer here..."
                      className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-xs text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
                    />
                  )}

                  {/* Short Answer */}
                  {q.question_type === 'short_answer' && (
                    <textarea
                      rows={4}
                      disabled={quizSubmitted}
                      value={quizAnswers[q.id] || ''}
                      onChange={(e) => setQuizAnswers({ ...quizAnswers, [q.id]: e.target.value })}
                      placeholder="Provide a thorough, mathematically and conceptually rigorous explanation..."
                      className="w-full px-3 py-2 bg-academic-ivory border border-academic-border rounded text-xs text-academic-ink font-serif focus:outline-none focus:ring-1 focus:ring-academic-forest"
                    />
                  )}

                  {/* Post-submission Review details */}
                  {resultInfo && (
                    <div className="mt-4 pt-3 border-t border-academic-borderSubtle text-xs space-y-1">
                      <p className={`font-semibold ${resultInfo.is_correct ? 'text-academic-forest' : 'text-red-600'}`}>
                        {resultInfo.is_correct ? '✓ Correct Response' : '✗ Incorrect Response'} ({resultInfo.points_awarded} pts)
                      </p>
                      <p className="text-academic-graphite text-[11px] leading-relaxed">
                        <strong>Explanation:</strong> {resultInfo.explanation}
                      </p>
                      {resultInfo.correct_answer && (
                        <p className="text-[11px] text-academic-muted font-mono">
                          Official Key: {resultInfo.correct_answer}
                        </p>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {!quizSubmitted && (
            <div className="flex justify-end pt-4">
              <button
                onClick={handleSubmitQuiz}
                disabled={submittingQuiz || !quiz?.questions?.length}
                className="px-6 py-2.5 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded shadow-academic-sm disabled:opacity-50 transition-all"
              >
                {submittingQuiz ? 'Evaluating Academic Responses...' : 'Submit Assessment Answers'}
              </button>
            </div>
          )}
        </div>
      )}

      {/* TAB 5: ASK ANYTHING (AI RAG LEARNING ASSISTANT) */}
      {activeTab === 'ask' && (
        <div className="bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm overflow-hidden flex flex-col h-[650px] max-w-4xl mx-auto">
          <div className="p-4 px-6 border-b border-academic-border bg-academic-ivory flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-academic-forest" />
              <div>
                <h3 className="font-editorial text-sm font-bold text-academic-ink">
                  Ask Anything — Course Tutor (RAG Grounded)
                </h3>
                <p className="text-[10px] text-academic-graphite font-mono">
                  Grounded in section lectures & reference documents • Cites course materials
                </p>
              </div>
            </div>
          </div>

          <div className="flex-1 p-6 overflow-y-auto space-y-4">
            {chatMessages.map((m, idx) => (
              <div
                key={idx}
                className={`flex gap-3 text-xs leading-relaxed ${
                  m.role === 'user' ? 'justify-end' : 'justify-start'
                }`}
              >
                {m.role === 'assistant' && (
                  <div className="w-7 h-7 rounded bg-academic-forest text-white font-editorial font-bold flex items-center justify-center shrink-0 text-xs">
                    E
                  </div>
                )}
                <div
                  className={`p-4 rounded-lg max-w-2xl whitespace-pre-line ${
                    m.role === 'user'
                      ? 'bg-academic-forest text-white shadow-academic-sm'
                      : 'bg-academic-ivory border border-academic-border text-academic-ink font-serif'
                  }`}
                >
                  {m.content}

                  {m.sources && m.sources.length > 0 && (
                    <div className="mt-3 pt-2 border-t border-academic-borderSubtle text-[10px] font-mono text-academic-muted space-y-1">
                      <span className="font-bold uppercase text-academic-forest block">Academic Citations:</span>
                      {m.sources.map((s: any, sIdx: number) => (
                        <div key={sIdx} className="truncate">
                          • {s.source} {s.preview ? `— "${s.preview.slice(0, 60)}..."` : ''}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
            {chatLoading && (
              <div className="flex gap-3 text-xs text-academic-graphite italic">
                <div className="w-7 h-7 rounded bg-academic-forest text-white font-editorial font-bold flex items-center justify-center shrink-0 text-xs">
                  E
                </div>
                <div className="p-3 bg-academic-ivory border border-academic-border rounded-lg">
                  Searching section transcripts and reference notes...
                </div>
              </div>
            )}
          </div>

          <form onSubmit={handleSendChat} className="p-4 bg-academic-ivory border-t border-academic-border flex gap-3">
            <input
              type="text"
              value={chatInput}
              onChange={(e) => setChatInput(e.target.value)}
              placeholder="Ask a clarifying question about this lecture or formula..."
              className="flex-1 px-3 py-2 bg-academic-paper border border-academic-border rounded-md text-xs text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
            />
            <button
              type="submit"
              disabled={chatLoading || !chatInput.trim()}
              className="px-4 py-2 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded-md shadow-academic-sm disabled:opacity-50 transition-all flex items-center gap-1.5"
            >
              <span>Ask</span>
              <Send className="w-3.5 h-3.5" />
            </button>
          </form>
        </div>
      )}
    </div>
  );
};
