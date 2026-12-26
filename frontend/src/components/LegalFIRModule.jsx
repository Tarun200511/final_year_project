import React, { useState } from 'react';
import { Scale, ShieldCheck, FileText, Search, Sparkles, BookOpen, Mic, Lock, CheckCircle, Bot } from 'lucide-react';
import GroundedAgentPanel from './GroundedAgentPanel';

export default function LegalFIRModule({ firRecommendation, activeCaseId = 'CASE-2026-001' }) {
  const [subTab, setSubTab] = useState('fir_form1');

  // FIR Form 1 State
  const [incidentText, setIncidentText] = useState(
    "Suspect cut vault door using thermal lance, stole gold bullion, and assaulted security officer with fixed blade tactical knife causing deep arterial laceration."
  );
  const [firResult, setFirResult] = useState(firRecommendation || null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  // Statement Recording Station State
  const [deponentName, setDeponentName] = useState('Ramesh Verma');
  const [deponentRole, setDeponentRole] = useState('EYE_WITNESS_SECURITY_GUARD');
  const [legalType, setLegalType] = useState('CRPC_161_POLICE_EXAMINATION');
  const [statementText, setStatementText] = useState('I was on duty near the east entrance when I saw the suspect flee wearing black boots and holding a weapon.');
  const [recordingOfficer, setRecordingOfficer] = useState('INV-8802-DEF');
  const [recordedStatements, setRecordedStatements] = useState([]);
  const [isRecording, setIsRecording] = useState(false);

  // Search Library State
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);

  const handleAnalyzeFIR = async (e) => {
    e?.preventDefault();
    if (!incidentText.trim()) return;
    setIsAnalyzing(true);
    try {
      const formData = new FormData();
      formData.append('incident_description', incidentText);
      const res = await fetch('/api/v1/legal/recommend_fir', {
        method: 'POST',
        body: formData
      });
      if (res.ok) {
        const data = await res.json();
        setFirResult(data);
      }
    } catch (err) {
      console.error('Error recommending FIR:', err);
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleRecordStatement = async (e) => {
    e?.preventDefault();
    if (!deponentName.trim() || !statementText.trim()) return;
    setIsRecording(true);
    try {
      const formData = new FormData();
      formData.append('case_id', activeCaseId);
      formData.append('deponent_name', deponentName);
      formData.append('deponent_role', deponentRole);
      formData.append('legal_type', legalType);
      formData.append('statement_text', statementText);
      formData.append('recording_officer', recordingOfficer);

      const res = await fetch('/api/v1/legal/statement/record', {
        method: 'POST',
        body: formData
      });
      if (res.ok) {
        const data = await res.json();
        setRecordedStatements(data.all_statements || []);
        setStatementText('');
      }
    } catch (err) {
      console.error('Error recording statement:', err);
    } finally {
      setIsRecording(false);
    }
  };

  const handleSearchLegal = async (e) => {
    e?.preventDefault();
    if (!searchQuery.trim()) return;
    try {
      const res = await fetch(`/api/v1/legal/search?query=${encodeURIComponent(searchQuery)}`);
      if (res.ok) {
        const data = await res.json();
        setSearchResults(data.results || []);
      }
    } catch (err) {
      console.error('Error searching legal library:', err);
    }
  };

  const loadSample = (sampleTxt) => {
    setIncidentText(sampleTxt);
  };

  return (
    <div className="space-y-6 font-mono text-slate-100">
      {/* Top Banner */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-amber-950/60 border border-amber-800/60 rounded text-amber-400">
            <Scale className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-sm font-bold tracking-wider uppercase text-slate-100">
              INDIAN PENAL CODE (IPC / BNS) & CONSTITUTION LEGAL FIR INTELLIGENCE
            </h2>
            <p className="text-xs text-slate-400">
              Form 1 FIR Generator • CrPC Sec 161/164 Witness Statements • IPC/BNS & Constitutional Rights Library
            </p>
          </div>
        </div>

        {/* Decoupled Sub-Navigation Tabs */}
        <div className="flex items-center gap-2 bg-slate-950 p-1 border border-slate-800 rounded">
          <button
            onClick={() => setSubTab('fir_form1')}
            className={`px-3 py-1.5 rounded text-xs font-bold transition-all cursor-pointer ${
              subTab === 'fir_form1'
                ? 'bg-amber-500 text-slate-950 shadow-[0_0_10px_rgba(245,158,11,0.3)]'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            FIR FORM 1 GENERATOR
          </button>

          <button
            onClick={() => setSubTab('statements')}
            className={`px-3 py-1.5 rounded text-xs font-bold transition-all cursor-pointer ${
              subTab === 'statements'
                ? 'bg-sky-500 text-slate-950 shadow-[0_0_10px_rgba(56,189,248,0.3)]'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            CrPC 161/164 STATEMENTS
          </button>

          <button
            onClick={() => setSubTab('library')}
            className={`px-3 py-1.5 rounded text-xs font-bold transition-all cursor-pointer ${
              subTab === 'library'
                ? 'bg-emerald-500 text-slate-950 shadow-[0_0_10px_rgba(16,185,129,0.3)]'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            IPC / BNS LIBRARY
          </button>

          <button
            onClick={() => setSubTab('agent')}
            className={`px-3 py-1.5 rounded text-xs font-bold transition-all cursor-pointer flex items-center gap-1.5 ${
              subTab === 'agent'
                ? 'bg-zinc-200 text-zinc-950'
                : 'text-zinc-400 hover:text-zinc-200'
            }`}
          >
            <Bot className="w-3.5 h-3.5" /> GROUNDED AGENT
          </button>
        </div>
      </div>

      {/* SUB-SECTION 1: OFFICIAL FIR FORM 1 GENERATOR */}
      {subTab === 'fir_form1' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Left: Incident Description Input */}
          <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-4">
            <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 text-amber-400 font-bold uppercase">
              <span className="flex items-center gap-2">
                <FileText className="w-4 h-4" /> CRIME INCIDENT DESCRIPTION INPUT
              </span>
            </div>

            <form onSubmit={handleAnalyzeFIR} className="space-y-3 text-xs">
              <div className="flex flex-wrap gap-2 text-[10px]">
                <span className="text-slate-500 flex items-center">SAMPLES:</span>
                <button
                  type="button"
                  onClick={() => loadSample("Suspect cut vault door using thermal lance, stole gold bullion, and assaulted security officer with fixed blade knife causing arterial bleeding.")}
                  className="bg-slate-950 border border-slate-800 hover:border-amber-500 text-amber-300 px-2 py-0.5 rounded cursor-pointer"
                >
                  Vault Burglary & Assault
                </button>
                <button
                  type="button"
                  onClick={() => loadSample("Suspect fired 9mm semi-automatic pistol multiple times in warehouse pier dock, fatally injuring victim in chest thorax.")}
                  className="bg-slate-950 border border-slate-800 hover:border-amber-500 text-amber-300 px-2 py-0.5 rounded cursor-pointer"
                >
                  Warehouse Shootout
                </button>
                <button
                  type="button"
                  onClick={() => loadSample("Suspect broke residence window glass at night, entered living room, stole jewellery, and fled egress route.")}
                  className="bg-slate-950 border border-slate-800 hover:border-amber-500 text-amber-300 px-2 py-0.5 rounded cursor-pointer"
                >
                  House Break-in & Theft
                </button>
              </div>

              <textarea
                rows={6}
                value={incidentText}
                onChange={(e) => setIncidentText(e.target.value)}
                placeholder="Describe what the suspect did..."
                className="w-full bg-slate-950 border border-slate-800 rounded p-3 text-slate-200 focus:outline-none focus:border-amber-500"
              />

              <button
                type="submit"
                disabled={isAnalyzing}
                className="w-full bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold py-2.5 rounded text-xs flex items-center justify-center gap-2 transition-all cursor-pointer uppercase shadow-[0_0_12px_rgba(245,158,11,0.3)]"
              >
                <Sparkles className="w-4 h-4" />
                <span>{isAnalyzing ? 'PARSING LEGAL CODE...' : 'GENERATE FIR FORM 1 RECOMMENDATION'}</span>
              </button>
            </form>
          </div>

          {/* Right: Recommended FIR Form 1 Statutory Charges */}
          <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
            <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 text-slate-200 font-bold uppercase">
              <span className="flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-emerald-400" /> RECOMMENDED FIR FORM 1 CHARGE SHEET
              </span>
            </div>

            {firResult ? (
              <div className="space-y-3 text-xs">
                <div className="bg-slate-950 border border-slate-800 p-3 rounded space-y-1">
                  <div className="text-[10px] text-slate-500">OFFICIAL FIR FORM:</div>
                  <strong className="text-amber-300 block">{firResult.overall_classification?.recommended_fir_type}</strong>
                  <div className="flex gap-2 pt-1">
                    <span className="bg-red-950/80 border border-red-800 text-red-300 text-[10px] px-2 py-0.5 rounded font-bold">
                      {firResult.overall_classification?.cognizable_status}
                    </span>
                    <span className="bg-amber-950/80 border border-amber-800 text-amber-300 text-[10px] px-2 py-0.5 rounded font-bold">
                      {firResult.overall_classification?.bail_status}
                    </span>
                  </div>
                </div>

                <div className="space-y-2">
                  <div className="text-[11px] font-bold text-slate-400">STATUTORY IPC / BNS SECTIONS TO CHARGE:</div>
                  {firResult.recommended_sections && firResult.recommended_sections.map((sec, idx) => (
                    <div key={idx} className="bg-slate-950 border border-slate-800 p-3 rounded space-y-1">
                      <div className="flex justify-between items-center">
                        <strong className="text-sky-400 text-sm">{sec.ipc_section} / {sec.bns_section}</strong>
                        <span className="text-[10px] text-emerald-400 font-bold">{sec.cognizable} • {sec.bailable}</span>
                      </div>
                      <div className="text-slate-200 font-bold">{sec.title}</div>
                      <p className="text-[11px] text-slate-400 leading-relaxed">{sec.description}</p>
                      <div className="text-[10px] text-amber-400 font-bold pt-1">MAXIMUM PUNISHMENT: {sec.max_punishment}</div>
                    </div>
                  ))}
                </div>

                <div className="bg-sky-950/40 border border-sky-800/60 p-3 rounded text-[11px] text-sky-200 space-y-1">
                  <strong className="block text-sky-400 font-bold">CrPC / BNSS ARREST PROCEDURE:</strong>
                  <p>{firResult.crpc_bnss_arrest_procedure}</p>
                </div>
              </div>
            ) : (
              <div className="text-slate-600 text-xs text-center pt-20 font-mono">
                NO INCIDENT PARSED. TYPE INCIDENT DESCRIPTION & CLICK GENERATE.
              </div>
            )}
          </div>
        </div>
      )}

      {/* SUB-SECTION 2: CrPC 161 / 164 STATEMENT RECORDING STATION */}
      {subTab === 'statements' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Left: Record Witness / Accused Statement Form */}
          <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-4">
            <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 text-sky-400 font-bold uppercase">
              <span className="flex items-center gap-2">
                <Mic className="w-4 h-4 text-sky-400" /> RECORD WITNESS / VICTIM STATEMENT (CrPC SEC 161 / 164)
              </span>
            </div>

            <form onSubmit={handleRecordStatement} className="space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1">
                  <label className="text-slate-400">DEPONENT NAME:</label>
                  <input
                    type="text"
                    value={deponentName}
                    onChange={(e) => setDeponentName(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded px-3 py-1.5 text-slate-200 focus:outline-none focus:border-sky-500"
                  />
                </div>

                <div className="space-y-1">
                  <label className="text-slate-400">DEPONENT ROLE:</label>
                  <select
                    value={deponentRole}
                    onChange={(e) => setDeponentRole(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 text-slate-200 rounded px-3 py-1.5 focus:outline-none focus:border-sky-500 cursor-pointer"
                  >
                    <option value="EYE_WITNESS_SECURITY_GUARD">EYE WITNESS / SECURITY GUARD</option>
                    <option value="VICTIM_COMPLAINANT">VICTIM / COMPLAINANT</option>
                    <option value="FORENSIC_EXPERT">FORENSIC EXPERT</option>
                    <option value="ACCUSED_SUSPECT">ACCUSED SUSPECT</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1">
                  <label className="text-slate-400">LEGAL SECTION TYPE:</label>
                  <select
                    value={legalType}
                    onChange={(e) => setLegalType(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 text-sky-300 font-bold rounded px-3 py-1.5 focus:outline-none focus:border-sky-500 cursor-pointer"
                  >
                    <option value="CRPC_161_POLICE_EXAMINATION">CrPC Sec 161 / BNSS Sec 180 (Police Examination)</option>
                    <option value="CRPC_164_MAGISTRATE_CONFESSION">CrPC Sec 164 / BNSS Sec 183 (Judicial Magistrate Confession)</option>
                  </select>
                </div>

                <div className="space-y-1">
                  <label className="text-slate-400">RECORDING OFFICER ID:</label>
                  <input
                    type="text"
                    value={recordingOfficer}
                    onChange={(e) => setRecordingOfficer(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded px-3 py-1.5 text-slate-200 focus:outline-none focus:border-sky-500"
                  />
                </div>
              </div>

              <div className="space-y-1">
                <label className="text-slate-400">STATEMENT NARRATIVE TEXT:</label>
                <textarea
                  rows={4}
                  value={statementText}
                  onChange={(e) => setStatementText(e.target.value)}
                  placeholder="Record verbatim testimony..."
                  className="w-full bg-slate-950 border border-slate-800 rounded p-3 text-slate-200 focus:outline-none focus:border-sky-500"
                />
              </div>

              <button
                type="submit"
                disabled={isRecording}
                className="w-full bg-sky-600 hover:bg-sky-500 text-slate-950 font-bold py-2 rounded text-xs flex items-center justify-center gap-2 transition-all cursor-pointer uppercase shadow-[0_0_12px_rgba(56,189,248,0.3)]"
              >
                <CheckCircle className="w-4 h-4" />
                <span>{isRecording ? 'RECORDING & SEALING...' : 'SEAL STATEMENT WITH SHA-256 HASH'}</span>
              </button>
            </form>
          </div>

          {/* Right: Recorded Statements History List */}
          <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
            <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 text-slate-200 font-bold uppercase">
              <span className="flex items-center gap-2">
                <Lock className="w-4 h-4 text-emerald-400" /> SEALED CrPC STATEMENTS LEDGER ({recordedStatements.length})
              </span>
            </div>

            <div className="h-[360px] overflow-y-auto space-y-3 pr-1 text-xs">
              {recordedStatements && recordedStatements.length > 0 ? (
                recordedStatements.map((st, idx) => (
                  <div key={idx} className="bg-slate-950 border border-slate-800 p-3 rounded space-y-1">
                    <div className="flex justify-between items-center">
                      <strong className="text-sky-400">{st.statement_id}: {st.deponent_name} ({st.deponent_role})</strong>
                      <span className="text-[10px] text-amber-400 font-bold">{st.legal_type}</span>
                    </div>
                    <p className="text-[11px] text-slate-300 leading-relaxed">{st.statement_text}</p>
                    <div className="text-[10px] text-slate-500 pt-1">
                      RECORDED BY {st.recording_officer} • {st.timestamp}
                    </div>
                    <div className="text-[10px] text-emerald-400 font-mono">
                      SHA-256 HASH: {st.sha256_hash}
                    </div>
                  </div>
                ))
              ) : (
                <div className="text-slate-600 text-xs text-center pt-28 font-mono">
                  NO CrPC STATEMENTS RECORDED FOR THIS CASE.
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* SUB-SECTION 3: IPC / BNS & CONSTITUTION LIBRARY */}
      {subTab === 'library' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Left: Constitution of India Article Rights */}
          <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
            <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 text-sky-400 font-bold uppercase">
              <span className="flex items-center gap-2">
                <BookOpen className="w-4 h-4 text-sky-400" /> CONSTITUTION OF INDIA PROCEDURAL GUARANTEES
              </span>
            </div>

            <div className="space-y-2 text-xs">
              {firResult?.constitutional_guarantees?.map((art, idx) => (
                <div key={idx} className="bg-slate-950 border border-slate-800 p-3 rounded space-y-1">
                  <div className="flex justify-between items-center">
                    <strong className="text-cyan-300 font-bold">{art.article}: {art.title}</strong>
                  </div>
                  <p className="text-[11px] text-slate-300 leading-relaxed">{art.summary}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Right: Search IPC / BNS Legal Library */}
          <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
            <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 text-slate-200 font-bold uppercase">
              <span className="flex items-center gap-2">
                <Search className="w-4 h-4 text-amber-400" /> IPC / BNS STATUTORY SECTION SEARCH
              </span>
            </div>

            <form onSubmit={handleSearchLegal} className="flex gap-2 text-xs">
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search section number (e.g. 302, 420) or keyword..."
                className="flex-1 bg-slate-950 border border-slate-800 rounded px-3 py-1.5 text-slate-200 focus:outline-none focus:border-amber-500"
              />
              <button
                type="submit"
                className="bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold px-4 py-1.5 rounded transition-all cursor-pointer uppercase"
              >
                SEARCH
              </button>
            </form>

            <div className="h-[240px] overflow-y-auto space-y-2 pr-1 text-xs">
              {searchResults && searchResults.length > 0 ? (
                searchResults.map((sec, idx) => (
                  <div key={idx} className="bg-slate-950 border border-slate-800 p-3 rounded space-y-1">
                    <div className="flex justify-between items-center">
                      <strong className="text-sky-400">{sec.ipc_section} / {sec.bns_section}</strong>
                      <span className="text-[10px] text-amber-400 font-bold">{sec.cognizable}</span>
                    </div>
                    <div className="text-slate-200 font-bold">{sec.title}</div>
                    <p className="text-[11px] text-slate-400">{sec.description}</p>
                  </div>
                ))
              ) : (
                <div className="text-slate-600 text-xs text-center pt-20 font-mono">
                  SEARCH THE IPC / BNS STATUTORY LIBRARY ABOVE.
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* SUB-SECTION 4: GROUNDED LEGAL & EVIDENCE AGENT */}
      {subTab === 'agent' && (
        <GroundedAgentPanel activeCaseId={activeCaseId} />
      )}
    </div>
  );
}
