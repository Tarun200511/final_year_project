import React from 'react';
import { Target, Zap, ShieldAlert, Compass, Flame, MapPin } from 'lucide-react';
import BallisticsDecayChart from './charts/BallisticsDecayChart';

// ─── SVG Trajectory Arc ───────────────────────────────────────────────────────
function TrajectoryArc({ entry_angle_deg, flight_distance_m, calibre }) {
  const W = 420, H = 220;
  const pad = 30;

  // Simulate parabolic arc
  const steps = 60;
  const angleRad = (entry_angle_deg || 15) * Math.PI / 180;
  const points = [];
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const x = pad + t * (W - 2 * pad);
    const y = H - pad - Math.sin(t * Math.PI) * (H - 2 * pad) * Math.sin(angleRad) * 2
              - t * (H - 2 * pad) * 0.05;
    points.push([x, Math.max(pad, Math.min(H - pad, y))]);
  }
  const pathD = points.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(' ');
  const lastPt = points[points.length - 1];
  const firstPt = points[0];

  return (
    <div style={{ background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(51,65,85,0.8)',
      borderRadius: 8, padding: 4, overflow: 'hidden' }}>
      <svg width="100%" viewBox={`0 0 ${W} ${H}`} style={{ display: 'block' }}>
        {/* Grid */}
        {Array.from({ length: 8 }).map((_, i) => (
          <line key={`g${i}`} x1={pad} y1={pad + i * (H - 2*pad)/7}
            x2={W-pad} y2={pad + i * (H - 2*pad)/7}
            stroke="rgba(51,65,85,0.3)" strokeWidth={0.5} />
        ))}
        {Array.from({ length: 10 }).map((_, i) => (
          <line key={`gv${i}`} x1={pad + i * (W - 2*pad)/9} y1={pad}
            x2={pad + i * (W - 2*pad)/9} y2={H - pad}
            stroke="rgba(51,65,85,0.3)" strokeWidth={0.5} />
        ))}

        {/* Ground line */}
        <line x1={pad} y1={H-pad} x2={W-pad} y2={H-pad} stroke="#334155" strokeWidth={1.5} />

        {/* Trajectory glow */}
        <path d={pathD} fill="none" stroke="#f59e0b" strokeWidth={6} strokeOpacity={0.15} />
        <path d={pathD} fill="none" stroke="#f59e0b" strokeWidth={2}
          strokeDasharray="4 2" style={{ filter: 'drop-shadow(0 0 6px #f59e0b)' }} />

        {/* Shooter position */}
        <circle cx={firstPt[0]} cy={firstPt[1]} r={5} fill="#ef4444"
          style={{ filter: 'drop-shadow(0 0 8px #ef4444)' }} />
        <text x={firstPt[0]+8} y={firstPt[1]+4} fill="#ef4444"
          fontSize="9" fontFamily="monospace">SHOOTER</text>

        {/* Impact point */}
        <circle cx={lastPt[0]} cy={H-pad} r={6} fill="#f59e0b"
          style={{ filter: 'drop-shadow(0 0 10px #f59e0b)' }} />
        <text x={lastPt[0]-16} y={H-pad-10} fill="#f59e0b"
          fontSize="9" fontFamily="monospace">IMPACT</text>

        {/* Labels */}
        <text x={12} y={H-pad+14} fill="#334155" fontSize="8" fontFamily="monospace">ORIGIN</text>
        <text x={W-pad-30} y={H-pad+14} fill="#334155" fontSize="8" fontFamily="monospace">{flight_distance_m}m</text>

        {/* Calibre badge */}
        <rect x={W/2-30} y={8} width={60} height={16} rx={3}
          fill="rgba(245,158,11,0.15)" stroke="rgba(245,158,11,0.4)" />
        <text x={W/2} y={20} fill="#fbbf24" fontSize="9" fontFamily="monospace"
          textAnchor="middle">{calibre}</text>
      </svg>
    </div>
  );
}

// ─── Metric Card ──────────────────────────────────────────────────────────────
function MetricCard({ icon: Icon, color, label, value, sub, glow }) {
  return (
    <div style={{ background: 'rgba(15,23,42,0.8)', border: '1px solid rgba(51,65,85,0.7)',
      borderRadius: 10, padding: '14px 16px', borderLeft: `3px solid ${color}`,
      boxShadow: glow ? `0 0 20px ${color}22` : 'none' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6 }}>
        <Icon style={{ width: 14, height: 14, color }} />
        <span style={{ fontFamily: 'monospace', fontSize: 9, color: '#475569',
          letterSpacing: '0.1em', fontWeight: 700 }}>{label}</span>
      </div>
      <div style={{ fontFamily: 'monospace', fontSize: 22, fontWeight: 900, color,
        lineHeight: 1, marginBottom: 4 }}>{value}</div>
      {sub && <div style={{ fontFamily: 'monospace', fontSize: 9, color: '#334155' }}>{sub}</div>}
    </div>
  );
}

// ─── Casing Ellipse SVG ────────────────────────────────────────────────────────
function CasingEllipse({ zone }) {
  if (!zone) return null;
  const W = 200, H = 150, cx = 100, cy = 75;
  const rx = Math.min(80, (zone.ellipse_semi_major_mm || 300) / 8);
  const ry = Math.min(60, (zone.ellipse_semi_minor_mm || 150) / 8);
  const rot = zone.ellipse_rotation_deg || 0;
  return (
    <div style={{ background: 'rgba(0,0,0,0.3)', borderRadius: 8,
      border: '1px solid rgba(51,65,85,0.6)', padding: 8, display: 'inline-block' }}>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`}>
        <ellipse cx={cx} cy={cy} rx={rx} ry={ry}
          transform={`rotate(${rot} ${cx} ${cy})`}
          fill="rgba(16,185,129,0.08)" stroke="#10b981" strokeWidth={1.5}
          strokeDasharray="4 2" style={{ filter: 'drop-shadow(0 0 6px #10b981)' }} />
        <circle cx={zone.predicted_center_mm?.[0]/8 + cx - rx/2 || cx}
          cy={zone.predicted_center_mm?.[1]/8 + cy - ry/2 || cy}
          r={3} fill="#ef4444" style={{ filter: 'drop-shadow(0 0 5px #ef4444)' }} />
        <text x={cx} y={H-8} fill="#334155" fontSize="8" fontFamily="monospace"
          textAnchor="middle">92% GAUSSIAN CONF.</text>
      </svg>
    </div>
  );
}

export default function BallisticsModule({ ballisticsData }) {
  if (!ballisticsData) return (
    <div className="bg-slate-900 border border-slate-800 p-10 rounded-xl text-center space-y-3">
      <Target className="w-10 h-10 text-slate-700 mx-auto" />
      <div className="text-slate-500 font-mono text-xs">LOADING 3D BALLISTICS TRAJECTORY ENGINE...</div>
    </div>
  );

  const {
    calibre, flight_distance_m, muzzle_velocity_ms, terminal_velocity_ms,
    initial_kinetic_energy_j, terminal_kinetic_energy_j, entry_angle_deg,
    azimuth_deg, casing_ejection_zone
  } = ballisticsData;

  const energyLoss = ((initial_kinetic_energy_j - terminal_kinetic_energy_j) /
    (initial_kinetic_energy_j || 1) * 100).toFixed(0);

  return (
    <div className="space-y-5 font-mono">

      {/* Header */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl flex flex-wrap items-center justify-between gap-4"
        style={{ boxShadow: '0 0 30px rgba(245,158,11,0.05)' }}>
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-amber-950/60 border border-amber-800/60 rounded-lg text-amber-400"
            style={{ boxShadow: '0 0 14px rgba(245,158,11,0.2)' }}>
            <Target className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-sm font-extrabold tracking-wider text-slate-100 uppercase">
              PILLAR 5: 3D BALLISTICS TRAJECTORY &amp; SHELL CASING EJECTION ENGINE
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Drag Model (F&#x2082; = &#xbd;&#x03c1;v&#xb2;AC&#x2090;) &#x2022; Velocity Decay &#x2022; Gaussian Dispersal Ellipse &#x2022; Shooter Position Inference
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3 text-xs">
          <span className="bg-amber-950/60 text-amber-400 border border-amber-800/60 px-3 py-1.5 rounded-lg font-bold">
            {calibre}
          </span>
          <span className="bg-emerald-950/60 text-emerald-400 border border-emerald-800/60 px-3 py-1.5 rounded-lg font-bold">
            {muzzle_velocity_ms} M/S MUZZLE
          </span>
          <span className="bg-red-950/60 text-red-400 border border-red-800/60 px-3 py-1.5 rounded-lg font-bold">
            {energyLoss}% ENERGY LOST
          </span>
        </div>
      </div>

      {/* Trajectory Arc Visualization */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl space-y-2">
        <div className="text-xs text-slate-400 uppercase tracking-widest font-bold border-b border-slate-800 pb-2 flex items-center gap-2">
          <Zap className="w-4 h-4 text-amber-400" /> SIMULATED 3D PROJECTILE FLIGHT TRAJECTORY — {calibre} ROUND
        </div>
        <TrajectoryArc entry_angle_deg={entry_angle_deg}
          flight_distance_m={flight_distance_m} calibre={calibre} />
      </div>

      {/* Velocity/KE Decay Curves & Casing Contour */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl space-y-2">
        <div className="flex items-center justify-between text-xs text-slate-400 uppercase tracking-widest font-bold border-b border-slate-800 pb-2">
          <span>VELOCITY &amp; KINETIC ENERGY DECAY + CASING CONTOUR</span>
          {ballisticsData.euler_vs_rk4_position_error_mm !== undefined && (
            <span className="text-[10px] text-zinc-400 font-normal tabular-nums">
              Euler vs RK4 drift: {ballisticsData.euler_vs_rk4_position_error_mm} mm
            </span>
          )}
        </div>
        <BallisticsDecayChart ballisticsData={ballisticsData} />
      </div>

      {/* Metrics Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard icon={Zap} color="#f59e0b" label="FLIGHT DISTANCE"
          value={`${flight_distance_m} m`} sub="3D projectile vector" glow />
        <MetricCard icon={Flame} color="#ef4444" label="KINETIC ENERGY"
          value={`${initial_kinetic_energy_j}J`}
          sub={`Terminal: ${terminal_kinetic_energy_j}J (−${energyLoss}%)`} glow />
        <MetricCard icon={Compass} color="#38bdf8" label="ENTRY ANGLE / AZIMUTH"
          value={`${entry_angle_deg}° / ${azimuth_deg}°`} sub="Spherical vector projection" />
        <MetricCard icon={ShieldAlert} color="#10b981" label="CASING ZONE"
          value={`${casing_ejection_zone?.ellipse_semi_major_mm}×${casing_ejection_zone?.ellipse_semi_minor_mm}mm`}
          sub="92% Gaussian confidence ellipse" />
      </div>

      {/* Shooter Position Inference */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-slate-900 border border-amber-900/30 p-4 rounded-xl space-y-3"
          style={{ boxShadow: '0 0 20px rgba(245,158,11,0.05)' }}>
          <div className="text-xs text-amber-400 uppercase tracking-widest font-bold border-b border-slate-800 pb-2 flex items-center gap-2">
            <MapPin className="w-4 h-4" /> SHOOTER POSITION RECONSTRUCTION
          </div>
          <div className="grid grid-cols-2 gap-3 text-xs">
            {[
              { label: 'FIRING DIRECTION', value: `${azimuth_deg}° AZIMUTH` },
              { label: 'ELEVATION ANGLE', value: `${entry_angle_deg}°` },
              { label: 'FLIGHT DISTANCE', value: `${flight_distance_m} m` },
              { label: 'TERMINAL VELOCITY', value: `${terminal_velocity_ms} m/s` },
            ].map(({ label, value }) => (
              <div key={label} style={{ background: 'rgba(255,255,255,0.02)',
                border: '1px solid rgba(255,255,255,0.06)', padding: '8px 10px', borderRadius: 6 }}>
                <div style={{ fontSize: 9, color: '#475569', letterSpacing: '0.08em' }}>{label}</div>
                <div style={{ fontSize: 13, fontWeight: 800, color: '#e2e8f0', marginTop: 2 }}>{value}</div>
              </div>
            ))}
          </div>
        </div>

        {/* Casing Ejection Ellipse */}
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl space-y-3">
          <div className="text-xs text-emerald-400 uppercase tracking-widest font-bold border-b border-slate-800 pb-2 flex items-center gap-2">
            <ShieldAlert className="w-4 h-4" /> SHELL CASING DISPERSAL ZONE
          </div>
          <div className="flex items-center justify-between gap-4">
            <CasingEllipse zone={casing_ejection_zone} />
            {casing_ejection_zone && (
              <div className="flex-1 space-y-2 text-xs">
                <div style={{ background: 'rgba(255,255,255,0.02)', border: '1px solid rgba(255,255,255,0.06)',
                  padding: '8px', borderRadius: 6 }}>
                  <div style={{ fontSize: 9, color: '#475569' }}>CENTER POINT</div>
                  <div style={{ color: '#e2e8f0', fontWeight: 700, marginTop: 2 }}>
                    X:{casing_ejection_zone.predicted_center_mm?.[0]}mm,
                    Y:{casing_ejection_zone.predicted_center_mm?.[1]}mm
                  </div>
                </div>
                <div style={{ background: 'rgba(255,255,255,0.02)', border: '1px solid rgba(255,255,255,0.06)',
                  padding: '8px', borderRadius: 6 }}>
                  <div style={{ fontSize: 9, color: '#475569' }}>ROTATION</div>
                  <div style={{ color: '#fbbf24', fontWeight: 700, marginTop: 2 }}>
                    {casing_ejection_zone.ellipse_rotation_deg}° relative to firing axis
                  </div>
                </div>
                <div style={{ background: 'rgba(16,185,129,0.08)', border: '1px solid rgba(16,185,129,0.2)',
                  padding: '8px', borderRadius: 6 }}>
                  <div style={{ fontSize: 9, color: '#475569' }}>CONFIDENCE</div>
                  <div style={{ color: '#10b981', fontWeight: 900, marginTop: 2 }}>
                    {((casing_ejection_zone.probability_confidence || 0.92) * 100).toFixed(0)}% GAUSSIAN
                  </div>
                </div>
              </div>
            )}
          </div>
          {casing_ejection_zone?.description && (
            <div style={{ fontFamily: 'monospace', fontSize: 10, color: '#475569',
              borderTop: '1px solid rgba(51,65,85,0.4)', paddingTop: 8 }}>
              {casing_ejection_zone.description}
            </div>
          )}
        </div>
      </div>

    </div>
  );
}
