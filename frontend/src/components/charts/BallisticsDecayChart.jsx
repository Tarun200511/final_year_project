import React from 'react';

export default function BallisticsDecayChart({ ballisticsData }) {
  const profile = ballisticsData?.velocity_profile_ms || [];
  const muzzleV = Number(ballisticsData?.muzzle_velocity_ms) || 380;
  const initKE = Number(ballisticsData?.initial_kinetic_energy_j) || 577;
  const termKE = Number(ballisticsData?.terminal_kinetic_energy_j) || initKE;
  const zone = ballisticsData?.casing_ejection_zone;

  if (!profile.length) {
    return (
      <div className="fx-inset p-4 text-[11px] font-mono text-zinc-500 text-center">
        No ballistic velocity decay profile available.
      </div>
    );
  }

  const W = 380;
  const H = 140;
  const padL = 38;
  const padR = 14;
  const padT = 12;
  const padB = 22;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  const vMax = Math.max(muzzleV, ...profile, 1);
  const vMin = Math.max(0, Math.min(...profile) * 0.96);
  const vSpan = Math.max(1, vMax - vMin);

  const velPoints = profile
    .map((v, i) => {
      const x = padL + (i / Math.max(1, profile.length - 1)) * plotW;
      const y = H - padB - ((v - vMin) / vSpan) * plotH;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(' ');

  // Derive kinetic energy curve proportionally E_k / E_0 = (v / v_0)^2
  const keRatio = profile.map((v) => Math.pow(v / Math.max(1, profile[0]), 2));
  const kePoints = keRatio
    .map((r, i) => {
      const x = padL + (i / Math.max(1, keRatio.length - 1)) * plotW;
      const y = H - padB - Math.max(0, Math.min(1, r)) * plotH;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(' ');

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-3 font-mono">
      {/* Velocity & Kinetic Energy Decay */}
      <div className="fx-inset p-3 space-y-1.5">
        <div className="flex items-center justify-between text-[10px] text-zinc-400">
          <span className="font-bold uppercase tracking-wider">VELOCITY &amp; KE DECAY (RK4)</span>
          <span className="tabular-nums text-zinc-500">
            err: {ballisticsData?.rk4_step_convergence_error_mm ?? 0} mm
          </span>
        </div>
        <svg viewBox={`0 0 ${W} ${H}`} className="w-full h-[145px]">
          <line x1={padL} y1={padT} x2={padL} y2={H - padB} stroke="#323944" strokeWidth="1" />
          <line x1={padL} y1={H - padB} x2={W - padR} y2={H - padB} stroke="#323944" strokeWidth="1" />
          <text x={padL - 4} y={padT + 8} textAnchor="end" fontSize="8" fill="#71717a">{vMax.toFixed(0)} m/s</text>
          <text x={padL - 4} y={H - padB} textAnchor="end" fontSize="8" fill="#71717a">{vMin.toFixed(0)}</text>
          <text x={padL} y={H - 6} fontSize="8" fill="#71717a">t=0</text>
          <text x={W - padR} y={H - 6} textAnchor="end" fontSize="8" fill="#71717a">target</text>
          <polyline fill="none" stroke="#e5e7eb" strokeWidth="1.8" points={velPoints} />
          <polyline fill="none" stroke="#f59e0b" strokeWidth="1.5" strokeDasharray="4 3" points={kePoints} />
        </svg>
        <div className="flex items-center justify-between text-[9px] text-zinc-500 tabular-nums">
          <span>Solid: Velocity (m/s)</span>
          <span>Dashed: KE Ratio ({initKE.toFixed(1)} J → {termKE.toFixed(1)} J)</span>
        </div>
      </div>

      {/* Top-Down Casing Ejection Contour */}
      <div className="fx-inset p-3 space-y-1.5">
        <div className="flex items-center justify-between text-[10px] text-zinc-400">
          <span className="font-bold uppercase tracking-wider">CASING EJECTION CONTOUR</span>
          <span className="tabular-nums text-zinc-500">
            {((zone?.probability_confidence || 0.92) * 100).toFixed(0)}% bound
          </span>
        </div>
        <svg viewBox="0 0 380 140" className="w-full h-[145px]">
          <line x1="20" y1="70" x2="360" y2="70" stroke="#1f242d" strokeWidth="1" strokeDasharray="3 3" />
          <line x1="110" y1="10" x2="110" y2="130" stroke="#1f242d" strokeWidth="1" strokeDasharray="3 3" />
          {/* Firing origin */}
          <circle cx="110" cy="70" r="5" fill="#e5e7eb" />
          <text x="110" y="88" textAnchor="middle" fontSize="8" fill="#9ca3af">ORIGIN</text>
          {/* Outer 92% contour + inner 68% contour */}
          <g transform={`translate(245, 70) rotate(${Number(zone?.ellipse_rotation_deg || 95) - 90})`}>
            <ellipse cx="0" cy="0" rx="68" ry="38" fill="rgba(245,158,11,0.08)" stroke="#f59e0b" strokeWidth="1" strokeDasharray="4 2" />
            <ellipse cx="0" cy="0" rx="38" ry="21" fill="rgba(245,158,11,0.16)" stroke="#f59e0b" strokeWidth="1.2" />
            <circle cx="0" cy="0" r="3" fill="#f59e0b" />
          </g>
          <text x="245" y="128" textAnchor="middle" fontSize="8" fill="#9ca3af">
            Center: [{zone?.predicted_center_mm?.[0] ?? 0}, {zone?.predicted_center_mm?.[1] ?? 0}] mm
          </text>
        </svg>
      </div>
    </div>
  );
}
