import React, { useState } from 'react';

export default function FootprintMatrixChart({ footprintData }) {
  const [splitPct, setSplitPct] = useState(50);
  const matches = footprintData?.all_matches || [];
  const wearPct = Number(footprintData?.tread_wear_and_defects?.wear_degradation_percent || 0);
  const defectsCount = Number(footprintData?.tread_wear_and_defects?.defects_count || 0);
  const claheUrl = footprintData?.clahe_url;
  const gaborUrl = footprintData?.defects_url || footprintData?.gabor_url;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-3 font-mono">
      {/* Similarity vs Wear-Defect Matrix */}
      <div className="fx-inset p-3 space-y-2">
        <div className="flex items-center justify-between text-[10px] text-zinc-400">
          <span className="font-bold uppercase tracking-wider">SIMILARITY vs. WEAR MATRIX</span>
          <span className="tabular-nums text-zinc-500">
            wear: {wearPct.toFixed(1)}% | defects: {defectsCount}
          </span>
        </div>
        {matches.length === 0 ? (
          <div className="py-10 text-center text-[10px] text-zinc-500">
            Embedding matches unavailable (torchvision degraded or no scan run).
          </div>
        ) : (
          <div className="space-y-1.5 text-[10px] tabular-nums">
            {matches.slice(0, 6).map((m) => {
              const sim = Math.max(0, Math.min(100, Number(m.similarity_score) || 0));
              const scoreColor = sim >= 82 ? '#10b981' : sim >= 65 ? '#f59e0b' : '#71717a';
              return (
                <div key={m.shoe_id} className="space-y-0.5">
                  <div className="flex justify-between">
                    <span className="text-zinc-200 truncate">{m.shoe_id}: {m.brand} {m.model}</span>
                    <span style={{ color: scoreColor }} className="font-bold">{sim.toFixed(1)}%</span>
                  </div>
                  <div className="w-full h-2 bg-zinc-900 border border-zinc-800 rounded-sm overflow-hidden">
                    <div
                      style={{ width: `${sim}%`, backgroundColor: scoreColor }}
                      className="h-full"
                    />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Side-by-Side ROI Comparison Scrubber */}
      <div className="fx-inset p-3 space-y-2">
        <div className="flex items-center justify-between text-[10px] text-zinc-400">
          <span className="font-bold uppercase tracking-wider">CLAHE / DEFECT ROI SCRUBBER</span>
          <span className="tabular-nums text-zinc-500">Split: {splitPct}%</span>
        </div>
        {claheUrl && gaborUrl ? (
          <div className="space-y-2">
            <div className="relative w-full h-[145px] bg-black border border-zinc-800 overflow-hidden rounded-sm select-none">
              <img
                src={gaborUrl}
                alt="Defects overlay"
                className="absolute inset-0 w-full h-full object-contain"
              />
              <div
                style={{ width: `${splitPct}%` }}
                className="absolute inset-y-0 left-0 overflow-hidden border-r border-zinc-200"
              >
                <img
                  src={claheUrl}
                  alt="CLAHE enhanced"
                  className="w-full h-full object-contain max-w-none"
                  style={{ width: `${splitPct > 0 ? (10000 / splitPct) : 100}%` }}
                />
              </div>
              <span className="absolute top-1 left-1.5 text-[9px] bg-zinc-950/80 px-1 text-zinc-200">CLAHE</span>
              <span className="absolute top-1 right-1.5 text-[9px] bg-zinc-950/80 px-1 text-zinc-200">DEFECTS</span>
            </div>
            <input
              type="range"
              min="10"
              max="90"
              value={splitPct}
              onChange={(e) => setSplitPct(Number(e.target.value))}
              className="w-full accent-zinc-200 cursor-pointer"
            />
          </div>
        ) : (
          <div className="py-10 text-center text-[10px] text-zinc-500">
            Run footprint analysis to enable CLAHE / defect comparison scrubber.
          </div>
        )}
      </div>
    </div>
  );
}
