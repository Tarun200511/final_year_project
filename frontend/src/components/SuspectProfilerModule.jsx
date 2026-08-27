import React from 'react';
import { UserCheck, Ruler, Scale, Activity, ShieldCheck, FileText } from 'lucide-react';

export default function SuspectProfilerModule({ profilerData }) {
  if (!profilerData) {
    return (
      <div className="bg-slate-900 border border-slate-800 p-8 rounded-lg text-center text-slate-500 font-mono text-xs">
        GENERATING AI MULTI-MODAL SUSPECT BIOMETRIC PROFILE...
      </div>
    );
  }

  const { biometric_profile_summary, anthropometric_ratios, investigative_descriptors } = profilerData;

  return (
    <div className="space-y-6 font-mono">
      {/* Header Banner */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-emerald-950/60 border border-emerald-800/60 rounded text-emerald-400">
            <UserCheck className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-sm font-bold tracking-wider text-slate-100 uppercase">
              PILLAR 6: AI MULTI-MODAL SUSPECT BIOMETRIC PROFILER
            </h2>
            <p className="text-xs text-slate-400">
              Anthropometric Index (H = 6.6 * L_foot) • Stride Ratio • Weight & Assailant Kinetic Force Prediction
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <span className="bg-emerald-950 text-emerald-400 border border-emerald-800 px-3 py-1 rounded text-xs font-bold flex items-center gap-2">
            <ShieldCheck className="w-4 h-4" /> BIOMETRIC CONFIDENCE: {(anthropometric_ratios?.biometric_confidence_score * 100).toFixed(0)}%
          </span>
        </div>
      </div>

      {/* Main Biometric Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Height Prediction Card */}
        <div className="bg-slate-900 border border-slate-800 p-5 rounded-lg space-y-4">
          <div className="flex items-center justify-between border-b border-slate-800 pb-2 text-sky-400 font-bold text-xs uppercase">
            <span className="flex items-center gap-2">
              <Ruler className="w-4 h-4" /> ESTIMATED HEIGHT
            </span>
            <span className="text-slate-400">{biometric_profile_summary.estimated_height_imperial}</span>
          </div>

          <div className="space-y-1">
            <strong className="text-3xl font-extrabold text-slate-100 block">
              {biometric_profile_summary.estimated_height_cm} cm
            </strong>
            <p className="text-xs text-slate-400">
              Range: {biometric_profile_summary.height_confidence_range_cm?.[0]} cm – {biometric_profile_summary.height_confidence_range_cm?.[1]} cm
            </p>
          </div>

          <div className="bg-slate-950 p-3 rounded border border-slate-800 text-[11px] space-y-1">
            <span className="text-slate-500 block">ESTIMATED SHOE SIZE:</span>
            <strong className="text-sky-300">US Men's Size {biometric_profile_summary.shoe_size_us_mens}</strong>
          </div>
        </div>

        {/* Weight Range & Stride Card */}
        <div className="bg-slate-900 border border-slate-800 p-5 rounded-lg space-y-4">
          <div className="flex items-center justify-between border-b border-slate-800 pb-2 text-amber-400 font-bold text-xs uppercase">
            <span className="flex items-center gap-2">
              <Scale className="w-4 h-4" /> BODY MASS & GAIT
            </span>
            <span className="text-slate-400">{biometric_profile_summary.estimated_gait_speed_ms} m/s</span>
          </div>

          <div className="space-y-1">
            <strong className="text-3xl font-extrabold text-amber-400 block">
              {biometric_profile_summary.estimated_weight_kg} kg
            </strong>
            <p className="text-xs text-slate-400">
              Mass Range: {biometric_profile_summary.weight_confidence_range_kg?.[0]} kg – {biometric_profile_summary.weight_confidence_range_kg?.[1]} kg
            </p>
          </div>

          <div className="bg-slate-950 p-3 rounded border border-slate-800 text-[11px] space-y-1">
            <span className="text-slate-500 block">ESTIMATED STRIDE LENGTH:</span>
            <strong className="text-amber-300">{biometric_profile_summary.estimated_stride_length_cm} cm</strong>
          </div>
        </div>

        {/* Assailant Force & Tread Wear Card */}
        <div className="bg-slate-900 border border-slate-800 p-5 rounded-lg space-y-4">
          <div className="flex items-center justify-between border-b border-slate-800 pb-2 text-red-400 font-bold text-xs uppercase">
            <span className="flex items-center gap-2">
              <Activity className="w-4 h-4" /> KINETIC FORCE RATING
            </span>
            <span className="text-red-400 font-bold">{biometric_profile_summary.assailant_physical_force_rating}</span>
          </div>

          <div className="space-y-1">
            <strong className="text-3xl font-extrabold text-red-400 block">
              {biometric_profile_summary.minimum_assailant_force_n} N
            </strong>
            <p className="text-xs text-slate-400">
              Minimum Assailant Kinetic Strike Force
            </p>
          </div>

          <div className="bg-slate-950 p-3 rounded border border-slate-800 text-[11px] space-y-1">
            <span className="text-slate-500 block">TREAD WEAR DEGRADATION:</span>
            <strong className="text-red-300">{biometric_profile_summary.tread_wear_degradation_percent}% Wear</strong>
          </div>
        </div>
      </div>

      {/* Investigative Descriptors List */}
      <div className="bg-slate-900 border border-slate-800 p-5 rounded-lg space-y-3">
        <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 text-slate-200 font-bold uppercase">
          <span className="flex items-center gap-2">
            <FileText className="w-4 h-4 text-emerald-400" /> AI ANTHROPOMETRIC INVESTIGATIVE DESCRIPTORS
          </span>
        </div>

        <ul className="space-y-2 text-xs text-slate-300">
          {investigative_descriptors && investigative_descriptors.map((desc, idx) => (
            <li key={idx} className="bg-slate-950 p-3 rounded border border-slate-800 flex items-start gap-3">
              <span className="w-2 h-2 rounded-full bg-emerald-400 mt-1.5 shrink-0" />
              <span className="leading-relaxed">{desc}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
