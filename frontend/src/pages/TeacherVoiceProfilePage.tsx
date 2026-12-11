import React, { useState, useEffect } from 'react';
import { api, resolveApiUrl } from '../services/api';
import { Mic, Image as ImageIcon, ShieldCheck, CheckCircle2, AlertCircle, Upload } from 'lucide-react';

export const TeacherVoiceProfilePage: React.FC = () => {
  const [profile, setProfile] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [updatingConsent, setUpdatingConsent] = useState(false);
  const [uploadingVoice, setUploadingVoice] = useState(false);
  const [uploadingPortrait, setUploadingPortrait] = useState(false);
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const loadProfile = async () => {
    try {
      const data = await api.getTeacherMediaProfile();
      setProfile(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProfile();
  }, []);

  const handleToggleConsent = async () => {
    if (!profile) return;
    setUpdatingConsent(true);
    setMessage(null);
    try {
      const newStatus = !profile.consent_given;
      const res = await api.updateTeacherConsent(newStatus);
      setProfile({
        ...profile,
        consent_given: res.consent_given,
        consent_timestamp: res.consent_timestamp,
      });
      setMessage({
        type: 'success',
        text: `Media usage consent updated to ${newStatus ? 'AUTHORIZED' : 'REVOKED'}.`,
      });
    } catch (e: any) {
      setMessage({ type: 'error', text: e.message || 'Consent update failed' });
    } finally {
      setUpdatingConsent(false);
    }
  };

  const handleVoiceUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingVoice(true);
    setMessage(null);
    try {
      const fd = new FormData();
      fd.append('file', file);
      const res = await api.uploadTeacherVoice(fd);
      setProfile((prev: any) => ({ ...prev, voice_sample_url: res.voice_sample_url }));
      setMessage({ type: 'success', text: `Uploaded voice reference (${(res.size_bytes / 1024).toFixed(1)} KB).` });
    } catch (err: any) {
      setMessage({ type: 'error', text: err.message || 'Voice upload failed' });
    } finally {
      setUploadingVoice(false);
    }
  };

  const handlePortraitUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingPortrait(true);
    setMessage(null);
    try {
      const fd = new FormData();
      fd.append('file', file);
      const res = await api.uploadTeacherPortrait(fd);
      setProfile((prev: any) => ({ ...prev, portrait_image_url: res.portrait_image_url }));
      setMessage({ type: 'success', text: `Uploaded portrait photo (${(res.size_bytes / 1024).toFixed(1)} KB).` });
    } catch (err: any) {
      setMessage({ type: 'error', text: err.message || 'Portrait upload failed' });
    } finally {
      setUploadingPortrait(false);
    }
  };

  if (loading) {
    return (
      <div className="py-12 text-center text-sm font-serif text-academic-graphite">
        Loading instructor media identity profile...
      </div>
    );
  }

  return (
    <div className="max-w-3xl space-y-6">
      <div className="border-b border-academic-border pb-6">
        <span className="text-[10px] font-mono uppercase tracking-widest text-academic-forest font-semibold">
          Instructor Media Profile & Synthesis Ethics
        </span>
        <h1 className="font-editorial text-3xl font-bold text-academic-ink mt-1">
          Voice & Portrait Media Profile
        </h1>
        <p className="text-sm text-academic-graphite mt-1 font-serif italic">
          Upload faculty reference media, preview stored assets, and manage narration consent permissions.
        </p>
      </div>

      {message && (
        <div
          className={`p-3.5 rounded-lg border text-xs flex items-center gap-2 ${
            message.type === 'success'
              ? 'bg-emerald-50 dark:bg-emerald-950/40 border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-200'
              : 'bg-red-50 dark:bg-red-950/40 border-red-200 dark:border-red-800 text-red-700 dark:text-red-300'
          }`}
        >
          {message.type === 'success' ? <CheckCircle2 className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
          <span>{message.text}</span>
        </div>
      )}

      {/* Consent Card */}
      <div className="p-6 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm space-y-4">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-3">
            <ShieldCheck
              className={`w-6 h-6 mt-0.5 flex-shrink-0 ${
                profile?.consent_given ? 'text-emerald-600' : 'text-amber-600'
              }`}
            />
            <div>
              <h3 className="font-editorial text-lg font-bold text-academic-ink">
                Automated Lecture Narration & Attribution Consent
              </h3>
              <p className="text-xs text-academic-graphite mt-1 leading-relaxed">
                Lectures currently synthesize narration via EduAI&apos;s multi-scene gTTS + Pillow slide pipeline. Recording consent logs institutional approval timestamps alongside any instructor audio/portrait reference media stored in this profile.
              </p>
              {profile?.consent_timestamp && (
                <p className="text-[11px] font-mono text-academic-muted mt-2">
                  Last Recorded: {new Date(profile.consent_timestamp).toLocaleString()}
                </p>
              )}
            </div>
          </div>

          <button
            onClick={handleToggleConsent}
            disabled={updatingConsent}
            className={`px-4 py-2 text-xs font-mono font-semibold rounded transition-colors flex-shrink-0 ${
              profile?.consent_given
                ? 'bg-red-50 text-red-700 border border-red-200 hover:bg-red-100'
                : 'bg-academic-forest text-white hover:bg-academic-forestHover'
            }`}
          >
            {updatingConsent
              ? 'Updating...'
              : profile?.consent_given
              ? 'Revoke Consent'
              : 'Grant Media Consent'}
          </button>
        </div>
      </div>

      {/* Voice & Portrait Uploads */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="p-5 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm space-y-3">
          <div className="flex items-center justify-between">
            <h4 className="font-editorial text-base font-bold text-academic-ink flex items-center gap-2">
              <Mic className="w-4 h-4 text-academic-forest" /> Voice Reference Audio
            </h4>
            <span className="text-[10px] font-mono uppercase text-academic-muted">MP3 / WAV / M4A</span>
          </div>

          {profile?.voice_sample_url ? (
            <div className="space-y-2 p-3 rounded bg-academic-ivory border border-academic-border">
              <p className="text-[11px] font-mono text-academic-forest truncate">
                Saved: {profile.voice_sample_url}
              </p>
              <audio controls src={resolveApiUrl(profile.voice_sample_url)} className="w-full h-9" />
            </div>
          ) : (
            <div className="p-3 rounded bg-academic-ivory border border-dashed border-academic-border text-xs text-academic-graphite">
              No voice reference sample uploaded yet.
            </div>
          )}

          <label className="inline-flex items-center gap-2 px-3.5 py-2 text-xs font-mono bg-academic-ivory border border-academic-border hover:border-academic-forest rounded cursor-pointer text-academic-ink transition-colors">
            <Upload className="w-3.5 h-3.5 text-academic-forest" />
            <span>{uploadingVoice ? 'Uploading Audio...' : 'Upload Voice Sample'}</span>
            <input
              type="file"
              accept=".mp3,.wav,.m4a,.ogg,.webm,audio/*"
              onChange={handleVoiceUpload}
              disabled={uploadingVoice}
              className="hidden"
            />
          </label>
        </div>

        <div className="p-5 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm space-y-3">
          <div className="flex items-center justify-between">
            <h4 className="font-editorial text-base font-bold text-academic-ink flex items-center gap-2">
              <ImageIcon className="w-4 h-4 text-academic-forest" /> Instructor Portrait Photo
            </h4>
            <span className="text-[10px] font-mono uppercase text-academic-muted">PNG / JPG / WEBP</span>
          </div>

          {profile?.portrait_image_url ? (
            <div className="flex items-center gap-3 p-3 rounded bg-academic-ivory border border-academic-border">
              <img
                src={resolveApiUrl(profile.portrait_image_url)}
                alt="Instructor portrait"
                className="w-16 h-16 rounded-lg object-cover border border-academic-border"
              />
              <span className="text-[11px] font-mono text-academic-forest truncate">
                Active portrait uploaded
              </span>
            </div>
          ) : (
            <div className="p-3 rounded bg-academic-ivory border border-dashed border-academic-border text-xs text-academic-graphite">
              No portrait photo uploaded yet.
            </div>
          )}

          <label className="inline-flex items-center gap-2 px-3.5 py-2 text-xs font-mono bg-academic-ivory border border-academic-border hover:border-academic-forest rounded cursor-pointer text-academic-ink transition-colors">
            <Upload className="w-3.5 h-3.5 text-academic-forest" />
            <span>{uploadingPortrait ? 'Uploading Image...' : 'Upload Portrait Photo'}</span>
            <input
              type="file"
              accept=".png,.jpg,.jpeg,.webp,image/*"
              onChange={handlePortraitUpload}
              disabled={uploadingPortrait}
              className="hidden"
            />
          </label>
        </div>
      </div>

      {/* Honest Runtime Disclosure */}
      <div className="p-4 rounded-lg bg-academic-ivory border border-academic-borderSubtle text-xs text-academic-graphite">
        <strong>Active Local Media Engine:</strong>{' '}
        {profile?.tts_engine || 'gTTS Neural Narration + Pillow Multi-Scene Slide Renderer'}.
      </div>
    </div>
  );
};
