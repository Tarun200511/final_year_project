import React, { useEffect } from 'react';
import { X, Loader2 } from 'lucide-react';

const TAB_LABELS = {
  overview: 'WORKSTATION OVERVIEW',
  face: 'FACE INTELLIGENCE',
  agent: 'GROUNDED AGENT',
  legal: 'INDIAN FIR & CONSTITUTION',
  casebook: 'CASEBOOK & ALPR',
  lidar: '3D LiDAR (SIMULATED)',
  profiler: 'SUSPECT PROFILER',
  ballistics: '3D BALLISTICS',
  bpa: '3D BPA & FLUIDS',
  footprint: 'SHOE MATCHER',
  graph: 'SPATIAL GRAPH',
  custody: 'CUSTODY LEDGER',
};

/**
 * Brief, skippable, non-blocking transition status strip.
 * Never blocks user interaction or hides viewport content.
 */
export default function FeatureLoadingScreen({ tab, onDone }) {
  useEffect(() => {
    const timer = setTimeout(() => {
      onDone();
    }, 220);
    return () => clearTimeout(timer);
  }, [tab, onDone]);

  const label = TAB_LABELS[tab] || String(tab || '').toUpperCase();

  return (
    <div
      role="status"
      aria-live="polite"
      className="fixed bottom-4 right-4 z-50 pointer-events-auto bg-[#111419] border border-[#323944] rounded-sm px-3 py-1.5 flex items-center gap-2.5 font-mono text-[10px] text-zinc-200 no-print"
    >
      <Loader2 className="w-3 h-3 animate-spin text-zinc-400" />
      <span className="tracking-wider uppercase">SWITCHED: {label}</span>
      <button
        type="button"
        onClick={onDone}
        aria-label="Skip transition indicator"
        className="text-zinc-500 hover:text-zinc-200 cursor-pointer"
      >
        <X className="w-3 h-3" />
      </button>
    </div>
  );
}
