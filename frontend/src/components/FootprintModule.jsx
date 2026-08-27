import React, { useState } from 'react';
import { Footprints, Upload, RefreshCw, Sliders, AlertTriangle, Layers, SlidersHorizontal } from 'lucide-react';

export default function FootprintModule({ footprintData, onMatchFootprint, isLoading }) {
  const [clipLimit, setClipLimit] = useState(2.5);
  const [gaborSigma, setGaborSigma] = useState(4.0);
  const [gaborOrientations, setGaborOrientations] = useState(8);
  const [overlayOpacity, setOverlayOpacity] = useState(0.5);

  const handleTune = () => {
    onMatchFootprint(null, {
      clip_limit: clipLimit,
      gabor_sigma: gaborSigma,
      gabor_orientations: gaborOrientations
    });
  };

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-emerald-950/60 border border-emerald-800/60 rounded text-emerald-400">
            <Footprints className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-sm font-bold tracking-wider text-slate-100 uppercase">
              PILLAR 2: LATENT SHOE PRINT DEEP METRIC MATCHING & DEFECT ENGINE
            </h2>
            <p className="text-xs text-slate-400 font-mono">
              Live Filter Tuning • Tread Wear % • Individualizing Defect (CIC) • 512-Dim ResNet L2 Cosine Match
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <label className="bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 px-3 py-1.5 rounded text-xs font-mono flex items-center gap-2 cursor-pointer transition-colors">
            <Upload className="w-3.5 h-3.5" />
            <span>UPLOAD LATENT PRINT</span>
            <input
              type="file"
              accept="image/*"
              className="hidden"
              onChange={(e) => e.target.files?.[0] && onMatchFootprint(e.target.files[0])}
            />
          </label>

          <button
            onClick={() => onMatchFootprint(null)}
            disabled={isLoading}
            className="bg-emerald-600 hover:bg-emerald-500 text-slate-950 font-bold px-3 py-1.5 rounded text-xs font-mono flex items-center gap-2 transition-all cursor-pointer"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
            <span>RUN MATCH</span>
          </button>
        </div>
      </div>

      {/* Interactive Dynamic Gabor & CLAHE Parameter Tuning Control Bar */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg font-mono text-xs space-y-3">
        <div className="flex justify-between items-center text-sky-400 font-bold uppercase border-b border-slate-800 pb-2">
          <span className="flex items-center gap-2">
            <SlidersHorizontal className="w-4 h-4" /> DYNAMIC GABOR & CLAHE TUNING SLIDERS
          </span>
          <button
            onClick={handleTune}
            className="bg-sky-600 hover:bg-sky-500 text-slate-950 font-bold px-3 py-1 rounded text-[11px] cursor-pointer"
          >
            APPLY FILTER PARAMETERS
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-6 pt-1">
          <div className="space-y-1">
            <div className="flex justify-between text-slate-300">
              <span>CLAHE CLIP LIMIT:</span>
              <strong className="text-sky-400">{clipLimit}</strong>
            </div>
            <input
              type="range"
              min="1.0"
              max="5.0"
              step="0.1"
              value={clipLimit}
              onChange={(e) => setClipLimit(parseFloat(e.target.value))}
              className="w-full accent-sky-400 cursor-pointer"
            />
          </div>

          <div className="space-y-1">
            <div className="flex justify-between text-slate-300">
              <span>GABOR SIGMA (SIGMA):</span>
              <strong className="text-emerald-400">{gaborSigma}</strong>
            </div>
            <input
              type="range"
              min="1.0"
              max="10.0"
              step="0.5"
              value={gaborSigma}
              onChange={(e) => setGaborSigma(parseFloat(e.target.value))}
              className="w-full accent-emerald-400 cursor-pointer"
            />
          </div>

          <div className="space-y-1">
            <div className="flex justify-between text-slate-300">
              <span>GABOR ORIENTATIONS:</span>
              <strong className="text-amber-400">{gaborOrientations} ANGLES</strong>
            </div>
            <input
              type="range"
              min="4"
              max="16"
              step="2"
              value={gaborOrientations}
              onChange={(e) => setGaborOrientations(parseInt(e.target.value))}
              className="w-full accent-amber-400 cursor-pointer"
            />
          </div>
        </div>
      </div>

      {/* Tread Wear Degradation & Individualizing Defects (CIC) Banner */}
      {footprintData?.tread_wear_and_defects && (
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg grid grid-cols-1 md:grid-cols-3 gap-4 font-mono text-xs">
          <div className="space-y-1">
            <span className="text-slate-500">TREAD WEAR DEGRADATION:</span>
            <div className="text-base font-bold text-amber-400">
              {footprintData.tread_wear_and_defects.wear_degradation_percent || 46.1}% LUG WEAR
            </div>
          </div>

          <div className="space-y-1">
            <span className="text-slate-500">INDIVIDUALIZING DEFECTS (CIC):</span>
            <div className="text-base font-bold text-red-400">
              {footprintData.tread_wear_and_defects.defects_count || 0} UNIQUE CUTS / VOIDS
            </div>
          </div>

          <div className="space-y-1">
            <span className="text-slate-500">TUNING PARAMETERS IN USE:</span>
            <div className="text-xs font-bold text-sky-400">
              CLAHE={clipLimit} | SIGMA={gaborSigma} | ANGLES={gaborOrientations}
            </div>
          </div>
        </div>
      )}

      {/* Quad-Pane Visualizer */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        {/* Pane 1: CLAHE Contrast Enhanced */}
        <div className="bg-slate-900 border border-slate-800 p-3 rounded-lg space-y-2">
          <div className="text-xs font-mono text-slate-300 font-bold border-b border-slate-800 pb-1">
            1. CLAHE ENHANCEMENT
          </div>
          <div className="h-56 bg-slate-950 border border-slate-800 rounded flex items-center justify-center overflow-hidden grid-tactical">
            {footprintData?.clahe_url || footprintData?.clahe_enhanced_url ? (
              <img
                src={footprintData.clahe_url || footprintData.clahe_enhanced_url}
                alt="CLAHE Enhanced Print"
                className="max-w-full max-h-full object-contain"
              />
            ) : (
              <div className="text-slate-600 text-xs font-mono">NO IMAGE</div>
            )}
          </div>
        </div>

        {/* Pane 2: Gabor Filter Response */}
        <div className="bg-slate-900 border border-slate-800 p-3 rounded-lg space-y-2">
          <div className="text-xs font-mono text-sky-400 font-bold border-b border-slate-800 pb-1">
            2. GABOR RESPONSE
          </div>
          <div className="h-56 bg-slate-950 border border-slate-800 rounded flex items-center justify-center overflow-hidden grid-tactical">
            {footprintData?.gabor_url || footprintData?.gabor_enhanced_url ? (
              <img
                src={footprintData.gabor_url || footprintData.gabor_enhanced_url}
                alt="Gabor Filter Map"
                className="max-w-full max-h-full object-contain"
              />
            ) : (
              <div className="text-slate-600 text-xs font-mono">NO IMAGE</div>
            )}
          </div>
        </div>

        {/* Pane 3: Defect & Wear Annotation (CIC) */}
        <div className="bg-slate-900 border border-slate-800 p-3 rounded-lg space-y-2">
          <div className="text-xs font-mono text-red-400 font-bold border-b border-slate-800 pb-1">
            3. INDIVIDUAL DEFECTS (CIC)
          </div>
          <div className="h-56 bg-slate-950 border border-slate-800 rounded flex items-center justify-center overflow-hidden grid-tactical">
            {footprintData?.defects_url || footprintData?.defects_annotated_url ? (
              <img
                src={footprintData.defects_url || footprintData.defects_annotated_url}
                alt="Individualizing Defects (CIC)"
                className="max-w-full max-h-full object-contain"
              />
            ) : (
              <div className="text-slate-600 text-xs font-mono">NO DEFECTS</div>
            )}
          </div>
        </div>

        {/* Pane 4: Keypoint Alignment */}
        <div className="bg-slate-900 border border-slate-800 p-3 rounded-lg space-y-2">
          <div className="text-xs font-mono text-emerald-400 font-bold border-b border-slate-800 pb-1">
            4. KEYPOINT ALIGNMENT
          </div>
          <div className="h-56 bg-slate-950 border border-slate-800 rounded flex items-center justify-center overflow-hidden grid-tactical">
            {footprintData?.keypoint_alignment_url ? (
              <img
                src={footprintData.keypoint_alignment_url}
                alt="Keypoint Feature Alignment"
                className="max-w-full max-h-full object-contain"
              />
            ) : (
              <div className="text-slate-600 text-xs font-mono">NO ALIGNMENT</div>
            )}
          </div>
        </div>
      </div>

      {/* Candidate Reference Tread Matches Table */}
      {footprintData?.all_matches && footprintData.all_matches.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 space-y-3">
          <div className="flex justify-between items-center text-xs font-mono border-b border-slate-800 pb-2">
            <span className="text-slate-200 font-bold uppercase tracking-wider">
              CANDIDATE REFERENCE TREAD MATCHES (512-DIM COSINE VECTOR SIMILARITY)
            </span>
            <span className="text-slate-400">
              VECTOR DIM: <strong className="text-sky-400">512</strong>
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse table-dense">
              <thead>
                <tr>
                  <th>RANK</th>
                  <th>SHOE ID</th>
                  <th>BRAND & MODEL</th>
                  <th>TREAD PATTERN TYPE</th>
                  <th>COSINE SIMILARITY</th>
                  <th>EUCLIDEAN DIST</th>
                  <th>MATCH GRADE</th>
                </tr>
              </thead>
              <tbody>
                {footprintData.all_matches.map((m, idx) => (
                  <tr key={m.shoe_id} className={idx === 0 ? 'bg-emerald-950/30' : ''}>
                    <td className="font-bold text-slate-400">#{idx + 1}</td>
                    <td className="text-sky-400 font-bold">{m.shoe_id}</td>
                    <td className="text-slate-100 font-bold">{m.brand} - {m.model}</td>
                    <td>{m.tread_pattern_type}</td>
                    <td className="text-emerald-400 font-bold text-base">{m.similarity_score.toFixed(2)}%</td>
                    <td>{m.euclidean_distance.toFixed(4)}</td>
                    <td>
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        m.confidence_grade === 'HIGH_MATCH'
                          ? 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                          : 'bg-slate-800 text-slate-400'
                      }`}>
                        {m.confidence_grade}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
