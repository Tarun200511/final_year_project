import React, { useEffect, useState } from 'react';
import StatusBadge from '../StatusBadge';

export default function CustodyChainDAG({ custodyLogs = [] }) {
  const [chainState, setChainState] = useState(null);

  useEffect(() => {
    let active = true;
    fetch('/api/v1/custody/chain/verify')
      .then((r) => r.json().then((d) => ({ status: r.status, data: d })))
      .then(({ data }) => {
        if (active) setChainState(data);
      })
      .catch(() => {
        if (active) setChainState({ status: 'UNAVAILABLE', valid: false, reason: 'Chain verify endpoint unreachable.' });
      });
    return () => {
      active = false;
    };
  }, [custodyLogs.length]);

  const nodes = custodyLogs.slice(0, 6).reverse();
  const isBroken = chainState && chainState.valid === false && chainState.status === 'TAMPER_DETECTED';

  return (
    <div className="fx-inset p-3 space-y-2 font-mono">
      <div className="flex flex-wrap items-center justify-between gap-2 text-[10px]">
        <span className="font-bold uppercase tracking-wider text-zinc-300">
          CUSTODY HASH-CHAIN DAG (GENESIS → HEAD)
        </span>
        <div className="flex items-center gap-2 tabular-nums">
          <StatusBadge status={chainState?.status || 'UNAVAILABLE'} />
          <span className="text-zinc-500">
            entries: {chainState?.total_entries ?? 0} | key: {chainState?.key_mode || '—'}
          </span>
        </div>
      </div>

      {chainState?.reason && isBroken && (
        <div className="text-[10px] text-red-300 border border-red-800/70 bg-red-950/30 p-1.5 rounded-sm">
          CHAIN BREAK: {chainState.reason}
        </div>
      )}

      <div className="overflow-x-auto pb-1">
        <div className="flex items-center gap-1.5 min-w-max py-1">
          <div className="px-2 py-1.5 border border-zinc-700 bg-zinc-900 rounded-sm text-[9px] text-zinc-400">
            <div className="font-bold text-zinc-200">GENESIS</div>
            <div className="tabular-nums">00000000…</div>
          </div>

          {nodes.map((rec, idx) => {
            const brokenHere = isBroken && idx === nodes.length - 1;
            return (
              <React.Fragment key={rec.evidence_id}>
                <svg width="22" height="14" className="shrink-0">
                  <line
                    x1="0"
                    y1="7"
                    x2="16"
                    y2="7"
                    stroke={brokenHere ? '#ef4444' : '#52525b'}
                    strokeWidth="1.5"
                    strokeDasharray={brokenHere ? '3 2' : undefined}
                  />
                  <polygon points="16,3 22,7 16,11" fill={brokenHere ? '#ef4444' : '#71717a'} />
                </svg>
                <div
                  className={`px-2 py-1.5 border rounded-sm text-[9px] max-w-[130px] ${
                    brokenHere
                      ? 'border-red-700 bg-red-950/40 text-red-200'
                      : 'border-zinc-700 bg-zinc-950 text-zinc-300'
                  }`}
                  title={`${rec.evidence_id}\nSHA-256: ${rec.sha256_hash}`}
                >
                  <div className="font-bold truncate">{rec.evidence_id}</div>
                  <div className="text-zinc-500 tabular-nums">{rec.sha256_hash.slice(0, 10)}…</div>
                </div>
              </React.Fragment>
            );
          })}
        </div>
      </div>

      {chainState?.chain_head_hash && (
        <div className="text-[9px] text-zinc-500 tabular-nums break-all">
          HEAD: {chainState.chain_head_hash}
        </div>
      )}
    </div>
  );
}
