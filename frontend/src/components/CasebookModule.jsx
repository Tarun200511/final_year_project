import React, { useState, useRef } from 'react';
import { BookOpen, Send, FileText, Download, Activity, Target, Thermometer, ShieldCheck, PenTool, CheckCircle, Car, ExternalLink, Loader2 } from 'lucide-react';
import StatusBadge from './StatusBadge';

export default function CasebookModule({ caseMeta, notes, onAddNote, onExportReport, warrantCert, alprRecon }) {
  const [newNoteText, setNewNoteText] = useState('');
  const [author] = useState('INV-8802-DEF');
  const [signedStatus, setSignedStatus] = useState(null);
  const [signLoading, setSignLoading] = useState(false);
  const [signError, setSignError] = useState(null);
  const [noteLoading, setNoteLoading] = useState(false);
  const [noteError, setNoteError] = useState(null);

  const canvasRef = useRef(null);
  const [isDrawing, setIsDrawing] = useState(false);

  const startDrawing = (e) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const rect = canvas.getBoundingClientRect();
    ctx.beginPath();
    ctx.moveTo(e.clientX - rect.left, e.clientY - rect.top);
    setIsDrawing(true);
  };

  const draw = (e) => {
    if (!isDrawing) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const rect = canvas.getBoundingClientRect();
    ctx.strokeStyle = '#e5e7eb';
    ctx.lineWidth = 2;
    ctx.lineTo(e.clientX - rect.left, e.clientY - rect.top);
    ctx.stroke();
  };

  const stopDrawing = () => setIsDrawing(false);

  const clearSignature = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    setSignedStatus(null);
    setSignError(null);
  };

  const handleSealSignature = async () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    setSignLoading(true);
    setSignError(null);
    try {
      const sigDataUrl = canvas.toDataURL('image/png');
      const formData = new FormData();
      formData.append('case_id', caseMeta?.case_id || 'CASE-2026-001');
      formData.append('investigator_id', author);
      formData.append('signature_b64', sigDataUrl);

      const res = await fetch('/api/v1/evidence/sign_off', { method: 'POST', body: formData });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      setSignedStatus(data);
    } catch (err) {
      setSignError(err.message);
    } finally {
      setSignLoading(false);
    }
  };

  const handleOpenPdfCertificate = () => {
    const caseId = caseMeta?.case_id || 'CASE-2026-001';
    window.open(`/api/v1/evidence/pdf_certificate/${encodeURIComponent(caseId)}`, '_blank');
  };

  const handleNoteSubmit = async (e) => {
    e.preventDefault();
    if (!newNoteText.trim()) return;
    setNoteLoading(true);
    setNoteError(null);
    try {
      await onAddNote(caseMeta?.case_id || 'CASE-2026-001', newNoteText.trim(), author);
      setNewNoteText('');
    } catch (err) {
      setNoteError(err.message);
    } finally {
      setNoteLoading(false);
    }
  };

  const pathology = caseMeta?.pathology;
  const ballistics = caseMeta?.ballistics_dossier;
  const env = caseMeta?.environmental_telemetry;
  const warrantOk = warrantCert?.status === 'JUDICIALLY_VERIFIED_AND_SEALED';
  const alprStatus = alprRecon?.status || 'OCR_UNAVAILABLE';

  return (
    <div className="space-y-4 font-mono">
      {/* Header */}
      <div className="fx-panel p-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <BookOpen className="w-4 h-4 text-zinc-300" />
          <div>
            <h2 className="text-xs font-bold tracking-wider text-zinc-100 uppercase">
              CASEBOOK, WARRANT, ALPR &amp; OFFICER SIGN-OFF
            </h2>
            <p className="text-[11px] text-zinc-400">
              Pathology briefing, ALPR OCR status, environmental telemetry, SQLite notes, and signature seal
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleOpenPdfCertificate}
            className="px-2.5 py-1.5 border border-[#323944] bg-[#161a21] hover:border-zinc-500 text-zinc-200 font-bold rounded-sm text-[10px] flex items-center gap-1.5 cursor-pointer uppercase"
          >
            <ExternalLink className="w-3.5 h-3.5" />
            <span>PRINT HTML CERT</span>
          </button>
          <button
            type="button"
            onClick={onExportReport}
            className="px-2.5 py-1.5 bg-zinc-200 hover:bg-white text-zinc-950 font-bold rounded-sm text-[10px] flex items-center gap-1.5 cursor-pointer uppercase"
          >
            <Download className="w-3.5 h-3.5" />
            <span>EXPORT JSON</span>
          </button>
        </div>
      </div>

      {/* Warrant Record Banner */}
      <div className="fx-panel p-3.5 grid grid-cols-1 md:grid-cols-4 gap-3 text-[11px] tabular-nums">
        <div>
          <span className="text-[9px] text-zinc-500 uppercase flex items-center gap-1 mb-0.5">
            <ShieldCheck className="w-3 h-3" /> WARRANT NUMBER
          </span>
          <strong className="text-zinc-100">{warrantCert?.warrant_number || 'UNAVAILABLE'}</strong>
        </div>
        <div>
          <span className="text-[9px] text-zinc-500 uppercase block mb-0.5">ISSUING COURT / JUDGE</span>
          <span className="text-zinc-300">{warrantCert?.issuing_judge || '—'}</span>
        </div>
        <div>
          <span className="text-[9px] text-zinc-500 uppercase block mb-0.5">JURISDICTION</span>
          <span className="text-zinc-400 text-[10px]">{warrantCert?.court_jurisdiction || '—'}</span>
        </div>
        <div>
          <span className="text-[9px] text-zinc-500 uppercase block mb-1">STATUS</span>
          <StatusBadge status={warrantOk ? 'VERIFIED' : 'UNAVAILABLE'} label={warrantCert?.status || 'UNAVAILABLE'} />
        </div>
      </div>

      {/* Dense Dossier Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3">
        <div className="fx-panel p-3 space-y-2">
          <div className="fx-section-header flex items-center justify-between">
            <span className="flex items-center gap-1.5"><Car className="w-3.5 h-3.5" /> ALPR OCR</span>
            <StatusBadge status={alprStatus} />
          </div>
          <div className="space-y-1 text-[11px] text-zinc-300 tabular-nums">
            <div><span className="text-zinc-500">Engine:</span> {alprRecon?.ocr_engine || 'none'}</div>
            <div><span className="text-zinc-500">Plate:</span> <strong className="text-zinc-100">{alprRecon?.plate_text || 'UNAVAILABLE'}</strong></div>
            <div><span className="text-zinc-500">Conf:</span> {alprRecon?.ocr_confidence_percent ? `${alprRecon.ocr_confidence_percent}%` : '0.0%'}</div>
            <div><span className="text-zinc-500">Join:</span> {alprRecon?.match_source || 'unmatched'}</div>
            {alprRecon?.vehicle && (
              <div><span className="text-zinc-500">Vehicle:</span> {alprRecon.vehicle.make_model} ({alprRecon.vehicle.color})</div>
            )}
          </div>
        </div>

        {pathology && (
          <div className="fx-panel p-3 space-y-2">
            <div className="fx-section-header flex items-center justify-between">
              <span className="flex items-center gap-1.5"><Activity className="w-3.5 h-3.5" /> PATHOLOGY</span>
              <span className="text-zinc-300">{pathology.blood_type}</span>
            </div>
            <div className="space-y-1 text-[11px] text-zinc-300 tabular-nums">
              <div><span className="text-zinc-500">ID:</span> {pathology.victim_id} ({pathology.victim_gender}, {pathology.victim_age})</div>
              <div><span className="text-zinc-500">TOD:</span> {pathology.estimated_tod}</div>
              <div><span className="text-zinc-500">Cause:</span> {pathology.cause_of_death}</div>
            </div>
          </div>
        )}

        {ballistics && (
          <div className="fx-panel p-3 space-y-2">
            <div className="fx-section-header flex items-center justify-between">
              <span className="flex items-center gap-1.5"><Target className="w-3.5 h-3.5" /> WEAPON</span>
              <span className="text-zinc-300">{ballistics.firearm_calibre}</span>
            </div>
            <div className="space-y-1 text-[11px] text-zinc-300 tabular-nums">
              <div><span className="text-zinc-500">Item:</span> {ballistics.weapon_recovered}</div>
              <div><span className="text-zinc-500">Serial:</span> {ballistics.serial_number}</div>
              <div><span className="text-zinc-500">Twist:</span> {ballistics.rifling_twist_rate}</div>
            </div>
          </div>
        )}

        {env && (
          <div className="fx-panel p-3 space-y-2">
            <div className="fx-section-header flex items-center justify-between">
              <span className="flex items-center gap-1.5"><Thermometer className="w-3.5 h-3.5" /> ENVIRONMENT</span>
              <span className="text-zinc-300 tabular-nums">{env.ambient_temperature_c}°C</span>
            </div>
            <div className="space-y-1 text-[11px] text-zinc-300 tabular-nums">
              <div><span className="text-zinc-500">RH:</span> {env.relative_humidity_percent}%</div>
              <div><span className="text-zinc-500">Surface:</span> {env.surface_material}</div>
              <div><span className="text-zinc-500">Porosity:</span> {env.surface_porosity_index}</div>
            </div>
          </div>
        )}
      </div>

      {/* Signature & Case Notes */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="fx-panel p-4 space-y-3">
          <div className="fx-section-header flex items-center justify-between">
            <span className="flex items-center gap-1.5"><PenTool className="w-3.5 h-3.5" /> OFFICER SIGNATURE SEAL</span>
            <span className="text-zinc-500">{author}</span>
          </div>
          <div className="fx-inset p-2 flex justify-center">
            <canvas
              ref={canvasRef}
              width={420}
              height={120}
              onMouseDown={startDrawing}
              onMouseMove={draw}
              onMouseUp={stopDrawing}
              onMouseLeave={stopDrawing}
              className="bg-[#0a0c0f] border border-[#232830] rounded-sm cursor-crosshair max-w-full"
            />
          </div>
          <div className="flex items-center justify-between gap-2">
            <button
              type="button"
              onClick={clearSignature}
              className="px-2.5 py-1 border border-[#323944] text-zinc-300 hover:border-zinc-500 rounded-sm text-[10px] cursor-pointer uppercase"
            >
              CLEAR
            </button>
            <button
              type="button"
              onClick={handleSealSignature}
              disabled={signLoading}
              className="px-3 py-1 bg-zinc-200 hover:bg-white disabled:bg-zinc-800 disabled:text-zinc-500 text-zinc-950 font-bold rounded-sm text-[10px] flex items-center gap-1.5 cursor-pointer uppercase"
            >
              {signLoading ? <Loader2 className="w-3 h-3 animate-spin" /> : <CheckCircle className="w-3 h-3" />}
              <span>{signLoading ? 'SEALING...' : 'SIGN & SEAL'}</span>
            </button>
          </div>
          {signError && <div className="text-[10px] text-red-300 border border-red-800/70 bg-red-950/30 p-2 rounded-sm">{signError}</div>}
          {signedStatus && (
            <div className="fx-inset p-2.5 text-[10px] space-y-1 tabular-nums">
              <StatusBadge status="VERIFIED" label={signedStatus.status} />
              <div className="text-zinc-400 break-all">SHA-256: {signedStatus.signature_sha256_hash}</div>
              <div className="text-zinc-500">{signedStatus.signature_timestamp}</div>
            </div>
          )}
        </div>

        <div className="fx-panel p-4 space-y-3">
          <div className="fx-section-header flex items-center justify-between">
            <span className="flex items-center gap-1.5"><FileText className="w-3.5 h-3.5" /> CASE NOTES ({notes?.length || 0})</span>
            <StatusBadge status="VERIFIED" label="SQLITE" />
          </div>
          <form onSubmit={handleNoteSubmit} className="space-y-2 text-[11px]">
            <textarea
              rows={2}
              value={newNoteText}
              onChange={(e) => setNewNoteText(e.target.value)}
              placeholder="Record investigator note (persisted to SQLite)..."
              className="w-full fx-inset p-2 text-zinc-200 focus:outline-none focus:border-zinc-500"
            />
            <div className="flex items-center justify-between gap-2">
              <button
                type="submit"
                disabled={noteLoading || !newNoteText.trim()}
                className="px-3 py-1 bg-zinc-200 hover:bg-white disabled:bg-zinc-800 disabled:text-zinc-500 text-zinc-950 font-bold rounded-sm text-[10px] flex items-center gap-1.5 cursor-pointer uppercase"
              >
                {noteLoading ? <Loader2 className="w-3 h-3 animate-spin" /> : <Send className="w-3 h-3" />}
                <span>{noteLoading ? 'SAVING...' : 'RECORD NOTE'}</span>
              </button>
              {noteError && <span className="text-[10px] text-red-300">{noteError}</span>}
            </div>
          </form>

          <div className="h-[150px] overflow-y-auto space-y-1.5 pr-1">
            {notes && notes.length > 0 ? (
              notes.map((n, idx) => (
                <div key={n.id || idx} className="fx-inset p-2 text-[11px] space-y-0.5 tabular-nums">
                  <div className="flex justify-between items-center text-[10px]">
                    <span className="text-zinc-200 font-bold">{n.id} • {n.author}</span>
                    <span className="text-zinc-500">{n.timestamp}</span>
                  </div>
                  <p className="text-zinc-400 text-[11px]">{n.text}</p>
                </div>
              ))
            ) : (
              <div className="text-zinc-600 text-[11px] text-center pt-8">No case notes recorded.</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
