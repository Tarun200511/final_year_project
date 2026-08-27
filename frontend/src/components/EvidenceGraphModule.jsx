import React, { useState } from 'react';
import { Network, Upload, RefreshCw, Eye, ArrowRight, Compass, Clock, CheckCircle2 } from 'lucide-react';

export default function EvidenceGraphModule({ graphData, onDetectAndGraph, isLoading }) {
  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      onDetectAndGraph(e.target.files[0]);
    }
  };

  const nodes = graphData?.spatial_graph?.nodes || [];
  const edges = graphData?.spatial_graph?.edges || [];
  const timeline = graphData?.event_reconstruction_timeline || [];

  return (
    <div className="space-y-6">
      {/* Controls & Header */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-amber-950/60 border border-amber-800/60 rounded text-amber-400">
            <Network className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-sm font-bold tracking-wider text-slate-100 uppercase">
              PILLAR 3: OBJECT DETECTION & KINEMATIC EVENT SEQUENCE TIMELINE
            </h2>
            <p className="text-xs text-slate-400 font-mono">
              YOLOv8 Detection • Pairwise Distance Matrix d_ij • Kinematic Trajectory Vectors • Chronological Event Sequence
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <label className="bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 px-3 py-1.5 rounded text-xs font-mono flex items-center gap-2 cursor-pointer transition-colors">
            <Upload className="w-3.5 h-3.5" />
            <span>UPLOAD IMAGE</span>
            <input type="file" accept="image/*" className="hidden" onChange={handleFileChange} />
          </label>

          <button
            onClick={() => onDetectAndGraph(null)}
            disabled={isLoading}
            className="bg-amber-600 hover:bg-amber-500 text-slate-950 font-bold px-3 py-1.5 rounded text-xs font-mono flex items-center gap-2 transition-all cursor-pointer"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
            <span>RECONSTRUCT SCENE</span>
          </button>
        </div>
      </div>

      {/* Chronological Kinematic Event Reconstruction Sequence Timeline */}
      {timeline && timeline.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3 font-mono text-xs">
          <div className="flex items-center justify-between text-amber-400 font-bold uppercase border-b border-slate-800 pb-2">
            <span className="flex items-center gap-2">
              <Clock className="w-4 h-4" /> CHRONOLOGICAL KINEMATIC EVENT RECONSTRUCTION TIMELINE
            </span>
            <span className="text-slate-500">SEQUENTIAL STEPS: {timeline.length}</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-4 gap-3 pt-1">
            {timeline.map((evt, idx) => (
              <div key={idx} className="bg-slate-950 border border-slate-800 p-3 rounded space-y-2 relative grid-tactical">
                <div className="flex justify-between items-center text-sky-400 font-bold">
                  <span className="bg-sky-950 border border-sky-800 px-2 py-0.5 rounded text-[11px]">
                    {evt.step}
                  </span>
                  <span className="text-[10px] text-amber-400">{evt.event_type}</span>
                </div>
                <p className="text-slate-300 text-[11px] leading-relaxed">{evt.description}</p>
                <div className="text-[10px] text-slate-500">TARGET: {evt.node_id}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Workstation Dual View */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left: YOLOv8 Bounding Box Detection Canvas */}
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
          <div className="flex justify-between items-center text-xs font-mono border-b border-slate-800 pb-2">
            <span className="text-amber-400 font-bold flex items-center gap-1.5">
              <Eye className="w-4 h-4" /> YOLOv8 OBJECT DETECTION ANNOTATION
            </span>
            <span className="text-slate-400">
              ITEMS DETECTED: <strong className="text-slate-100">{graphData?.detections_count || 0}</strong>
            </span>
          </div>

          <div className="relative w-full h-[400px] bg-slate-950 border border-slate-800 rounded flex items-center justify-center overflow-hidden grid-tactical">
            {graphData?.annotated_scene_url ? (
              <img
                src={graphData.annotated_scene_url}
                alt="YOLOv8 Detection Overlay"
                className="max-w-full max-h-full object-contain"
              />
            ) : (
              <div className="text-slate-600 text-xs font-mono text-center p-6">
                NO SCENE LOADED. CLICK "RECONSTRUCT SCENE" OR UPLOAD AN IMAGE.
              </div>
            )}
          </div>
        </div>

        {/* Right: Directed Scene Graph Node-Link Network */}
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-3">
          <div className="flex justify-between items-center text-xs font-mono border-b border-slate-800 pb-2">
            <span className="text-sky-400 font-bold flex items-center gap-1.5">
              <Compass className="w-4 h-4" /> DIRECTED SCENE GRAPH (NODES & CATEGORIES)
            </span>
            <span className="text-slate-400">
              NODES: <strong className="text-sky-400">{nodes.length}</strong> | EDGES: <strong className="text-amber-400">{edges.length}</strong>
            </span>
          </div>

          <div className="relative w-full h-[400px] bg-slate-950 border border-slate-800 rounded p-4 overflow-y-auto font-mono text-xs space-y-3">
            {nodes.length > 0 ? (
              <div className="space-y-3">
                <div className="text-slate-400 font-bold text-[11px] uppercase tracking-wider">
                  DETECTED ENTITIES BY CATEGORY
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {nodes.map((n) => (
                    <div key={n.id} className="bg-slate-900 border border-slate-800 p-2.5 rounded space-y-1">
                      <div className="flex justify-between items-center text-sky-300 font-bold">
                        <span>{n.id}</span>
                        <span className="text-[10px] text-amber-400 bg-amber-950 border border-amber-800/60 px-1.5 py-0.5 rounded">
                          {n.category || 'OTHER'}
                        </span>
                      </div>
                      <div className="text-slate-200">{n.label}</div>
                      <div className="text-[10px] text-slate-500">
                        3D POS: [{n.coordinates_3d_mm.map(v => v.toFixed(1)).join(', ')}] mm
                      </div>
                    </div>
                  ))}
                </div>

                <div className="text-slate-400 font-bold text-[11px] uppercase tracking-wider pt-2">
                  KINEMATIC SPATIAL EDGES & VECTORS
                </div>
                <div className="space-y-2">
                  {edges.map((e, idx) => (
                    <div key={idx} className="bg-slate-900 border border-slate-800 p-2 rounded flex flex-wrap justify-between items-center text-slate-300 text-[11px]">
                      <div className="flex items-center gap-1.5">
                        <span className="text-sky-400 font-bold">{e.source}</span>
                        <ArrowRight className="w-3 h-3 text-slate-500" />
                        <span className="text-sky-400 font-bold">{e.target}</span>
                      </div>
                      <div className="text-amber-400 font-bold">
                        {e.distance_mm.toFixed(1)} mm
                      </div>
                      <div className="text-slate-500 text-[10px]">
                        REL: {e.relation}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="text-slate-600 text-xs font-mono text-center pt-24">
                GRAPH NODES WILL BE POPULATED ON CASE EXECUTION.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
