import React, { useState } from 'react';
import { UserCheck, Ruler, Scale, Activity, ShieldCheck, FileText,
  Printer, AlertCircle, Brain } from 'lucide-react';

// ─── SVG Silhouette with height indicator ─────────────────────────────────────
function SuspectSilhouette({ height_cm, weight_kg, gait }) {
  const H = 200, W = 100;
  // Scale silhouette to height
  const scale = Math.min(1.2, Math.max(0.7, height_cm / 175));
  const headR = 12 * scale, bodyH = 70 * scale, legH = 60 * scale;
  const cx = W / 2;
  const headY = H - legH - bodyH - headR * 2 - 10;
  const shoulderY = headY + headR * 2 + 4;
  const hipY = shoulderY + bodyH;
  const feetY = hipY + legH;
  const bodyW = 22 * scale;

  const gaitColor = gait === 'PRONATION' ? '#f59e0b' : gait === 'SUPINATION' ? '#ef4444' : '#10b981';

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 4 }}>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`}>
        {/* Height ruler line */}
        <line x1={W-8} y1={headY} x2={W-8} y2={feetY} stroke="#334155" strokeWidth={1} />
        <line x1={W-12} y1={headY} x2={W-4} y2={headY} stroke="#334155" strokeWidth={1} />
        <line x1={W-12} y1={feetY} x2={W-4} y2={feetY} stroke="#334155" strokeWidth={1} />
        <text x={W-2} y={(headY+feetY)/2} fill="#475569" fontSize="7" fontFamily="monospace"
          dominantBaseline="middle">{height_cm}cm</text>

        {/* Head */}
        <circle cx={cx} cy={headY + headR} r={headR}
          fill="rgba(148,163,184,0.15)" stroke="rgba(148,163,184,0.4)" strokeWidth={1.5} />

        {/* Body */}
        <path d={`M${cx-bodyW} ${shoulderY} Q${cx} ${shoulderY-5} ${cx+bodyW} ${shoulderY}
          L${cx+bodyW*0.7} ${hipY} Q${cx} ${hipY+5} ${cx-bodyW*0.7} ${hipY} Z`}
          fill="rgba(148,163,184,0.12)" stroke="rgba(148,163,184,0.35)" strokeWidth={1.5} />

        {/* Left leg */}
        <path d={`M${cx-bodyW*0.5} ${hipY} L${cx-bodyW*0.6} ${feetY}`}
          stroke="rgba(148,163,184,0.35)" strokeWidth={bodyW*0.5} strokeLinecap="round" fill="none" />
        {/* Right leg */}
        <path d={`M${cx+bodyW*0.5} ${hipY} L${cx+bodyW*0.6} ${feetY}`}
          stroke="rgba(148,163,184,0.35)" strokeWidth={bodyW*0.5} strokeLinecap="round" fill="none" />

        {/* Gait indicator at feet */}
        <ellipse cx={cx} cy={feetY} rx={bodyW*0.8} ry={4}
          fill={gaitColor} opacity={0.3} />
        <text x={cx} y={feetY+14} fill={gaitColor} fontSize="7" fontFamily="monospace"
          textAnchor="middle">{gait}</text>

        {/* Weight label */}
        <text x={cx} y={shoulderY + bodyH/2 + 4} fill="#475569" fontSize="8"
          fontFamily="monospace" textAnchor="middle">{weight_kg}kg</text>
      </svg>
    </div>
  );
}

// ─── Biometric Bar ────────────────────────────────────────────────────────────
function BiometricBar({ label, value, max, color, unit }) {
  const pct = Math.min(100, (value / max) * 100);
  return (
    <div style={{ marginBottom: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4,
        fontFamily: 'monospace', fontSize: 10 }}>
        <span style={{ color: '#64748b' }}>{label}</span>
        <strong style={{ color }}>{value}{unit}</strong>
      </div>
      <div style={{ height: 5, background: 'rgba(255,255,255,0.06)', borderRadius: 99, overflow: 'hidden' }}>
        <div style={{ height: '100%', width: `${pct}%`, background: color, borderRadius: 99,
          transition: 'width 1s ease', boxShadow: `0 0 8px ${color}88` }} />
      </div>
    </div>
  );
}

export default function SuspectProfilerModule({ profilerData }) {
  const [printMode, setPrintMode] = useState(false);

  if (!profilerData) return (
    <div className="bg-slate-900 border border-slate-800 p-10 rounded-xl text-center space-y-3">
      <Brain className="w-10 h-10 text-slate-700 mx-auto" />
      <div className="text-slate-500 font-mono text-xs">GENERATING AI SUSPECT BIOMETRIC PROFILE...</div>
    </div>
  );

  const { biometric_profile_summary: bio, anthropometric_ratios: ratios,
    investigative_descriptors: descriptors } = profilerData;

  const exportAPB = () => {
    const txt = `
===========================================
   FORENSIX — ALL POINTS BULLETIN (APB)
===========================================
Generated: ${new Date().toISOString()}

SUSPECT BIOMETRIC PROFILE:
  Estimated Height : ${bio?.estimated_height_cm} cm (${bio?.estimated_height_imperial})
  Height Range     : ${bio?.height_confidence_range_cm?.[0]}–${bio?.height_confidence_range_cm?.[1]} cm
  Estimated Weight : ${bio?.estimated_weight_kg} kg
  Weight Range     : ${bio?.weight_confidence_range_kg?.[0]}–${bio?.weight_confidence_range_kg?.[1]} kg
  Shoe Size (US)   : Men's ${bio?.shoe_size_us_mens}
  Stride Length    : ${bio?.estimated_stride_length_cm} cm
  Gait Speed       : ${bio?.estimated_gait_speed_ms} m/s
  Force Rating     : ${bio?.assailant_physical_force_rating}
  Min Strike Force : ${bio?.minimum_assailant_force_n} N

INVESTIGATIVE DESCRIPTORS:
${descriptors?.map((d, i) => `  ${i+1}. ${d}`).join('\n') || 'N/A'}

CONFIDENCE SCORE: ${((ratios?.biometric_confidence_score || 0) * 100).toFixed(0)}%
===========================================
    `.trim();
    const blob = new Blob([txt], { type: 'text/plain' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `FORENSIX_APB_${Date.now()}.txt`;
    a.click();
  };

  return (
    <div className="space-y-5 font-mono">

      {/* Header */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl flex flex-wrap items-center justify-between gap-4"
        style={{ boxShadow: '0 0 30px rgba(16,185,129,0.05)' }}>
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-emerald-950/60 border border-emerald-800/60 rounded-lg text-emerald-400"
            style={{ boxShadow: '0 0 14px rgba(16,185,129,0.2)' }}>
            <UserCheck className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-sm font-extrabold tracking-wider text-slate-100 uppercase">
              PILLAR 6: AI MULTI-MODAL SUSPECT BIOMETRIC PROFILER
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Anthropometric Index &#x2022; H = 6.6&#xd7;L&#x2099;&#x2091;&#x2091;&#x2094; &#x2022; Weber Dynamics &#x2022; Kinetic Force &#x2022; APB Export
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <span className="bg-emerald-950/60 text-emerald-400 border border-emerald-800/60 px-3 py-1.5 rounded-lg text-xs font-bold flex items-center gap-2">
            <ShieldCheck className="w-4 h-4" />
            CONFIDENCE: {((ratios?.biometric_confidence_score || 0) * 100).toFixed(0)}%
          </span>
          <button onClick={exportAPB}
            className="bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 px-3 py-1.5 rounded-lg text-xs flex items-center gap-2 cursor-pointer transition-colors">
            <Printer className="w-3.5 h-3.5" /> EXPORT APB
          </button>
        </div>
      </div>

      {/* Main Layout: Silhouette + Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-5">

        {/* Silhouette */}
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl flex flex-col items-center justify-center gap-3">
          <div className="text-xs text-slate-500 uppercase tracking-widest font-bold border-b border-slate-800 pb-2 w-full text-center">
            SUSPECT COMPOSITE
          </div>
          <SuspectSilhouette
            height_cm={bio?.estimated_height_cm || 175}
            weight_kg={bio?.estimated_weight_kg || 75}
            gait={bio?.estimated_gait_type || 'NEUTRAL'} />
          <div style={{ fontFamily: 'monospace', fontSize: 9, color: '#475569', textAlign: 'center',
            letterSpacing: '0.08em' }}>
            ANTHROPOMETRIC SILHOUETTE<br />AI-GENERATED PROFILE
          </div>
        </div>

        {/* 3 Metric Cards */}
        <div className="md:col-span-3 grid grid-cols-1 md:grid-cols-3 gap-4">

          {/* Height */}
          <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2 text-sky-400 font-bold text-xs uppercase">
              <span className="flex items-center gap-2"><Ruler className="w-4 h-4" /> HEIGHT</span>
              <span className="text-slate-400 font-normal">{bio?.estimated_height_imperial}</span>
            </div>
            <div>
              <strong className="text-4xl font-black text-slate-100 block">{bio?.estimated_height_cm}</strong>
              <span className="text-lg text-slate-400">cm</span>
            </div>
            <BiometricBar label="HEIGHT RANGE" value={bio?.estimated_height_cm || 175}
              max={220} color="#38bdf8" unit=" cm" />
            <div className="bg-slate-950/60 p-3 rounded-lg border border-slate-800 text-xs space-y-1">
              <span className="text-slate-500 block">CONFIDENCE RANGE:</span>
              <strong className="text-sky-300">
                {bio?.height_confidence_range_cm?.[0]}–{bio?.height_confidence_range_cm?.[1]} cm
              </strong>
            </div>
            <div className="bg-slate-950/60 p-3 rounded-lg border border-slate-800 text-xs space-y-1">
              <span className="text-slate-500 block">SHOE SIZE (US):</span>
              <strong className="text-sky-300">Men's US {bio?.shoe_size_us_mens}</strong>
            </div>
          </div>

          {/* Weight + Gait */}
          <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2 text-amber-400 font-bold text-xs uppercase">
              <span className="flex items-center gap-2"><Scale className="w-4 h-4" /> MASS &amp; GAIT</span>
              <span className="text-slate-400 font-normal">{bio?.estimated_gait_speed_ms} m/s</span>
            </div>
            <div>
              <strong className="text-4xl font-black text-amber-400 block">{bio?.estimated_weight_kg}</strong>
              <span className="text-lg text-amber-600">kg</span>
            </div>
            <BiometricBar label="WEIGHT RANGE" value={bio?.estimated_weight_kg || 75}
              max={140} color="#f59e0b" unit=" kg" />
            <div className="bg-slate-950/60 p-3 rounded-lg border border-slate-800 text-xs space-y-1">
              <span className="text-slate-500 block">WEIGHT RANGE:</span>
              <strong className="text-amber-300">
                {bio?.weight_confidence_range_kg?.[0]}–{bio?.weight_confidence_range_kg?.[1]} kg
              </strong>
            </div>
            <div className="bg-slate-950/60 p-3 rounded-lg border border-slate-800 text-xs space-y-1">
              <span className="text-slate-500 block">STRIDE LENGTH:</span>
              <strong className="text-amber-300">{bio?.estimated_stride_length_cm} cm</strong>
            </div>
          </div>

          {/* Kinetic Force */}
          <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2 text-red-400 font-bold text-xs uppercase">
              <span className="flex items-center gap-2"><Activity className="w-4 h-4" /> FORCE</span>
              <span className="text-red-400 font-bold text-[10px] bg-red-950/60 border border-red-900/40 px-2 py-0.5 rounded">
                {bio?.assailant_physical_force_rating}
              </span>
            </div>
            <div>
              <strong className="text-4xl font-black text-red-400 block">{bio?.minimum_assailant_force_n}</strong>
              <span className="text-lg text-red-600">N</span>
            </div>
            <BiometricBar label="STRIKE FORCE" value={Math.min(bio?.minimum_assailant_force_n || 500, 2000)}
              max={2000} color="#ef4444" unit=" N" />
            <div className="bg-slate-950/60 p-3 rounded-lg border border-slate-800 text-xs space-y-1">
              <span className="text-slate-500 block">FORCE RATING:</span>
              <strong className="text-red-300">{bio?.assailant_physical_force_rating}</strong>
            </div>
            <div className="bg-slate-950/60 p-3 rounded-lg border border-slate-800 text-xs space-y-1">
              <span className="text-slate-500 block">TREAD WEAR:</span>
              <strong className="text-red-300">{bio?.tread_wear_degradation_percent}% DEGRADED</strong>
            </div>
          </div>
        </div>
      </div>

      {/* Investigative Descriptors */}
      <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
        <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 font-bold uppercase">
          <span className="flex items-center gap-2 text-emerald-400">
            <FileText className="w-4 h-4" /> AI ANTHROPOMETRIC INVESTIGATIVE DESCRIPTORS
          </span>
          <span className="text-slate-500 font-normal">{descriptors?.length || 0} POINTS</span>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {descriptors?.map((desc, idx) => (
            <div key={idx} style={{
              background: 'rgba(16,185,129,0.04)', border: '1px solid rgba(16,185,129,0.12)',
              borderLeft: '3px solid rgba(16,185,129,0.4)',
              padding: '10px 14px', borderRadius: 6, display: 'flex', alignItems: 'flex-start', gap: 10
            }}>
              <span style={{ fontFamily: 'monospace', fontSize: 10, fontWeight: 900,
                color: '#10b981', minWidth: 20 }}>{String(idx+1).padStart(2,'0')}</span>
              <span style={{ fontFamily: 'monospace', fontSize: 11, color: '#94a3b8',
                lineHeight: 1.5 }}>{desc}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Anthropometric Ratios */}
      {ratios && (
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl">
          <div className="text-xs text-slate-500 uppercase tracking-widest font-bold border-b border-slate-800 pb-2 mb-4 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-violet-400" /> ANTHROPOMETRIC INDEX RATIOS
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
            {Object.entries(ratios).filter(([k]) => k !== 'biometric_confidence_score').map(([key, val]) => (
              <div key={key} style={{ background: 'rgba(255,255,255,0.02)',
                border: '1px solid rgba(255,255,255,0.06)', padding: '10px 12px', borderRadius: 6 }}>
                <div style={{ fontSize: 9, color: '#475569', letterSpacing: '0.08em',
                  textTransform: 'uppercase', marginBottom: 4 }}>
                  {key.replace(/_/g, ' ')}
                </div>
                <div style={{ fontFamily: 'monospace', fontSize: 14, fontWeight: 800,
                  color: '#a78bfa' }}>{typeof val === 'number' ? val.toFixed(3) : val}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
