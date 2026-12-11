import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { api, resolveApiUrl } from '../services/api';
import { ShieldCheck, XCircle, Download, ArrowLeft, Award, CheckCircle } from 'lucide-react';

export const VerifyCertificatePage: React.FC = () => {
  const { code: urlCode } = useParams<{ code?: string }>();
  const [code, setCode] = useState(urlCode === 'demo' ? 'EDU-DEMO-2026' : (urlCode || 'EDU-DEMO-2026'));
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any | null>(null);

  const handleVerify = async (codeToVerify: string) => {
    if (!codeToVerify.trim()) return;
    setLoading(true);
    try {
      const res = await api.verifyCertificate(codeToVerify.trim());
      setResult(res);
    } catch {
      setResult({ valid: false, message: 'Verification lookup failed' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (code) {
      handleVerify(code);
    }
  }, []);

  return (
    <div className="min-h-screen bg-academic-ivory py-12 px-4 sm:px-6 lg:px-8 transition-colors">
      <div className="max-w-2xl mx-auto">
        <Link to="/login" className="inline-flex items-center gap-2 text-xs text-academic-graphite hover:text-academic-ink mb-6">
          <ArrowLeft className="w-3.5 h-3.5" /> Back to EduAI Portal
        </Link>

        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded bg-academic-forest text-white font-editorial text-2xl font-bold mb-3 shadow-academic-md">
            E
          </div>
          <h1 className="font-editorial text-3xl font-bold text-academic-ink">
            Official Credential Verification
          </h1>
          <p className="mt-1 text-sm text-academic-graphite font-serif italic">
            EduAI University Registry of Conferred Degrees & Certificates
          </p>
        </div>

        <div className="bg-academic-paper p-6 border border-academic-border rounded-lg shadow-academic-md mb-8">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleVerify(code);
            }}
            className="flex gap-3"
          >
            <input
              type="text"
              value={code}
              onChange={(e) => setCode(e.target.value)}
              placeholder="e.g. EDU-DEMO-2026"
              className="flex-1 px-3 py-2 bg-academic-ivory border border-academic-border rounded-md text-sm font-mono text-academic-ink focus:outline-none focus:ring-1 focus:ring-academic-forest"
            />
            <button
              type="submit"
              disabled={loading}
              className="px-5 py-2 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded-md shadow-academic-sm transition-all"
            >
              {loading ? 'Verifying...' : 'Verify Credential'}
            </button>
          </form>
        </div>

        {result && (
          <div className={`p-8 bg-academic-paper border rounded-lg shadow-academic-lg ${result.valid ? 'border-academic-forest' : 'border-red-300'}`}>
            {result.valid ? (
              <div className="space-y-6">
                <div className="flex items-center gap-3 pb-4 border-b border-academic-border">
                  <ShieldCheck className="w-8 h-8 text-academic-forest" />
                  <div>
                    <h2 className="font-editorial text-xl font-bold text-academic-ink">
                      Authentic Credential Verified
                    </h2>
                    <p className="text-xs text-academic-graphite font-mono">
                      Identifier: {result.certificate_code}
                    </p>
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                  <div className="p-3 bg-academic-ivory rounded border border-academic-borderSubtle">
                    <span className="text-[10px] font-mono uppercase text-academic-muted">Awarded Scholar</span>
                    <p className="font-bold text-academic-ink text-sm mt-0.5">{result.student_name}</p>
                  </div>

                  <div className="p-3 bg-academic-ivory rounded border border-academic-borderSubtle">
                    <span className="text-[10px] font-mono uppercase text-academic-muted">Issuing Institution</span>
                    <p className="font-bold text-academic-ink text-sm mt-0.5">{result.institution_name}</p>
                  </div>

                  <div className="p-3 bg-academic-ivory rounded border border-academic-borderSubtle sm:col-span-2">
                    <span className="text-[10px] font-mono uppercase text-academic-muted">Accredited Course</span>
                    <p className="font-bold text-academic-forest text-sm mt-0.5">{result.course_title}</p>
                  </div>

                  <div className="p-3 bg-academic-ivory rounded border border-academic-borderSubtle">
                    <span className="text-[10px] font-mono uppercase text-academic-muted">Conferral Date</span>
                    <p className="font-medium text-academic-ink mt-0.5">
                      {new Date(result.issued_at).toLocaleDateString(undefined, { dateStyle: 'long' })}
                    </p>
                  </div>

                  <div className="p-3 bg-academic-ivory rounded border border-academic-borderSubtle">
                    <span className="text-[10px] font-mono uppercase text-academic-muted">Accreditation Status</span>
                    <p className="font-medium text-academic-forest flex items-center gap-1 mt-0.5">
                      <CheckCircle className="w-3.5 h-3.5" /> {result.verification_status}
                    </p>
                  </div>
                </div>

                <div className="pt-4 flex justify-end">
                  <a
                    href={resolveApiUrl(`/api/v1/certificates/download/${result.certificate_code}`)}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-2 px-4 py-2 bg-academic-forest text-white text-xs font-semibold rounded-md shadow-academic-sm hover:bg-academic-forestHover transition-all"
                  >
                    <Download className="w-4 h-4" /> Download Official PDF Diploma
                  </a>
                </div>
              </div>
            ) : (
              <div className="text-center py-6 space-y-3">
                <XCircle className="w-10 h-10 text-red-500 mx-auto" />
                <h3 className="font-editorial text-lg font-bold text-academic-ink">
                  Credential Not Found
                </h3>
                <p className="text-xs text-academic-graphite max-w-md mx-auto">
                  {result.message || 'No record matches this identifier in the EduAI central academic registry.'}
                </p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
