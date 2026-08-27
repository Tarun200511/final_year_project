import React, { useState } from 'react';
import { Lock, Upload, ShieldCheck, AlertTriangle, FileCheck, RefreshCw, Key, Download } from 'lucide-react';

export default function ChainOfCustodyModule({
  custodyLogs,
  onVerifyEvidence,
  onUploadEvidence,
  onSimulateTamper,
  onExportReport,
  verifyResult
}) {
  const [selectedEvidenceId, setSelectedEvidenceId] = useState('');
  const [isVerifying, setIsVerifying] = useState(false);
  const [isDragOver, setIsDragOver] = useState(false);

  const handleVerify = async () => {
    if (!selectedEvidenceId) return;
    setIsVerifying(true);
    await onVerifyEvidence(selectedEvidenceId);
    setIsVerifying(false);
  };

  const handleSimulateTamperClick = async () => {
    if (!selectedEvidenceId) return;
    setIsVerifying(true);
    await onSimulateTamper(selectedEvidenceId);
    setIsVerifying(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      onUploadEvidence(e.dataTransfer.files[0]);
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragOver(true);
  };

  const handleDragLeave = () => {
    setIsDragOver(false);
  };

  const handleFileInput = (e) => {
    if (e.target.files && e.target.files[0]) {
      onUploadEvidence(e.target.files[0]);
    }
  };

  return (
    <div className="space-y-6 font-mono">
      {/* Top Banner */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-sky-950/60 border border-sky-800/60 rounded text-sky-400">
            <Lock className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-sm font-bold tracking-wider text-slate-100 uppercase">
              PILLAR 4: IMMUTABLE CHAIN-OF-CUSTODY & CRYPTOGRAPHIC LEDGER
            </h2>
            <p className="text-xs text-slate-400">
              SHA-256 Cryptographic Hash • EXIF Sensor Metadata Verification • Hardware Trust Seal • Court Report Export
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={onExportReport}
            className="bg-emerald-600 hover:bg-emerald-500 text-slate-950 font-bold px-4 py-1.5 rounded text-xs flex items-center gap-2 transition-all cursor-pointer shadow-[0_0_12px_rgba(16,185,129,0.3)] uppercase"
          >
            <Download className="w-3.5 h-3.5" />
            <span>EXPORT COURT REPORT</span>
          </button>
        </div>
      </div>

      {/* Main Dual Grid: Drag & Drop Ingestion vs SHA-256 Verification */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left: Drag & Drop Field Ingestion Dropzone */}
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
          <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 text-slate-200 font-bold uppercase">
            <span className="flex items-center gap-2">
              <Upload className="w-4 h-4 text-sky-400" /> LIVE FIELD EVIDENCE DRAG & DROP INGESTION
            </span>
          </div>

          <div
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            className={`w-full h-[180px] border-2 border-dashed rounded-lg flex flex-col items-center justify-center p-6 text-center transition-all cursor-pointer ${
              isDragOver
                ? 'border-sky-400 bg-sky-950/40 text-sky-200 scale-[1.01]'
                : 'border-slate-700 bg-slate-950 hover:border-slate-600 text-slate-400'
            }`}
          >
            <Upload className="w-8 h-8 text-sky-400 mb-2 animate-bounce" />
            <div className="text-xs font-bold text-slate-200 mb-1">
              DRAG & DROP EVIDENCE PHOTO / BINARY FILE HERE
            </div>
            <div className="text-[10px] text-slate-400 mb-3">
              Instantly calculates SHA-256 hash, extracts EXIF GPS telemetry, and seals in SQLite audit log
            </div>
            <label className="bg-sky-600 hover:bg-sky-500 text-slate-950 font-bold px-3 py-1 rounded text-xs cursor-pointer uppercase">
              BROWSE FILES
              <input type="file" onChange={handleFileInput} className="hidden" />
            </label>
          </div>
        </div>

        {/* Right: Cryptographic SHA-256 Verification & Tamper Simulation */}
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
          <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 text-slate-200 font-bold uppercase">
            <span className="flex items-center gap-2">
              <Key className="w-4 h-4 text-amber-400" /> SHA-256 INTEGRITY VERIFIER & TAMPER TEST
            </span>
          </div>

          <div className="space-y-3 text-xs">
            <div className="space-y-1">
              <label className="text-slate-400">SELECT REGISTERED EVIDENCE ITEM:</label>
              <select
                value={selectedEvidenceId}
                onChange={(e) => setSelectedEvidenceId(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 text-slate-200 rounded p-2 focus:outline-none focus:border-sky-500 cursor-pointer"
              >
                <option value="">-- SELECT EVIDENCE ITEM --</option>
                {custodyLogs.map((log) => (
                  <option key={log.evidence_id} value={log.evidence_id}>
                    {log.evidence_id} ({log.filename})
                  </option>
                ))}
              </select>
            </div>

            <div className="flex items-center gap-3 pt-1">
              <button
                onClick={handleVerify}
                disabled={!selectedEvidenceId || isVerifying}
                className="flex-1 bg-emerald-600 hover:bg-emerald-500 disabled:bg-slate-800 text-slate-950 font-bold py-2 rounded text-xs flex items-center justify-center gap-2 transition-all cursor-pointer uppercase"
              >
                <ShieldCheck className="w-4 h-4" />
                <span>VERIFY INTEGRITY</span>
              </button>

              <button
                onClick={handleSimulateTamperClick}
                disabled={!selectedEvidenceId || isVerifying}
                className="flex-1 bg-red-600 hover:bg-red-500 disabled:bg-slate-800 text-slate-950 font-bold py-2 rounded text-xs flex items-center justify-center gap-2 transition-all cursor-pointer uppercase shadow-[0_0_12px_rgba(239,68,68,0.3)]"
              >
                <AlertTriangle className="w-4 h-4" />
                <span>SIMULATE TAMPER ALERT</span>
              </button>
            </div>

            {verifyResult && (
              <div className={`p-3 rounded border text-xs space-y-1 ${
                verifyResult.status === 'TAMPER_DETECTED'
                  ? 'bg-red-950/60 border-red-800 text-red-300'
                  : 'bg-emerald-950/60 border-emerald-800 text-emerald-300'
              }`}>
                <div className="font-bold uppercase flex items-center gap-2">
                  {verifyResult.status === 'TAMPER_DETECTED' ? <AlertTriangle className="w-4 h-4 text-red-400 animate-pulse" /> : <FileCheck className="w-4 h-4 text-emerald-400" />}
                  <span>STATUS: {verifyResult.status}</span>
                </div>
                <div className="text-[10px] text-slate-400">EVIDENCE ID: {verifyResult.evidence_id}</div>
                <div className="text-[10px] text-slate-400">EXPECTED HASH: {verifyResult.expected_hash}</div>
                <div className="text-[10px] text-slate-400">COMPUTED HASH: {verifyResult.computed_hash}</div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Immutable Audit Ledger Table */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
        <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 text-slate-200 font-bold uppercase">
          <span>IMMUTABLE SQLITE CHAIN-OF-CUSTODY AUDIT LEDGER</span>
          <span className="text-sky-400">{custodyLogs.length} SEALED RECORDS</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse table-dense text-xs">
            <thead>
              <tr>
                <th>EVIDENCE ID</th>
                <th>FILENAME</th>
                <th>SHA-256 CRYPTOGRAPHIC HASH</th>
                <th>FILE SIZE</th>
                <th>TIMESTAMP (UTC)</th>
                <th>OFFICER ID</th>
                <th>EXIF CAMERA TELEMETRY</th>
              </tr>
            </thead>
            <tbody>
              {custodyLogs && custodyLogs.map((log) => (
                <tr key={log.evidence_id} className="hover:bg-slate-800/60 transition-colors">
                  <td className="text-sky-400 font-bold">{log.evidence_id}</td>
                  <td className="text-slate-200">{log.filename}</td>
                  <td className="text-amber-400 font-mono text-[10px]">{log.sha256_hash}</td>
                  <td className="text-slate-400">{log.file_size} B</td>
                  <td className="text-slate-300">{log.created_at}</td>
                  <td className="text-emerald-400 font-bold">{log.investigator_id}</td>
                  <td className="text-slate-400 text-[10px]">
                    {log.exif ? `${log.exif.camera_make} (${log.exif.gps_latitude}, ${log.exif.gps_longitude})` : 'EXIF SEALED'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
