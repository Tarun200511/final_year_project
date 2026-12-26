import React, { useEffect, useState, useCallback } from 'react';
import { Bot, Play, AlertTriangle, Crosshair, History, Loader2, GitCompare } from 'lucide-react';
import StatusBadge from './StatusBadge';

const SAMPLE_QUESTIONS = [
  'Check custody chain integrity, warrant seal, and corroborating artifacts.',
  'Corroborate footwear size estimates and BPA spatter rays against case statements.',
  'Does the case support charges under IPC 302 or BNS 103?',
];

const SEVERITY_STYLE = {
  CRITICAL: 'border-red-700/80 bg-red-950/50 text-red-200',
  HIGH: 'border-amber-600/80 bg-amber-950/50 text-amber-200',
  MEDIUM: 'border-amber-800/70 bg-amber-950/30 text-amber-300',
  LOW: 'border-zinc-700 bg-zinc-900 text-zinc-300',
};

export default function AgentWorkbenchModule({
  activeCaseId,
  onFocusEvidence,
  highlightedSourceId = null,
}) {
  const [question, setQuestion] = useState(SAMPLE_QUESTIONS[0]);
  const [result, setResult] = useState(null);
  const [runs, setRuns] = useState([]);
  const [isRunning, setIsRunning] = useState(false);
  const [isLoadingRuns, setIsLoadingRuns] = useState(false);
  const [error, setError] = useState(null);

  const fetchRuns = useCallback(async () => {
    if (!activeCaseId) return;
    setIsLoadingRuns(true);
    try {
      const res = await fetch(`/api/v1/agent/runs/${encodeURIComponent(activeCaseId)}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setRuns(data.runs || []);
    } catch (err) {
      setError(`Run history unavailable: ${err.message}`);
    } finally {
      setIsLoadingRuns(false);
    }
  }, [activeCaseId]);

  useEffect(() => {
    setResult(null);
    setError(null);
    fetchRuns();
  }, [activeCaseId, fetchRuns]);

  const handleInvestigate = async (qOverride) => {
    const q = (qOverride ?? question).trim();
    if (!q || !activeCaseId) return;
    setIsRunning(true);
    setError(null);
    try {
      const res = await fetch('/api/v1/agent/investigate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ case_id: activeCaseId, question: q, top_k: 5 }),
      });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(`HTTP ${res.status}: ${text.slice(0, 160)}`);
      }
      const data = await res.json();
      setResult(data);
      await fetchRuns();
    } catch (err) {
      setError(`Investigation failed: ${err.message}`);
    } finally {
      setIsRunning(false);
    }
  };

  return (
    <div className="space-y-4 font-mono">
      {/* Header */}
      <div className="fx-panel p-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <Bot className="w-4 h-4 text-zinc-200" />
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h2 className="text-xs font-bold tracking-wider text-zinc-100 uppercase">
                INVESTIGATIVE AGENT WORKBENCH
              </h2>
              <StatusBadge status={result?.status || 'UNAVAILABLE'} label={result?.status || 'IDLE'} />
            </div>
            <p className="text-[11px] text-zinc-400">
              Bounded 4-step cross-pillar loop: Plan → Execute &amp; Corroborate → Synthesize → Critic/Verify
            </p>
          </div>
        </div>
        {highlightedSourceId && (
          <button
            type="button"
            onClick={() => onFocusEvidence?.(null)}
            className="px-2 py-1 border border-amber-600/70 bg-amber-950/40 text-amber-200 rounded-sm text-[10px] cursor-pointer"
          >
            CLEAR 3D FOCUS: {highlightedSourceId}
          </button>
        )}
      </div>

      {/* Query Console */}
      <div className="fx-panel p-3.5 space-y-2.5">
        <div className="flex flex-wrap gap-1.5">
          {SAMPLE_QUESTIONS.map((sample) => (
            <button
              key={sample}
              type="button"
              onClick={() => {
                setQuestion(sample);
                handleInvestigate(sample);
              }}
              className="px-2 py-1 text-[9px] border border-[#2c333f] bg-[#0d1014] hover:border-zinc-500 text-zinc-300 rounded-sm cursor-pointer text-left"
            >
              {sample}
            </button>
          ))}
        </div>

        <div className="flex flex-col sm:flex-row gap-2">
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') handleInvestigate();
            }}
            placeholder={`Ask cross-pillar question for ${activeCaseId}...`}
            className="flex-1 fx-inset px-3 py-2 text-[11px] text-zinc-100 focus:outline-none focus:border-zinc-400"
          />
          <button
            type="button"
            onClick={() => handleInvestigate()}
            disabled={isRunning || !question.trim()}
            className="px-4 py-2 bg-zinc-200 hover:bg-white disabled:bg-zinc-800 disabled:text-zinc-500 text-zinc-950 font-bold text-[10px] rounded-sm flex items-center justify-center gap-1.5 cursor-pointer uppercase whitespace-nowrap"
          >
            {isRunning ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
            <span>{isRunning ? 'INVESTIGATING...' : 'RUN AGENT'}</span>
          </button>
        </div>

        {error && (
          <div className="border border-red-800/70 bg-red-950/30 p-2 text-[10px] text-red-300 rounded-sm">
            {error}
          </div>
        )}
      </div>

      {/* Active Result */}
      {result && (
        <div className="space-y-4">
          {/* Summary telemetry */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-[10px] tabular-nums">
            <div className="fx-inset p-2.5">
              <div className="text-zinc-500 text-[9px] uppercase">VERDICT</div>
              <div className="mt-1"><StatusBadge status={result.status} /></div>
            </div>
            <div className="fx-inset p-2.5">
              <div className="text-zinc-500 text-[9px] uppercase">CONFIDENCE CAP</div>
              <div className="text-sm font-bold text-zinc-100 mt-0.5">
                {(Number(result.confidence_cap || 0) * 100).toFixed(1)}%
              </div>
            </div>
            <div className="fx-inset p-2.5">
              <div className="text-zinc-500 text-[9px] uppercase">CONTRADICTIONS</div>
              <div className="text-sm font-bold text-zinc-100 mt-0.5">
                {result.contradictions?.length || 0}
              </div>
            </div>
            <div className="fx-inset p-2.5">
              <div className="text-zinc-500 text-[9px] uppercase">CRITIC RETRIES</div>
              <div className="text-sm font-bold text-zinc-100 mt-0.5">
                {result.retries_used ?? 0} / 2
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {/* Reasoning Steps */}
            <div className="fx-panel p-3.5 space-y-2">
              <div className="fx-section-header">REASONING TRACE ({result.trace?.length || 0} STEPS)</div>
              <div className="space-y-1.5 text-[10px]">
                {(result.trace || []).map((step, idx) => (
                  <div key={idx} className="fx-inset p-2 space-y-1">
                    <div className="flex justify-between text-zinc-200 font-bold uppercase">
                      <span>{idx + 1}. {step.step}</span>
                      {step.attempt !== undefined && (
                        <span className="text-zinc-500 tabular-nums">attempt {step.attempt}</span>
                      )}
                    </div>
                    {step.planned_tools && (
                      <div className="text-zinc-400">
                        tools: {step.planned_tools.join(', ')}
                      </div>
                    )}
                    {step.valid !== undefined && (
                      <div className="text-zinc-400">
                        critic: {step.valid ? 'PASSED' : 'FAILED'}
                        {step.error ? ` — ${step.error}` : ''}
                      </div>
                    )}
                    {step.contradictions_found !== undefined && (
                      <div className="text-zinc-400 tabular-nums">
                        contradictions flagged: {step.contradictions_found}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>

            {/* Contradictions */}
            <div className="fx-panel p-3.5 space-y-2">
              <div className="fx-section-header flex items-center gap-1.5">
                <AlertTriangle className="w-3.5 h-3.5" /> CONTRADICTION CALLOUTS
              </div>
              {(!result.contradictions || result.contradictions.length === 0) ? (
                <div className="fx-inset p-3 text-[10px] text-zinc-500">
                  No cross-pillar contradictions detected in current case state.
                </div>
              ) : (
                <div className="space-y-2">
                  {result.contradictions.map((c, idx) => (
                    <div
                      key={idx}
                      className={`p-2.5 border rounded-sm text-[10px] space-y-1 ${
                        SEVERITY_STYLE[c.severity] || SEVERITY_STYLE.LOW
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-bold uppercase">{c.kind}</span>
                        <span className="text-[9px] font-bold px-1 border border-current rounded-sm">
                          {c.severity}
                        </span>
                      </div>
                      <div>{c.description}</div>
                      {c.source_ids?.length > 0 && (
                        <div className="flex flex-wrap gap-1 pt-1">
                          {c.source_ids.map((sid) => (
                            <button
                              key={sid}
                              type="button"
                              onClick={() => onFocusEvidence?.(sid)}
                              className="inline-flex items-center gap-1 px-1.5 py-0.5 bg-black/40 border border-current/40 rounded-sm text-[9px] cursor-pointer hover:bg-black/70"
                            >
                              <Crosshair className="w-2.5 h-2.5" /> {sid}
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Grounded Claims & Clickable Evidence Links */}
          <div className="fx-panel p-3.5 space-y-2">
            <div className="fx-section-header">
              CLAIMS &amp; CLICKABLE EVIDENCE LINKS ({result.claims?.length || 0})
            </div>
            {(!result.claims || result.claims.length === 0) ? (
              <div className="text-[10px] text-zinc-500">
                No verified claims emitted. Missing: {(result.missing_evidence || []).join(', ') || 'insufficient evidence'}
              </div>
            ) : (
              <div className="space-y-2">
                {result.claims.map((cl, idx) => (
                  <div key={idx} className="fx-inset p-2.5 text-[10px] space-y-1.5">
                    <div className="flex items-start justify-between gap-2">
                      <span className="text-zinc-200">{cl.claim}</span>
                      <StatusBadge status={cl.status} />
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {(cl.citations || []).map((cit, ci) => {
                        const active = highlightedSourceId === cit.source_id;
                        return (
                          <button
                            key={ci}
                            type="button"
                            onClick={() => onFocusEvidence?.(cit.source_id)}
                            className={`inline-flex items-center gap-1 px-2 py-0.5 border rounded-sm text-[9px] cursor-pointer tabular-nums ${
                              active
                                ? 'border-amber-400 bg-amber-950/60 text-amber-200 font-bold'
                                : 'border-zinc-700 bg-zinc-900 hover:border-zinc-400 text-zinc-300'
                            }`}
                            title={`${cit.field_path}${cit.sha256 ? `\nsha256: ${cit.sha256}` : ''}`}
                          >
                            <Crosshair className="w-2.5 h-2.5" />
                            <span>{cit.source_id}</span>
                            {cit.sha256 && <span className="text-zinc-500">{cit.sha256.slice(0, 8)}</span>}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Episodic Runs History */}
      <div className="fx-panel p-3.5 space-y-2">
        <div className="fx-section-header flex items-center justify-between">
          <span className="flex items-center gap-1.5">
            <History className="w-3.5 h-3.5" /> EPISODIC CASE MEMORY ({runs.length})
          </span>
          {isLoadingRuns && <Loader2 className="w-3 h-3 animate-spin text-zinc-400" />}
        </div>

        {runs.length === 0 ? (
          <div className="text-[10px] text-zinc-500 py-3">
            No persisted agent runs for {activeCaseId} yet.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="table-dense">
              <thead>
                <tr>
                  <th>Run ID</th>
                  <th>Question</th>
                  <th>Status</th>
                  <th>Cap</th>
                  <th>Contradictions</th>
                  <th>Diff vs Prev</th>
                  <th>Timestamp</th>
                </tr>
              </thead>
              <tbody>
                {runs.map((r) => (
                  <tr key={r.run_id}>
                    <td className="text-zinc-100 font-bold">{r.run_id}</td>
                    <td className="max-w-[220px] truncate" title={r.question}>{r.question}</td>
                    <td><StatusBadge status={r.status} /></td>
                    <td>{(Number(r.confidence_cap || 0) * 100).toFixed(0)}%</td>
                    <td>{r.contradictions?.length || 0}</td>
                    <td className="text-[10px] text-zinc-400">
                      {r.diff_from_previous ? (
                        <span className="inline-flex items-center gap-1">
                          <GitCompare className="w-3 h-3" />
                          {r.diff_from_previous.status_changed ? 'Δstatus ' : ''}
                          {r.diff_from_previous.confidence_delta >= 0 ? '+' : ''}
                          {(r.diff_from_previous.confidence_delta * 100).toFixed(0)}%
                          {' '}({r.diff_from_previous.contradiction_delta >= 0 ? '+' : ''}
                          {r.diff_from_previous.contradiction_delta}c)
                        </span>
                      ) : 'baseline'}
                    </td>
                    <td className="text-zinc-500 text-[10px]">{r.created_at}</td>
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
