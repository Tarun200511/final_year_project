import React from 'react';
import { Target, Zap, ShieldAlert, Compass, Flame } from 'lucide-react';

export default function BallisticsModule({ ballisticsData }) {
  if (!ballisticsData) {
    return (
      <div className="bg-slate-900 border border-slate-800 p-8 rounded-lg text-center text-slate-500 font-mono text-xs">
        LOADING 3D BALLISTICS FLIGHT & CASING DISPERSAL TRAJECTORY DATA...
      </div>
    );
  }

  const {
    calibre,
    flight_distance_m,
    muzzle_velocity_ms,
    terminal_velocity_ms,
    initial_kinetic_energy_j,
    terminal_kinetic_energy_j,
    entry_angle_deg,
    azimuth_deg,
    casing_ejection_zone
  } = ballisticsData;

  return (
    <div className="space-y-6 font-mono">
      {/* Top Banner */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-amber-950/60 border border-amber-800/60 rounded text-amber-400">
            <Target className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-sm font-bold tracking-wider text-slate-100 uppercase">
              PILLAR 5: 3D BALLISTICS TRAJECTORY & SHELL CASING EJECTION ENGINE
            </h2>
            <p className="text-xs text-slate-400">
              Drag Modeling (F_d = 0.5 * rho * v^2 * A * C_d) • Velocity Decay • Gaussian Dispersal Ellipse
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3 text-xs">
          <span className="bg-amber-950 text-amber-400 border border-amber-800 px-3 py-1 rounded font-bold">
            CALIBRE: {calibre}
          </span>
          <span className="bg-emerald-950 text-emerald-400 border border-emerald-800 px-3 py-1 rounded font-bold">
            MUZZLE VELOCITY: {muzzle_velocity_ms} M/S
          </span>
        </div>
      </div>

      {/* Metrics Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 text-xs">
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-1">
          <span className="text-slate-500 block flex items-center gap-1.5">
            <Zap className="w-3.5 h-3.5 text-amber-400" /> FLIGHT DISTANCE:
          </span>
          <strong className="text-xl font-bold text-amber-400 block">{flight_distance_m} m</strong>
          <span className="text-[10px] text-slate-400">Measured 3D projectile vector</span>
        </div>

        <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-1">
          <span className="text-slate-500 block flex items-center gap-1.5">
            <Flame className="w-3.5 h-3.5 text-red-400" /> KINETIC ENERGY LOSS:
          </span>
          <strong className="text-xl font-bold text-red-400 block">
            {initial_kinetic_energy_j} J → {terminal_kinetic_energy_j} J
          </strong>
          <span className="text-[10px] text-slate-400">Terminal velocity: {terminal_velocity_ms} m/s</span>
        </div>

        <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-1">
          <span className="text-slate-500 block flex items-center gap-1.5">
            <Compass className="w-3.5 h-3.5 text-sky-400" /> ENTRY ANGLE & AZIMUTH:
          </span>
          <strong className="text-xl font-bold text-sky-400 block">
            {entry_angle_deg}° Pitch / {azimuth_deg}° Azimuth
          </strong>
          <span className="text-[10px] text-slate-400">Spherical vector projection</span>
        </div>

        <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-1">
          <span className="text-slate-500 block flex items-center gap-1.5">
            <ShieldAlert className="w-3.5 h-3.5 text-emerald-400" /> CASING EJECTION ZONE:
          </span>
          <strong className="text-sm font-bold text-emerald-400 block">
            {casing_ejection_zone?.ellipse_semi_major_mm}mm × {casing_ejection_zone?.ellipse_semi_minor_mm}mm
          </strong>
          <span className="text-[10px] text-slate-400">92% Gaussian confidence ellipse</span>
        </div>
      </div>

      {/* Dispersal & Trajectory Details */}
      {casing_ejection_zone && (
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
          <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 text-slate-200 font-bold uppercase">
            <span>PREDICTED SHELL CASING DISPERSAL BOUNDARY</span>
            <span className="text-amber-400 font-normal">{casing_ejection_zone.description}</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            <div className="bg-slate-950 p-3 rounded border border-slate-800">
              <span className="text-slate-500 block">PREDICTED EJECTION CENTER:</span>
              <strong className="text-slate-200">
                X:{casing_ejection_zone.predicted_center_mm[0]}mm, Y:{casing_ejection_zone.predicted_center_mm[1]}mm
              </strong>
            </div>

            <div className="bg-slate-950 p-3 rounded border border-slate-800">
              <span className="text-slate-500 block">ROTATION ANGLE:</span>
              <strong className="text-amber-400">{casing_ejection_zone.ellipse_rotation_deg}° relative to firing axis</strong>
            </div>

            <div className="bg-slate-950 p-3 rounded border border-slate-800">
              <span className="text-slate-500 block">CONFIDENCE ACCURACY:</span>
              <strong className="text-emerald-400">{(casing_ejection_zone.probability_confidence * 100).toFixed(0)}% GAUSSIAN BOUND</strong>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
