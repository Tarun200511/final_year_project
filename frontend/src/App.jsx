import React, { useState, useEffect } from 'react';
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
import FeatureLoadingScreen from './components/FeatureLoadingScreen';
import { Crosshair, Footprints, Network, Lock, LayoutGrid, BookOpen, Target, UserCheck, Tv, Radio, Scale } from 'lucide-react';

const API_BASE = '/api/v1';

export default function App() {
  const [activeTab, setActiveTab] = useState('overview');
  const [loadingTab, setLoadingTab] = useState(null); // tab currently showing loading screen
  const [courtroomMode, setCourtroomMode] = useState(false);
  const [casesList, setCasesList] = useState([]);
  const [activeCaseId, setActiveCaseId] = useState('CASE-2026-001');
  const [caseMeta, setCaseMeta] = useState(null);
  const [warrantCert, setWarrantCert] = useState(null);
  const [alprRecon, setAlprRecon] = useState(null);
  const [firRecommendation, setFirRecommendation] = useState(null);
  const [caseNotes, setCaseNotes] = useState([]);
  const [isRunningDemo, setIsRunningDemo] = useState(false);
  const [bpaData, setBpaData] = useState(null);
  const [footprintData, setFootprintData] = useState(null);
  const [graphData, setGraphData] = useState(null);
  const [ballisticsData, setBallisticsData] = useState(null);
  const [profilerData, setProfilerData] = useState(null);
  const [lidarData, setLidarData] = useState(null);
  const [custodyLogs, setCustodyLogs] = useState([]);
  const [verifyResult, setVerifyResult] = useState(null);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    fetchCasesList();
    loadCaseDetails('CASE-2026-001');
  }, []);

  const fetchCasesList = async () => {
    try {
      const res = await fetch(`${API_BASE}/cases/list`);
      if (res.ok) {
        const data = await res.json();
        setCasesList(data.cases || []);
      }
    } catch (err) {
      console.error('Error fetching cases list:', err);
    }
  };

  const loadCaseDetails = async (caseId) => {
    setIsLoading(true);
    setActiveCaseId(caseId);
    try {
      const res = await fetch(`${API_BASE}/cases/${caseId}`);
      if (res.ok) {
        const data = await res.json();
        setCaseMeta(data.case_metadata);
        setWarrantCert(data.warrant_certificate);
        setAlprRecon(data.alpr_reconnaissance);
        setFirRecommendation(data.fir_recommendation);
        setCaseNotes(data.case_metadata?.notes || []);
        setBpaData(data.pillar_1_bpa);
        setFootprintData(data.pillar_2_footprint);
        setGraphData(data.pillar_3_evidence_graph);
        setBallisticsData(data.pillar_5_ballistics);
        setProfilerData(data.pillar_6_suspect_profiler);
        setLidarData(data.pillar_7_lidar_scan);
        setCustodyLogs(data.custody_ledger_summary || []);
      }
    } catch (err) {
      console.error('Error loading case details:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSelectCase = (caseId) => {
    loadCaseDetails(caseId);
  };

  const handleRunFullDemo = async () => {
    setIsRunningDemo(true);
    await loadCaseDetails(activeCaseId);
    setTimeout(() => setIsRunningDemo(false), 800);
  };

  const handleRunLidarScan = async (numPoints = 5000) => {
    try {
      const formData = new FormData();
      formData.append('num_points', numPoints.toString());
      const res = await fetch(`${API_BASE}/lidar/scan`, {
        method: 'POST',
        body: formData
      });
      if (res.ok) {
        const data = await res.json();
        setLidarData(data);
      }
    } catch (err) {
      console.error('Error running LiDAR scan:', err);
    }
  };

  const handleAddNote = async (caseId, noteText, author) => {
    try {
      const formData = new FormData();
      formData.append('case_id', caseId);
      formData.append('note_text', noteText);
      formData.append('author', author);

      const res = await fetch(`${API_BASE}/cases/add_note`, {
        method: 'POST',
        body: formData
      });
      if (res.ok) {
        const data = await res.json();
        setCaseNotes(data.all_notes || []);
      }
    } catch (err) {
      console.error('Error adding case note:', err);
    }
  };

  const handleAnalyzeBPA = async (file, surfaceType = 'vertical_wall') => {
    setIsLoading(true);
    try {
      const formData = new FormData();
      if (file) formData.append('file', file);
      formData.append('surface_type', surfaceType);

      const res = await fetch(`${API_BASE}/bpa/analyze`, {
        method: 'POST',
        body: formData
      });
      if (res.ok) {
        const data = await res.json();
        setBpaData(data);
        fetchCustodyLogs();
      }
    } catch (err) {
      console.error('Error analyzing BPA:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleMatchFootprint = async (file, params = {}) => {
    setIsLoading(true);
    try {
      const formData = new FormData();
      if (file) formData.append('file', file);
      formData.append('clip_limit', (params.clip_limit || 2.5).toString());
      formData.append('gabor_sigma', (params.gabor_sigma || 4.0).toString());
      formData.append('gabor_orientations', (params.gabor_orientations || 8).toString());

      const res = await fetch(`${API_BASE}/footprint/match`, {
        method: 'POST',
        body: formData
      });
      if (res.ok) {
        const data = await res.json();
        setFootprintData(data);
        fetchCustodyLogs();
      }
    } catch (err) {
      console.error('Error matching footprint:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleDetectAndGraph = async (file) => {
    setIsLoading(true);
    try {
      const formData = new FormData();
      if (file) formData.append('file', file);
      const res = await fetch(`${API_BASE}/evidence/detect_and_graph`, {
        method: 'POST',
        body: formData
      });
      if (res.ok) {
        const data = await res.json();
        setGraphData(data);
        fetchCustodyLogs();
      }
    } catch (err) {
      console.error('Error in detect and graph:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleVerifyEvidence = async (evidenceId) => {
    try {
      const formData = new FormData();
      formData.append('evidence_id', evidenceId);
      const res = await fetch(`${API_BASE}/evidence/verify`, {
        method: 'POST',
        body: formData
      });
      if (res.ok) {
        const data = await res.json();
        setVerifyResult(data);
        return data;
      }
    } catch (err) {
      console.error('Error verifying evidence:', err);
    }
    return null;
  };

  const handleSimulateTamper = async (evidenceId) => {
    try {
      const formData = new FormData();
      formData.append('evidence_id', evidenceId);
      const res = await fetch(`${API_BASE}/evidence/simulate_tamper`, {
        method: 'POST',
        body: formData
      });
      if (res.ok) {
        const data = await res.json();
        setVerifyResult(data.verification_details);
        return data;
      }
    } catch (err) {
      console.error('Error simulating tamper:', err);
    }
    return null;
  };

  const handleExportReport = async () => {
    try {
      const formData = new FormData();
      formData.append('case_id', activeCaseId);
      const res = await fetch(`${API_BASE}/evidence/export_report`, {
        method: 'POST',
        body: formData
      });
      if (res.ok) {
        const data = await res.json();
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `FORENSIX_COURT_REPORT_${activeCaseId}.json`;
        a.click();
        URL.revokeObjectURL(url);
      }
    } catch (err) {
      console.error('Error exporting report:', err);
    }
  };

  const handleUploadEvidence = async (file) => {
    try {
      const formData = new FormData();
      formData.append('file', file);
      const res = await fetch(`${API_BASE}/evidence/upload`, {
        method: 'POST',
        body: formData
      });
      if (res.ok) {
        fetchCustodyLogs();
      }
    } catch (err) {
      console.error('Error uploading evidence:', err);
    }
  };

  const fetchCustodyLogs = async () => {
    try {
      const res = await fetch(`${API_BASE}/custody/logs`);
      if (res.ok) {
        const data = await res.json();
        setCustodyLogs(data.ledger || []);
      }
    } catch (err) {
      console.error('Error fetching custody logs:', err);
    }
  };

  return (
    <div className={`min-h-screen ${courtroomMode ? 'bg-[#030712] text-slate-100 ring-4 ring-sky-500/50' : 'bg-[#090d14] text-slate-100'} flex flex-col font-sans selection:bg-sky-500 selection:text-slate-950`}>
      <Header
        casesList={casesList}
        activeCaseId={activeCaseId}
        onSelectCase={handleSelectCase}
        onRunFullDemo={handleRunFullDemo}
        isRunningDemo={isRunningDemo}
        lastVerifyStatus={verifyResult?.status}
        warrantCert={warrantCert}
      />

      <nav className="bg-slate-900/90 border-b border-slate-800 px-6 py-2 flex flex-wrap items-center justify-between gap-2 sticky top-[61px] z-40 backdrop-blur-md">
        <div className="flex flex-wrap items-center gap-2">
          {[
            { id: 'overview',   label: 'COMMAND WORKSTATION',       icon: LayoutGrid, active: 'bg-sky-600 text-slate-950 shadow-[0_0_12px_rgba(56,189,248,0.3)]' },
            { id: 'legal',      label: 'INDIAN FIR & CONSTITUTION',  icon: Scale,      active: 'bg-amber-500 text-slate-950 shadow-[0_0_12px_rgba(245,158,11,0.3)]' },
            { id: 'casebook',   label: 'CASEBOOK & ALPR',            icon: BookOpen,   active: 'bg-amber-500 text-slate-950 shadow-[0_0_12px_rgba(245,158,11,0.3)]' },
            { id: 'lidar',      label: '3D LiDAR SCANNER',           icon: Radio,      active: 'bg-cyan-500 text-slate-950 shadow-[0_0_12px_rgba(6,182,212,0.3)]' },
            { id: 'profiler',   label: 'SUSPECT PROFILER',           icon: UserCheck,  active: 'bg-emerald-600 text-slate-950 shadow-[0_0_12px_rgba(16,185,129,0.3)]' },
            { id: 'ballistics', label: '3D BALLISTICS',              icon: Target,     active: 'bg-amber-500 text-slate-950 shadow-[0_0_12px_rgba(245,158,11,0.3)]' },
            { id: 'bpa',        label: '3D BPA & FLUIDS',            icon: Crosshair,  active: 'bg-red-600 text-slate-950 shadow-[0_0_12px_rgba(239,68,68,0.3)]' },
            { id: 'footprint',  label: 'SHOE MATCHER',               icon: Footprints, active: 'bg-emerald-600 text-slate-950 shadow-[0_0_12px_rgba(16,185,129,0.3)]' },
            { id: 'graph',      label: 'SPATIAL GRAPH',              icon: Network,    active: 'bg-sky-500 text-slate-950 shadow-[0_0_12px_rgba(56,189,248,0.3)]' },
            { id: 'custody',    label: 'CUSTODY LEDGER',             icon: Lock,       active: 'bg-sky-500 text-slate-950 shadow-[0_0_12px_rgba(56,189,248,0.3)]' },
          ].map(({ id, label, icon: TabIcon, active }) => (
            <button
              key={id}
              onClick={() => { if (activeTab !== id) setLoadingTab(id); }}
              className={`px-3 py-1.5 rounded text-xs font-mono font-bold flex items-center gap-2 transition-all cursor-pointer ${
                activeTab === id ? active : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800'
              }`}
            >
              <TabIcon className="w-3.5 h-3.5" />
              <span>{label}</span>
            </button>
          ))}
        </div>

        {/* Courtroom Mode Toggle */}
        <button
          onClick={() => setCourtroomMode(!courtroomMode)}
          className={`px-3 py-1.5 rounded text-xs font-mono font-bold flex items-center gap-2 transition-all cursor-pointer border ${
            courtroomMode
              ? 'bg-emerald-600 text-slate-950 border-emerald-400 animate-pulse'
              : 'bg-slate-950 text-slate-300 border-slate-700 hover:bg-slate-800'
          }`}
        >
          <Tv className="w-3.5 h-3.5" />
          <span>COURTROOM MODE {courtroomMode ? 'ON' : 'OFF'}</span>
        </button>
      </nav>

      {/* Per-feature loading screen */}
      {loadingTab && (
        <FeatureLoadingScreen
          tab={loadingTab}
          onDone={() => {
            setActiveTab(loadingTab);
            setLoadingTab(null);
          }}
        />
      )}

      <main className="flex-1 p-6 space-y-6 max-w-[1700px] w-full mx-auto">
        {activeTab === 'overview' && (
          <div className="space-y-6">
            <div className="bg-slate-900 border border-slate-800 p-5 rounded-lg grid grid-cols-1 md:grid-cols-5 gap-4 font-mono text-xs">
              <div className="space-y-1">
                <span className="text-slate-500">ACTIVE CASE ID:</span>
                <div className="text-base font-bold text-sky-400">{activeCaseId}</div>
                <div className="text-[10px] text-slate-400">{caseMeta?.title}</div>
              </div>
              <div className="space-y-1">
                <span className="text-slate-500">3D ROOM MESH & LiDAR:</span>
                <div className="text-sm font-bold text-cyan-300">
                  {lidarData?.total_lidar_points || 5000} SCAN NODES ACTIVE
                </div>
              </div>
              <div className="space-y-1">
                <span className="text-slate-500">SUSPECT HEIGHT (EST.):</span>
                <div className="text-sm font-bold text-emerald-400">
                  {profilerData?.biometric_profile_summary?.estimated_height_imperial || 'COMPUTING...'}
                </div>
              </div>
              <div className="space-y-1">
                <span className="text-slate-500">RECOMMENDED FIR CHARGE:</span>
                <div className="text-sm font-bold text-amber-400">
                  {firRecommendation?.recommended_sections?.[0]?.ipc_section || 'IPC Sec 392/397'}
                </div>
              </div>
              <div className="space-y-1">
                <span className="text-slate-500">CUSTODY LEDGER:</span>
                <div className="text-sm font-bold text-slate-100">
                  {custodyLogs.length} SEALED SHA-256 RECORDS
                </div>
              </div>
            </div>

            <div className="space-y-8">
              <LegalFIRModule firRecommendation={firRecommendation} />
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
              <BPAModule bpaData={bpaData} onAnalyzeBPA={handleAnalyzeBPA} isLoading={isLoading} />
              <FootprintModule footprintData={footprintData} onMatchFootprint={handleMatchFootprint} isLoading={isLoading} />
              <EvidenceGraphModule graphData={graphData} onDetectAndGraph={handleDetectAndGraph} isLoading={isLoading} />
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

        {activeTab === 'legal' && (
          <LegalFIRModule firRecommendation={firRecommendation} />
        )}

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

        {activeTab === 'lidar' && (
          <LiDARModule lidarData={lidarData} onRunLidarScan={handleRunLidarScan} />
        )}

        {activeTab === 'profiler' && (
          <SuspectProfilerModule profilerData={profilerData} />
        )}

        {activeTab === 'ballistics' && (
          <BallisticsModule ballisticsData={ballisticsData} />
        )}

        {activeTab === 'bpa' && (
          <BPAModule bpaData={bpaData} onAnalyzeBPA={handleAnalyzeBPA} isLoading={isLoading} />
        )}

        {activeTab === 'footprint' && (
          <FootprintModule footprintData={footprintData} onMatchFootprint={handleMatchFootprint} isLoading={isLoading} />
        )}

        {activeTab === 'graph' && (
          <EvidenceGraphModule graphData={graphData} onDetectAndGraph={handleDetectAndGraph} isLoading={isLoading} />
        )}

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

      <footer className="bg-slate-900 border-t border-slate-800 py-3 px-6 text-center text-xs font-mono text-slate-500 flex flex-wrap justify-between items-center gap-2">
        <div>FORENSIX AI EDGE CRIME SCENE INTELLIGENCE PLATFORM v1.0 TACTICAL COMMAND</div>
        <div>CONFIDENTIAL • LAW ENFORCEMENT TOP OFFICER COMMAND HUD</div>
        <div>LOCAL NPU & CPU HYBRID HARDWARE ACCELERATED</div>
      </footer>
    </div>
  );
}
