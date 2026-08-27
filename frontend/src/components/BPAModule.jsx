import React, { useState } from 'react';
import { Crosshair, Play, Eye, Droplet, Activity, Layers } from 'lucide-react';
import ThreeScene3D from './ThreeScene3D';

export default function BPAModule({ bpaData, onAnalyzeBPA, isLoading }) {
  const [surfaceType, setSurfaceType] = useState('vertical_wall');
  const [selectedDroplet, setSelectedDroplet] = useState(null);

  const handleRunAnalysis = () => {
    onAnalyzeBPA(null, surfaceType);
  };

  return (
    <div className="space-y-6 font-mono">
      {/* Top Banner */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-red-950/60 border border-red-800/60 rounded text-red-400">
            <Crosshair className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-sm font-bold tracking-wider text-slate-100 uppercase">
              PILLAR 1: PHYSICS-INFORMED 3D BLOODSTAIN PATTERN ANALYSIS (BPA)
            </h2>
            <p className="text-xs text-slate-400">
              Droplet Impact Angle (alpha = arcsin(W/L)) • Fluid Dynamics (V = (pi/6)*W^2*L) • 3D Least-Squares Area of Origin
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <select
            value={surfaceType}
            onChange={(e) => setSurfaceType(e.target.value)}
            className="bg-slate-950 border border-slate-800 text-slate-200 rounded px-3 py-1.5 text-xs focus:outline-none focus:border-red-500 cursor-pointer"
          >
            <option value="vertical_wall">VERTICAL WALL SURFACE</option>
            <option value="horizontal_floor">HORIZONTAL FLOOR SURFACE</option>
          </select>

          <button
            onClick={handleRunAnalysis}
            disabled={isLoading}
            className="bg-red-600 hover:bg-red-500 text-slate-950 font-bold px-4 py-1.5 rounded text-xs flex items-center gap-2 transition-all cursor-pointer shadow-[0_0_12px_rgba(239,68,68,0.3)] uppercase"
          >
            <Play className="w-3.5 h-3.5 fill-current" />
            <span>{isLoading ? 'ANALYZING...' : 'RUN ANALYZER'}</span>
          </button>
        </div>
      </div>

      {/* Main Dual Grid: 2D Droplet Annotations vs 3D Room Orbit Canvas */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left: 2D Droplet Annotation Canvas Viewer */}
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
          <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 text-slate-200 font-bold uppercase">
            <span className="flex items-center gap-2">
              <Eye className="w-4 h-4 text-red-400" /> 2D DROPLET GEOMETRY ANNOTATION CANVAS
            </span>
            <span className="text-sky-400 font-normal">
              DROPLETS DETECTED: {bpaData?.droplet_count || bpaData?.droplets?.length || 0}
            </span>
          </div>

          <div className="relative w-full h-[420px] bg-slate-950 border border-slate-800 rounded flex items-center justify-center overflow-hidden">
            {bpaData?.annotated_image_url ? (
              <img
                src={bpaData.annotated_image_url}
                alt="2D Bloodstain Droplet Annotation"
                className="max-w-full max-h-full object-contain"
              />
            ) : (
              <div className="text-slate-600 text-xs font-mono">
                NO SPATTER IMAGE LOADED. CLICK 'RUN ANALYZER'.
              </div>
            )}
          </div>
        </div>

        {/* Right: 3D Crime Scene Room & Orbit Canvas */}
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
          <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 text-slate-200 font-bold uppercase">
            <span className="flex items-center gap-2">
              <Layers className="w-4 h-4 text-cyan-400" /> 3D AREA OF ORIGIN (AO) LEAST-SQUARES BACK-PROJECTION
            </span>
            <span className="text-emerald-400 font-normal">COMPUTED_SUCCESS</span>
          </div>

          <ThreeScene3D bpaData={bpaData} />
        </div>
      </div>

      {/* Fluid Dynamics & Fluid Summary Cards */}
      {bpaData?.fluid_summary && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-1">
            <span className="text-slate-500 block flex items-center gap-1.5">
              <Droplet className="w-3.5 h-3.5 text-red-400" /> TOTAL SPATTER VOLUME:
            </span>
            <strong className="text-xl font-bold text-red-400 block">{bpaData.fluid_summary.total_volume_microliters} μL</strong>
            <span className="text-[10px] text-slate-400">Prolate spheroid integration</span>
          </div>

          <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-1">
            <span className="text-slate-500 block flex items-center gap-1.5">
              <Activity className="w-3.5 h-3.5 text-amber-400" /> MEAN IMPACT VELOCITY:
            </span>
            <strong className="text-xl font-bold text-amber-400 block">{bpaData.fluid_summary.mean_impact_velocity_ms} m/s</strong>
            <span className="text-[10px] text-slate-400">Weber-number impact force</span>
          </div>

          <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-1">
            <span className="text-slate-500 block flex items-center gap-1.5">
              <Crosshair className="w-3.5 h-3.5 text-sky-400" /> MEAN IMPACT ANGLE:
            </span>
            <strong className="text-xl font-bold text-sky-400 block">{bpaData.fluid_summary.mean_impact_angle_deg}°</strong>
            <span className="text-[10px] text-slate-400">arcsin(W/L) spatial mean</span>
          </div>
        </div>
      )}

      {/* Sub-Millimeter Droplet Coordinate Audit Table */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
        <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 text-slate-200 font-bold uppercase">
          <span>SUB-MILLIMETER BLOODSTAIN DROPLET COORDINATE AUDIT TRAIL</span>
          <span className="text-sky-400">{bpaData?.droplets?.length || 0} RECORDS</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse table-dense text-xs">
            <thead>
              <tr>
                <th>DROPLET ID</th>
                <th>2D CANVAS POS (PX)</th>
                <th>MAJOR (PX)</th>
                <th>MINOR (PX)</th>
                <th>IMPACT ANGLE (α)</th>
                <th>TAIL ORIENTATION (θ)</th>
                <th>VOLUME (μL)</th>
                <th>IMPACT VELOCITY (M/S)</th>
                <th>3D SURFACE POS (MM)</th>
              </tr>
            </thead>
            <tbody>
              {bpaData?.droplets && bpaData.droplets.map((d) => (
                <tr
                  key={d.id}
                  onClick={() => setSelectedDroplet(d)}
                  className={`cursor-pointer transition-colors ${selectedDroplet?.id === d.id ? 'bg-red-950/80 text-white' : 'hover:bg-slate-800/60'}`}
                >
                  <td className="text-red-400 font-bold">{d.id}</td>
                  <td>({d.center_2d[0]}, {d.center_2d[1]})</td>
                  <td>{d.major_axis_px}</td>
                  <td>{d.minor_axis_px}</td>
                  <td className="text-amber-400 font-bold">{d.impact_angle_deg}°</td>
                  <td>{d.orientation_angle_deg}°</td>
                  <td className="text-sky-300">{d.droplet_volume_ul}</td>
                  <td className="text-emerald-400 font-bold">{d.estimated_impact_velocity_ms}</td>
                  <td className="text-slate-400 text-[10px]">({d.surface_pos_mm.join(', ')}) mm</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
