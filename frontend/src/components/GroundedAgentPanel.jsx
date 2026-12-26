import React, { useState } from 'react';
import { Send, Loader2, ShieldAlert, FileCheck2, Search } from 'lucide-react';
import StatusBadge from './StatusBadge';

const SAMPLE_QUERIES = [
  'What is the punishment for murder under IPC 302 BNS 103?',
  'What does Article 22(2) require upon arrest?',
  'What does IPC Section 999 say about orbital theft?',
  'What were the DNA toxicology results for this case?',
];

export default function GroundedAgentPanel({ activeCaseId = 'CASE-2026-001', compact = false }) {
  const [query, setQuery] = useState(SAMPLE_QUERIES[0]);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const runQuery = async (qText) => {
    const trimmed = (qText ?? query).trim();
    if (!trimmed) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch('/api/v1/agent/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: trimmed, case_id: activeCaseId, top_k: 5 }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      setResult(data);
    } catch (err) {
      setError(err.message);
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    runQuery(query);
  };

  return (
    <div className={`space-y-3 font-mono ${compact ? '' : 'fx-panel p-4'}`}>
      <div className="fx-section-header flex items-center justify-between gap-2">
        <span className="flex items-center gap-2">
          <Search className="w-3.5 h-3.5" /> GROUNDED LEGAL &amp; EVIDENCE AGENT
        </span>
        <span className="text-[10px] text-zinc-500 tabular-nums">SCOPE: {activeCaseId}</span>
      </div>

      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Ask about IPC/BNS sections, Constitution, CrPC statements, or case notes..."
          className="fx-inset flex-1 px-2.5 py-1.5 text-[11px] text-zinc-100 focus:outline-none focus:border-zinc-500"
        />
        <button
          type="submit"
          disabled={loading}
          className="px-3 py-1.5 bg-zinc-200 hover:bg-white disabled:bg-zinc-800 disabled:text-zinc-500 text-zinc-950 font-bold text-[11px] uppercase rounded-sm cursor-pointer flex items-center gap-1.5 shrink-0"
        >
          {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
          <span>{loading ? 'QUERYING' : 'QUERY'}</span>
        </button>
      </form>

      <div className="flex flex-wrap gap-1.5">
        {SAMPLE_QUERIES.map((sq, idx) => (
          <button
            key={idx}
            type="button"
            onClick={() => {
              setQuery(sq);
              runQuery(sq);
            }}
            className="text-[10px] px-2 py-0.5 border border-zinc-800 bg-zinc-950 text-zinc-400 hover:text-zinc-200 hover:border-zinc-600 rounded-sm cursor-pointer truncate max-w-[300px]"
            title={sq}
          >
            {sq}
          </button>
        ))}
      </div>

      {error && (
        <div className="border border-red-800/70 bg-red-950/30 p-2.5 text-[11px] text-red-300 rounded-sm">
          ERROR: {error}
        </div>
      )}

      {!result && !loading && !error && (
        <div className="fx-inset p-4 text-[11px] text-zinc-500 text-center">
          Submit a query to retrieve SQLite FTS5 + embedding evidence chunks with SHA-256 citations.
        </div>
      )}

      {result && (
        <div className="fx-inset p-3 space-y-3 text-[11px]">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-800 pb-2">
            <div className="flex items-center gap-2">
              <StatusBadge status={result.status} />
              <span className="text-[10px] text-zinc-400 uppercase">MODE: {result.provider_mode}</span>
            </div>
            <div className="text-[10px] text-zinc-500 tabular-nums">
              Hits: {result.retrieval_count} | Top Score: {Number(result.top_score || 0).toFixed(4)}
            </div>
          </div>

          {result.status === 'INSUFFICIENT_EVIDENCE' ? (
            <div className="space-y-2">
              <div className="flex items-start gap-2 text-rose-200">
                <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5 text-rose-400" />
                <span>{result.answer}</span>
              </div>
              {result.missing_evidence?.length > 0 && (
                <div className="border border-rose-900/60 bg-rose-950/20 p-2 rounded-sm">
                  <div className="text-[10px] font-bold uppercase text-rose-300 mb-1">Missing Evidence / Abstention Reason</div>
                  <ul className="list-disc list-inside text-[10px] text-rose-200/90 space-y-0.5">
                    {result.missing_evidence.map((m, i) => (
                      <li key={i}>{m}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ) : (
            <div className="space-y-3">
              <div className="text-zinc-200 leading-relaxed flex items-start gap-2">
                <FileCheck2 className="w-4 h-4 shrink-0 mt-0.5 text-emerald-400" />
                <span>{result.answer}</span>
              </div>

              {result.claims?.length > 0 && (
                <div className="space-y-1.5">
                  <div className="text-[10px] font-bold uppercase text-zinc-400">Grounded Claims ({result.claims.length})</div>
                  {result.claims.map((cl, idx) => (
                    <div key={idx} className="border border-zinc-800 bg-zinc-950 p-2 rounded-sm space-y-1">
                      <div className="flex items-start justify-between gap-2">
                        <span className="text-zinc-200">{cl.claim}</span>
                        <StatusBadge status={cl.status} />
                      </div>
                      {cl.citations?.map((cit, ci) => (
                        <div key={ci} className="text-[10px] text-zinc-400 tabular-nums">
                          src=<span className="text-zinc-200">{cit.source_id}</span> | path=
                          <span className="text-zinc-300">{cit.field_path}</span> | sha256=
                          <span className="text-zinc-300">{cit.sha256 ? `${cit.sha256.slice(0, 16)}…` : 'NULL'}</span>
                        </div>
                      ))}
                    </div>
                  ))}
                </div>
              )}

              {result.citations?.length > 0 && (
                <div className="overflow-x-auto border border-zinc-800 rounded-sm">
                  <table className="table-dense">
                    <thead>
                      <tr>
                        <th>Source ID</th>
                        <th>Field Path</th>
                        <th>SHA-256</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {result.citations.map((cit, idx) => (
                        <tr key={idx}>
                          <td className="text-zinc-100 font-bold">{cit.source_id}</td>
                          <td className="text-zinc-400">{cit.field_path}</td>
                          <td title={cit.sha256 || ''}>{cit.sha256 ? `${cit.sha256.slice(0, 16)}…` : '—'}</td>
                          <td><StatusBadge status={cit.status} /></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
