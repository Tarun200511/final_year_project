import React from 'react';
import { RefreshCw, Loader2, Shield, Scale, Bot, PanelLeft, PanelRight, Printer } from 'lucide-react';
import StatusBadge from './StatusBadge';

export default function Header({
  casesList,
  activeCaseId,
  onSelectCase,
  onRunFullDemo,
  isRunningDemo,
  lastVerifyStatus,
  warrantCert,
  courtroomMode,
  onToggleCourtroom,
  onToggleAgentDrawer,
  agentDrawerOpen,
  onToggleLeftRail,
  onToggleRightRail,
}) {
  const warrantStatus = warrantCert?.status === 'JUDICIALLY_VERIFIED_AND_SEALED' ? 'VERIFIED' : 'UNAVAILABLE';
  const custodyStatus = lastVerifyStatus === 'TAMPER_DETECTED' ? 'TAMPER_DETECTED' : 'VERIFIED';

  return (
    <header className="bg-[#0d1014] border-b border-[#232830] px-3 py-2 flex flex-wrap items-center justify-between gap-2 sticky top-0 z-50 font-mono no-print">
      {/* Left: Brand + Rail toggles */}
      <div className="flex items-center gap-2.5">
        <button
          type="button"
          onClick={onToggleLeftRail}
          title="Toggle Evidence Tree"
          className="p-1.5 border border-[#232830] hover:border-zinc-500 text-zinc-400 hover:text-zinc-100 rounded-sm cursor-pointer"
        >
          <PanelLeft className="w-3.5 h-3.5" />
        </button>

        <div className="flex items-center gap-2">
          <div className="w-6 h-6 bg-zinc-200 text-zinc-950 font-bold text-[11px] flex items-center justify-center rounded-sm tracking-tighter">
            FX
          </div>
          <div className="leading-tight">
            <div className="text-xs font-bold tracking-widest text-zinc-100 uppercase">
              FORENSIX <span className="text-[10px] font-normal text-zinc-500">LAB v1.0</span>
            </div>
            <div className="text-[9px] text-zinc-500 uppercase tracking-wider hidden sm:block">
              Edge Crime Scene Workstation
            </div>
          </div>
        </div>
      </div>

      {/* Center: Active Case + Real Provenance Badges */}
      <div className="flex flex-wrap items-center gap-2 text-[10px]">
        <select
          aria-label="Active Case"
          value={activeCaseId}
          onChange={(e) => onSelectCase(e.target.value)}
          className="bg-[#111419] text-zinc-200 border border-[#2a303a] rounded-sm px-2 py-1 focus:outline-none focus:border-zinc-400 cursor-pointer tabular-nums max-w-[270px]"
        >
          {casesList && casesList.length > 0 ? (
            casesList.map((c) => (
              <option key={c.case_id} value={c.case_id}>
                {c.case_id} — {c.title}
              </option>
            ))
          ) : (
            <option value={activeCaseId}>{activeCaseId}</option>
          )}
        </select>

        <div className="hidden md:flex items-center gap-1.5 border border-[#232830] bg-[#111419] px-2 py-1 rounded-sm">
          <Scale className="w-3 h-3 text-zinc-500" />
          <span className="text-zinc-400 tabular-nums">
            {warrantCert?.warrant_number || 'NO WARRANT'}
          </span>
          <StatusBadge status={warrantStatus} />
        </div>

        <div className="flex items-center gap-1.5 border border-[#232830] bg-[#111419] px-2 py-1 rounded-sm">
          <Shield className="w-3 h-3 text-zinc-500" />
          <span className="text-zinc-400">LEDGER</span>
          <StatusBadge status={custodyStatus} />
        </div>
      </div>

      {/* Right: Operational Controls */}
      <div className="flex items-center gap-1.5 text-[10px]">
        <button
          type="button"
          onClick={onRunFullDemo}
          disabled={isRunningDemo}
          className="px-2.5 py-1 bg-zinc-200 hover:bg-white disabled:bg-zinc-800 disabled:text-zinc-500 text-zinc-950 font-bold rounded-sm flex items-center gap-1.5 uppercase cursor-pointer"
        >
          {isRunningDemo ? (
            <Loader2 className="w-3 h-3 animate-spin" />
          ) : (
            <RefreshCw className="w-3 h-3" />
          )}
          <span>{isRunningDemo ? 'RUNNING' : 'RE-RUN'}</span>
        </button>

        <button
          type="button"
          onClick={onToggleAgentDrawer}
          className={`px-2 py-1 border rounded-sm flex items-center gap-1 font-bold uppercase cursor-pointer ${
            agentDrawerOpen
              ? 'border-zinc-300 bg-zinc-200 text-zinc-950'
              : 'border-[#2a303a] bg-[#111419] text-zinc-300 hover:border-zinc-500'
          }`}
        >
          <Bot className="w-3 h-3" />
          <span className="hidden sm:inline">AGENT</span>
        </button>

        <button
          type="button"
          onClick={onToggleCourtroom}
          className={`px-2 py-1 border rounded-sm flex items-center gap-1 font-bold uppercase cursor-pointer ${
            courtroomMode
              ? 'border-zinc-200 bg-zinc-100 text-zinc-950'
              : 'border-[#2a303a] bg-[#111419] text-zinc-300 hover:border-zinc-500'
          }`}
        >
          <Printer className="w-3 h-3" />
          <span className="hidden sm:inline">{courtroomMode ? 'COURT: ON' : 'COURT'}</span>
        </button>

        <button
          type="button"
          onClick={onToggleRightRail}
          title="Toggle Inspector"
          className="p-1.5 border border-[#232830] hover:border-zinc-500 text-zinc-400 hover:text-zinc-100 rounded-sm cursor-pointer"
        >
          <PanelRight className="w-3.5 h-3.5" />
        </button>
      </div>
    </header>
  );
}
