import React, { useState } from 'react';
import {
  UploadCloud,
  ShieldAlert,
  ShieldCheck,
  FileWarning,
  HelpCircle,
  Lock,
  ScanText,
  UserCheck,
  Trash2,
  CheckCircle2,
  Loader2,
} from 'lucide-react';
import { DOCUMENT_TYPES } from '../../data/indiaData';
import { documentsAPI } from '../../services/api';

const STATUS_STYLE = {
  Verified: {
    badge: 'bg-emerald-100 text-emerald-900 border-emerald-200',
    icon: ShieldCheck,
    desc: 'Verified – No major issues detected.',
  },
  Suspicious: {
    badge: 'bg-amber-100 text-amber-900 border-amber-200',
    icon: ShieldAlert,
    desc: 'Suspicious – Further manual verification required.',
  },
  Invalid: {
    badge: 'bg-rose-100 text-rose-900 border-rose-200',
    icon: FileWarning,
    desc: 'Invalid – Required information or format is incorrect.',
  },
  'Unable to Verify': {
    badge: 'bg-slate-100 text-slate-800 border-slate-200',
    icon: HelpCircle,
    desc: 'Unable to Verify – Insufficient image quality or unavailable verification data.',
  },
};

export default function DocumentVerificationTab({ documents, onDocumentsChanged, onAskBot }) {
  const [docType, setDocType] = useState(DOCUMENT_TYPES[0].id);
  const [file, setFile] = useState(null);
  const [ephemeralMode, setEphemeralMode] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [activeStage, setActiveStage] = useState(0);
  const [error, setError] = useState('');
  const [latestResult, setLatestResult] = useState(null);
  const [reviewMsg, setReviewMsg] = useState('');

  const selectedDocMeta = DOCUMENT_TYPES.find((d) => d.id === docType) || DOCUMENT_TYPES[0];

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) {
      setError('Please select a PDF, JPG, or PNG file first.');
      return;
    }
    setError('');
    setReviewMsg('');
    setUploading(true);
    setActiveStage(1);

    const timer1 = setTimeout(() => setActiveStage(2), 450);
    const timer2 = setTimeout(() => setActiveStage(3), 900);
    const timer3 = setTimeout(() => setActiveStage(4), 1350);

    try {
      const fd = new FormData();
      fd.append('document_type', docType);
      fd.append('ephemeral', String(ephemeralMode));
      fd.append('file', file);

      const res = await documentsAPI.upload(fd);
      setActiveStage(5);
      setLatestResult(res);
      setFile(null);
      await onDocumentsChanged();
    } catch (err) {
      setError(err.message);
      setActiveStage(0);
    } finally {
      clearTimeout(timer1);
      clearTimeout(timer2);
      clearTimeout(timer3);
      setUploading(false);
    }
  };

  const handleManualReview = async (docId) => {
    try {
      await documentsAPI.requestManualReview(
        docId,
        'Student requested human reviewer verification for preliminary AI screening.'
      );
      setReviewMsg('Manual verification request submitted to Admin Review Queue.');
      await onDocumentsChanged();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDelete = async (docId) => {
    try {
      await documentsAPI.delete(docId);
      if (latestResult?.id === docId) setLatestResult(null);
      await onDocumentsChanged();
    } catch (err) {
      setError(err.message);
    }
  };

  const stages = [
    '1. Document Upload',
    '2. OCR Text Extraction',
    '3. Document Validation',
    '4. AI Anomaly Detection',
    '5. Screening Result',
  ];

  return (
    <div className="space-y-6 animate-fade-in-up">
      <div>
        <span className="inline-flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-widest text-[#46533D]">
          <Lock className="w-3.5 h-3.5 text-[#183D2F]" /> Responsible AI Preliminary Screening
        </span>
        <h2 className="text-2xl font-extrabold text-[#183D2F] mt-1">
          AI Document Verification &amp; Fraud Detection
        </h2>
        <p className="text-xs sm:text-sm text-[#46533D] mt-1">
          Pre-screen scholarship certificates for OCR completeness, expiry dates, name consistency, and visual anomalies before official portal upload.
        </p>
      </div>

      {/* Responsible AI & Privacy Safeguard Box */}
      <div className="rounded-2xl bg-[#183D2F] text-[#E9E5D8] p-4 sm:p-5 text-xs leading-relaxed space-y-1.5">
        <p className="font-bold text-sm flex items-center gap-2">
          <ShieldCheck className="w-4 h-4" /> Preliminary Screening &amp; Privacy Guarantee
        </p>
        <p className="text-[#E9E5D8]/85">
          • AI screening results are <strong>preliminary quality &amp; anomaly checks only</strong> — SCHOLARAI never accuses a student of fraud based on an AI score.
          <br />• SCHOLARAI does <strong>not</strong> claim live government database (DigiLocker/UIDAI/Revenue) verification unless an authorized API is explicitly integrated.
          <br />• Uploaded files are encrypted at rest using Fernet symmetric encryption, and you can enable auto-purge after analysis or delete documents anytime.
        </p>
      </div>

      {/* Pipeline Stepper */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5">
        {stages.map((label, idx) => {
          const stepNum = idx + 1;
          const active = activeStage >= stepNum;
          return (
            <div
              key={label}
              className={`rounded-xl px-3 py-2.5 text-xs font-bold border transition-all flex items-center gap-2 ${
                active
                  ? 'bg-[#183D2F] text-[#E9E5D8] border-[#183D2F]'
                  : 'bg-[#F6F4EC] text-[#46533D] border-[#46533D]/20'
              }`}
            >
              {uploading && activeStage === stepNum ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin shrink-0" />
              ) : (
                <CheckCircle2 className={`w-3.5 h-3.5 shrink-0 ${active ? 'opacity-100' : 'opacity-30'}`} />
              )}
              <span className="truncate">{label}</span>
            </div>
          );
        })}
      </div>

      {/* Upload Form */}
      <form
        onSubmit={handleUpload}
        className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/20 p-5 sm:p-6 space-y-5"
      >
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
          <div className="lg:col-span-5 space-y-3">
            <label className="block text-xs font-bold text-[#183D2F]">Select Document Type</label>
            <select
              value={docType}
              onChange={(e) => setDocType(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm font-semibold"
            >
              {DOCUMENT_TYPES.map((d) => (
                <option key={d.id} value={d.id}>{d.label}</option>
              ))}
            </select>

            <div className="rounded-xl bg-[#E9E5D8]/70 p-3.5 text-xs space-y-1.5">
              <p className="font-bold text-[#183D2F]">{selectedDocMeta.label}</p>
              <p className="text-[#46533D]">{selectedDocMeta.hint}</p>
              <p className="font-semibold text-[#183D2F] pt-1">
                Checked Fields: {selectedDocMeta.requiredFields.join(', ')}
              </p>
            </div>

            <label className="flex items-center gap-2 text-xs font-semibold text-[#183D2F] cursor-pointer">
              <input
                type="checkbox"
                checked={ephemeralMode}
                onChange={(e) => setEphemeralMode(e.target.checked)}
                className="rounded border-[#46533D]"
              />
              Do not store uploaded file permanently (purge binary after screening)
            </label>
          </div>

          <div className="lg:col-span-7">
            <label className="block text-xs font-bold text-[#183D2F] mb-1.5">
              Upload Document (PDF, JPG, PNG · Max 10 MB)
            </label>
            <label className="flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-[#46533D]/35 bg-white hover:border-[#183D2F] transition-colors p-8 cursor-pointer text-center">
              <UploadCloud className="w-10 h-10 text-[#183D2F] mb-2" />
              <p className="text-sm font-bold text-[#183D2F]">
                {file ? file.name : 'Click to choose PDF, JPG, or PNG document'}
              </p>
              <p className="text-xs text-[#46533D] mt-1">
                {file
                  ? `${(file.size / 1024).toFixed(1)} KB selected`
                  : 'Encrypted during processing · OCR + ELA & sharpness anomaly checks'}
              </p>
              <input
                type="file"
                accept=".pdf,.jpg,.jpeg,.png"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
                className="hidden"
              />
            </label>

            {error && (
              <p className="mt-3 text-xs font-semibold text-red-700 bg-red-50 border border-red-200 rounded-xl p-2.5">
                {error}
              </p>
            )}
            {reviewMsg && (
              <p className="mt-3 text-xs font-semibold text-emerald-800 bg-emerald-50 border border-emerald-200 rounded-xl p-2.5">
                {reviewMsg}
              </p>
            )}

            <div className="mt-4 flex justify-end">
              <button
                type="submit"
                disabled={uploading}
                className="inline-flex items-center gap-2 px-6 py-3 rounded-xl text-sm font-bold bg-[#183D2F] text-[#E9E5D8] hover:bg-[#46533D] transition-colors disabled:opacity-60"
              >
                <ScanText className="w-4 h-4" />
                {uploading ? 'Running OCR & Anomaly Screening...' : 'Analyze & Verify Document'}
              </button>
            </div>
          </div>
        </div>
      </form>

      {/* Verification History & Detailed Results */}
      <div className="space-y-4">
        <h3 className="text-lg font-extrabold text-[#183D2F]">
          Screened Documents ({documents.length})
        </h3>

        {documents.length === 0 ? (
          <div className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-8 text-center text-xs text-[#46533D]">
            No documents screened yet. Upload a certificate above to run preliminary OCR and image anomaly verification.
          </div>
        ) : (
          documents.map((doc) => {
            const st = STATUS_STYLE[doc.status] || STATUS_STYLE['Unable to Verify'];
            const Icon = st.icon;
            return (
              <div
                key={doc.id}
                className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/20 p-5 space-y-4 shadow-xs"
              >
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold border ${st.badge}`}>
                        <Icon className="w-3.5 h-3.5" /> {doc.status}
                      </span>
                      <span className="text-xs font-bold text-[#46533D]">
                        {doc.document_label || doc.document_type}
                      </span>
                      {doc.manual_review_requested && (
                        <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-[#183D2F] text-[#E9E5D8]">
                          Manual Review: {doc.admin_decision || 'Pending'}
                        </span>
                      )}
                    </div>
                    <p className="mt-1.5 text-sm font-bold text-[#183D2F]">{doc.filename}</p>
                    <p className="text-[11px] text-[#46533D]">{st.desc}</p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() =>
                        onAskBot(
                          `What does my document verification result "${doc.status}" for "${doc.document_label || doc.document_type}" mean?`
                        )
                      }
                      className="px-3 py-1.5 rounded-xl text-xs font-bold bg-white border border-[#46533D]/25 text-[#183D2F]"
                    >
                      Ask ScholarBot
                    </button>
                    {!doc.manual_review_requested && (
                      <button
                        type="button"
                        onClick={() => handleManualReview(doc.id)}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl text-xs font-bold bg-[#183D2F] text-[#E9E5D8] hover:bg-[#46533D]"
                      >
                        <UserCheck className="w-3.5 h-3.5" /> Request Manual Verification
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => handleDelete(doc.id)}
                      className="p-2 rounded-xl bg-white border border-rose-200 text-rose-700 hover:bg-rose-50"
                      title="Delete encrypted document"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                {/* Forensic & OCR Metrics */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
                  <div className="rounded-xl bg-white p-3.5 border border-[#46533D]/15">
                    <p className="font-bold text-[#46533D] mb-1">Anomaly &amp; Quality Scores</p>
                    <p className="text-[#183D2F]">
                      Anomaly Risk Score: <strong>{Math.round((doc.anomaly_score || 0) * 100)}%</strong>
                    </p>
                    <p className="text-[#183D2F]">
                      OCR Engine: <strong>{doc.ocr_engine || 'pypdf/pillow'}</strong>
                    </p>
                  </div>

                  <div className="md:col-span-2 rounded-xl bg-white p-3.5 border border-[#46533D]/15">
                    <p className="font-bold text-[#46533D] mb-1">Detailed Explanation of Findings</p>
                    <ul className="space-y-1 text-[#183D2F]">
                      {(doc.issues || []).map((issue, idx) => (
                        <li key={idx}>• {issue}</li>
                      ))}
                    </ul>
                  </div>
                </div>

                {doc.extracted_text_preview && (
                  <details className="rounded-xl bg-[#E9E5D8]/60 p-3 text-xs">
                    <summary className="font-bold text-[#183D2F] cursor-pointer">
                      View Extracted Text Snippet (OCR Preview)
                    </summary>
                    <pre className="mt-2 whitespace-pre-wrap font-mono text-[11px] text-[#183D2F]/80">
                      {doc.extracted_text_preview}
                    </pre>
                  </details>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
