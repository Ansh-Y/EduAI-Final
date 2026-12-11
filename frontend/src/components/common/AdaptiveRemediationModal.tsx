import React, { useState, useEffect } from 'react';
import { api } from '../../services/api';
import { X, Sparkles, CheckCircle2, AlertTriangle, RefreshCw, PlayCircle } from 'lucide-react';
import { AcademicMarkdown } from './AcademicMarkdown';

interface Props {
  conceptTag: string;
  sectionId: string;
  onClose: () => void;
  onJumpToTimestamp?: (sec: number) => void;
  onCompleted?: () => void;
}

export const AdaptiveRemediationModal: React.FC<Props> = ({
  conceptTag,
  sectionId,
  onClose,
  onJumpToTimestamp,
  onCompleted,
}) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<any>(null);
  const [selectedAnswers, setSelectedAnswers] = useState<string[]>(['', '', '']);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<any>(null);

  const loadRemediation = async (forceRefresh = false) => {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await api.getAdaptiveRecommendation(sectionId || 'sec-default', conceptTag, forceRefresh);
      setData(res);
      setSelectedAnswers(new Array((res.mini_quiz || []).length || 3).fill(''));
    } catch (e: any) {
      setError(e.message || 'Unable to generate personalized remediation right now.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRemediation(false);
  }, [conceptTag, sectionId]);

  const handleSubmitMiniQuiz = async () => {
    if (!data?.id) return;
    setSubmitting(true);
    try {
      const res = await api.submitMiniQuiz({
        history_id: data.id,
        answers: selectedAnswers,
      });
      setResult(res);
      if (onCompleted) onCompleted();
    } catch (e: any) {
      setError(e.message || 'Failed to submit remediation check.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/55 flex items-center justify-center p-4">
      <div className="bg-academic-paper border border-academic-border rounded-xl max-w-2xl w-full max-h-[90vh] flex flex-col shadow-2xl overflow-hidden">
        <div className="flex items-center justify-between px-6 py-4 border-b border-academic-border bg-academic-ivory">
          <div className="flex items-center gap-2.5">
            <Sparkles className="w-5 h-5 text-academic-forest" />
            <div>
              <span className="text-[10px] font-mono uppercase tracking-wider text-academic-orange font-semibold block">
                Adaptive Concept Remediation
              </span>
              <h3 className="font-editorial text-lg font-bold text-academic-ink">
                Concept Recovery: {conceptTag.replace(/_/g, ' ')}
              </h3>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => loadRemediation(true)}
              disabled={loading}
              title="Regenerate fresh explanation & check"
              className="inline-flex items-center gap-1 px-2.5 py-1 text-[11px] font-mono border border-academic-border rounded hover:border-academic-forest text-academic-graphite"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} /> Refresh
            </button>
            <button
              type="button"
              onClick={onClose}
              className="p-1.5 rounded hover:bg-academic-border/40 text-academic-graphite"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        <div className="p-6 overflow-y-auto space-y-5">
          {loading ? (
            <div className="py-10 text-center space-y-2">
              <div className="inline-block w-6 h-6 border-2 border-academic-forest border-t-transparent rounded-full animate-spin" />
              <p className="text-xs font-mono text-academic-graphite">
                Synthesizing targeted micro-lesson & diagnostic check...
              </p>
            </div>
          ) : error ? (
            <div className="p-4 rounded-lg bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 text-xs text-red-700 dark:text-red-300 space-y-2">
              <p className="font-semibold flex items-center gap-1.5">
                <AlertTriangle className="w-4 h-4" /> Remediation Error
              </p>
              <p>{error}</p>
            </div>
          ) : data ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 rounded-lg bg-academic-ivory border border-academic-border text-xs font-mono">
                <span>
                  Baseline Concept Accuracy:{' '}
                  <strong className="text-academic-orange">{data.initial_score}%</strong>
                </span>
                {onJumpToTimestamp && Number(data.video_timestamp_sec) > 0 && (
                  <button
                    type="button"
                    onClick={() => {
                      onJumpToTimestamp(Number(data.video_timestamp_sec));
                      onClose();
                    }}
                    className="inline-flex items-center gap-1 text-academic-forest hover:underline font-semibold"
                  >
                    <PlayCircle className="w-3.5 h-3.5" /> Rewatch Topic Segment ({Math.floor(data.video_timestamp_sec / 60)}:
                    {String(data.video_timestamp_sec % 60).padStart(2, '0')})
                  </button>
                )}
              </div>

              <div className="space-y-2">
                <h4 className="text-xs font-mono uppercase tracking-wider text-academic-forest font-semibold">
                  Focused Micro-Lesson
                </h4>
                <div className="p-4 rounded-lg bg-academic-ivory border border-academic-borderSubtle">
                  <AcademicMarkdown content={data.micro_lesson} />
                </div>
              </div>

              {data.revision_note && (
                <div className="space-y-2">
                  <h4 className="text-xs font-mono uppercase tracking-wider text-academic-orange font-semibold">
                    Quick Revision Cheat Sheet
                  </h4>
                  <div className="p-4 rounded-lg bg-amber-50/70 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-800">
                    <AcademicMarkdown content={data.revision_note} />
                  </div>
                </div>
              )}

              {/* Diagnostic Mini-Quiz */}
              <div className="space-y-3 pt-2 border-t border-academic-border">
                <h4 className="text-xs font-mono uppercase tracking-wider text-academic-ink font-semibold">
                  Mastery Verification Check ({(data.mini_quiz || []).length} Questions)
                </h4>

                {(data.mini_quiz || []).map((q: any, idx: number) => (
                  <div
                    key={idx}
                    className="p-4 rounded-lg bg-academic-ivory border border-academic-border space-y-2.5"
                  >
                    <p className="text-sm font-medium text-academic-ink">
                      {idx + 1}. {q.question}
                    </p>
                    <div className="space-y-1.5">
                      {(q.options || []).map((opt: string, oIdx: number) => {
                        const checked = selectedAnswers[idx] === opt;
                        return (
                          <label
                            key={oIdx}
                            className={`flex items-center gap-2.5 p-2 rounded border text-xs cursor-pointer transition-colors ${
                              checked
                                ? 'bg-academic-forest/10 border-academic-forest text-academic-ink font-medium'
                                : 'bg-academic-paper border-academic-borderSubtle text-academic-graphite hover:border-academic-border'
                            }`}
                          >
                            <input
                              type="radio"
                              name={`mq-${idx}`}
                              value={opt}
                              checked={checked}
                              disabled={!!result}
                              onChange={() => {
                                const copy = [...selectedAnswers];
                                copy[idx] = opt;
                                setSelectedAnswers(copy);
                              }}
                            />
                            <span>{opt}</span>
                          </label>
                        );
                      })}
                    </div>
                  </div>
                ))}

                {result ? (
                  <div className="p-4 rounded-lg bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800 space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-sm text-emerald-800 dark:text-emerald-200 flex items-center gap-1.5">
                        <CheckCircle2 className="w-4 h-4" /> {result.status}
                      </span>
                      <span className="font-mono text-sm font-bold text-academic-forest">
                        Post-Revision: {result.post_revision_score}% ({result.improvement_percentage >= 0 ? '+' : ''}
                        {result.improvement_percentage}%)
                      </span>
                    </div>
                    {(result.question_breakdown || []).map((qb: any, bi: number) => (
                      <div key={bi} className="text-xs text-academic-graphite">
                        Q{bi + 1}: {qb.is_correct ? 'Correct' : `Incorrect (Expected: ${qb.correct_answer})`}
                      </div>
                    ))}
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={handleSubmitMiniQuiz}
                    disabled={submitting || selectedAnswers.some((a) => !a)}
                    className="w-full py-2.5 px-4 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded-md transition-colors disabled:opacity-50"
                  >
                    {submitting ? 'Verifying Mastery...' : 'Submit Mastery Verification Check'}
                  </button>
                )}
              </div>
            </>
          ) : null}
        </div>
      </div>
    </div>
  );
};
