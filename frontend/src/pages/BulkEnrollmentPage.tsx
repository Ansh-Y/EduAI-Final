import React, { useState } from 'react';
import { api } from '../services/api';
import { UploadCloud, CheckCircle2, AlertCircle, FileText, Download } from 'lucide-react';

export const BulkEnrollmentPage: React.FC = () => {
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any | null>(null);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;

    setLoading(true);
    setResult(null);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const res = await api.bulkEnroll(formData);
      setResult(res);
    } catch (e: any) {
      alert(e.message || 'Bulk upload failed');
    } finally {
      setLoading(false);
    }
  };

  const handleDownloadSample = async () => {
    let sampleCourseId = "sample-course-id";
    try {
      const courses = await api.getCourses();
      if (courses && courses.length > 0) {
        sampleCourseId = courses[0].id;
      }
    } catch {
      // Fallback
    }
    const csvContent = `data:text/csv;charset=utf-8,email,course_id,department,semester\nstudent1@eduai.edu,${sampleCourseId},CS,Fall 2026\nstudent2@eduai.edu,${sampleCourseId},CS,Fall 2026`;
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", "sample_bulk_enrollment.csv");
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="space-y-6 max-w-3xl mx-auto">
      <div className="border-b border-academic-border pb-4 flex items-center justify-between">
        <div>
          <span className="text-[10px] font-mono uppercase tracking-widest text-academic-forest font-semibold">
            Cohort Administration
          </span>
          <h1 className="font-editorial text-2xl font-bold text-academic-ink mt-1">
            Bulk CSV Student Enrollment
          </h1>
        </div>

        <button
          onClick={handleDownloadSample}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-academic-paper border border-academic-border rounded text-xs font-semibold text-academic-ink hover:border-academic-forest transition-all"
        >
          <Download className="w-3.5 h-3.5 text-academic-forest" /> Download Sample CSV
        </button>
      </div>

      <div className="bg-academic-paper p-6 border border-academic-border rounded-lg shadow-academic-sm space-y-4">
        <form onSubmit={handleUpload} className="space-y-4">
          <div className="border-2 border-dashed border-academic-border rounded-lg p-6 text-center bg-academic-ivory/50">
            <UploadCloud className="w-10 h-10 text-academic-forest mx-auto mb-2 opacity-60" />
            <p className="text-xs text-academic-ink font-semibold mb-1">
              Select or Drop Cohort Enrollment CSV
            </p>
            <p className="text-[11px] text-academic-graphite mb-4">
              Columns required: <code>email, course_id, department, semester</code>
            </p>

            <input
              type="file"
              accept=".csv"
              required
              onChange={(e) => {
                if (e.target.files && e.target.files[0]) {
                  setFile(e.target.files[0]);
                }
              }}
              className="text-xs text-academic-graphite file:mr-4 file:py-1.5 file:px-3 file:rounded file:border-0 file:text-xs file:font-semibold file:bg-academic-forest file:text-white hover:file:bg-academic-forestHover"
            />
            {file && (
              <p className="mt-2 text-xs font-mono text-academic-forest">
                Selected: {file.name} ({(file.size / 1024).toFixed(1)} KB)
              </p>
            )}
          </div>

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={loading || !file}
              className="px-5 py-2.5 bg-academic-forest hover:bg-academic-forestHover text-white text-xs font-semibold rounded shadow-academic-sm disabled:opacity-50 transition-all"
            >
              {loading ? 'Validating & Processing Records...' : 'Process Bulk Enrollment'}
            </button>
          </div>
        </form>
      </div>

      {result && (
        <div className="bg-academic-paper p-6 border border-academic-border rounded-lg shadow-academic-sm space-y-4">
          <h3 className="font-editorial text-lg font-bold text-academic-ink">
            Enrollment Processing Audit Report
          </h3>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-mono">
            <div className="p-3 bg-academic-ivory rounded border border-academic-borderSubtle">
              <span className="text-[10px] text-academic-muted block">TOTAL RECORDS</span>
              <span className="text-lg font-bold text-academic-ink">{result.total_records}</span>
            </div>
            <div className="p-3 bg-academic-sage/30 rounded border border-academic-forest">
              <span className="text-[10px] text-academic-forest block">SUCCESSFUL</span>
              <span className="text-lg font-bold text-academic-forest">{result.successful_enrollments}</span>
            </div>
            <div className="p-3 bg-academic-ivory rounded border border-academic-borderSubtle">
              <span className="text-[10px] text-academic-orange block">DUPLICATES</span>
              <span className="text-lg font-bold text-academic-orange">{result.duplicate_records}</span>
            </div>
            <div className="p-3 bg-red-50 dark:bg-red-950/30 rounded border border-red-300">
              <span className="text-[10px] text-red-600 block">FAILED</span>
              <span className="text-lg font-bold text-red-600">{result.failed_enrollments}</span>
            </div>
          </div>

          {result.detailed_errors && result.detailed_errors.length > 0 && (
            <div className="mt-4 p-4 bg-red-50 dark:bg-red-950/20 border border-red-200 dark:border-red-800 rounded text-xs space-y-1">
              <span className="font-bold text-red-700 dark:text-red-300 block mb-1">Processing Exceptions:</span>
              {result.detailed_errors.map((err: string, idx: number) => (
                <p key={idx} className="text-red-600 dark:text-red-400 font-mono text-[11px]">• {err}</p>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
