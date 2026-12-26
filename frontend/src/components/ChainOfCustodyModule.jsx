import React, { useState } from 'react';
import { Lock, Upload, ShieldCheck, AlertTriangle, Key, Download, Loader2 } from 'lucide-react';
import StatusBadge from './StatusBadge';
import CustodyChainDAG from './charts/CustodyChainDAG';

export default function ChainOfCustodyModule({
  custodyLogs,
  onVerifyEvidence,
  onUploadEvidence,
  onSimulateTamper,
  onExportReport,
  verifyResult,
}) {
  const [selectedEvidenceId, setSelectedEvidenceId] = useState('');
  const [isVerifying, setIsVerifying] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [actionError, setActionError] = useState(null);
  const [uploadSuccess, setUploadSuccess] = useState(null);
  const [isDragOver, setIsDragOver] = useState(false);

  const handleVerify = async () => {
    if (!selectedEvidenceId) return;
    setIsVerifying(true);
    setActionError(null);
    try {
      const res = await onVerifyEvidence(selectedEvidenceId);
      if (!res) setActionError('Verification returned no result.');
    } catch (err) {
      setActionError(err.message);
    } finally {
      setIsVerifying(false);
    }
  };

  const handleSimulateTamperClick = async () => {
    if (!selectedEvidenceId) return;
    setIsVerifying(true);
    setActionError(null);
    try {
      const res = await onSimulateTamper(selectedEvidenceId);
      if (!res) setActionError('Tamper simulation returned no result.');
    } catch (err) {
      setActionError(err.message);
    } finally {
      setIsVerifying(false);
    }
  };

  const processUpload = async (file) => {
    setIsUploading(true);
    setActionError(null);
    setUploadSuccess(null);
    try {
      const ok = await onUploadEvidence(file);
      if (ok === false) {
        setActionError(`Failed to ingest ${file.name}.`);
      } else {
        setUploadSuccess(`Ingested and hashed ${file.name}.`);
      }
    } catch (err) {
      setActionError(err.message);
    } finally {
      setIsUploading(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      processUpload(e.dataTransfer.files[0]);
    }
  };

  const handleFileInput = (e) => {
    if (e.target.files && e.target.files[0]) {
      processUpload(e.target.files[0]);
      e.target.value = '';
    }
  };

  return (
    <div className="space-y-4 font-mono">
      <div className="fx-panel p-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <Lock className="w-4 h-4 text-zinc-300" />
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-xs font-bold tracking-wider text-zinc-100 uppercase">
                PILLAR 4 — CHAIN-OF-CUSTODY LEDGER
              </h2>
              <StatusBadge status="VERIFIED" label="SQLITE SHA-256" />
            </div>
            <p className="text-[11px] text-zinc-400">
              Evidence binary hashing, EXIF capture metadata, tamper injection testing, and report export
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={onExportReport}
          className="px-3 py-1.5 bg-zinc-200 hover:bg-white text-zinc-950 font-bold rounded-sm text-[10px] flex items-center gap-1.5 cursor-pointer uppercase"
        >
          <Download className="w-3.5 h-3.5" />
          <span>EXPORT JSON REPORT</span>
        </button>
      </div>

      {actionError && (
        <div className="border border-red-800/70 bg-red-950/30 p-2.5 text-[11px] text-red-300 rounded-sm">
          ERROR: {actionError}
        </div>
      )}
      {uploadSuccess && (
        <div className="border border-emerald-800/70 bg-emerald-950/30 p-2.5 text-[11px] text-emerald-300 rounded-sm">
          {uploadSuccess}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Field Ingestion */}
        <div className="fx-panel p-4 space-y-3">
          <div className="fx-section-header flex items-center gap-2">
            <Upload className="w-3.5 h-3.5" /> EVIDENCE INGESTION
          </div>
          <div
            onDrop={handleDrop}
            onDragOver={(e) => {
              e.preventDefault();
              setIsDragOver(true);
            }}
            onDragLeave={() => setIsDragOver(false)}
            className={`w-full h-[156px] border border-dashed rounded-sm flex flex-col items-center justify-center p-4 text-center transition-colors ${
              isDragOver
                ? 'border-zinc-300 bg-zinc-900 text-zinc-100'
                : 'border-[#323944] bg-[#0d1014] text-zinc-400'
            }`}
          >
            {isUploading ? (
              <Loader2 className="w-6 h-6 text-zinc-300 animate-spin mb-2" />
            ) : (
              <Upload className="w-6 h-6 text-zinc-500 mb-2" />
            )}
            <div className="text-[11px] font-bold text-zinc-200 mb-1">
              {isUploading ? 'HASHING & REGISTERING...' : 'DROP EVIDENCE FILE OR BROWSE'}
            </div>
            <div className="text-[10px] text-zinc-500 mb-2.5">
              Computes SHA-256 digest and inserts row into SQLite custody_ledger
            </div>
            <label className="px-3 py-1 bg-zinc-200 hover:bg-white text-zinc-950 font-bold rounded-sm text-[10px] cursor-pointer uppercase">
              SELECT FILE
              <input type="file" onChange={handleFileInput} disabled={isUploading} className="hidden" />
            </label>
          </div>
        </div>

        {/* Integrity Verifier */}
        <div className="fx-panel p-4 space-y-3">
          <div className="fx-section-header flex items-center gap-2">
            <Key className="w-3.5 h-3.5" /> SHA-256 VERIFIER &amp; TAMPER TEST
          </div>

          <div className="space-y-2.5 text-[11px]">
            <select
              aria-label="Select evidence record"
              value={selectedEvidenceId}
              onChange={(e) => setSelectedEvidenceId(e.target.value)}
              className="w-full fx-inset p-2 text-zinc-200 text-[11px] focus:outline-none focus:border-zinc-500 cursor-pointer"
            >
              <option value="">-- Select registered evidence ID --</option>
              {custodyLogs.map((log) => (
                <option key={log.evidence_id} value={log.evidence_id}>
                  {log.evidence_id} ({log.filename})
                </option>
              ))}
            </select>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={handleVerify}
                disabled={!selectedEvidenceId || isVerifying}
                className="flex-1 px-3 py-1.5 bg-zinc-200 hover:bg-white disabled:bg-zinc-800 disabled:text-zinc-500 text-zinc-950 font-bold rounded-sm text-[10px] flex items-center justify-center gap-1.5 cursor-pointer uppercase"
              >
                {isVerifying ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <ShieldCheck className="w-3.5 h-3.5" />}
                <span>VERIFY INTEGRITY</span>
              </button>

              <button
                type="button"
                onClick={handleSimulateTamperClick}
                disabled={!selectedEvidenceId || isVerifying}
                className="flex-1 px-3 py-1.5 border border-red-800/80 bg-red-950/40 hover:bg-red-950/70 disabled:bg-zinc-900 disabled:border-zinc-800 disabled:text-zinc-600 text-red-200 font-bold rounded-sm text-[10px] flex items-center justify-center gap-1.5 cursor-pointer uppercase"
              >
                <AlertTriangle className="w-3.5 h-3.5" />
                <span>SIMULATE TAMPER</span>
              </button>
            </div>

            {verifyResult && (
              <div className="fx-inset p-2.5 space-y-1 text-[10px] tabular-nums">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-zinc-300 font-bold">{verifyResult.evidence_id}</span>
                  <StatusBadge status={verifyResult.status} />
                </div>
                <div className="text-zinc-400 break-all">Expected: {verifyResult.expected_hash || '—'}</div>
                <div className="text-zinc-300 break-all">Computed: {verifyResult.computed_hash || '—'}</div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Tamper-Evident Hash-Chain DAG */}
      <CustodyChainDAG custodyLogs={custodyLogs} />

      {/* Dense Audit Ledger Table */}
      <div className="fx-panel p-4 space-y-2">
        <div className="fx-section-header flex justify-between items-center">
          <span>SQLITE AUDIT LEDGER</span>
          <span className="text-zinc-300 tabular-nums">{custodyLogs.length} RECORDS</span>
        </div>

        {custodyLogs.length === 0 ? (
          <div className="py-6 text-center text-[11px] text-zinc-500">
            No custody records found in ledger.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="table-dense">
              <thead>
                <tr>
                  <th>Evidence ID</th>
                  <th>Filename</th>
                  <th>SHA-256 Digest</th>
                  <th>Size</th>
                  <th>Timestamp (UTC)</th>
                  <th>Officer</th>
                  <th>EXIF Telemetry</th>
                </tr>
              </thead>
              <tbody>
                {custodyLogs.map((log) => (
                  <tr key={log.evidence_id}>
                    <td className="text-zinc-100 font-bold">{log.evidence_id}</td>
                    <td>{log.filename}</td>
                    <td className="text-zinc-300 text-[10px]" title={log.sha256_hash}>
                      {log.sha256_hash}
                    </td>
                    <td>{log.file_size} B</td>
                    <td className="text-zinc-400">{log.created_at}</td>
                    <td>{log.investigator_id}</td>
                    <td className="text-zinc-500 text-[10px]">
                      {log.exif ? `${log.exif.camera_make} (${log.exif.gps_latitude}, ${log.exif.gps_longitude})` : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
