import React, { useState, useEffect } from 'react';
import { api, resolveApiUrl } from '../services/api';
import { Award, Download, CheckCircle, ExternalLink } from 'lucide-react';
import { Link } from 'react-router-dom';

export const StudentCertificatesPage: React.FC = () => {
  const [certs, setCerts] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getMyCertificates()
      .then(setCerts)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="py-12 text-center text-sm text-academic-graphite font-serif">Loading accredited credentials...</div>;
  }

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div className="border-b border-academic-border pb-4">
        <span className="text-[10px] font-mono uppercase tracking-widest text-academic-forest font-semibold">
          Conferred Academic Degrees & Honors
        </span>
        <h1 className="font-editorial text-2xl font-bold text-academic-ink mt-1">
          Certificates of Academic Completion
        </h1>
      </div>

      {certs.length === 0 ? (
        <div className="p-12 text-center bg-academic-paper border border-academic-border rounded-lg text-xs text-academic-graphite space-y-2">
          <Award className="w-8 h-8 text-academic-muted mx-auto" />
          <p className="font-semibold text-academic-ink">No certificates earned yet</p>
          <p>Complete all course sections (≥ 80% video watch & passing quizzes) to earn your verified credential.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {certs.map((c) => (
            <div
              key={c.id}
              className="p-6 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4"
            >
              <div className="flex items-start gap-4">
                <div className="w-10 h-10 rounded bg-academic-forest text-white flex items-center justify-center shrink-0">
                  <Award className="w-6 h-6 text-academic-orange" />
                </div>
                <div>
                  <span className="text-[10px] font-mono uppercase text-academic-forest font-bold">
                    OFFICIALLY ACCREDITED • {c.certificate_code}
                  </span>
                  <h3 className="font-editorial text-lg font-bold text-academic-ink mt-0.5">
                    {c.course_title}
                  </h3>
                  <p className="text-xs text-academic-graphite mt-1">
                    Conferred: {new Date(c.issued_at).toLocaleDateString(undefined, { dateStyle: 'long' })}
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-3 self-end sm:self-auto">
                <Link
                  to={c.verification_url}
                  className="inline-flex items-center gap-1.5 px-3 py-2 bg-academic-ivory border border-academic-border rounded text-xs font-semibold text-academic-ink hover:text-academic-forest transition-colors"
                >
                  <ExternalLink className="w-3.5 h-3.5" /> Verify Authenticity
                </Link>
                <a
                  href={resolveApiUrl(c.download_url)}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 px-4 py-2 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded shadow-academic-sm transition-all"
                >
                  <Download className="w-3.5 h-3.5" /> Download PDF Diploma
                </a>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
