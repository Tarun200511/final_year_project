import React, { useState, useRef } from 'react';
import { BookOpen, Tag, Plus, Send, FileText, Download, User, Activity, Target, Thermometer, ShieldCheck, PenTool, CheckCircle, Car, ExternalLink } from 'lucide-react';

export default function CasebookModule({ caseMeta, notes, onAddNote, onExportReport, warrantCert, alprRecon }) {
  const [newNoteText, setNewNoteText] = useState('');
  const [author, setAuthor] = useState('INV-8802-DEF');
  const [signedStatus, setSignedStatus] = useState(null);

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
    ctx.strokeStyle = '#38bdf8';
    ctx.lineWidth = 2;
    ctx.lineTo(e.clientX - rect.left, e.clientY - rect.top);
    ctx.stroke();
  };

  const stopDrawing = () => {
    setIsDrawing(false);
  };

  const clearSignature = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    setSignedStatus(null);
  };

  const handleSealSignature = async () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const sigDataUrl = canvas.toDataURL('image/png');

    try {
      const formData = new FormData();
      formData.append('case_id', caseMeta?.case_id || 'CASE-2026-001');
      formData.append('investigator_id', author);
      formData.append('signature_b64', sigDataUrl);

      const res = await fetch('/api/v1/evidence/sign_off', {
        method: 'POST',
        body: formData
      });
      if (res.ok) {
        const data = await res.json();
        setSignedStatus(data);
      }
    } catch (err) {
      console.error('Error signing case dossier:', err);
    }
  };

  const handleOpenPdfCertificate = () => {
    const caseId = caseMeta?.case_id || 'CASE-2026-001';
    window.open(`/api/v1/evidence/pdf_certificate/${caseId}`, '_blank');
  };

  const handleNoteSubmit = (e) => {
    e.preventDefault();
    if (!newNoteText.trim()) return;
    onAddNote(caseMeta?.case_id || 'CASE-2026-001', newNoteText, author);
    setNewNoteText('');
  };

  const pathology = caseMeta?.pathology;
  const ballistics = caseMeta?.ballistics_dossier;
  const env = caseMeta?.environmental_telemetry;

  return (
    <div className="space-y-6 font-mono">
      {/* Controls & Header */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-sky-950/60 border border-sky-800/60 rounded text-sky-400">
            <BookOpen className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-sm font-bold tracking-wider text-slate-100 uppercase">
              INVESTIGATOR DOSSIER, ALPR RECONNAISSANCE & COURT EXHIBIT MANIFEST
            </h2>
            <p className="text-xs text-slate-400">
              Pathology Briefing • ALPR Getaway License Plate • Environmental Telemetry • Digital Officer Sign-off
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleOpenPdfCertificate}
            className="bg-sky-600 hover:bg-sky-500 text-slate-950 font-bold px-3 py-1.5 rounded text-xs flex items-center gap-2 transition-all cursor-pointer shadow-[0_0_12px_rgba(56,189,248,0.3)] uppercase"
          >
            <ExternalLink className="w-3.5 h-3.5" />
            <span>PRINT MASTER COURT PDF CERTIFICATE</span>
          </button>

          <button
            onClick={onExportReport}
            className="bg-emerald-600 hover:bg-emerald-500 text-slate-950 font-bold px-3 py-1.5 rounded text-xs flex items-center gap-2 transition-all cursor-pointer shadow-[0_0_12px_rgba(16,185,129,0.3)] uppercase"
          >
            <Download className="w-3.5 h-3.5" />
            <span>EXPORT COURT JSON REPORT</span>
          </button>
        </div>
      </div>

      {/* Judicial Warrant Certificate Banner */}
      {warrantCert && (
        <div className="bg-amber-950/30 border border-amber-800/80 p-4 rounded-lg grid grid-cols-1 md:grid-cols-4 gap-4 text-xs">
          <div>
            <span className="text-amber-500 block font-bold flex items-center gap-1">
              <ShieldCheck className="w-4 h-4 text-amber-400" /> JUDICIAL WARRANT NUMBER:
            </span>
            <strong className="text-amber-300 text-sm">{warrantCert.warrant_number}</strong>
          </div>
          <div>
            <span className="text-amber-500 block font-bold">ISSUING JUDGE:</span>
            <strong className="text-slate-200">{warrantCert.issuing_judge}</strong>
          </div>
          <div>
            <span className="text-amber-500 block font-bold">COURT JURISDICTION:</span>
            <strong className="text-slate-300 text-[11px]">{warrantCert.court_jurisdiction}</strong>
          </div>
          <div>
            <span className="text-amber-500 block font-bold">LEGAL ADMISSIBILITY:</span>
            <strong className="text-emerald-400 text-xs">4TH AMENDMENT COMPLIANT</strong>
          </div>
        </div>
      )}

      {/* Forensic Intelligence & ALPR Dossiers Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        {/* ALPR Getaway Vehicle Reconnaissance Card */}
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
          <div className="flex items-center justify-between border-b border-slate-800 pb-2 text-cyan-400 font-bold text-xs uppercase">
            <span className="flex items-center gap-2">
              <Car className="w-4 h-4" /> ALPR GETAWAY VEHICLE
            </span>
            <span>98.4% OCR</span>
          </div>

          <div className="space-y-1.5 text-xs text-slate-300">
            <div><span className="text-slate-500">PLATE #:</span> <strong className="text-cyan-300 text-sm block font-mono">{alprRecon?.license_plate_number || '7XYZ982'}</strong></div>
            <div><span className="text-slate-500">MAKE / MODEL:</span> <strong className="text-slate-200">{alprRecon?.vehicle?.make_model || 'Dodge Charger Pursuit'}</strong></div>
            <div><span className="text-slate-500">COLOR / TYPE:</span> <strong className="text-amber-300">{alprRecon?.vehicle?.color || 'Black'} ({alprRecon?.vehicle?.type || 'SEDAN_TACTICAL'})</strong></div>
          </div>
        </div>

        {/* Pathology Dossier Card */}
        {pathology && (
          <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2 text-red-400 font-bold text-xs uppercase">
              <span className="flex items-center gap-2">
                <Activity className="w-4 h-4" /> VICTIM PATHOLOGY
              </span>
              <span>{pathology.blood_type}</span>
            </div>

            <div className="space-y-1.5 text-xs text-slate-300">
              <div><span className="text-slate-500">VICTIM ID:</span> <strong className="text-slate-200">{pathology.victim_id} ({pathology.victim_gender}, {pathology.victim_age} y/o)</strong></div>
              <div><span className="text-slate-500">ESTIMATED TOD:</span> <strong className="text-amber-300">{pathology.estimated_tod}</strong></div>
              <div><span className="text-slate-500">CAUSE OF DEATH:</span> <strong className="text-red-300">{pathology.cause_of_death}</strong></div>
            </div>
          </div>
        )}

        {/* Ballistics & Weapon Dossier Card */}
        {ballistics && (
          <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2 text-amber-400 font-bold text-xs uppercase">
              <span className="flex items-center gap-2">
                <Target className="w-4 h-4" /> WEAPON & BALLISTICS
              </span>
              <span>{ballistics.firearm_calibre}</span>
            </div>

            <div className="space-y-1.5 text-xs text-slate-300">
              <div><span className="text-slate-500">WEAPON RECOVERED:</span> <strong className="text-slate-200">{ballistics.weapon_recovered}</strong></div>
              <div><span className="text-slate-500">SERIAL NUMBER:</span> <strong className="text-cyan-300">{ballistics.serial_number}</strong></div>
              <div><span className="text-slate-500">RIFLING TWIST:</span> <strong className="text-amber-300">{ballistics.rifling_twist_rate}</strong></div>
            </div>
          </div>
        )}

        {/* Environmental Sensor Telemetry Card */}
        {env && (
          <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2 text-cyan-400 font-bold text-xs uppercase">
              <span className="flex items-center gap-2">
                <Thermometer className="w-4 h-4" /> ENVIRONMENTAL TELEMETRY
              </span>
              <span>{env.ambient_temperature_c}°C</span>
            </div>

            <div className="space-y-1.5 text-xs text-slate-300">
              <div><span className="text-slate-500">RELATIVE HUMIDITY:</span> <strong className="text-slate-200">{env.relative_humidity_percent}% RH</strong></div>
              <div><span className="text-slate-500">SURFACE MATERIAL:</span> <strong className="text-cyan-300">{env.surface_material}</strong></div>
              <div><span className="text-slate-500">POROSITY INDEX:</span> <strong className="text-emerald-300">{env.surface_porosity_index}</strong></div>
            </div>
          </div>
        )}
      </div>

      {/* Digital Officer Signature Canvas & Case Notes Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left: Digital Officer Signature Pad */}
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
          <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 text-sky-400 font-bold uppercase">
            <span className="flex items-center gap-2">
              <PenTool className="w-4 h-4 text-sky-400" /> LEAD DETECTIVE DIGITAL SIGNATURE PAD
            </span>
            <span className="text-slate-400">CRYPTOGRAPHIC SEAL</span>
          </div>

          <p className="text-[11px] text-slate-400">
            Draw officer signature below to bind evidence payload with digital SHA-256 seal prior to court transfer.
          </p>

          <div className="bg-slate-950 border border-slate-800 rounded p-2 flex justify-center">
            <canvas
              ref={canvasRef}
              width={420}
              height={140}
              onMouseDown={startDrawing}
              onMouseMove={draw}
              onMouseUp={stopDrawing}
              onMouseLeave={stopDrawing}
              className="bg-slate-950 border border-slate-800 rounded cursor-crosshair"
            />
          </div>

          <div className="flex items-center justify-between">
            <button
              onClick={clearSignature}
              className="bg-slate-800 hover:bg-slate-700 text-slate-300 px-3 py-1 rounded text-xs transition-all cursor-pointer"
            >
              CLEAR SIGNATURE
            </button>

            <button
              onClick={handleSealSignature}
              className="bg-sky-600 hover:bg-sky-500 text-slate-950 font-bold px-4 py-1.5 rounded text-xs flex items-center gap-2 transition-all cursor-pointer shadow-[0_0_12px_rgba(56,189,248,0.3)] uppercase"
            >
              <CheckCircle className="w-3.5 h-3.5" />
              <span>SEAL & SIGN DOSSIER</span>
            </button>
          </div>

          {signedStatus && (
            <div className="bg-emerald-950/60 border border-emerald-800 p-3 rounded text-xs space-y-1 text-emerald-300">
              <div className="font-bold flex items-center gap-2">
                <CheckCircle className="w-4 h-4 text-emerald-400" /> STATUS: {signedStatus.status}
              </div>
              <div className="text-[10px] text-slate-400">SIGNATURE SHA-256 HASH: {signedStatus.signature_sha256_hash}</div>
              <div className="text-[10px] text-emerald-400">COURT STATUS: {signedStatus.court_admissibility_status}</div>
            </div>
          )}
        </div>

        {/* Right: Add & View Case Notes */}
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
          <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 text-slate-200 font-bold uppercase">
            <span className="flex items-center gap-2">
              <FileText className="w-4 h-4 text-emerald-400" /> RECORDED CASE LOG ENTRIES ({notes?.length || 0})
            </span>
          </div>

          <form onSubmit={handleNoteSubmit} className="space-y-2 text-xs">
            <textarea
              rows={2}
              value={newNoteText}
              onChange={(e) => setNewNoteText(e.target.value)}
              placeholder="Add investigator note..."
              className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-slate-200 focus:outline-none focus:border-sky-500"
            />
            <button
              type="submit"
              className="bg-sky-600 hover:bg-sky-500 text-slate-950 font-bold px-3 py-1 rounded text-xs flex items-center gap-2 transition-all cursor-pointer uppercase"
            >
              <Send className="w-3 h-3" />
              <span>RECORD NOTE</span>
            </button>
          </form>

          <div className="h-[140px] overflow-y-auto space-y-2 pr-1">
            {notes && notes.length > 0 ? (
              notes.map((n, idx) => (
                <div key={idx} className="bg-slate-950 border border-slate-800 p-2 rounded text-xs space-y-1">
                  <div className="flex justify-between items-center text-[10px]">
                    <span className="text-sky-400 font-bold">{n.id} • {n.author}</span>
                    <span className="text-slate-500">{n.timestamp}</span>
                  </div>
                  <p className="text-slate-300 text-[11px]">{n.text}</p>
                </div>
              ))
            ) : (
              <div className="text-slate-600 text-xs text-center pt-8">
                NO CASE NOTES RECORDED.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
