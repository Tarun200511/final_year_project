import React, { useState } from 'react';
import { Crosshair, Play, Eye, Droplet, Activity, Layers, ChevronDown,
  ChevronRight, Upload, AlertTriangle, TrendingUp } from 'lucide-react';
import ThreeScene3D from './ThreeScene3D';
import BPAResidualChart from './charts/BPAResidualChart';

// ─── Mini Bar Chart for velocity distribution ─────────────────────────────────
function VelocityHistogram({ droplets }) {
  if (!droplets?.length) return null;
  const velocities = droplets.map(d => parseFloat(d.estimated_impact_velocity_ms) || 0);
  const max = Math.max(...velocities, 0.1);
  const bins = 10;
  const binSize = max / bins;
  const counts = Array(bins).fill(0);
  velocities.forEach(v => {
    const b = Math.min(Math.floor(v / binSize), bins - 1);
    counts[b]++;
  });
  const maxCount = Math.max(...counts, 1);

  return (
    <div style={{ padding: '12px', background: 'rgba(239,68,68,0.04)', borderRadius: 8,
      border: '1px solid rgba(239,68,68,0.15)' }}>
      <div style={{ fontFamily: 'monospace', fontSize: 9, color: 'rgba(148,163,184,0.6)',
        letterSpacing: '0.1em', marginBottom: 8 }}>
        VELOCITY DISTRIBUTION HISTOGRAM — {velocities.length} DROPLETS
      </div>
      <div style={{ display: 'flex', alignItems: 'flex-end', gap: 2, height: 60 }}>
        {counts.map((c, i) => {
          const h = (c / maxCount) * 60;
          const vel = (i * binSize).toFixed(1);
          const pct = c / velocities.length;
          const color = pct > 0.3 ? '#ef4444' : pct > 0.15 ? '#f59e0b' : '#10b981';
          return (
            <div key={i} style={{ flex: 1, display: 'flex', flexDirection: 'column',
              alignItems: 'center', gap: 2 }}>
              <div title={`${c} droplets @ ${vel}m/s`}
                style={{ width: '100%', height: h, background: color, borderRadius: '2px 2px 0 0',
                  opacity: 0.8, transition: 'height 0.5s ease', minHeight: c > 0 ? 2 : 0 }} />
            </div>
          );
        })}
      </div>
      <div style={{ display: 'flex', justifyContent: 'space-between', fontFamily: 'monospace',
        fontSize: 8, color: '#334155', marginTop: 4 }}>
        <span>0 m/s</span><span>{(max/2).toFixed(1)}</span><span>{max.toFixed(1)} m/s</span>
      </div>
    </div>
  );
}

// ─── Bloodstain Classification Badge ─────────────────────────────────────────
function PatternBadge({ pattern }) {
  const map = {
    arterial_spray: { c: '#ef4444', bg: '#ef444420', border: '#ef444444', icon: '⚡', label: 'ARTERIAL SPRAY' },
    cast_off:       { c: '#f59e0b', bg: '#f59e0b20', border: '#f59e0b44', icon: '↗', label: 'CAST-OFF ARC' },
    passive_drip:   { c: '#38bdf8', bg: '#38bdf820', border: '#38bdf844', icon: '◉', label: 'PASSIVE DRIP' },
    impact_spatter: { c: '#a855f7', bg: '#a855f720', border: '#a855f744', icon: '✸', label: 'IMPACT SPATTER' },
    wipe_smear:     { c: '#10b981', bg: '#10b98120', border: '#10b98144', icon: '⟶', label: 'WIPE / SMEAR' },
    transfer:       { c: '#64748b', bg: '#64748b20', border: '#64748b44', icon: '⧉', label: 'TRANSFER' },
  };
  const p = map[pattern?.toLowerCase?.()?.replace(/ /g,'_')] || map.impact_spatter;
  return (
    <span style={{ background: p.bg, border: `1px solid ${p.border}`, color: p.c,
      padding: '4px 12px', borderRadius: 4, fontFamily: 'monospace', fontSize: 11,
      fontWeight: 700, letterSpacing: '0.08em', display: 'inline-flex', alignItems: 'center', gap: 5 }}>
      <span>{p.icon}</span><span>{p.label}</span>
    </span>
  );
}

// ─── Droplet Row ──────────────────────────────────────────────────────────────
function DropletRow({ d, selected, onClick }) {
  const vel = parseFloat(d.estimated_impact_velocity_ms) || 0;
  const velColor = vel > 4 ? '#ef4444' : vel > 2.5 ? '#f59e0b' : '#10b981';
  return (
    <tr onClick={onClick}
      style={{ cursor: 'pointer', transition: 'background 0.15s',
        background: selected ? 'rgba(239,68,68,0.12)' : 'transparent',
        borderBottom: '1px solid rgba(51,65,85,0.4)' }}>
      <td style={{ padding: '7px 10px', fontFamily: 'monospace', fontSize: 11,
        color: '#f87171', fontWeight: 700 }}>{d.id}</td>
      <td style={{ padding: '7px 10px', fontFamily: 'monospace', fontSize: 11,
        color: '#64748b' }}>({d.center_2d?.[0]},{d.center_2d?.[1]})</td>
      <td style={{ padding: '7px 10px', fontFamily: 'monospace', fontSize: 11,
        color: '#e2e8f0' }}>{d.major_axis_px}</td>
      <td style={{ padding: '7px 10px', fontFamily: 'monospace', fontSize: 11,
        color: '#94a3b8' }}>{d.minor_axis_px}</td>
      <td style={{ padding: '7px 10px', fontFamily: 'monospace', fontSize: 12,
        color: '#fbbf24', fontWeight: 700 }}>{d.impact_angle_deg}°</td>
      <td style={{ padding: '7px 10px', fontFamily: 'monospace', fontSize: 11,
        color: '#64748b' }}>{d.orientation_angle_deg}°</td>
      <td style={{ padding: '7px 10px', fontFamily: 'monospace', fontSize: 11,
        color: '#38bdf8' }}>{d.droplet_volume_ul}</td>
      <td style={{ padding: '7px 10px', fontFamily: 'monospace', fontSize: 13,
        fontWeight: 900, color: velColor }}>{d.estimated_impact_velocity_ms}</td>
      <td style={{ padding: '7px 10px', fontFamily: 'monospace', fontSize: 10,
        color: '#475569' }}>({d.surface_pos_mm?.join(', ')}) mm</td>
    </tr>
  );
}

export default function BPAModule({
  bpaData,
  onAnalyzeBPA,
  isLoading,
  lidarPoints = null,
  highlightedSourceId = null,
}) {
  const [surfaceType, setSurfaceType] = useState('vertical_wall');
  const [selectedDroplet, setSelectedDroplet] = useState(null);
  const [auditOpen, setAuditOpen] = useState(true);

  const fluid = bpaData?.fluid_summary;
  const droplets = bpaData?.droplets || [];
  const ao = bpaData?.area_of_origin_3d;
  const patternType = bpaData?.bloodstain_pattern_type || bpaData?.pattern_type;

  // Derived stats
  const highVelCount = droplets.filter(d => parseFloat(d.estimated_impact_velocity_ms) > 4).length;
  const meanAngle = droplets.length
    ? (droplets.reduce((s, d) => s + (parseFloat(d.impact_angle_deg) || 0), 0) / droplets.length).toFixed(1)
    : 0;

  return (
    <div className="space-y-5 font-mono">

      {/* ── Header ── */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl flex flex-wrap items-center justify-between gap-4"
        style={{ boxShadow: '0 0 30px rgba(239,68,68,0.05)' }}>
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-red-950/60 border border-red-800/60 rounded-lg text-red-400"
            style={{ boxShadow: '0 0 14px rgba(239,68,68,0.2)' }}>
            <Crosshair className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-sm font-extrabold tracking-wider text-slate-100 uppercase">
              PILLAR 1: PHYSICS-INFORMED 3D BLOODSTAIN PATTERN ANALYSIS ENGINE
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Ellipse Fit &#x2022; arcsin(W/L) &#x2022; Weber-Number &#x2022; Least-Squares 3D Area of Origin &#x2022; Fluid Dynamics
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3 flex-wrap">
          <select value={surfaceType} onChange={(e) => setSurfaceType(e.target.value)}
            className="bg-slate-950 border border-slate-800 text-slate-200 rounded-lg px-3 py-1.5 text-xs focus:outline-none focus:border-red-500 cursor-pointer font-mono">
            <option value="vertical_wall">VERTICAL WALL SURFACE</option>
            <option value="horizontal_floor">HORIZONTAL FLOOR SURFACE</option>
            <option value="angled_ceiling">ANGLED CEILING SURFACE</option>
          </select>
          <label className="bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 px-3 py-1.5 rounded-lg text-xs flex items-center gap-2 cursor-pointer transition-colors">
            <Upload className="w-3.5 h-3.5" /> UPLOAD SCENE
            <input type="file" accept="image/*" className="hidden"
              onChange={(e) => e.target.files?.[0] && onAnalyzeBPA(e.target.files[0], surfaceType)} />
          </label>
          <button onClick={() => onAnalyzeBPA(null, surfaceType)} disabled={isLoading}
            className="bg-red-600 hover:bg-red-500 text-slate-950 font-extrabold px-4 py-1.5 rounded-lg text-xs flex items-center gap-2 transition-all cursor-pointer disabled:opacity-60 uppercase"
            style={{ boxShadow: isLoading ? 'none' : '0 0 16px rgba(239,68,68,0.3)' }}>
            <Play className="w-3.5 h-3.5 fill-current" />
            {isLoading ? 'ANALYZING...' : 'RUN ANALYZER'}
          </button>
        </div>
      </div>

      {/* ── Pattern Classification + Velocity Histogram ── */}
      {(patternType || droplets.length > 0) && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl space-y-3">
            <div className="text-xs text-slate-500 uppercase tracking-widest font-bold border-b border-slate-800 pb-2 flex items-center gap-2">
              <AlertTriangle className="w-3.5 h-3.5 text-red-400" /> BLOODSTAIN PATTERN CLASSIFICATION
            </div>
            <PatternBadge pattern={patternType || 'impact_spatter'} />
            <div className="grid grid-cols-3 gap-3 text-xs mt-2">
              <div>
                <div className="text-slate-500 text-[10px] uppercase tracking-widest">Total Droplets</div>
                <div className="text-2xl font-black text-red-400">{droplets.length}</div>
              </div>
              <div>
                <div className="text-slate-500 text-[10px] uppercase tracking-widest">High Velocity</div>
                <div className="text-2xl font-black text-amber-400">{highVelCount}</div>
              </div>
              <div>
                <div className="text-slate-500 text-[10px] uppercase tracking-widest">Mean Angle</div>
                <div className="text-2xl font-black text-sky-400">{meanAngle}°</div>
              </div>
            </div>
          </div>
          <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl space-y-2">
            <div className="text-xs text-slate-500 uppercase tracking-widest font-bold border-b border-slate-800 pb-2 flex items-center gap-2">
              <TrendingUp className="w-3.5 h-3.5 text-amber-400" /> IMPACT VELOCITY DISTRIBUTION
            </div>
            <VelocityHistogram droplets={droplets} />
          </div>
        </div>
      )}

      {/* ── Main Dual Grid ── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl space-y-3">
          <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 font-bold uppercase">
            <span className="flex items-center gap-2 text-slate-200">
              <Eye className="w-4 h-4 text-red-400" /> 2D DROPLET GEOMETRY ANNOTATION CANVAS
            </span>
            <span className="text-sky-400 font-normal">
              {bpaData?.droplet_count || droplets.length} DETECTED
            </span>
          </div>
          <div className="relative w-full h-[420px] bg-slate-950 border border-slate-800 rounded-lg flex items-center justify-center overflow-hidden"
            style={{ boxShadow: 'inset 0 0 40px rgba(0,0,0,0.5)' }}>
            {bpaData?.annotated_image_url ? (
              <img src={bpaData.annotated_image_url} alt="BPA Annotation"
                className="max-w-full max-h-full object-contain" />
            ) : (
              <div className="flex flex-col items-center gap-3 text-slate-600">
                <Crosshair className="w-10 h-10 opacity-20" />
                <span className="text-xs">NO SPATTER IMAGE — CLICK RUN ANALYZER</span>
              </div>
            )}
          </div>
          {/* Selected droplet detail */}
          {selectedDroplet && (
            <div className="bg-red-950/20 border border-red-900/40 rounded-lg p-3 text-xs grid grid-cols-3 gap-2">
              <div><span className="text-slate-500">ID:</span> <strong className="text-red-400">{selectedDroplet.id}</strong></div>
              <div><span className="text-slate-500">Angle:</span> <strong className="text-amber-400">{selectedDroplet.impact_angle_deg}°</strong></div>
              <div><span className="text-slate-500">Velocity:</span> <strong className="text-emerald-400">{selectedDroplet.estimated_impact_velocity_ms} m/s</strong></div>
              <div><span className="text-slate-500">Volume:</span> <strong className="text-sky-400">{selectedDroplet.droplet_volume_ul} μL</strong></div>
              <div><span className="text-slate-500">Major:</span> <strong className="text-slate-200">{selectedDroplet.major_axis_px}px</strong></div>
              <div><span className="text-slate-500">Minor:</span> <strong className="text-slate-200">{selectedDroplet.minor_axis_px}px</strong></div>
            </div>
          )}
        </div>

        <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl space-y-3">
          <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 font-bold uppercase">
            <span className="flex items-center gap-2 text-slate-200">
              <Layers className="w-4 h-4 text-cyan-400" /> 3D AREA OF ORIGIN BACK-PROJECTION
            </span>
            {ao && <span className="text-emerald-400 font-normal font-mono text-[10px]">
              AO: ({ao.x_cm?.toFixed(1)}cm, {ao.y_cm?.toFixed(1)}cm, {ao.z_cm?.toFixed(1)}cm)
            </span>}
          </div>
          <ThreeScene3D
            bpaData={bpaData}
            lidarPoints={lidarPoints}
            highlightedSourceId={highlightedSourceId}
          />
          {ao && (
            <div className="grid grid-cols-3 gap-2 text-xs">
              {[['X', ao.x_cm, '#38bdf8'], ['Y', ao.y_cm, '#10b981'], ['Z', ao.z_cm, '#f59e0b']].map(([ax, val, c]) => (
                <div key={ax} style={{ background: 'rgba(255,255,255,0.02)', border: '1px solid rgba(255,255,255,0.06)',
                  padding: '6px 10px', borderRadius: 6, fontFamily: 'monospace' }}>
                  <div style={{ fontSize: 9, color: '#475569', letterSpacing: '0.1em' }}>AO {ax}-AXIS</div>
                  <div style={{ fontSize: 16, fontWeight: 900, color: c }}>{val?.toFixed(2)} cm</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* ── Fluid Dynamics Summary ── */}
      {fluid && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          {[
            { icon: Droplet, color: '#ef4444', label: 'TOTAL SPATTER VOLUME', value: `${fluid.total_volume_microliters} μL`, sub: 'Prolate spheroid ∫' },
            { icon: Activity, color: '#f59e0b', label: 'MEAN IMPACT VELOCITY', value: `${fluid.mean_impact_velocity_ms} m/s`, sub: 'Weber-number dynamics' },
            { icon: Crosshair, color: '#38bdf8', label: 'MEAN IMPACT ANGLE', value: `${fluid.mean_impact_angle_deg}°`, sub: 'arcsin(W/L) spatial mean' },
          ].map(({ icon: Icon, color, label, value, sub }) => (
            <div key={label} className="bg-slate-900 border border-slate-800 p-4 rounded-xl space-y-2">
              <span style={{ color: '#64748b', fontSize: 10, letterSpacing: '0.1em', display: 'flex', alignItems: 'center', gap: 6 }}>
                <Icon style={{ width: 14, height: 14, color }} /> {label}
              </span>
              <strong style={{ fontSize: 24, fontWeight: 900, color, display: 'block' }}>{value}</strong>
              <span style={{ fontSize: 10, color: '#475569' }}>{sub}</span>
            </div>
          ))}
        </div>
      )}

      {/* ── Residual & Impact-Angle Analytics ── */}
      {droplets.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl space-y-2">
          <div className="text-xs text-slate-400 uppercase tracking-widest font-bold border-b border-slate-800 pb-2">
            RANSAC / IRLS RAY RESIDUAL &amp; IMPACT-ANGLE TELEMETRY
          </div>
          <BPAResidualChart droplets={droplets} areaOfOrigin={ao} />
        </div>
      )}

      {/* ── Droplet Audit Table ── */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
        <button onClick={() => setAuditOpen(!auditOpen)}
          className="w-full flex items-center justify-between px-4 py-3 text-xs font-mono font-bold text-slate-200 hover:bg-slate-800/50 transition-colors cursor-pointer">
          <span>SUB-MILLIMETER DROPLET COORDINATE AUDIT TRAIL — {droplets.length} RECORDS</span>
          {auditOpen ? <ChevronDown className="w-4 h-4 text-slate-500" /> : <ChevronRight className="w-4 h-4 text-slate-500" />}
        </button>
        {auditOpen && (
          <div className="overflow-x-auto">
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ background: 'rgba(239,68,68,0.05)', borderBottom: '2px solid rgba(51,65,85,0.8)' }}>
                  {['DROPLET ID','2D POS (PX)','MAJOR PX','MINOR PX','ANGLE α','ORIENTATION θ','VOLUME μL','VELOCITY M/S','3D POS (MM)'].map(h => (
                    <th key={h} style={{ padding: '8px 10px', textAlign: 'left', fontFamily: 'monospace',
                      fontSize: 9, color: 'rgba(100,116,139,0.65)', letterSpacing: '0.08em', fontWeight: 700,
                      whiteSpace: 'nowrap' }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {droplets.map((d) => (
                  <DropletRow key={d.id} d={d} selected={selectedDroplet?.id === d.id}
                    onClick={() => setSelectedDroplet(selectedDroplet?.id === d.id ? null : d)} />
                ))}
              </tbody>
            </table>
            {droplets.length === 0 && (
              <div style={{ padding: '20px', textAlign: 'center', fontFamily: 'monospace',
                fontSize: 11, color: '#334155' }}>
                NO DROPLET DATA — RUN THE ANALYZER FIRST
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
