import React from 'react';

export default function BPAResidualChart({ droplets = [], areaOfOrigin = null }) {
  const residuals = areaOfOrigin?.per_ray_residuals_mm || [];
  const outliers = new Set(areaOfOrigin?.outlier_indices || []);

  if (!droplets.length) {
    return (
      <div className="fx-inset p-4 text-[11px] font-mono text-zinc-500 text-center">
        No droplet rays available for residual &amp; impact-angle plotting.
      </div>
    );
  }

  const angles = droplets.map((d) => Number(d.impact_angle_deg) || 0);
  const maxAngle = Math.max(90, ...angles);
  const bins = 9;
  const binW = maxAngle / bins;
  const hist = Array(bins).fill(0);
  angles.forEach((a) => {
    hist[Math.min(bins - 1, Math.floor(a / binW))] += 1;
  });
  const maxHist = Math.max(1, ...hist);

  const scatterPts = droplets.map((d, i) => ({
    id: d.id,
    angle: Number(d.impact_angle_deg) || 0,
    residual: residuals[i] !== undefined ? Number(residuals[i]) : 0,
    isOutlier: outliers.has(i),
  }));
  const maxRes = Math.max(20, ...scatterPts.map((p) => p.residual));

  const W = 380;
  const H = 140;
  const padL = 34;
  const padB = 22;
  const padT = 10;
  const padR = 12;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-3 font-mono">
      {/* Scatter: Impact Angle vs Ray Residual */}
      <div className="fx-inset p-3 space-y-1.5">
        <div className="flex items-center justify-between text-[10px] text-zinc-400">
          <span className="font-bold uppercase tracking-wider">RAY RESIDUAL vs. IMPACT ANGLE</span>
          <span className="tabular-nums text-zinc-500">
            {areaOfOrigin?.solver_method || 'wls'} | outliers: {outliers.size}
          </span>
        </div>
        <svg viewBox={`0 0 ${W} ${H}`} className="w-full h-[145px]">
          <line x1={padL} y1={padT} x2={padL} y2={H - padB} stroke="#323944" strokeWidth="1" />
          <line x1={padL} y1={H - padB} x2={W - padR} y2={H - padB} stroke="#323944" strokeWidth="1" />
          <text x={padL - 4} y={padT + 8} textAnchor="end" fontSize="8" fill="#71717a">{maxRes.toFixed(0)}mm</text>
          <text x={padL - 4} y={H - padB} textAnchor="end" fontSize="8" fill="#71717a">0</text>
          <text x={padL} y={H - 6} fontSize="8" fill="#71717a">0°</text>
          <text x={W - padR} y={H - 6} textAnchor="end" fontSize="8" fill="#71717a">{maxAngle.toFixed(0)}°</text>
          {scatterPts.map((pt) => {
            const cx = padL + (pt.angle / maxAngle) * plotW;
            const cy = H - padB - (pt.residual / maxRes) * plotH;
            return (
              <circle
                key={pt.id}
                cx={cx}
                cy={cy}
                r={pt.isOutlier ? 4.5 : 3.2}
                fill={pt.isOutlier ? '#ef4444' : '#e5e7eb'}
                fillOpacity={pt.isOutlier ? 0.95 : 0.78}
                stroke={pt.isOutlier ? '#fecaca' : '#0a0c0f'}
                strokeWidth="0.8"
              >
                <title>{`${pt.id}: angle=${pt.angle}°, residual=${pt.residual.toFixed(2)}mm${pt.isOutlier ? ' (OUTLIER)' : ''}`}</title>
              </circle>
            );
          })}
        </svg>
      </div>

      {/* Histogram: Impact Angle Distribution */}
      <div className="fx-inset p-3 space-y-1.5">
        <div className="flex items-center justify-between text-[10px] text-zinc-400">
          <span className="font-bold uppercase tracking-wider">IMPACT-ANGLE HISTOGRAM</span>
          <span className="tabular-nums text-zinc-500">{droplets.length} droplets</span>
        </div>
        <svg viewBox={`0 0 ${W} ${H}`} className="w-full h-[145px]">
          <line x1={padL} y1={padT} x2={padL} y2={H - padB} stroke="#323944" strokeWidth="1" />
          <line x1={padL} y1={H - padB} x2={W - padR} y2={H - padB} stroke="#323944" strokeWidth="1" />
          <text x={padL - 4} y={padT + 8} textAnchor="end" fontSize="8" fill="#71717a">{maxHist}</text>
          <text x={padL - 4} y={H - padB} textAnchor="end" fontSize="8" fill="#71717a">0</text>
          {hist.map((count, i) => {
            const bw = plotW / bins - 4;
            const bh = (count / maxHist) * plotH;
            const x = padL + i * (plotW / bins) + 2;
            const y = H - padB - bh;
            return (
              <g key={i}>
                <rect x={x} y={y} width={Math.max(2, bw)} height={Math.max(0, bh)} fill="#94a3b8" fillOpacity="0.8">
                  <title>{`${(i * binW).toFixed(0)}°–${((i + 1) * binW).toFixed(0)}°: ${count} droplets`}</title>
                </rect>
                <text x={x + bw / 2} y={H - 6} textAnchor="middle" fontSize="7.5" fill="#71717a">
                  {Math.round(i * binW)}°
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}
