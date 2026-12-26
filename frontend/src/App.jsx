import React, { useState, useEffect, useCallback } from 'react';
import Header from './components/Header';
import BPAModule from './components/BPAModule';
import FootprintModule from './components/FootprintModule';
import EvidenceGraphModule from './components/EvidenceGraphModule';
import ChainOfCustodyModule from './components/ChainOfCustodyModule';
import CasebookModule from './components/CasebookModule';
import BallisticsModule from './components/BallisticsModule';
import SuspectProfilerModule from './components/SuspectProfilerModule';
import LiDARModule from './components/LiDARModule';
import LegalFIRModule from './components/LegalFIRModule';
import FaceModule from './components/FaceModule';
import GroundedAgentPanel from './components/GroundedAgentPanel';
import AgentWorkbenchModule from './components/AgentWorkbenchModule';
import FeatureLoadingScreen from './components/FeatureLoadingScreen';
import StatusBadge from './components/StatusBadge';
import {
  Crosshair, Footprints, Network, Lock, LayoutGrid, BookOpen,
  Target, UserCheck, Radio, Scale, ScanFace, Bot, ChevronRight, X, AlertCircle, Cpu,
} from 'lucide-react';

const API_BASE = '/api/v1';

const NAV_ITEMS = [
  { id: 'overview', label: 'OVERVIEW', icon: LayoutGrid, simulated: false },
  { id: 'bpa', label: '3D BPA & FLUIDS', icon: Crosshair, simulated: false },
  { id: 'footprint', label: 'SHOE MATCHER', icon: Footprints, simulated: false },
  { id: 'graph', label: 'SPATIAL GRAPH', icon: Network, simulated: false },
  { id: 'face', label: 'FACE INTEL', icon: ScanFace, simulated: false },
  { id: 'ballistics', label: '3D BALLISTICS', icon: Target, simulated: true },
  { id: 'profiler', label: 'SUSPECT PROFILER', icon: UserCheck, simulated: false },
  { id: 'lidar', label: '3D LiDAR SCANNER', icon: Radio, simulated: true },
  { id: 'casebook', label: 'CASEBOOK & ALPR', icon: BookOpen, simulated: false },
  { id: 'legal', label: 'FIR & CONSTITUTION', icon: Scale, simulated: false },
  { id: 'agent', label: 'GROUNDED AGENT', icon: Bot, simulated: false },
  { id: 'workbench', label: 'WORKBENCH', icon: Cpu, simulated: false },
  { id: 'custody', label: 'CUSTODY LEDGER', icon: Lock, simulated: false },
];

export default function App() {
  const [activeTab, setActiveTab] = useState('overview');
  const [transitionTab, setTransitionTab] = useState(null);
  const [courtroomMode, setCourtroomMode] = useState(false);
  const [leftRailOpen, setLeftRailOpen] = useState(true);
  const [rightRailOpen, setRightRailOpen] = useState(true);
  const [agentDrawerOpen, setAgentDrawerOpen] = useState(false);

  const [casesList, setCasesList] = useState([]);
  const [activeCaseId, setActiveCaseId] = useState('CASE-2026-001');
  const [caseMeta, setCaseMeta] = useState(null);
  const [warrantCert, setWarrantCert] = useState(null);
  const [alprRecon, setAlprRecon] = useState(null);
  const [faceSummary, setFaceSummary] = useState(null);
  const [firRecommendation, setFirRecommendation] = useState(null);
  const [caseNotes, setCaseNotes] = useState([]);
  const [citations, setCitations] = useState([]);
  const [groundedClaims, setGroundedClaims] = useState([]);
  const [isRunningDemo, setIsRunningDemo] = useState(false);
  const [bpaData, setBpaData] = useState(null);
  const [footprintData, setFootprintData] = useState(null);
  const [graphData, setGraphData] = useState(null);
  const [ballisticsData, setBallisticsData] = useState(null);
  const [profilerData, setProfilerData] = useState(null);
  const [lidarData, setLidarData] = useState(null);
  const [custodyLogs, setCustodyLogs] = useState([]);
  const [verifyResult, setVerifyResult] = useState(null);
  const [highlightedSourceId, setHighlightedSourceId] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [apiError, setApiError] = useState(null);

  const handleFocusEvidence = useCallback((sourceId) => {
    setHighlightedSourceId(sourceId || null);
    if (!sourceId) return;
    const upper = String(sourceId).toUpperCase();
    if (upper.startsWith('BPA') || upper.startsWith('DROP')) {
      setActiveTab('bpa');
    } else if (upper.startsWith('FOOT') || upper.startsWith('SHOE')) {
      setActiveTab('footprint');
    } else if (upper.startsWith('CUSTODY') || upper.startsWith('WRT')) {
      setActiveTab('custody');
    }
  }, []);

  const fetchCustodyLogs = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/custody/logs`);
      if (res.ok) {
        const data = await res.json();
        setCustodyLogs(data.ledger || []);
      }
    } catch (err) {
      setApiError(`Custody ledger fetch failed: ${err.message}`);
    }
  }, []);

  const fetchCasesList = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/cases/list`);
      if (res.ok) {
        const data = await res.json();
        setCasesList(data.cases || []);
      }
    } catch (err) {
      setApiError(`Case list fetch failed: ${err.message}`);
    }
  }, []);

  const loadCaseDetails = useCallback(async (caseId) => {
    setIsLoading(true);
    setApiError(null);
    setActiveCaseId(caseId);
    try {
      const res = await fetch(`${API_BASE}/cases/${encodeURIComponent(caseId)}`);
      if (!res.ok) throw new Error(`HTTP ${res.status} loading ${caseId}`);
      const data = await res.json();
      setCaseMeta(data.case_metadata);
      setWarrantCert(data.warrant_certificate);
      setAlprRecon(data.alpr_reconnaissance);
      setFaceSummary(data.face_intelligence || null);
      setFirRecommendation(data.fir_recommendation);
      setCaseNotes(data.case_metadata?.notes || []);
      setCitations(data.citations || []);
      setGroundedClaims(data.grounded_claims || []);
      setBpaData(data.pillar_1_bpa);
      setFootprintData(data.pillar_2_footprint);
      setGraphData(data.pillar_3_evidence_graph);
      setBallisticsData(data.pillar_5_ballistics);
      setProfilerData(data.pillar_6_suspect_profiler);
      setLidarData(data.pillar_7_lidar_scan);
      setCustodyLogs(data.custody_ledger_summary || []);
    } catch (err) {
      setApiError(`Failed to load ${caseId}: ${err.message}`);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchCasesList();
    loadCaseDetails('CASE-2026-001');
  }, [fetchCasesList, loadCaseDetails]);

  const handleSelectTab = (id) => {
    if (activeTab === id) return;
    setActiveTab(id);
    setTransitionTab(id);
  };

  const handleClearTransition = useCallback(() => {
    setTransitionTab(null);
  }, []);

  const handleRunFullDemo = async () => {
    setIsRunningDemo(true);
    await loadCaseDetails(activeCaseId);
    setIsRunningDemo(false);
  };

  const handleRunLidarScan = async (numPoints = 5000, opts = {}) => {
    setApiError(null);
    try {
      const formData = new FormData();
      formData.append('num_points', numPoints.toString());
      if (opts.voxel_size_mm !== undefined) formData.append('voxel_size_mm', String(opts.voxel_size_mm));
      if (opts.chunk_size !== undefined) formData.append('chunk_size', String(opts.chunk_size));
      if (opts.chunk_index !== undefined) formData.append('chunk_index', String(opts.chunk_index));
      if (opts.file) formData.append('file', opts.file);
      const res = await fetch(`${API_BASE}/lidar/scan`, { method: 'POST', body: formData });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setLidarData(data);
      return data;
    } catch (err) {
      setApiError(`LiDAR scan failed: ${err.message}`);
      throw err;
    }
  };

  const handleAddNote = async (caseId, noteText, author) => {
    setApiError(null);
    try {
      const formData = new FormData();
      formData.append('case_id', caseId);
      formData.append('note_text', noteText);
      formData.append('author', author);
      const res = await fetch(`${API_BASE}/cases/add_note`, { method: 'POST', body: formData });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setCaseNotes(data.all_notes || []);
      return data;
    } catch (err) {
      setApiError(`Note save failed: ${err.message}`);
      throw err;
    }
  };

  const handleAnalyzeBPA = async (file, surfaceType = 'vertical_wall') => {
    setIsLoading(true);
    setApiError(null);
    try {
      const formData = new FormData();
      if (file) formData.append('file', file);
      formData.append('surface_type', surfaceType);
      const res = await fetch(`${API_BASE}/bpa/analyze`, { method: 'POST', body: formData });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setBpaData(data);
      fetchCustodyLogs();
    } catch (err) {
      setApiError(`BPA analysis failed: ${err.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleMatchFootprint = async (file, params = {}) => {
    setIsLoading(true);
    setApiError(null);
    try {
      const formData = new FormData();
      if (file) formData.append('file', file);
      formData.append('clip_limit', (params.clip_limit ?? 2.5).toString());
      formData.append('gabor_sigma', (params.gabor_sigma ?? 4.0).toString());
      formData.append('gabor_orientations', (params.gabor_orientations ?? 8).toString());
      const res = await fetch(`${API_BASE}/footprint/match`, { method: 'POST', body: formData });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setFootprintData(data);
      fetchCustodyLogs();
    } catch (err) {
      setApiError(`Footprint matching failed: ${err.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleDetectAndGraph = async (file) => {
    setIsLoading(true);
    setApiError(null);
    try {
      const formData = new FormData();
      if (file) formData.append('file', file);
      const res = await fetch(`${API_BASE}/evidence/detect_and_graph`, { method: 'POST', body: formData });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setGraphData(data);
      fetchCustodyLogs();
    } catch (err) {
      setApiError(`Spatial graph detection failed: ${err.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleVerifyEvidence = async (evidenceId) => {
    setApiError(null);
    try {
      const formData = new FormData();
      formData.append('evidence_id', evidenceId);
      const res = await fetch(`${API_BASE}/evidence/verify`, { method: 'POST', body: formData });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setVerifyResult(data);
      return data;
    } catch (err) {
      setApiError(`Verification failed: ${err.message}`);
      return null;
    }
  };

  const handleSimulateTamper = async (evidenceId) => {
    setApiError(null);
    try {
      const formData = new FormData();
      formData.append('evidence_id', evidenceId);
      const res = await fetch(`${API_BASE}/evidence/simulate_tamper`, { method: 'POST', body: formData });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setVerifyResult(data.verification_details);
      return data;
    } catch (err) {
      setApiError(`Tamper simulation failed: ${err.message}`);
      return null;
    }
  };

  const handleExportReport = async () => {
    setApiError(null);
    try {
      const formData = new FormData();
      formData.append('case_id', activeCaseId);
      const res = await fetch(`${API_BASE}/evidence/export_report`, { method: 'POST', body: formData });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `FORENSIX_COURT_REPORT_${activeCaseId}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setApiError(`Report export failed: ${err.message}`);
    }
  };

  const handleUploadEvidence = async (file) => {
    setApiError(null);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const res = await fetch(`${API_BASE}/evidence/upload`, { method: 'POST', body: formData });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      await fetchCustodyLogs();
      return true;
    } catch (err) {
      setApiError(`Evidence upload failed: ${err.message}`);
      return false;
    }
  };

  const activeEvidenceItems = [
    { label: 'BPA Spatter', rec: bpaData?.custody || bpaData?.evidence_custody },
    { label: 'Footprint Print', rec: footprintData?.custody || footprintData?.evidence_custody },
    { label: 'Scene Graph', rec: graphData?.custody || graphData?.evidence_custody },
  ];

  return (
    <div
      className={`min-h-screen flex flex-col font-sans ${
        courtroomMode ? 'courtroom-mode' : 'bg-[#0a0c0f] text-zinc-200'
      }`}
    >
      <Header
        casesList={casesList}
        activeCaseId={activeCaseId}
        onSelectCase={loadCaseDetails}
        onRunFullDemo={handleRunFullDemo}
        isRunningDemo={isRunningDemo}
        lastVerifyStatus={verifyResult?.status}
        warrantCert={warrantCert}
        courtroomMode={courtroomMode}
        onToggleCourtroom={() => setCourtroomMode((v) => !v)}
        onToggleAgentDrawer={() => setAgentDrawerOpen((v) => !v)}
        agentDrawerOpen={agentDrawerOpen}
        onToggleLeftRail={() => setLeftRailOpen((v) => !v)}
        onToggleRightRail={() => setRightRailOpen((v) => !v)}
      />

      {/* Persistent Courtroom Mode / Custody Disclosure Strip */}
      {courtroomMode && (
        <div className="bg-zinc-950 border-b border-zinc-700 px-4 py-2 font-mono text-[11px] flex flex-wrap items-center justify-between gap-2 courtroom-print-surface">
          <div className="flex items-center gap-3 flex-wrap">
            <strong className="text-zinc-100 uppercase tracking-wider">COURTROOM PRESENTATION MODE</strong>
            <span className="text-zinc-400 tabular-nums">Case: {activeCaseId} — {caseMeta?.title}</span>
            <span className="text-zinc-400 tabular-nums">Warrant: {warrantCert?.warrant_number || 'UNAVAILABLE'}</span>
          </div>
          <div className="flex items-center gap-2">
            <StatusBadge status={verifyResult?.status === 'TAMPER_DETECTED' ? 'TAMPER_DETECTED' : 'VERIFIED'} />
            <StatusBadge status="SIMULATED" label="SYNTHETIC DATA PRESENT" />
            <span className="text-zinc-500 text-[10px] tabular-nums">{custodyLogs.length} SEALED RECORDS</span>
          </div>
        </div>
      )}

      {/* Global non-blocking API error banner */}
      {apiError && (
        <div className="bg-red-950/40 border-b border-red-800/70 px-4 py-1.5 font-mono text-[11px] text-red-200 flex items-center justify-between gap-2 no-print">
          <span className="flex items-center gap-2">
            <AlertCircle className="w-3.5 h-3.5 text-red-400 shrink-0" />
            {apiError}
          </span>
          <button
            type="button"
            onClick={() => setApiError(null)}
            className="text-red-300 hover:text-white cursor-pointer"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Main 3-Pane Forensic Workstation */}
      <div className="flex-1 flex min-h-0 overflow-hidden">
        {/* LEFT RAIL: Persistent Case & Evidence Tree + Module Nav */}
        {leftRailOpen && !courtroomMode && (
          <aside className="w-60 shrink-0 bg-[#0d1014] border-r border-[#232830] flex flex-col overflow-y-auto font-mono no-print hidden lg:flex">
            <div className="p-3 border-b border-[#232830] space-y-1.5">
              <div className="text-[10px] font-bold tracking-wider uppercase text-zinc-500">
                MODULES
              </div>
              <nav className="space-y-0.5">
                {NAV_ITEMS.map(({ id, label, icon: Icon, simulated }) => {
                  const active = activeTab === id;
                  return (
                    <button
                      key={id}
                      type="button"
                      onClick={() => handleSelectTab(id)}
                      className={`w-full px-2 py-1.5 rounded-sm text-[10px] flex items-center justify-between gap-1.5 cursor-pointer transition-colors ${
                        active
                          ? 'bg-zinc-200 text-zinc-950 font-bold'
                          : 'text-zinc-400 hover:text-zinc-100 hover:bg-zinc-900'
                      }`}
                    >
                      <span className="flex items-center gap-2 truncate">
                        <Icon className="w-3.5 h-3.5 shrink-0" />
                        <span className="truncate">{label}</span>
                      </span>
                      {simulated && (
                        <span
                          className={`text-[9px] px-1 rounded-sm border ${
                            active
                              ? 'border-zinc-700 text-zinc-900'
                              : 'border-amber-800/70 text-amber-400'
                          }`}
                        >
                          SIM
                        </span>
                      )}
                    </button>
                  );
                })}
              </nav>
            </div>

            {/* Active Case Evidence Tree */}
            <div className="p-3 border-b border-[#232830] space-y-2">
              <div className="text-[10px] font-bold tracking-wider uppercase text-zinc-500">
                EVIDENCE TREE ({activeCaseId})
              </div>
              <div className="space-y-1.5 text-[10px]">
                {activeEvidenceItems.map(({ label, rec }) => (
                  <div key={label} className="fx-inset p-2 space-y-0.5">
                    <div className="flex items-center justify-between gap-1">
                      <span className="text-zinc-200 font-bold truncate">{label}</span>
                      <StatusBadge status={rec?.sha256_hash ? 'VERIFIED' : 'UNAVAILABLE'} />
                    </div>
                    <div className="text-[9px] text-zinc-500 tabular-nums truncate">
                      {rec?.sha256_hash ? rec.sha256_hash.slice(0, 18) + '…' : 'not ingested'}
                    </div>
                  </div>
                ))}
                <div className="fx-inset p-2 space-y-0.5">
                  <div className="flex items-center justify-between gap-1">
                    <span className="text-zinc-200 font-bold">Warrant</span>
                    <StatusBadge
                      status={warrantCert?.status === 'JUDICIALLY_VERIFIED_AND_SEALED' ? 'VERIFIED' : 'UNAVAILABLE'}
                    />
                  </div>
                  <div className="text-[9px] text-zinc-500 tabular-nums truncate">
                    {warrantCert?.warrant_number || 'none registered'}
                  </div>
                </div>
                <div className="fx-inset p-2 space-y-0.5">
                  <div className="flex items-center justify-between gap-1">
                    <span className="text-zinc-200 font-bold">ALPR OCR</span>
                    <StatusBadge status={alprRecon?.status || 'OCR_UNAVAILABLE'} />
                  </div>
                  <div className="text-[9px] text-zinc-500 tabular-nums truncate">
                    engine: {alprRecon?.ocr_engine || 'none'}
                  </div>
                </div>
                <div className="fx-inset p-2 space-y-0.5">
                  <div className="flex items-center justify-between gap-1">
                    <span className="text-zinc-200 font-bold">Face Engine</span>
                    <StatusBadge status={faceSummary?.engine_status || 'UNAVAILABLE'} />
                  </div>
                  <div className="text-[9px] text-zinc-500 tabular-nums truncate">
                    gallery: {faceSummary?.gallery_count ?? 0} entries
                  </div>
                </div>
              </div>
            </div>

            {/* Compact Case Switcher List */}
            <div className="p-3 space-y-1">
              <div className="text-[10px] font-bold tracking-wider uppercase text-zinc-500 mb-1.5">
                CASEFILES ({casesList.length})
              </div>
              {casesList.map((c) => (
                <button
                  key={c.case_id}
                  type="button"
                  onClick={() => loadCaseDetails(c.case_id)}
                  className={`w-full text-left px-2 py-1 rounded-sm text-[10px] flex items-center justify-between gap-1 cursor-pointer tabular-nums ${
                    c.case_id === activeCaseId
                      ? 'bg-zinc-900 text-zinc-100 border border-zinc-700'
                      : 'text-zinc-500 hover:text-zinc-300 hover:bg-zinc-900/50 border border-transparent'
                  }`}
                >
                  <span className="truncate">{c.case_id}</span>
                  <ChevronRight className="w-3 h-3 shrink-0" />
                </button>
              ))}
            </div>
          </aside>
        )}

        {/* CENTER VIEWPORT */}
        <main className="flex-1 min-w-0 overflow-y-auto p-4 space-y-4">
          {/* Compact mobile/narrow module strip */}
          {!courtroomMode && (
            <div className="flex lg:hidden overflow-x-auto gap-1 pb-1 font-mono no-print">
              {NAV_ITEMS.map(({ id, label }) => (
                <button
                  key={id}
                  type="button"
                  onClick={() => handleSelectTab(id)}
                  className={`px-2.5 py-1 rounded-sm text-[10px] whitespace-nowrap border cursor-pointer ${
                    activeTab === id
                      ? 'bg-zinc-200 text-zinc-950 border-zinc-200 font-bold'
                      : 'bg-[#111419] text-zinc-400 border-[#232830]'
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          )}

          {activeTab === 'overview' && (
            <div className="space-y-4">
              {/* Dense Monochrome Telemetry Strip */}
              <div className="grid grid-cols-2 md:grid-cols-5 gap-2 font-mono text-[11px]">
                <div className="fx-panel p-3 space-y-0.5">
                  <div className="text-[9px] text-zinc-500 uppercase">ACTIVE CASE</div>
                  <div className="text-xs font-bold text-zinc-100 tabular-nums">{activeCaseId}</div>
                  <div className="text-[10px] text-zinc-400 truncate">{caseMeta?.title || 'Loading…'}</div>
                </div>
                <div className="fx-panel p-3 space-y-0.5">
                  <div className="flex items-center justify-between text-[9px] text-zinc-500 uppercase">
                    <span>LiDAR</span>
                    <StatusBadge status="SIMULATED" />
                  </div>
                  <div className="text-xs font-bold text-zinc-100 tabular-nums">
                    {lidarData?.total_lidar_points ?? '—'} pts
                  </div>
                  <div className="text-[10px] text-zinc-500">synthetic cloud</div>
                </div>
                <div className="fx-panel p-3 space-y-0.5">
                  <div className="text-[9px] text-zinc-500 uppercase">EST. HEIGHT</div>
                  <div className="text-xs font-bold text-zinc-100 tabular-nums">
                    {profilerData?.biometric_profile_summary?.estimated_height_imperial || 'UNAVAILABLE'}
                  </div>
                  <div className="text-[10px] text-zinc-500">
                    {profilerData?.provenance?.is_estimated ? 'contour est.' : 'unverified'}
                  </div>
                </div>
                <div className="fx-panel p-3 space-y-0.5">
                  <div className="text-[9px] text-zinc-500 uppercase">FACE / ALPR</div>
                  <div className="flex items-center gap-1 pt-0.5 flex-wrap">
                    <StatusBadge status={faceSummary?.engine_status || 'UNAVAILABLE'} />
                    <StatusBadge status={alprRecon?.status || 'OCR_UNAVAILABLE'} />
                  </div>
                </div>
                <div className="fx-panel p-3 space-y-0.5">
                  <div className="text-[9px] text-zinc-500 uppercase">CUSTODY LEDGER</div>
                  <div className="text-xs font-bold text-zinc-100 tabular-nums">
                    {custodyLogs.length} SHA-256 ROWS
                  </div>
                  <div className="text-[10px] text-zinc-500">SQLite persistent</div>
                </div>
              </div>

              <div className="space-y-6">
                <BPAModule
                  bpaData={bpaData}
                  onAnalyzeBPA={handleAnalyzeBPA}
                  isLoading={isLoading}
                  lidarPoints={lidarData?.point_cloud_nodes}
                  highlightedSourceId={highlightedSourceId}
                />
                <FootprintModule footprintData={footprintData} onMatchFootprint={handleMatchFootprint} isLoading={isLoading} />
                <EvidenceGraphModule graphData={graphData} onDetectAndGraph={handleDetectAndGraph} isLoading={isLoading} />
                <FaceModule activeCaseId={activeCaseId} faceSummary={faceSummary} />
                <AgentWorkbenchModule
                  activeCaseId={activeCaseId}
                  onFocusEvidence={handleFocusEvidence}
                  highlightedSourceId={highlightedSourceId}
                />
                <LegalFIRModule firRecommendation={firRecommendation} activeCaseId={activeCaseId} />
                <CasebookModule
                  caseMeta={caseMeta}
                  notes={caseNotes}
                  onAddNote={handleAddNote}
                  onExportReport={handleExportReport}
                  warrantCert={warrantCert}
                  alprRecon={alprRecon}
                />
                <LiDARModule lidarData={lidarData} onRunLidarScan={handleRunLidarScan} />
                <SuspectProfilerModule profilerData={profilerData} />
                <BallisticsModule ballisticsData={ballisticsData} />
                <ChainOfCustodyModule
                  custodyLogs={custodyLogs}
                  onVerifyEvidence={handleVerifyEvidence}
                  onUploadEvidence={handleUploadEvidence}
                  onSimulateTamper={handleSimulateTamper}
                  onExportReport={handleExportReport}
                  verifyResult={verifyResult}
                />
              </div>
            </div>
          )}

          {activeTab === 'face' && <FaceModule activeCaseId={activeCaseId} faceSummary={faceSummary} />}
          {activeTab === 'agent' && <GroundedAgentPanel activeCaseId={activeCaseId} />}
          {activeTab === 'workbench' && (
            <AgentWorkbenchModule
              activeCaseId={activeCaseId}
              onFocusEvidence={handleFocusEvidence}
              highlightedSourceId={highlightedSourceId}
            />
          )}
          {activeTab === 'legal' && <LegalFIRModule firRecommendation={firRecommendation} activeCaseId={activeCaseId} />}
          {activeTab === 'casebook' && (
            <CasebookModule
              caseMeta={caseMeta}
              notes={caseNotes}
              onAddNote={handleAddNote}
              onExportReport={handleExportReport}
              warrantCert={warrantCert}
              alprRecon={alprRecon}
            />
          )}
          {activeTab === 'lidar' && <LiDARModule lidarData={lidarData} onRunLidarScan={handleRunLidarScan} />}
          {activeTab === 'profiler' && <SuspectProfilerModule profilerData={profilerData} />}
          {activeTab === 'ballistics' && <BallisticsModule ballisticsData={ballisticsData} />}
          {activeTab === 'bpa' && (
            <BPAModule
              bpaData={bpaData}
              onAnalyzeBPA={handleAnalyzeBPA}
              isLoading={isLoading}
              lidarPoints={lidarData?.point_cloud_nodes}
              highlightedSourceId={highlightedSourceId}
            />
          )}
          {activeTab === 'footprint' && <FootprintModule footprintData={footprintData} onMatchFootprint={handleMatchFootprint} isLoading={isLoading} />}
          {activeTab === 'graph' && <EvidenceGraphModule graphData={graphData} onDetectAndGraph={handleDetectAndGraph} isLoading={isLoading} />}
          {activeTab === 'custody' && (
            <ChainOfCustodyModule
              custodyLogs={custodyLogs}
              onVerifyEvidence={handleVerifyEvidence}
              onUploadEvidence={handleUploadEvidence}
              onSimulateTamper={handleSimulateTamper}
              onExportReport={handleExportReport}
              verifyResult={verifyResult}
            />
          )}
        </main>

        {/* RIGHT RAIL: Docked Inspector (Citations, Claims, Parameters, Ledger) */}
        {rightRailOpen && !courtroomMode && (
          <aside className="w-72 shrink-0 bg-[#0d1014] border-l border-[#232830] overflow-y-auto p-3 space-y-4 font-mono no-print hidden xl:block">
            <div className="space-y-2">
              <div className="fx-section-header">INSPECTOR — CITATIONS ({citations.length})</div>
              {citations.length === 0 ? (
                <div className="text-[10px] text-zinc-500">No citations loaded.</div>
              ) : (
                <div className="space-y-1.5">
                  {citations.map((cit, idx) => (
                    <div key={idx} className="fx-inset p-2 space-y-1 text-[10px]">
                      <div className="flex items-center justify-between gap-1">
                        <span className="text-zinc-200 font-bold truncate" title={cit.source_id}>
                          {cit.source_id}
                        </span>
                        <StatusBadge status={cit.status} />
                      </div>
                      <div className="text-zinc-500 truncate">{cit.field_path}</div>
                      {cit.sha256 && (
                        <div className="text-[9px] text-zinc-400 tabular-nums" title={cit.sha256}>
                          sha256: {cit.sha256.slice(0, 18)}…
                        </div>
                      )}
                      {cit.note && <div className="text-[9px] text-zinc-500">{cit.note}</div>}
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="space-y-2">
              <div className="fx-section-header">GROUNDED CLAIMS ({groundedClaims.length})</div>
              <div className="space-y-1.5 text-[10px]">
                {groundedClaims.map((g, idx) => (
                  <div key={idx} className="fx-inset p-2 space-y-1">
                    <div className="flex items-start justify-between gap-1">
                      <span className="text-zinc-300">{g.claim}</span>
                      <StatusBadge status={g.status} />
                    </div>
                    <div className="text-zinc-100 font-bold tabular-nums">
                      {g.value === null || g.value === undefined ? 'UNAVAILABLE' : String(g.value)}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-2">
              <div className="fx-section-header">CASE PARAMETERS</div>
              <div className="fx-inset p-2 text-[10px] space-y-1 tabular-nums">
                <div className="flex justify-between"><span className="text-zinc-500">Surface</span><span className="text-zinc-200">{caseMeta?.surface_type || '—'}</span></div>
                <div className="flex justify-between"><span className="text-zinc-500">Investigator</span><span className="text-zinc-200">{caseMeta?.investigator || '—'}</span></div>
                <div className="flex justify-between"><span className="text-zinc-500">Date</span><span className="text-zinc-200">{caseMeta?.date || '—'}</span></div>
                <div className="flex justify-between"><span className="text-zinc-500">GPS</span><span className="text-zinc-200 truncate ml-2">{caseMeta?.gps_coordinates || '—'}</span></div>
              </div>
            </div>

            <div className="space-y-2">
              <div className="fx-section-header">RECENT LEDGER ({custodyLogs.length})</div>
              <div className="space-y-1 text-[9px]">
                {custodyLogs.slice(0, 6).map((rec) => (
                  <div key={rec.evidence_id} className="fx-inset p-1.5 space-y-0.5 tabular-nums">
                    <div className="flex justify-between gap-1">
                      <span className="text-zinc-200 font-bold truncate">{rec.evidence_id}</span>
                      <span className="text-zinc-500">{rec.investigator_id}</span>
                    </div>
                    <div className="text-zinc-500 truncate">{rec.sha256_hash.slice(0, 22)}…</div>
                  </div>
                ))}
              </div>
            </div>
          </aside>
        )}
      </div>

      {/* Slide-over Grounded Agent Drawer */}
      {agentDrawerOpen && (
        <div className="fixed inset-y-0 right-0 w-full max-w-md z-50 bg-[#0d1014] border-l border-[#323944] flex flex-col font-mono no-print">
          <div className="px-4 py-2.5 border-b border-[#232830] flex items-center justify-between">
            <span className="text-xs font-bold text-zinc-100 uppercase flex items-center gap-2">
              <Bot className="w-3.5 h-3.5" /> GROUNDED AGENT DRAWER
            </span>
            <button
              type="button"
              onClick={() => setAgentDrawerOpen(false)}
              className="text-zinc-400 hover:text-zinc-100 cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
          <div className="flex-1 overflow-y-auto p-4">
            <GroundedAgentPanel activeCaseId={activeCaseId} compact />
          </div>
        </div>
      )}

      {/* Non-blocking, skippable transition indicator */}
      {transitionTab && (
        <FeatureLoadingScreen tab={transitionTab} onDone={handleClearTransition} />
      )}

      <footer className="bg-[#0d1014] border-t border-[#232830] py-1.5 px-4 text-[10px] font-mono text-zinc-500 flex flex-wrap justify-between items-center gap-2 tabular-nums">
        <div>FORENSIX LAB v1.0 | LOCAL EDGE WORKSTATION</div>
        <div>ALL SYNTHETIC/SIMULATED OUTPUTS EXPLICITLY MARKED</div>
        <div>{custodyLogs.length} SQLITE CUSTODY RECORDS</div>
      </footer>
    </div>
  );
}
