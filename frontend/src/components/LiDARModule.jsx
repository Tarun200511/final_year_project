import React, { useState } from 'react';
import { Radio, Layers, Play, CheckCircle2, Cpu, Shield, Zap } from 'lucide-react';

export default function LiDARModule({ lidarData, onRunLidarScan }) {
  const [numPoints, setNumPoints] = useState(5000);
  const [isScanning, setIsScanning] = useState(false);

  const handleScanTrigger = () => {
    setIsScanning(true);
    onRunLidarScan(numPoints);
    setTimeout(() => setIsScanning(false), 1200);
  };

  return (
    <div className="space-y-6 font-mono">
      {/* Header Banner */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-cyan-950/60 border border-cyan-800/60 rounded text-cyan-400">
            <Radio className="w-5 h-5 animate-pulse" />
          </div>
          <div>
            <h2 className="text-sm font-bold tracking-wider text-slate-100 uppercase">
              PILLAR 7: LiDAR 3D POINT CLOUD SCENE SCANNER & DEPTH MESH
            </h2>
            <p className="text-xs text-slate-400">
              Dual-Axis Solid State Laser • Sub-Millimeter Spatial Node Density • Surface Reflectivity Index
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleScanTrigger}
            disabled={isScanning}
            className="bg-cyan-600 hover:bg-cyan-500 disabled:bg-slate-800 text-slate-950 font-bold px-4 py-2 rounded text-xs flex items-center gap-2 transition-all cursor-pointer uppercase shadow-[0_0_15px_rgba(6,182,212,0.3)]"
          >
            <Play className="w-3.5 h-3.5 fill-current" />
            <span>{isScanning ? 'SCANNING 3D ROOM...' : 'EXECUTE LiDAR SCAN'}</span>
          </button>
        </div>
      </div>

      {/* Control Slider & System Stats */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg grid grid-cols-1 md:grid-cols-3 gap-6 text-xs">
        <div className="space-y-2">
          <label className="text-slate-400 flex justify-between">
            <span>POINT CLOUD DENSITY:</span>
            <strong className="text-cyan-400">{numPoints} NODES</strong>
          </label>
          <input
            type="range"
            min="1000"
            max="10000"
            step="500"
            value={numPoints}
            onChange={(e) => setNumPoints(Number(e.target.value))}
            className="w-full accent-cyan-400 cursor-pointer"
          />
        </div>

        <div className="space-y-1">
          <span className="text-slate-500">SENSOR WAVELENGTH:</span>
          <div className="text-sm font-bold text-slate-100">905 nm NIR Laser</div>
          <span className="text-[10px] text-slate-400">Dual-axis galvanometer scanner</span>
        </div>

        <div className="space-y-1">
          <span className="text-slate-500">SPATIAL RESOLUTION:</span>
          <div className="text-sm font-bold text-emerald-400">±0.45 mm Accuracy</div>
          <span className="text-[10px] text-slate-400">Calibrated against crime scene datum</span>
        </div>
      </div>

      {/* Point Cloud Classifications & Table */}
      {lidarData && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 text-xs">
            <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg">
              <span className="text-slate-500 block">TOTAL POINT NODES:</span>
              <strong className="text-2xl font-bold text-cyan-400">{lidarData.total_lidar_points}</strong>
            </div>

            <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg">
              <span className="text-slate-500 block">FLOOR SURFACE POINTS:</span>
              <strong className="text-2xl font-bold text-sky-400">{lidarData.summary?.floor_points}</strong>
            </div>

            <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg">
              <span className="text-slate-500 block">SOFA FURNITURE POINTS:</span>
              <strong className="text-2xl font-bold text-amber-400">{lidarData.summary?.sofa_points}</strong>
            </div>

            <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg">
              <span className="text-slate-500 block">SPATTER ORIGIN POINTS:</span>
              <strong className="text-2xl font-bold text-red-400">{lidarData.summary?.spatter_points}</strong>
            </div>
          </div>

          <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
            <div className="flex justify-between items-center text-xs border-b border-slate-800 pb-2 text-slate-200 font-bold uppercase">
              <span className="flex items-center gap-2">
                <Layers className="w-4 h-4 text-cyan-400" /> LiDAR POINT CLOUD SAMPLE NODES (SUBSET)
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse table-dense text-xs">
                <thead>
                  <tr>
                    <th>NODE #</th>
                    <th>X (MM)</th>
                    <th>Y (MM)</th>
                    <th>Z (MM)</th>
                    <th>CLASSIFICATION MESH</th>
                    <th>REFLECTIVITY INDEX</th>
                  </tr>
                </thead>
                <tbody>
                  {lidarData.point_cloud_nodes && lidarData.point_cloud_nodes.slice(0, 8).map((pt, idx) => (
                    <tr key={idx}>
                      <td className="text-cyan-400 font-bold">NODE-{String(idx + 1).padStart(4, '0')}</td>
                      <td>{pt.x}</td>
                      <td>{pt.y}</td>
                      <td>{pt.z}</td>
                      <td><span className="bg-slate-950 px-2 py-0.5 rounded border border-slate-800 text-slate-300">{pt.classification}</span></td>
                      <td className="text-emerald-400 font-bold">{pt.reflectivity}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
