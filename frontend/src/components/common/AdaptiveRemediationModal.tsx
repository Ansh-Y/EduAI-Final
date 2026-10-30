import React, { useState, useEffect } from 'react';
import { api } from '../../services/api';
import { X, Sparkles, CheckCircle2, AlertTriangle, ArrowRight } from 'lucide-react';

interface Props {
  conceptTag: string;
  sectionId: string;
  onClose: () => void;
}

export const AdaptiveRemediationModal: React.FC<Props> = ({ conceptTag, sectionId, onClose }) => {
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<any>(null);
  const [selectedAnswers, setSelectedAnswers] = useState<string[]>(['', '', '']);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<any>(null);

  useEffect(() => {
    const fetchRemediation = async () => {
      try {
        const res = await api.getAdaptiveRecommendation(sectionId || 'sec-default', conceptTag);
        setData(res);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchRemediation();
  }, [conceptTag, sectionId]);

  const handleSubmitMiniQuiz = async () => {
    setSubmitting(true);
    try {
      const res = await api.submitMiniQuiz({
        history_id: data.id,
        answers: selectedAnswers,
      });
      setResult(res);
    } catch (e) {
      console.error(e);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
      <div className="bg-academic-paper border border-academic-border rounded-lg shadow-academic-lg max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="p-4 px-6 border-b border-academic-border flex items-center justify-between bg-academic-ivory">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-academic-orange" />
            <h3 className="font-editorial text-lg font-bold text-academic-ink">
              Adaptive Remediation: {conceptTag}
            </h3>
          </div>
          <button onClick={onClose} className="p-1 rounded text-academic-graphite hover:text-academic-ink">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 space-y-6">
          {loading ? (
            <p className="text-center py-8 text-xs text-academic-graphite font-serif">
              Synthesizing targeted academic micro-lesson and diagnostic assessment...
            </p>
          ) : data ? (
            <>
              {/* Micro-lesson section */}
              <div>
                <h4 className="text-xs font-mono uppercase font-bold text-academic-forest tracking-wider mb-2">
                  1. Targeted Concept Micro-Lesson
                </h4>
                <div className="p-4 bg-academic-ivory border border-academic-border rounded text-xs text-academic-ink leading-relaxed whitespace-pre-line font-serif">
                  {data.micro_lesson}
                </div>
              </div>

              {/* Revision Notes Cheat Sheet */}
              <div>
                <h4 className="text-xs font-mono uppercase font-bold text-academic-forest tracking-wider mb-2">
                  2. Rapid Revision Cheat Sheet
                </h4>
                <div className="p-4 bg-academic-paper border border-academic-border rounded text-xs text-academic-graphite leading-relaxed whitespace-pre-line">
                  {data.revision_note}
                </div>
              </div>

              {/* 3-Question Mini Quiz */}
              <div>
                <h4 className="text-xs font-mono uppercase font-bold text-academic-forest tracking-wider mb-3">
                  3. Diagnostic Post-Revision Assessment
                </h4>

                {result ? (
                  <div className="p-5 bg-academic-sage/30 border border-academic-forest rounded-lg text-center space-y-3">
                    <CheckCircle2 className="w-8 h-8 text-academic-forest mx-auto" />
                    <h5 className="font-editorial text-base font-bold text-academic-ink">
                      Remediation Assessment Complete
                    </h5>
                    <div className="flex justify-center gap-8 text-xs font-mono">
                      <div>
                        <span className="text-academic-muted block text-[10px]">INITIAL SCORE</span>
                        <span className="font-bold text-red-600">{result.initial_score}%</span>
                      </div>
                      <div>
                        <span className="text-academic-muted block text-[10px]">POST-REVISION</span>
                        <span className="font-bold text-academic-forest">{result.post_revision_score}%</span>
                      </div>
                      <div>
                        <span className="text-academic-muted block text-[10px]">IMPROVEMENT</span>
                        <span className="font-bold text-academic-orange">+{result.improvement_percentage}%</span>
                      </div>
                    </div>
                    <p className="text-xs text-academic-ink font-medium mt-2">{result.status}</p>
                    <button
                      onClick={onClose}
                      className="mt-3 px-4 py-2 bg-academic-forest text-white text-xs font-semibold rounded shadow-academic-sm"
                    >
                      Close & Return to Dashboard
                    </button>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {data.mini_quiz?.map((q: any, idx: number) => (
                      <div key={idx} className="p-3 bg-academic-ivory border border-academic-borderSubtle rounded text-xs">
                        <p className="font-semibold text-academic-ink mb-2">
                          Q{idx + 1}: {q.question_text}
                        </p>
                        <div className="space-y-1.5">
                          {q.options?.map((opt: string) => (
                            <label
                              key={opt}
                              className={`flex items-center gap-2 p-2 rounded cursor-pointer border transition-colors ${
                                selectedAnswers[idx] === opt
                                  ? 'bg-academic-paper border-academic-forest font-medium text-academic-forest'
                                  : 'border-transparent hover:bg-academic-paper text-academic-graphite'
                              }`}
                            >
                              <input
                                type="radio"
                                name={`q_${idx}`}
                                value={opt}
                                checked={selectedAnswers[idx] === opt}
                                onChange={() => {
                                  const updated = [...selectedAnswers];
                                  updated[idx] = opt;
                                  setSelectedAnswers(updated);
                                }}
                                className="accent-academic-forest"
                              />
                              <span>{opt}</span>
                            </label>
                          ))}
                        </div>
                      </div>
                    ))}

                    <div className="flex justify-end pt-2">
                      <button
                        onClick={handleSubmitMiniQuiz}
                        disabled={submitting || selectedAnswers.some(a => !a)}
                        className="inline-flex items-center gap-2 px-4 py-2 bg-academic-forest text-white text-xs font-semibold rounded shadow-academic-sm hover:bg-academic-forestHover disabled:opacity-50 transition-all"
                      >
                        {submitting ? 'Evaluating...' : 'Submit Diagnostic Answers'}
                        <ArrowRight className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </>
          ) : (
            <p className="text-xs text-red-500">Failed to load remediation content.</p>
          )}
        </div>
      </div>
    </div>
  );
};
