import React from 'react';
import { Cpu, Activity, Play, Lock, FolderOpen, Loader2, Award, ShieldCheck } from 'lucide-react';

export default function Header({
  casesList,
  activeCaseId,
  onSelectCase,
  onRunFullDemo,
  isRunningDemo,
  lastVerifyStatus,
  warrantCert
}) {
  return (
    <header className="bg-slate-900 border-b border-slate-800 px-6 py-3 flex flex-wrap items-center justify-between gap-4 sticky top-0 z-50">
      {/* Brand & System Identifier */}
      <div className="flex items-center gap-3">
        <div className="w-9 h-9 bg-sky-950 border border-sky-500/40 rounded flex items-center justify-center text-sky-400 font-bold shadow-[0_0_12px_rgba(56,189,248,0.2)]">
          FX
        </div>
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-base font-extrabold tracking-wider text-slate-100 uppercase">
              FORENSIX
            </h1>
            <span className="bg-sky-950 text-sky-400 border border-sky-800 text-[10px] font-mono px-2 py-0.5 rounded uppercase">
              LAW ENFORCEMENT EDGE v1.0
            </span>
          </div>
          <p className="text-xs text-slate-400 font-mono">
            CRIME SCENE RECONSTRUCTION & CRYPTOGRAPHIC CUSTODY PLATFORM
          </p>
        </div>
      </div>

      {/* Multi-Case Switcher Dropdown & Telemetry */}
      <div className="flex items-center gap-4 text-xs font-mono">
        <div className="flex items-center bg-slate-950 border border-slate-800 px-3 py-1.5 rounded gap-2">
          <FolderOpen className="w-4 h-4 text-sky-400" />
          <span className="text-slate-500">ACTIVE CASE:</span>
          <select
            value={activeCaseId}
            onChange={(e) => onSelectCase(e.target.value)}
            className="bg-slate-900 text-sky-300 font-bold border border-slate-700 rounded px-2 py-0.5 focus:outline-none focus:border-sky-500 cursor-pointer"
          >
            {casesList && casesList.length > 0 ? (
              casesList.map((c) => (
                <option key={c.case_id} value={c.case_id}>
                  {c.case_id}: {c.title}
                </option>
              ))
            ) : (
              <option value="CASE-2026-001">CASE-2026-001: Nightclub Alley Homicide</option>
            )}
          </select>
        </div>

        {/* Judicial Warrant Badge */}
        <div className="bg-amber-950/60 border border-amber-800 text-amber-300 px-3 py-1.5 rounded flex items-center gap-2">
          <ShieldCheck className="w-4 h-4 text-amber-400" />
          <span className="font-bold">
            {warrantCert?.warrant_number || 'WRT-2026-9904-SF'} (JUDICIALLY VERIFIED)
          </span>
        </div>

        {/* Cryptographic Ledger Badge */}
        <div className={`px-3 py-1.5 border rounded flex items-center gap-2 ${
          lastVerifyStatus === 'TAMPER_DETECTED'
            ? 'bg-red-950/60 border-red-800 text-red-400 animate-pulse'
            : 'bg-emerald-950/60 border-emerald-800 text-emerald-400'
        }`}>
          <Lock className="w-3.5 h-3.5" />
          <span className="font-bold">
            {lastVerifyStatus === 'TAMPER_DETECTED' ? 'CUSTODY ALERT: HASH MISMATCH' : 'SHA-256 LEDGER: VERIFIED'}
          </span>
        </div>
      </div>

      {/* Action Button: Run Full 7-Pillar Pipeline */}
      <div className="flex items-center gap-3">
        <button
          onClick={onRunFullDemo}
          disabled={isRunningDemo}
          className="bg-sky-600 hover:bg-sky-500 disabled:bg-slate-800 text-slate-950 font-bold px-4 py-2 rounded text-xs tracking-wider flex items-center gap-2 uppercase transition-all shadow-[0_0_15px_rgba(56,189,248,0.3)] cursor-pointer"
        >
          {isRunningDemo ? (
            <>
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
              <span>RUNNING PIPELINE...</span>
            </>
          ) : (
            <>
              <Play className="w-3.5 h-3.5 fill-current" />
              <span>EXECUTE PIPELINE</span>
            </>
          )}
        </button>
      </div>
    </header>
  );
}
