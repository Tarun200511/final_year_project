import React, { useState } from "react";
import {
  Footprints, Upload, RefreshCw, SlidersHorizontal,
  ChevronDown, ChevronRight, Award, Scissors, Layers,
  ZoomIn, Download, Ruler, Activity, ArrowUpDown
} from "lucide-react";
import FootprintMatrixChart from "./charts/FootprintMatrixChart";

// ─── Animated Confidence Gauge ────────────────────────────────────────────────
function ConfidenceGauge({ value, grade }) {
  const r = 56;
  const circ = 2 * Math.PI * r;
  const pct = Math.min(Math.max(value, 0), 100);
  const offset = circ - (pct / 100) * circ;

  const palette = {
    HIGH_MATCH:     { stroke: "#10b981", text: "#10b981", bg: "rgba(16,185,129,0.08)", glow: "0 0 20px rgba(16,185,129,0.4)" },
    MODERATE_MATCH: { stroke: "#f59e0b", text: "#f59e0b", bg: "rgba(245,158,11,0.08)", glow: "0 0 20px rgba(245,158,11,0.35)" },
    LOW_MATCH:      { stroke: "#ef4444", text: "#ef4444", bg: "rgba(239,68,68,0.08)",  glow: "0 0 20px rgba(239,68,68,0.35)" },
  };
  const p = palette[grade] || palette.LOW_MATCH;

  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 10 }}>
      <div style={{ position: "relative", width: 140, height: 140, filter: p.glow }}>
        <svg width="140" height="140" style={{ transform: "rotate(-90deg)" }}>
          <circle cx="70" cy="70" r={r} fill="none" stroke="rgba(255,255,255,0.05)" strokeWidth={10} />
          <circle cx="70" cy="70" r={r} fill="none"
            stroke={p.stroke} strokeWidth={10}
            strokeDasharray={circ} strokeDashoffset={offset}
            strokeLinecap="round"
            style={{ transition: "stroke-dashoffset 1.2s cubic-bezier(.4,0,.2,1)" }} />
        </svg>
        <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column",
          alignItems: "center", justifyContent: "center" }}>
          <div style={{ fontFamily: "monospace", fontSize: 24, fontWeight: 900, color: p.text,
            lineHeight: 1 }}>{pct.toFixed(1)}%</div>
          <div style={{ fontFamily: "monospace", fontSize: 8, color: "rgba(148,163,184,0.5)",
            letterSpacing: "0.12em", marginTop: 2 }}>COSINE SIM</div>
        </div>
      </div>
      <div style={{ fontFamily: "monospace", fontSize: 10, fontWeight: 900, letterSpacing: "0.18em",
        color: p.text, background: p.bg, border: `1px solid ${p.stroke}33`,
        padding: "4px 12px", borderRadius: 4 }}>
        {grade.replace(/_/g, " ")}
      </div>
    </div>
  );
}

// ─── Shoe Physical Metrics Panel ──────────────────────────────────────────────
function PhysicalMetricsPanel({ metrics }) {
  if (!metrics) return null;
  const gaitColor = {
    PRONATION:  { text: "#f59e0b", bg: "rgba(245,158,11,0.1)", border: "#f59e0b44" },
    SUPINATION: { text: "#ef4444", bg: "rgba(239,68,68,0.1)", border: "#ef444444" },
    NEUTRAL:    { text: "#10b981", bg: "rgba(16,185,129,0.1)", border: "#10b98144" },
  }[metrics.gait_indicator] || {};

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-lg overflow-hidden">
      <div className="px-4 py-2.5 border-b border-slate-800 flex items-center gap-2 text-xs font-mono font-bold text-violet-400">
        <Ruler className="w-4 h-4" />
        SUSPECT PHYSICAL BIOMETRICS — SHOE IMPRESSION FORENSIC INFERENCE
      </div>
      <div className="p-4 grid grid-cols-2 md:grid-cols-4 gap-4 font-mono text-xs">
        <div className="bg-slate-950/60 border border-slate-800 rounded p-3 space-y-1">
          <div className="text-slate-500 text-[10px] uppercase tracking-widest">Foot Length</div>
          <div className="text-xl font-black text-violet-300">{metrics.estimated_foot_length_mm}<span className="text-sm font-normal text-slate-400"> mm</span></div>
        </div>
        <div className="bg-slate-950/60 border border-slate-800 rounded p-3 space-y-1">
          <div className="text-slate-500 text-[10px] uppercase tracking-widest">Shoe Size</div>
          <div className="text-xl font-black text-sky-300">UK {metrics.uk_size}</div>
          <div className="text-[10px] text-slate-500">US {metrics.us_size} / EU {metrics.eu_size}</div>
        </div>
        <div className="bg-slate-950/60 border border-slate-800 rounded p-3 space-y-1">
          <div className="text-slate-500 text-[10px] uppercase tracking-widest">Est. Height</div>
          <div className="text-xl font-black text-emerald-300">{metrics.estimated_height_cm}<span className="text-sm font-normal text-slate-400"> cm</span></div>
          <div className="text-[10px] text-slate-500">Wt: {metrics.estimated_weight_kg_range}</div>
        </div>
        <div className="bg-slate-950/60 border border-slate-800 rounded p-3 space-y-1">
          <div className="text-slate-500 text-[10px] uppercase tracking-widest">Gait Pattern</div>
          <div style={{ color: gaitColor.text, background: gaitColor.bg, border: `1px solid ${gaitColor.border}`,
            padding: "4px 8px", borderRadius: 4, display: "inline-block",
            fontSize: 11, fontWeight: 900, letterSpacing: "0.1em" }}>
            {metrics.gait_indicator}
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── CIC Defect Row ───────────────────────────────────────────────────────────
function DefectRow({ defect, idx }) {
  const typeMap = {
    cut_incision:  { bg: "#ef444420", border: "#ef444455", text: "#f87171",  icon: "✂", label: "CUT / INCISION" },
    embedded_void: { bg: "#f59e0b20", border: "#f59e0b55", text: "#fbbf24",  icon: "○", label: "EMBEDDED VOID" },
    wear_flat:     { bg: "#a855f720", border: "#a855f755", text: "#c084fc",  icon: "▬", label: "WEAR FLAT" },
  };
  const c = typeMap[defect.type] || typeMap.embedded_void;
  const conf = (defect.confidence ?? 0.9) * 100;
  return (
    <div style={{ display: "grid", gridTemplateColumns: "56px 160px 110px 80px 70px 1fr",
      gap: 8, alignItems: "center", padding: "8px 14px",
      background: idx % 2 === 0 ? "rgba(255,255,255,0.02)" : "transparent",
      borderBottom: "1px solid rgba(51,65,85,0.4)", fontFamily: "monospace", fontSize: 11 }}>
      <span style={{ color: "#64748b", fontWeight: 700 }}>{defect.defect_id}</span>
      <span style={{ background: c.bg, border: `1px solid ${c.border}`, color: c.text,
        padding: "2px 8px", borderRadius: 3, fontSize: 10, fontWeight: 700,
        display: "flex", alignItems: "center", gap: 4 }}>
        <span>{c.icon}</span><span>{c.label}</span>
      </span>
      <span style={{ color: "#64748b", fontFamily: "monospace" }}>
        ({defect.location_pixel?.[0] ?? "?"}px, {defect.location_pixel?.[1] ?? "?"}px)
      </span>
      <span style={{ color: "#475569" }}>{defect.area_px?.toFixed(1)} px&#178;</span>
      <span style={{ color: "#334155", fontSize: 10 }}>&#x3b1;{defect.aspect_ratio?.toFixed(2) ?? "n/a"}</span>
      <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
        <div style={{ flex: 1, height: 4, background: "rgba(255,255,255,0.06)", borderRadius: 99, overflow: "hidden" }}>
          <div style={{ height: "100%", width: `${conf}%`, borderRadius: 99,
            background: conf > 90 ? "#10b981" : conf > 75 ? "#f59e0b" : "#ef4444",
            transition: "width 0.8s ease" }} />
        </div>
        <span style={{ color: "#94a3b8", fontSize: 10, minWidth: 30 }}>{conf.toFixed(0)}%</span>
      </div>
    </div>
  );
}

// ─── Match Table Row ──────────────────────────────────────────────────────────
function MatchRow({ m, idx, isTop }) {
  const g = {
    HIGH_MATCH:     { cls: "text-emerald-400", bg: "rgba(16,185,129,0.1)", badge: "bg-emerald-950/80 text-emerald-300 border border-emerald-800" },
    MODERATE_MATCH: { cls: "text-amber-400",   bg: "rgba(245,158,11,0.08)", badge: "bg-amber-950/80 text-amber-300 border border-amber-800" },
    LOW_MATCH:      { cls: "text-red-400",     bg: "rgba(239,68,68,0.08)",  badge: "bg-red-950/80 text-red-300 border border-red-800" },
  }[m.confidence_grade] || {};
  return (
    <tr style={{ background: isTop ? "rgba(16,185,129,0.05)" : "transparent",
      borderBottom: "1px solid rgba(51,65,85,0.4)", transition: "background 0.2s" }}>
      <td style={{ padding: "9px 12px", fontFamily: "monospace", fontSize: 12,
        color: isTop ? "#10b981" : "#64748b", fontWeight: 800 }}>#{idx+1}{isTop ? " ★" : ""}</td>
      <td style={{ padding: "9px 12px", fontFamily: "monospace", fontSize: 11, color: "#38bdf8", fontWeight: 700 }}>{m.shoe_id}</td>
      <td style={{ padding: "9px 12px", fontFamily: "monospace", fontSize: 11, color: "#e2e8f0", fontWeight: 700 }}>{m.brand}</td>
      <td style={{ padding: "9px 12px", fontFamily: "monospace", fontSize: 11, color: "#cbd5e1" }}>{m.model}</td>
      <td style={{ padding: "9px 12px", fontFamily: "monospace", fontSize: 11, color: "#94a3b8" }}>{m.tread_pattern_type}</td>
      <td style={{ padding: "9px 12px", fontFamily: "monospace", fontSize: 15, fontWeight: 900 }} className={g.cls}>
        {m.similarity_score?.toFixed(2)}%</td>
      <td style={{ padding: "9px 12px", fontFamily: "monospace", fontSize: 11, color: "#64748b" }}>
        {m.euclidean_distance?.toFixed(4)}</td>
      <td style={{ padding: "9px 12px" }}>
        <span className={`px-2 py-0.5 rounded text-[10px] font-bold font-mono ${g.badge || ""}`}>
          {m.confidence_grade?.replace(/_/g, " ")}
        </span>
      </td>
    </tr>
  );
}

// ─── Zoomable Image Pane ──────────────────────────────────────────────────────
function ImagePane({ url, title, colorClass, emptyMsg, tall }) {
  const [zoom, setZoom] = useState(false);
  return (
    <>
      <div className="bg-slate-900 border border-slate-800 p-3 rounded-lg flex flex-col space-y-2">
        <div className={`text-xs font-mono font-bold border-b border-slate-800 pb-1.5 ${colorClass}`}>{title}</div>
        <div
          onClick={() => url && setZoom(true)}
          className={`${tall ? "h-64" : "h-52"} bg-slate-950 border border-slate-800 rounded flex items-center justify-center overflow-hidden relative group ${url ? "cursor-zoom-in" : ""}`}>
          {url ? (
            <>
              <img src={url} alt={title} className="max-w-full max-h-full object-contain transition-transform duration-300 group-hover:scale-105" />
              <div className="absolute inset-0 bg-black/50 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
                <ZoomIn className="w-8 h-8 text-white drop-shadow-lg" />
              </div>
            </>
          ) : (
            <div className="flex flex-col items-center gap-2 text-slate-600">
              <Layers className="w-8 h-8 opacity-30" />
              <span className="font-mono text-xs">{emptyMsg}</span>
            </div>
          )}
        </div>
      </div>
      {zoom && (
        <div onClick={() => setZoom(false)}
          className="fixed inset-0 z-50 bg-black/90 flex items-center justify-center cursor-zoom-out p-4">
          <img src={url} alt={title} className="max-w-full max-h-full object-contain rounded-lg shadow-2xl" />
          <div className="absolute top-4 right-4 bg-slate-800 text-white text-xs font-mono px-3 py-1 rounded">
            Click to close
          </div>
        </div>
      )}
    </>
  );
}

// ─── Parameters Tag Strip ─────────────────────────────────────────────────────
function ParamTag({ label, value, color }) {
  return (
    <div style={{ background: "rgba(255,255,255,0.03)", border: "1px solid rgba(255,255,255,0.08)",
      borderRadius: 4, padding: "4px 10px", fontFamily: "monospace", fontSize: 11 }}>
      <span style={{ color: "#475569" }}>{label}: </span>
      <strong style={{ color }}>{value}</strong>
    </div>
  );
}

// ─── Main FootprintModule ─────────────────────────────────────────────────────
export default function FootprintModule({ footprintData, onMatchFootprint, isLoading }) {
  const [clipLimit, setClipLimit]           = useState(2.5);
  const [gaborSigma, setGaborSigma]         = useState(4.0);
  const [gaborOrientations, setGaborOrientations] = useState(8);
  const [defectsOpen, setDefectsOpen]       = useState(true);
  const [matchesOpen, setMatchesOpen]       = useState(true);

  const topMatch    = footprintData?.top_match || footprintData?.all_matches?.[0];
  const allMatches  = footprintData?.all_matches || [];
  const defects     = footprintData?.tread_wear_and_defects?.defects || [];
  const wearPct     = footprintData?.tread_wear_and_defects?.wear_degradation_percent ?? 0;
  const defectCnt   = footprintData?.tread_wear_and_defects?.defects_count ?? defects.length;
  const embDim      = footprintData?.query_embedding_dim || 512;
  const phyMetrics  = footprintData?.shoe_physical_metrics;
  const paramsUsed  = footprintData?.parameters_used;

  const handleTune = () => onMatchFootprint(null, {
    clip_limit: clipLimit, gabor_sigma: gaborSigma, gabor_orientations: gaborOrientations
  });

  const exportCard = () => {
    if (!topMatch) return;
    const blob = new Blob([JSON.stringify({
      report_type: "FORENSIX_SHOE_MATCH_CARD_V2",
      generated: new Date().toISOString(),
      top_match: topMatch,
      all_matches: allMatches,
      tread_wear_percent: wearPct,
      defects_count: defectCnt,
      defects,
      shoe_physical_metrics: phyMetrics,
      parameters_used: paramsUsed,
    }, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `SHOE_MATCH_CARD_${topMatch.shoe_id}_${Date.now()}.json`;
    a.click();
  };

  return (
    <div className="space-y-5">

      {/* ── Header ── */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-emerald-950/60 border border-emerald-800/60 rounded-lg text-emerald-400"
            style={{ boxShadow: "0 0 14px rgba(16,185,129,0.2)" }}>
            <Footprints className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-sm font-extrabold tracking-wider text-slate-100 uppercase">
              PILLAR 2 — LATENT SHOE PRINT DEEP METRIC MATCHING &amp; DEFECT ENGINE
            </h2>
            <p className="text-xs text-slate-500 font-mono mt-0.5">
              ResNet18 &#x2022; 512-Dim Cosine &#x2022; CLAHE &#x2022; Gabor Bank &#x2022; CIC Defects &#x2022; ORB Keypoints &#x2022; Physical Biometrics
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          {topMatch && (
            <button onClick={exportCard}
              className="bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 px-3 py-1.5 rounded text-xs font-mono flex items-center gap-2 cursor-pointer transition-colors">
              <Download className="w-3.5 h-3.5" /> EXPORT MATCH CARD
            </button>
          )}
          <label className="bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 px-3 py-1.5 rounded text-xs font-mono flex items-center gap-2 cursor-pointer transition-colors">
            <Upload className="w-3.5 h-3.5" /> UPLOAD LATENT PRINT
            <input type="file" accept="image/*" className="hidden"
              onChange={(e) => e.target.files?.[0] && onMatchFootprint(e.target.files[0])} />
          </label>
          <button onClick={() => onMatchFootprint(null)} disabled={isLoading}
            className="bg-emerald-600 hover:bg-emerald-500 text-slate-950 font-extrabold px-4 py-1.5 rounded text-xs font-mono flex items-center gap-2 transition-all cursor-pointer disabled:opacity-60"
            style={{ boxShadow: isLoading ? "none" : "0 0 14px rgba(16,185,129,0.3)" }}>
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? "animate-spin" : ""}`} />
            {isLoading ? "PROCESSING..." : "RUN MATCH ENGINE"}
          </button>
        </div>
      </div>

      {/* ── Tuning Console ── */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
        <div className="flex justify-between items-center border-b border-slate-800 pb-2">
          <span className="text-xs font-mono font-bold text-sky-400 flex items-center gap-2 uppercase tracking-widest">
            <SlidersHorizontal className="w-4 h-4" /> Live Gabor &amp; CLAHE Parameter Tuning Console
          </span>
          <button onClick={handleTune}
            className="bg-sky-600 hover:bg-sky-500 text-slate-950 font-bold px-3 py-1 rounded text-xs font-mono cursor-pointer transition-colors">
            APPLY &amp; RECOMPUTE
          </button>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
          {[
            { label: "CLAHE CLIP LIMIT", val: clipLimit, set: setClipLimit, min: 1.0, max: 5.0, step: 0.1, color: "#38bdf8", isInt: false },
            { label: "GABOR \u03c3 SIGMA", val: gaborSigma, set: setGaborSigma, min: 1.0, max: 10.0, step: 0.5, color: "#10b981", isInt: false },
            { label: "GABOR \u03b8 ORIENTATIONS", val: gaborOrientations, set: setGaborOrientations, min: 4, max: 16, step: 2, color: "#f59e0b", isInt: true },
          ].map(({ label, val, set, min, max, step, color, isInt }) => (
            <div key={label} className="space-y-2">
              <div className="flex justify-between font-mono text-xs">
                <span className="text-slate-400">{label}</span>
                <strong style={{ color, fontFamily: "monospace" }}>{val}{isInt ? " \u03b8" : ""}</strong>
              </div>
              <input type="range" min={min} max={max} step={step} value={val}
                onChange={(e) => set(isInt ? parseInt(e.target.value) : parseFloat(e.target.value))}
                className="w-full cursor-pointer" style={{ accentColor: color }} />
            </div>
          ))}
        </div>
        {/* Active parameter tags */}
        {paramsUsed && (
          <div className="flex flex-wrap gap-2 pt-1">
            <ParamTag label="CLAHE" value={paramsUsed.clahe_clip_limit} color="#38bdf8" />
            <ParamTag label="\u03c3" value={paramsUsed.gabor_sigma} color="#10b981" />
            <ParamTag label="\u03bb" value={paramsUsed.gabor_lambd} color="#a78bfa" />
            <ParamTag label="\u03b8" value={`${paramsUsed.gabor_orientations} angles`} color="#f59e0b" />
          </div>
        )}
      </div>

      {/* ── Stats Overview Banner ── */}
      {footprintData?.tread_wear_and_defects && (
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg grid grid-cols-2 md:grid-cols-4 gap-4 font-mono text-xs">
          <div>
            <div className="text-slate-500 text-[10px] uppercase tracking-widest mb-1">Tread Wear Degradation</div>
            <div className="text-2xl font-black text-amber-400">{wearPct}%</div>
            <div className="h-2 bg-slate-800 rounded-full mt-1.5 overflow-hidden">
              <div style={{ width: `${wearPct}%`, height: "100%", background: "#f59e0b", borderRadius: 99,
                transition: "width 1s ease" }} />
            </div>
          </div>
          <div>
            <div className="text-slate-500 text-[10px] uppercase tracking-widest mb-1">CIC Defects Found</div>
            <div className="text-2xl font-black text-red-400">{defectCnt}</div>
            <div className="text-slate-500 text-[10px] mt-1">Unique cuts &amp; void impressions</div>
          </div>
          <div>
            <div className="text-slate-500 text-[10px] uppercase tracking-widest mb-1">Embedding Dimensions</div>
            <div className="text-2xl font-black text-sky-400">{embDim}<span className="text-sm font-normal text-slate-400">-D</span></div>
            <div className="text-slate-500 text-[10px] mt-1">ResNet18 normalized vector</div>
          </div>
          <div>
            <div className="text-slate-500 text-[10px] uppercase tracking-widest mb-1">Candidates Compared</div>
            <div className="text-2xl font-black text-emerald-400">{allMatches.length}</div>
            <div className="text-slate-500 text-[10px] mt-1">Reference tread database</div>
          </div>
        </div>
      )}

      {/* ── Top Match Hero Card ── */}
      {topMatch && (
        <div className="bg-slate-900 rounded-xl overflow-hidden"
          style={{ border: "1px solid rgba(16,185,129,0.3)", boxShadow: "0 0 40px rgba(16,185,129,0.08)" }}>
          <div className="bg-emerald-950/30 px-5 py-3 border-b border-emerald-900/40 flex items-center gap-2">
            <Award className="w-4 h-4 text-emerald-400" />
            <span className="text-xs font-mono font-bold text-emerald-300 uppercase tracking-widest">
              PRIMARY SUSPECT SHOE MATCH — TOP CANDIDATE
            </span>
          </div>
          <div className="p-5 flex flex-wrap gap-8 items-start">
            <ConfidenceGauge value={topMatch.similarity_score || 0} grade={topMatch.confidence_grade || "LOW_MATCH"} />
            <div className="flex-1 grid grid-cols-2 md:grid-cols-3 gap-5 font-mono text-xs min-w-[240px]">
              {[
                { label: "SHOE IDENTIFIER",     val: topMatch.shoe_id,          c: "#38bdf8" },
                { label: "MANUFACTURER BRAND",  val: topMatch.brand,            c: "#e2e8f0" },
                { label: "MODEL DESIGNATION",   val: topMatch.model,            c: "#cbd5e1" },
                { label: "TREAD PATTERN TYPE",  val: topMatch.tread_pattern_type,c: "#94a3b8" },
                { label: "EUCLIDEAN DISTANCE",  val: topMatch.euclidean_distance?.toFixed(4), c: "#64748b" },
                { label: "MATCH GRADE",         val: topMatch.confidence_grade?.replace(/_/g, " "),
                  c: topMatch.confidence_grade === "HIGH_MATCH" ? "#10b981"
                    : topMatch.confidence_grade === "MODERATE_MATCH" ? "#f59e0b" : "#ef4444" },
              ].map(({ label, val, c }) => (
                <div key={label} className="space-y-1">
                  <div className="text-[10px] tracking-widest text-slate-500 uppercase">{label}</div>
                  <div style={{ color: c, fontWeight: 800, fontSize: 12 }}>{val}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* ── Suspect Physical Biometrics ── */}
      <PhysicalMetricsPanel metrics={phyMetrics} />

      {/* ── Quad Image Visualizers ── */}
      <div>
        <div className="text-xs font-mono font-bold text-slate-400 uppercase tracking-widest mb-3 flex items-center gap-2">
          <Activity className="w-4 h-4" /> Forensic Image Enhancement Pipeline — 4-Stage Visualizer
        </div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <ImagePane url={footprintData?.clahe_url}
            title="① CLAHE ENHANCED" colorClass="text-slate-300" emptyMsg="AWAITING SCAN" />
          <ImagePane url={footprintData?.gabor_url}
            title="② GABOR BANK RESPONSE" colorClass="text-sky-400" emptyMsg="AWAITING SCAN" />
          <ImagePane url={footprintData?.defects_url}
            title="③ CIC DEFECT MAP" colorClass="text-red-400" emptyMsg="NO DEFECTS" />
          <ImagePane url={footprintData?.keypoint_alignment_url}
            title="④ ORB KEYPOINT ALIGNMENT" colorClass="text-emerald-400" emptyMsg="NO ALIGNMENT" />
        </div>
      </div>

      {/* ── Similarity vs. Wear Matrix & ROI Comparison Scrubber ── */}
      {footprintData && (
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-2">
          <div className="text-xs font-mono font-bold text-slate-400 uppercase tracking-widest border-b border-slate-800 pb-2">
            SIMILARITY vs. WEAR MATRIX &amp; CLAHE / DEFECT ROI SCRUBBER
          </div>
          <FootprintMatrixChart footprintData={footprintData} />
        </div>
      )}

      {/* ── CIC Defect Drill-Down ── */}
      {defects.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
          <button onClick={() => setDefectsOpen(!defectsOpen)}
            className="w-full flex items-center justify-between px-4 py-3 text-xs font-mono font-bold text-red-400 hover:bg-slate-800/50 transition-colors cursor-pointer">
            <span className="flex items-center gap-2">
              <Scissors className="w-4 h-4" />
              CIC INDIVIDUALIZING DEFECT ANALYSIS — {defects.length} UNIQUE CUTS &amp; VOIDS RECOVERED
            </span>
            {defectsOpen ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
          </button>
          {defectsOpen && (
            <div>
              {/* Table Header */}
              <div style={{ display: "grid", gridTemplateColumns: "56px 160px 110px 80px 70px 1fr",
                gap: 8, padding: "6px 14px",
                background: "rgba(239,68,68,0.04)",
                borderTop: "1px solid rgba(239,68,68,0.15)",
                borderBottom: "1px solid rgba(51,65,85,0.5)",
                fontFamily: "monospace", fontSize: 9, color: "rgba(100,116,139,0.6)",
                letterSpacing: "0.1em", fontWeight: 700 }}>
                <span>DEFECT ID</span><span>TYPE</span><span>LOCATION</span><span>AREA</span><span>ASPECT</span><span>CONFIDENCE</span>
              </div>
              {defects.map((d, i) => <DefectRow key={d.defect_id} defect={d} idx={i} />)}
              <div style={{ padding: "8px 14px", fontFamily: "monospace", fontSize: 10,
                color: "#475569", borderTop: "1px solid rgba(51,65,85,0.4)" }}>
                {defects.length} CIC individualizing marks recovered — court-admissible under s. 45 Indian Evidence Act
              </div>
            </div>
          )}
        </div>
      )}

      {/* ── All Matches Table ── */}
      {allMatches.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
          <button onClick={() => setMatchesOpen(!matchesOpen)}
            className="w-full flex items-center justify-between px-4 py-3 text-xs font-mono font-bold text-slate-200 hover:bg-slate-800/50 transition-colors cursor-pointer">
            <span className="flex items-center gap-2">
              <ArrowUpDown className="w-4 h-4 text-slate-400" />
              REFERENCE TREAD DATABASE — {allMatches.length} CANDIDATE MATCHES (RANKED BY 512-DIM COSINE SIMILARITY)
            </span>
            {matchesOpen ? <ChevronDown className="w-4 h-4 text-slate-500" /> : <ChevronRight className="w-4 h-4 text-slate-500" />}
          </button>
          {matchesOpen && (
            <div className="overflow-x-auto">
              <table style={{ width: "100%", borderCollapse: "collapse" }}>
                <thead>
                  <tr style={{ background: "rgba(255,255,255,0.02)", borderBottom: "2px solid rgba(51,65,85,0.8)" }}>
                    {["RANK","SHOE ID","BRAND","MODEL","TREAD PATTERN","COSINE SIM","EUCLIDEAN","GRADE"].map(h => (
                      <th key={h} style={{ padding: "9px 12px", textAlign: "left",
                        fontFamily: "monospace", fontSize: 9, color: "rgba(100,116,139,0.65)",
                        letterSpacing: "0.1em", fontWeight: 700, whiteSpace: "nowrap" }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {allMatches.map((m, i) => <MatchRow key={m.shoe_id + i} m={m} idx={i} isTop={i === 0} />)}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

    </div>
  );
}
