import React, { useState, useEffect, useCallback } from 'react';
import { ScanFace, Upload, AlertTriangle, Loader2, UserPlus, GitCompare, RefreshCw } from 'lucide-react';
import StatusBadge from './StatusBadge';

export default function FaceModule({ activeCaseId = 'CASE-2026-001', faceSummary = null }) {
  const [subView, setSubView] = useState('detect');
  const [engineStatus, setEngineStatus] = useState(faceSummary?.engine_status || 'UNAVAILABLE');
  const [backend, setBackend] = useState(faceSummary?.backend || 'none');

  // Detect state
  const [detectFile, setDetectFile] = useState(null);
  const [detectResult, setDetectResult] = useState(null);
  const [detectLoading, setDetectLoading] = useState(false);
  const [detectError, setDetectError] = useState(null);

  // Compare state
  const [fileA, setFileA] = useState(null);
  const [fileB, setFileB] = useState(null);
  const [compareResult, setCompareResult] = useState(null);
  const [compareLoading, setCompareLoading] = useState(false);
  const [compareError, setCompareError] = useState(null);

  // Gallery state
  const [gallery, setGallery] = useState([]);
  const [galleryLoading, setGalleryLoading] = useState(false);
  const [galleryError, setGalleryError] = useState(null);
  const [subjectLabel, setSubjectLabel] = useState('');
  const [consentConfirmed, setConsentConfirmed] = useState(false);
  const [enrollFile, setEnrollFile] = useState(null);
  const [enrollLoading, setEnrollLoading] = useState(false);
  const [enrollError, setEnrollError] = useState(null);
  const [enrollSuccess, setEnrollSuccess] = useState(null);

  const fetchGallery = useCallback(async () => {
    setGalleryLoading(true);
    setGalleryError(null);
    try {
      const res = await fetch(`/api/v1/face/gallery/${encodeURIComponent(activeCaseId)}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}: Failed to load gallery`);
      const data = await res.json();
      setGallery(data.entries || []);
      setEngineStatus(data.engine_status || 'UNAVAILABLE');
      setBackend(data.backend || 'none');
    } catch (err) {
      setGalleryError(err.message);
    } finally {
      setGalleryLoading(false);
    }
  }, [activeCaseId]);

  useEffect(() => {
    fetchGallery();
  }, [fetchGallery]);

  const handleDetect = async (e) => {
    e.preventDefault();
    if (!detectFile) {
      setDetectError('Select an image file before running detection.');
      return;
    }
    setDetectLoading(true);
    setDetectError(null);
    setDetectResult(null);
    try {
      const fd = new FormData();
      fd.append('file', detectFile);
      fd.append('case_id', activeCaseId);
      const res = await fetch('/api/v1/face/detect', { method: 'POST', body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      setDetectResult(data);
      setEngineStatus(data.engine_status || engineStatus);
      setBackend(data.backend || backend);
    } catch (err) {
      setDetectError(err.message);
    } finally {
      setDetectLoading(false);
    }
  };

  const handleCompare = async (e) => {
    e.preventDefault();
    if (!fileA || !fileB) {
      setCompareError('Select both Image A and Image B before comparing.');
      return;
    }
    setCompareLoading(true);
    setCompareError(null);
    setCompareResult(null);
    try {
      const fd = new FormData();
      fd.append('file_a', fileA);
      fd.append('file_b', fileB);
      fd.append('case_id', activeCaseId);
      const res = await fetch('/api/v1/face/compare', { method: 'POST', body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      setCompareResult(data);
    } catch (err) {
      setCompareError(err.message);
    } finally {
      setCompareLoading(false);
    }
  };

  const handleEnroll = async (e) => {
    e.preventDefault();
    setEnrollError(null);
    setEnrollSuccess(null);
    if (!consentConfirmed) {
      setEnrollError('Opt-in consent confirmation is required prior to gallery enrollment.');
      return;
    }
    if (!subjectLabel.trim() || !enrollFile) {
      setEnrollError('Provide a subject label and image file.');
      return;
    }
    setEnrollLoading(true);
    try {
      const fd = new FormData();
      fd.append('case_id', activeCaseId);
      fd.append('subject_label', subjectLabel.trim());
      fd.append('consent_confirmed', 'true');
      fd.append('file', enrollFile);
      const res = await fetch('/api/v1/face/gallery/enroll', { method: 'POST', body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      setEnrollSuccess(`Enrolled ${data.gallery_id} (${data.status})`);
      setSubjectLabel('');
      setEnrollFile(null);
      setConsentConfirmed(false);
      await fetchGallery();
    } catch (err) {
      setEnrollError(err.message);
    } finally {
      setEnrollLoading(false);
    }
  };

  return (
    <div className="space-y-4 font-mono">
      {/* Header Strip */}
      <div className="fx-panel p-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <ScanFace className="w-4 h-4 text-zinc-300" />
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h2 className="text-xs font-bold tracking-wider text-zinc-100 uppercase">
                FACE INTELLIGENCE &amp; QUALITY GATE
              </h2>
              <StatusBadge status={engineStatus} />
              <StatusBadge status="REQUIRES_HUMAN_VERIFICATION" label="REQUIRES HUMAN VERIFICATION" />
            </div>
            <p className="text-[11px] text-zinc-400 tabular-nums">
              Backend: {backend} | Case Scope: {activeCaseId} | Crop SHA-256 logged to SQLite
            </p>
          </div>
        </div>

        <div className="flex items-center gap-1 bg-zinc-950 p-0.5 border border-zinc-800 rounded-sm">
          {[
            { id: 'detect', label: 'DETECT' },
            { id: 'compare', label: 'COMPARE' },
            { id: 'gallery', label: `GALLERY (${gallery.length})` },
          ].map((t) => (
            <button
              key={t.id}
              onClick={() => setSubView(t.id)}
              className={`px-2.5 py-1 text-[10px] font-bold rounded-sm cursor-pointer transition-colors ${
                subView === t.id
                  ? 'bg-zinc-200 text-zinc-950'
                  : 'text-zinc-400 hover:text-zinc-200'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      {/* Disclosure Notice */}
      <div className="border border-amber-800/60 bg-amber-950/20 px-3 py-2 rounded-sm flex items-start gap-2 text-[11px] text-amber-200">
        <AlertTriangle className="w-3.5 h-3.5 mt-0.5 shrink-0 text-amber-400" />
        <span>
          Automated face outputs are investigative leads only. When running without InsightFace/ONNX Runtime,
          embeddings and cosine similarity scores are withheld (never fabricated). All comparisons require manual
          examiner review.
        </span>
      </div>

      {/* DETECT VIEW */}
      {subView === 'detect' && (
        <div className="fx-panel p-4 space-y-4">
          <form onSubmit={handleDetect} className="flex flex-wrap items-center gap-3">
            <label className="fx-inset px-3 py-1.5 text-[11px] text-zinc-300 cursor-pointer hover:border-zinc-500 flex items-center gap-2">
              <Upload className="w-3.5 h-3.5 text-zinc-400" />
              <span>{detectFile ? detectFile.name : 'Select face image...'}</span>
              <input
                type="file"
                accept="image/*"
                onChange={(e) => setDetectFile(e.target.files?.[0] || null)}
                className="hidden"
              />
            </label>
            <button
              type="submit"
              disabled={detectLoading}
              className="px-3 py-1.5 bg-zinc-200 hover:bg-white disabled:bg-zinc-800 disabled:text-zinc-500 text-zinc-950 font-bold text-[11px] uppercase rounded-sm cursor-pointer flex items-center gap-1.5"
            >
              {detectLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <ScanFace className="w-3.5 h-3.5" />}
              <span>{detectLoading ? 'ANALYZING...' : 'RUN DETECTION'}</span>
            </button>
          </form>

          {detectError && (
            <div className="border border-red-800/70 bg-red-950/30 p-2.5 text-[11px] text-red-300 rounded-sm">
              ERROR: {detectError}
            </div>
          )}

          {!detectResult && !detectLoading && !detectError && (
            <div className="fx-inset p-6 text-center text-[11px] text-zinc-500">
              No detection executed yet. Upload an image to check blur/occlusion quality and log crop SHA-256 hashes.
            </div>
          )}

          {detectResult && (
            <div className="space-y-3">
              <div className="flex flex-wrap items-center gap-2 text-[11px]">
                <StatusBadge status={detectResult.status} />
                <span className="text-zinc-400 tabular-nums">
                  Faces Detected: <strong className="text-zinc-100">{detectResult.faces_detected}</strong>
                </span>
                {detectResult.source_custody?.sha256_hash && (
                  <span className="text-zinc-500 tabular-nums">
                    Source SHA-256: {detectResult.source_custody.sha256_hash.slice(0, 16)}…
                  </span>
                )}
              </div>
              {detectResult.status_reason && (
                <div className="text-[11px] text-zinc-400">{detectResult.status_reason}</div>
              )}

              {detectResult.faces?.length > 0 && (
                <div className="overflow-x-auto border border-zinc-800 rounded-sm">
                  <table className="table-dense">
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Status</th>
                        <th>BBox [x1,y1,x2,y2]</th>
                        <th>Blur Score</th>
                        <th>Crop SHA-256</th>
                        <th>Warnings</th>
                      </tr>
                    </thead>
                    <tbody>
                      {detectResult.faces.map((f) => (
                        <tr key={f.detection_id}>
                          <td className="text-zinc-100 font-bold">{f.detection_id}</td>
                          <td><StatusBadge status={f.status} /></td>
                          <td>[{f.bbox.join(', ')}]</td>
                          <td>{f.quality?.blur_score?.toFixed?.(1) ?? '—'}</td>
                          <td title={f.crop_sha256}>{f.crop_sha256?.slice(0, 16)}…</td>
                          <td className="text-amber-300">
                            {f.quality?.warnings?.length ? f.quality.warnings.join(', ') : 'none'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* COMPARE VIEW */}
      {subView === 'compare' && (
        <div className="fx-panel p-4 space-y-4">
          <form onSubmit={handleCompare} className="flex flex-wrap items-center gap-3">
            <label className="fx-inset px-3 py-1.5 text-[11px] text-zinc-300 cursor-pointer hover:border-zinc-500">
              <span>A: {fileA ? fileA.name : 'Select Image A'}</span>
              <input type="file" accept="image/*" onChange={(e) => setFileA(e.target.files?.[0] || null)} className="hidden" />
            </label>
            <label className="fx-inset px-3 py-1.5 text-[11px] text-zinc-300 cursor-pointer hover:border-zinc-500">
              <span>B: {fileB ? fileB.name : 'Select Image B'}</span>
              <input type="file" accept="image/*" onChange={(e) => setFileB(e.target.files?.[0] || null)} className="hidden" />
            </label>
            <button
              type="submit"
              disabled={compareLoading}
              className="px-3 py-1.5 bg-zinc-200 hover:bg-white disabled:bg-zinc-800 disabled:text-zinc-500 text-zinc-950 font-bold text-[11px] uppercase rounded-sm cursor-pointer flex items-center gap-1.5"
            >
              {compareLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <GitCompare className="w-3.5 h-3.5" />}
              <span>{compareLoading ? 'COMPARING...' : 'COMPARE FACES'}</span>
            </button>
          </form>

          {compareError && (
            <div className="border border-red-800/70 bg-red-950/30 p-2.5 text-[11px] text-red-300 rounded-sm">
              ERROR: {compareError}
            </div>
          )}

          {!compareResult && !compareLoading && !compareError && (
            <div className="fx-inset p-6 text-center text-[11px] text-zinc-500">
              Select two face images to compare embeddings and review quality warnings.
            </div>
          )}

          {compareResult && (
            <div className="fx-inset p-3.5 space-y-3 text-[11px]">
              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge status={compareResult.status} />
                <StatusBadge status="REQUIRES_HUMAN_VERIFICATION" label="REQUIRES HUMAN VERIFICATION" />
                <span className="text-zinc-300 tabular-nums">
                  Cosine Similarity:{' '}
                  <strong className="text-zinc-100">
                    {compareResult.cosine_similarity === null || compareResult.cosine_similarity === undefined
                      ? 'WITHHELD (NO EMBEDDING)'
                      : compareResult.cosine_similarity.toFixed(4)}
                  </strong>
                </span>
              </div>
              {compareResult.message && <div className="text-zinc-400">{compareResult.message}</div>}
              {compareResult.quality_warnings?.length > 0 && (
                <div className="space-y-1">
                  <div className="text-[10px] font-bold uppercase text-amber-300">Quality &amp; Provenance Warnings</div>
                  <ul className="list-disc list-inside text-amber-200/90 space-y-0.5">
                    {compareResult.quality_warnings.map((w, idx) => (
                      <li key={idx}>{w}</li>
                    ))}
                  </ul>
                </div>
              )}
              {(compareResult.image_a_crop_sha256 || compareResult.image_b_crop_sha256) && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-[10px] text-zinc-400 tabular-nums">
                  <div>Crop A SHA-256: <span className="text-zinc-200">{compareResult.image_a_crop_sha256 || 'N/A'}</span></div>
                  <div>Crop B SHA-256: <span className="text-zinc-200">{compareResult.image_b_crop_sha256 || 'N/A'}</span></div>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* GALLERY VIEW */}
      {subView === 'gallery' && (
        <div className="space-y-4">
          <form onSubmit={handleEnroll} className="fx-panel p-4 space-y-3 text-[11px]">
            <div className="fx-section-header flex items-center gap-2">
              <UserPlus className="w-3.5 h-3.5" /> OPT-IN CASE GALLERY ENROLLMENT ({activeCaseId})
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <input
                type="text"
                placeholder="Subject label (e.g., Witness-01)"
                value={subjectLabel}
                onChange={(e) => setSubjectLabel(e.target.value)}
                className="fx-inset px-2.5 py-1.5 text-[11px] text-zinc-100 w-60 focus:outline-none focus:border-zinc-500"
              />
              <label className="fx-inset px-3 py-1.5 text-[11px] text-zinc-300 cursor-pointer hover:border-zinc-500">
                <span>{enrollFile ? enrollFile.name : 'Select authorized crop...'}</span>
                <input type="file" accept="image/*" onChange={(e) => setEnrollFile(e.target.files?.[0] || null)} className="hidden" />
              </label>
              <label className="flex items-center gap-2 text-zinc-300 cursor-pointer select-none">
                <input
                  type="checkbox"
                  checked={consentConfirmed}
                  onChange={(e) => setConsentConfirmed(e.target.checked)}
                  className="accent-zinc-200"
                />
                <span>Opt-in authorization confirmed</span>
              </label>
              <button
                type="submit"
                disabled={enrollLoading}
                className="px-3 py-1.5 bg-zinc-200 hover:bg-white disabled:bg-zinc-800 disabled:text-zinc-500 text-zinc-950 font-bold uppercase rounded-sm cursor-pointer"
              >
                {enrollLoading ? 'ENROLLING...' : 'ENROLL'}
              </button>
            </div>
            {enrollError && <div className="text-red-300 border border-red-800/60 bg-red-950/30 p-2 rounded-sm">{enrollError}</div>}
            {enrollSuccess && <div className="text-emerald-300 border border-emerald-800/60 bg-emerald-950/30 p-2 rounded-sm">{enrollSuccess}</div>}
          </form>

          <div className="fx-panel p-4 space-y-2">
            <div className="flex items-center justify-between fx-section-header">
              <span>ENROLLED SUBJECTS — {activeCaseId}</span>
              <button
                type="button"
                onClick={fetchGallery}
                className="flex items-center gap-1 text-zinc-400 hover:text-zinc-100 cursor-pointer"
              >
                <RefreshCw className={`w-3 h-3 ${galleryLoading ? 'animate-spin' : ''}`} />
                REFRESH
              </button>
            </div>
            {galleryError && <div className="text-[11px] text-red-300">{galleryError}</div>}
            {!galleryLoading && gallery.length === 0 && (
              <div className="py-6 text-center text-[11px] text-zinc-500">
                No face gallery entries enrolled for {activeCaseId}.
              </div>
            )}
            {gallery.length > 0 && (
              <div className="overflow-x-auto">
                <table className="table-dense">
                  <thead>
                    <tr>
                      <th>Gallery ID</th>
                      <th>Subject</th>
                      <th>Status</th>
                      <th>Crop SHA-256</th>
                      <th>Embedding</th>
                      <th>Enrolled At</th>
                    </tr>
                  </thead>
                  <tbody>
                    {gallery.map((g) => (
                      <tr key={g.gallery_id}>
                        <td className="text-zinc-100 font-bold">{g.gallery_id}</td>
                        <td>{g.subject_label}</td>
                        <td><StatusBadge status={g.status} /></td>
                        <td title={g.crop_sha256}>{g.crop_sha256.slice(0, 16)}…</td>
                        <td>{g.embedding_available ? 'YES' : 'NO'}</td>
                        <td className="text-zinc-400">{g.created_at}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
