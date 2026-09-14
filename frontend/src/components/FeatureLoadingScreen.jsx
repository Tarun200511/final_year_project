import React, { useEffect, useState } from 'react';
import {
  Crosshair, Footprints, Network, Lock, BookOpen,
  Target, UserCheck, Radio, Scale, LayoutGrid,
} from 'lucide-react';

// ─── Feature config ────────────────────────────────────────────────────────────
const FEATURE_CONFIG = {
  overview: {
    label: 'COMMAND WORKSTATION',
    subtitle: 'Initializing tactical intelligence hub…',
    icon: LayoutGrid,
    color: '#38bdf8',
    glow: 'rgba(56,189,248,0.4)',
    gridColor: 'rgba(56,189,248,0.06)',
    scanLines: true,
    particles: ['◈', '◉', '◎', '◇', '⬡'],
  },
  legal: {
    label: 'INDIAN FIR & CONSTITUTION',
    subtitle: 'Loading legal framework & IPC database…',
    icon: Scale,
    color: '#f59e0b',
    glow: 'rgba(245,158,11,0.4)',
    gridColor: 'rgba(245,158,11,0.06)',
    scanLines: false,
    particles: ['§', '¶', '⚖', '§', '¶'],
  },
  casebook: {
    label: 'CASEBOOK & ALPR',
    subtitle: 'Fetching case records & reconnaissance data…',
    icon: BookOpen,
    color: '#f59e0b',
    glow: 'rgba(245,158,11,0.4)',
    gridColor: 'rgba(245,158,11,0.05)',
    scanLines: true,
    particles: ['◈', '▶', '◉', '▸', '▹'],
  },
  lidar: {
    label: '3D LiDAR SCANNER',
    subtitle: 'Spinning up LiDAR array & mesh renderer…',
    icon: Radio,
    color: '#06b6d4',
    glow: 'rgba(6,182,212,0.5)',
    gridColor: 'rgba(6,182,212,0.07)',
    scanLines: true,
    particles: ['·', '∘', '○', '·', '∘'],
  },
  profiler: {
    label: 'SUSPECT PROFILER',
    subtitle: 'Loading biometric analysis engine…',
    icon: UserCheck,
    color: '#10b981',
    glow: 'rgba(16,185,129,0.4)',
    gridColor: 'rgba(16,185,129,0.06)',
    scanLines: false,
    particles: ['◉', '⊙', '◎', '⊕', '○'],
  },
  ballistics: {
    label: '3D BALLISTICS SIMULATOR',
    subtitle: 'Calibrating trajectory computation engine…',
    icon: Target,
    color: '#f59e0b',
    glow: 'rgba(245,158,11,0.4)',
    gridColor: 'rgba(245,158,11,0.06)',
    scanLines: true,
    particles: ['⊕', '✕', '⊗', '◎', '✦'],
  },
  bpa: {
    label: '3D BPA & FLUID DYNAMICS',
    subtitle: 'Loading bloodstain pattern analysis module…',
    icon: Crosshair,
    color: '#ef4444',
    glow: 'rgba(239,68,68,0.5)',
    gridColor: 'rgba(239,68,68,0.07)',
    scanLines: true,
    particles: ['●', '•', '∙', '○', '◉'],
  },
  footprint: {
    label: 'SHOE PRINT MATCHER',
    subtitle: 'Initializing Gabor filter forensic engine…',
    icon: Footprints,
    color: '#10b981',
    glow: 'rgba(16,185,129,0.4)',
    gridColor: 'rgba(16,185,129,0.06)',
    scanLines: false,
    particles: ['◈', '◉', '▸', '▹', '◎'],
  },
  graph: {
    label: 'SPATIAL EVIDENCE GRAPH',
    subtitle: 'Building evidence node network…',
    icon: Network,
    color: '#38bdf8',
    glow: 'rgba(56,189,248,0.4)',
    gridColor: 'rgba(56,189,248,0.06)',
    scanLines: false,
    particles: ['◈', '○', '◎', '◇', '◉'],
  },
  custody: {
    label: 'CHAIN OF CUSTODY LEDGER',
    subtitle: 'Verifying SHA-256 blockchain integrity…',
    icon: Lock,
    color: '#38bdf8',
    glow: 'rgba(56,189,248,0.4)',
    gridColor: 'rgba(56,189,248,0.06)',
    scanLines: true,
    particles: ['#', '■', '▪', '✓', '■'],
  },
};

const BOOT_LOGS = {
  overview: ['INIT COMMAND HUD…', 'LOADING PILLAR DATA…', 'SYNCING AI MODULES…', 'WORKSTATION READY'],
  legal:    ['LOADING IPC DATABASE…', 'PARSING FIR TEMPLATES…', 'VERIFYING SECTIONS…', 'LEGAL DB READY'],
  casebook: ['FETCHING CASE FILES…', 'LOADING ALPR FEEDS…', 'DECRYPTING WARRANT…', 'CASE RECORDS READY'],
  lidar:    ['SPINNING LiDAR ARRAY…', 'CALIBRATING SENSORS…', 'BUILDING POINT CLOUD…', 'MESH RENDERER ONLINE'],
  profiler: ['LOADING BIOMETRICS DB…', 'INIT GAIT ANALYSIS…', 'FACIAL GEOMETRY READY…', 'PROFILER ONLINE'],
  ballistics:['INIT PHYSICS ENGINE…', 'LOADING CALIBER DB…', 'TRAJECTORY SOLVER READY…', 'BALLISTICS ONLINE'],
  bpa:      ['LOADING FLUID MODEL…', 'INIT STAIN CLASSIFIER…', 'SPATTER VECTORS READY…', 'BPA MODULE ONLINE'],
  footprint:['INIT GABOR FILTER…', 'LOADING SHOE DATABASE…', 'RIDGE MATCHER READY…', 'MATCHER ONLINE'],
  graph:    ['INIT GRAPH ENGINE…', 'LOADING NODE SCHEMA…', 'BUILDING EDGE MAP…', 'SPATIAL GRAPH READY'],
  custody:  ['VERIFYING SHA-256…', 'LOADING LEDGER CHAIN…', 'SEAL INTEGRITY OK…', 'CUSTODY LOG READY'],
};

// ─── Sub-components ────────────────────────────────────────────────────────────

function GridOverlay({ gridColor }) {
  return (
    <div style={{
      position: 'absolute', inset: 0, pointerEvents: 'none',
      backgroundImage: `linear-gradient(${gridColor} 1px, transparent 1px),linear-gradient(90deg, ${gridColor} 1px, transparent 1px)`,
      backgroundSize: '48px 48px',
    }} />
  );
}

function ScanLineOverlay() {
  return (
    <div style={{
      position: 'absolute', inset: 0, pointerEvents: 'none', zIndex: 2,
      backgroundImage: 'repeating-linear-gradient(0deg, transparent, transparent 2px, rgba(0,0,0,0.07) 2px, rgba(0,0,0,0.07) 4px)',
    }} />
  );
}

function FloatingParticles({ particles, color }) {
  const [items] = useState(() =>
    Array.from({ length: 22 }, (_, i) => ({
      id: i,
      symbol: particles[i % particles.length],
      x: Math.random() * 100,
      y: Math.random() * 100,
      delay: Math.random() * 3,
      duration: 2.5 + Math.random() * 3,
      size: 10 + Math.random() * 14,
      opacity: 0.06 + Math.random() * 0.16,
    }))
  );
  return (
    <div style={{ position: 'absolute', inset: 0, overflow: 'hidden', pointerEvents: 'none' }}>
      {items.map(p => (
        <span key={p.id} style={{
          position: 'absolute', left: `${p.x}%`, top: `${p.y}%`,
          fontSize: `${p.size}px`, color, opacity: p.opacity, userSelect: 'none',
          animation: `fls-float ${p.duration}s ${p.delay}s ease-in-out infinite alternate`,
        }}>{p.symbol}</span>
      ))}
    </div>
  );
}

function PulsingRings({ color, glow }) {
  return (
    <div style={{ position: 'relative', width: 124, height: 124, flexShrink: 0 }}>
      {[0, 1, 2].map(i => (
        <div key={i} style={{
          position: 'absolute', inset: `${i * 14}px`, borderRadius: '50%',
          border: `${1.5 - i * 0.3}px solid ${color}${['55','33','22'][i]}`,
          animation: `fls-ring 2s ${i * 0.4}s ease-in-out infinite`,
          boxShadow: i === 0 ? `0 0 24px ${glow}` : 'none',
        }} />
      ))}
      <div style={{
        position: 'absolute', inset: '30px', borderRadius: '50%',
        background: `radial-gradient(circle, ${color}22, transparent)`,
      }} />
    </div>
  );
}

function BootLog({ tab, color, progress }) {
  const lines = BOOT_LOGS[tab] || BOOT_LOGS.overview;
  const visible = Math.ceil((progress / 100) * lines.length);
  return (
    <div style={{ fontFamily: 'monospace', fontSize: '11px', color: `${color}99`, lineHeight: 1.9, width: '100%', maxWidth: 340 }}>
      {lines.slice(0, visible).map((line, i) => (
        <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span style={{ color: '#22c55e', fontSize: 9 }}>▶</span>
          <span>{line}</span>
          {i === visible - 1
            ? <span style={{ animation: 'fls-blink 0.8s step-end infinite' }}>█</span>
            : <span style={{ color: '#22c55e', marginLeft: 'auto', fontSize: 9 }}>OK</span>}
        </div>
      ))}
    </div>
  );
}

// ─── Main ──────────────────────────────────────────────────────────────────────
export default function FeatureLoadingScreen({ tab, onDone }) {
  const cfg = FEATURE_CONFIG[tab] || FEATURE_CONFIG.overview;
  const Icon = cfg.icon;
  const [progress, setProgress] = useState(0);
  const [phase, setPhase] = useState('enter');

  useEffect(() => {
    setProgress(0);
    setPhase('enter');
    const t0 = setTimeout(() => {
      setPhase('loading');
      const iv = setInterval(() => {
        setProgress(p => {
          if (p >= 100) {
            clearInterval(iv);
            setPhase('exit');
            setTimeout(onDone, 280);
            return 100;
          }
          const step = p < 65 ? 4 + Math.random() * 7 : 10 + Math.random() * 14;
          return Math.min(p + step, 100);
        });
      }, 55);
    }, 60);
    return () => clearTimeout(t0);
  }, [tab]);

  const entering = phase === 'enter';
  const exiting  = phase === 'exit';

  return (
    <>
      <style>{`
        @keyframes fls-float { from { transform: translateY(0) rotate(0deg); } to { transform: translateY(-20px) rotate(10deg); } }
        @keyframes fls-ring  { 0%,100% { transform: scale(1);    opacity:.6; } 50% { transform: scale(1.07); opacity:1; } }
        @keyframes fls-blink { 0%,100% { opacity:1; } 50% { opacity:0; } }
        @keyframes fls-in    { from { opacity:0; transform: translateY(10px); } to { opacity:1; transform: translateY(0); } }
      `}</style>

      <div style={{
        position: 'fixed', inset: 0, zIndex: 9999,
        display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
        background: 'radial-gradient(ellipse at center, #0d1220 0%, #090d14 100%)',
        opacity: entering || exiting ? 0 : 1,
        transform: entering ? 'scale(0.97)' : exiting ? 'scale(1.02)' : 'scale(1)',
        transition: 'opacity 0.25s ease, transform 0.25s ease',
        overflow: 'hidden',
      }}>
        <GridOverlay gridColor={cfg.gridColor} />
        {cfg.scanLines && <ScanLineOverlay />}
        <FloatingParticles particles={cfg.particles} color={cfg.color} />

        {/* Corner brackets */}
        {[0,1,2,3].map(i => {
          const right  = i % 2 === 1;
          const bottom = i >= 2;
          return (
            <div key={i} style={{
              position: 'absolute',
              [bottom ? 'bottom' : 'top']: 22,
              [right  ? 'right'  : 'left']: 22,
              width: 26, height: 26,
              borderTop:    bottom ? 'none' : `2px solid ${cfg.color}44`,
              borderBottom: bottom ? `2px solid ${cfg.color}44` : 'none',
              borderLeft:   right  ? 'none' : `2px solid ${cfg.color}44`,
              borderRight:  right  ? `2px solid ${cfg.color}44` : 'none',
            }} />
          );
        })}

        {/* Top accent line */}
        <div style={{
          position: 'absolute', top: 0, left: 0, right: 0, height: 3,
          background: `linear-gradient(90deg, transparent, ${cfg.color}, transparent)`,
          opacity: 0.6,
        }} />

        {/* Content */}
        <div style={{
          display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 28,
          animation: 'fls-in 0.3s ease forwards', position: 'relative', zIndex: 3,
          padding: '0 28px', maxWidth: 500, width: '100%',
        }}>
          {/* Icon ring */}
          <div style={{ position: 'relative', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <PulsingRings color={cfg.color} glow={cfg.glow} />
            <div style={{
              position: 'absolute', display: 'flex', alignItems: 'center', justifyContent: 'center',
              filter: `drop-shadow(0 0 20px ${cfg.glow})`,
            }}>
              <Icon size={38} style={{ color: cfg.color }} />
            </div>
          </div>

          {/* Labels */}
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontFamily: 'monospace', fontSize: '10px', letterSpacing: '0.35em', color: `${cfg.color}77`, marginBottom: 6 }}>
              FORENSIX AI — MODULE INITIALIZING
            </div>
            <div style={{
              fontFamily: 'monospace', fontSize: '21px', fontWeight: 900,
              letterSpacing: '0.08em', color: cfg.color,
              textShadow: `0 0 40px ${cfg.glow}`, textTransform: 'uppercase',
            }}>
              {cfg.label}
            </div>
            <div style={{ fontFamily: 'monospace', fontSize: '12px', color: 'rgba(148,163,184,0.55)', marginTop: 6, letterSpacing: '0.04em' }}>
              {cfg.subtitle}
            </div>
          </div>

          {/* Progress */}
          <div style={{ width: '100%' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontFamily: 'monospace', fontSize: '10px', color: `${cfg.color}66`, marginBottom: 6 }}>
              <span>LOADING MODULE</span>
              <span>{Math.round(progress)}%</span>
            </div>
            <div style={{ height: 3, background: 'rgba(255,255,255,0.07)', borderRadius: 99, overflow: 'hidden' }}>
              <div style={{
                height: '100%', width: `${progress}%`,
                background: `linear-gradient(90deg, ${cfg.color}88, ${cfg.color})`,
                borderRadius: 99, boxShadow: `0 0 14px ${cfg.color}`,
                transition: 'width 0.12s linear',
              }} />
            </div>
          </div>

          {/* Boot log */}
          <BootLog tab={tab} color={cfg.color} progress={progress} />
        </div>

        {/* Bottom label */}
        <div style={{
          position: 'absolute', bottom: 18,
          fontFamily: 'monospace', fontSize: '10px',
          color: 'rgba(100,116,139,0.45)', letterSpacing: '0.14em', textTransform: 'uppercase',
        }}>
          FORENSIX AI EDGE CRIME SCENE INTELLIGENCE PLATFORM v1.0
        </div>
      </div>
    </>
  );
}
