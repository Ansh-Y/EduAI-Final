import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { ShieldCheck, Mic, Camera, CheckCircle2, AlertTriangle } from 'lucide-react';

export const TeacherVoiceProfilePage: React.FC = () => {
  const [profile, setProfile] = useState<any>(null);
  const [consentGiven, setConsentGiven] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const res = await api.getTeacherMediaProfile();
        setProfile(res);
        setConsentGiven(res.consent_given);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchProfile();
  }, []);

  const handleToggleConsent = async (val: boolean) => {
    setSaving(true);
    setStatusMsg(null);
    try {
      const res = await api.updateTeacherConsent(val);
      setConsentGiven(res.consent_given);
      setStatusMsg(val ? 'Consent registered and verified.' : 'Consent revoked. Generated synthetic media will use standard neutral avatars.');
    } catch (e: any) {
      alert(e.message || 'Failed to update consent');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <div className="py-12 text-center text-sm text-academic-graphite font-serif">Loading biometric profile settings...</div>;
  }

  return (
    <div className="space-y-8 max-w-3xl mx-auto">
      <div>
        <span className="text-[10px] font-mono uppercase tracking-widest text-academic-forest font-semibold">
          Biometric Governance & Ethics
        </span>
        <h1 className="font-editorial text-3xl font-bold text-academic-ink mt-1">
          Teacher Voice & Portrait Media Profile
        </h1>
        <p className="text-sm text-academic-graphite mt-1 font-serif italic">
          EduAI enforces strict academic privacy standards. Synthetic voice cloning and talking-head visual avatars require explicit informed consent.
        </p>
      </div>

      {statusMsg && (
        <div className="p-4 bg-academic-sage/40 border border-academic-forest text-academic-forest rounded text-xs font-semibold flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4" /> {statusMsg}
        </div>
      )}

      {/* Informed Consent Panel */}
      <div className="p-6 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm space-y-4">
        <div className="flex items-start gap-3">
          <ShieldCheck className="w-6 h-6 text-academic-forest shrink-0 mt-0.5" />
          <div className="space-y-2">
            <h3 className="font-editorial text-lg font-bold text-academic-ink">
              Ethical AI Consent Authorization
            </h3>
            <p className="text-xs text-academic-graphite leading-relaxed">
              By authorizing consent, you permit the EduAI lecture generation pipeline to synthesize course video narrations matching your vocal timbre and visual likeness strictly for courses authored under your university credentials.
            </p>
            <p className="text-xs text-academic-muted">
              You maintain ownership of your biometric samples and may revoke authorization at any time.
            </p>
          </div>
        </div>

        <div className="pt-4 border-t border-academic-borderSubtle flex items-center justify-between">
          <div>
            <span className="text-xs font-semibold text-academic-ink block">
              Authorization Status: {consentGiven ? 'GRANTED' : 'REVOKED / UNCONFIGURED'}
            </span>
            {profile?.consent_timestamp && (
              <span className="text-[10px] text-academic-muted font-mono">
                Last recorded: {new Date(profile.consent_timestamp).toLocaleString()}
              </span>
            )}
          </div>

          <button
            onClick={() => handleToggleConsent(!consentGiven)}
            disabled={saving}
            className={`px-4 py-2 rounded text-xs font-semibold transition-all ${
              consentGiven
                ? 'bg-red-50 text-red-700 border border-red-200 hover:bg-red-100'
                : 'bg-academic-forest text-white shadow-academic-sm hover:bg-academic-forestHover'
            }`}
          >
            {saving ? 'Updating...' : (consentGiven ? 'Revoke Authorization' : 'Grant Explicit Consent')}
          </button>
        </div>
      </div>

      {/* Voice Sample & Portrait Image Placeholders */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
        <div className="p-5 bg-academic-paper border border-academic-border rounded-lg space-y-3">
          <div className="flex items-center gap-2">
            <Mic className="w-4 h-4 text-academic-forest" />
            <h4 className="font-bold text-academic-ink">Vocal Calibration Sample</h4>
          </div>
          <p className="text-academic-graphite leading-relaxed text-[11px]">
            Upload a 30-second clean reading of academic text to calibrate speech synthesis.
          </p>
          <div className="p-3 bg-academic-ivory border border-academic-borderSubtle rounded text-center text-academic-muted">
            {profile?.voice_sample_url ? 'Custom audio sample loaded' : 'Using default academic neutral narration'}
          </div>
        </div>

        <div className="p-5 bg-academic-paper border border-academic-border rounded-lg space-y-3">
          <div className="flex items-center gap-2">
            <Camera className="w-4 h-4 text-academic-orange" />
            <h4 className="font-bold text-academic-ink">Faculty Portrait Calibration</h4>
          </div>
          <p className="text-academic-graphite leading-relaxed text-[11px]">
            Upload high-resolution front-facing university portrait for slide corner-cards.
          </p>
          <div className="p-3 bg-academic-ivory border border-academic-borderSubtle rounded text-center text-academic-muted">
            {profile?.portrait_image_url ? 'Portrait image loaded' : 'Using institutional academic crest'}
          </div>
        </div>
      </div>
    </div>
  );
};
