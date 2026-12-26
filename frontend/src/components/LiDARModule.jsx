import React, { useState } from 'react';
import { Radio, Layers, Play, Loader2, Upload } from 'lucide-react';
import StatusBadge from './StatusBadge';

export default function LiDARModule({ lidarData, onRunLidarScan }) {
  const [numPoints, setNumPoints] = useState(5000);
  const [voxelSize, setVoxelSize] = useState(25);
  const [chunkSize] = useState(400);
  const [chunkIndex, setChunkIndex] = useState(0);
  const [cloudFile, setCloudFile] = useState(null);
  const [isScanning, setIsScanning] = useState(false);
  const [scanError, setScanError] = useState(null);

  const runScan = async (nextChunk = 0) => {
    setIsScanning(true);
    setScanError(null);
    setChunkIndex(nextChunk);
    try {
      await onRunLidarScan(numPoints, {
        voxel_size_mm: voxelSize,
        chunk_size: chunkSize,
        chunk_index: nextChunk,
        file: cloudFile,
      });
    } catch (err) {
      setScanError(err.message);
    } finally {
      setIsScanning(false);
    }
  };

  const chunkMeta = lidarData?.chunk;
  const isUploaded = lidarData?.provenance === 'USER_UPLOAD';

  return (
    <div className="space-y-4 font-mono">
      <div className="fx-panel p-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <Radio className="w-4 h-4 text-zinc-300" />
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-xs font-bold tracking-wider text-zinc-100 uppercase">
                PILLAR 7 — 3D LiDAR POINT CLOUD
              </h2>
              <StatusBadge
                status={isUploaded ? 'VERIFIED' : 'SIMULATED'}
                label={isUploaded ? `UPLOADED ${String(lidarData?.source_format || '').toUpperCase()}` : 'SYNTHETIC CLOUD'}
              />
            </div>
            <p className="text-[11px] text-zinc-400">
              ASCII PLY/PCD ingest, deterministic voxel downsampling, and chunked streaming
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => runScan(0)}
          disabled={isScanning}
          className="px-3 py-1.5 bg-zinc-200 hover:bg-white disabled:bg-zinc-800 disabled:text-zinc-500 text-zinc-950 font-bold rounded-sm text-[10px] flex items-center gap-1.5 cursor-pointer uppercase"
        >
          {isScanning ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3 h-3 fill-current" />}
          <span>{isScanning ? 'PROCESSING...' : 'RUN SCAN'}</span>
        </button>
      </div>

      {scanError && (
        <div className="border border-red-800/70 bg-red-950/30 p-2.5 text-[11px] text-red-300 rounded-sm">
          ERROR: {scanError}
        </div>
      )}

      <div className="fx-panel p-3.5 grid grid-cols-1 md:grid-cols-3 gap-4 text-[11px]">
        <div className="space-y-1.5">
          <label className="text-zinc-400 flex justify-between tabular-nums">
            <span>SYNTHETIC NODE COUNT:</span>
            <strong className="text-zinc-100">{numPoints}</strong>
          </label>
          <input
            type="range"
            min="1000"
            max="10000"
            step="500"
            value={numPoints}
            onChange={(e) => setNumPoints(Number(e.target.value))}
            className="w-full accent-zinc-200 cursor-pointer"
          />
        </div>
        <div className="space-y-1.5">
          <label className="text-zinc-400 flex justify-between tabular-nums">
            <span>VOXEL DOWNSAMPLE:</span>
            <strong className="text-zinc-100">{voxelSize === 0 ? 'OFF' : `${voxelSize} mm`}</strong>
          </label>
          <input
            type="range"
            min="0"
            max="100"
            step="5"
            value={voxelSize}
            onChange={(e) => setVoxelSize(Number(e.target.value))}
            className="w-full accent-zinc-200 cursor-pointer"
          />
        </div>
        <div className="space-y-1.5">
          <span className="text-[9px] text-zinc-500 uppercase block">OPTIONAL ASCII PLY/PCD</span>
          <label className="fx-inset px-2.5 py-1.5 text-[10px] text-zinc-300 cursor-pointer hover:border-zinc-500 flex items-center gap-1.5 truncate">
            <Upload className="w-3 h-3 shrink-0" />
            <span className="truncate">{cloudFile ? cloudFile.name : 'Use synthetic fallback'}</span>
            <input
              type="file"
              accept=".ply,.pcd"
              onChange={(e) => setCloudFile(e.target.files?.[0] || null)}
              className="hidden"
            />
          </label>
        </div>
      </div>

      {!lidarData && !isScanning && (
        <div className="fx-inset p-6 text-center text-[11px] text-zinc-500">
          No point cloud loaded. Trigger RUN SCAN or upload an ASCII .ply / .pcd file.
        </div>
      )}

      {lidarData && (
        <div className="space-y-3">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-[11px] tabular-nums">
            <div className="fx-panel p-3">
              <span className="text-[9px] text-zinc-500 block uppercase">RAW / DOWNSAMPLED</span>
              <strong className="text-sm font-bold text-zinc-100">
                {lidarData.raw_point_count ?? lidarData.total_lidar_points} / {lidarData.downsampled_point_count ?? lidarData.total_lidar_points}
              </strong>
            </div>
            <div className="fx-panel p-3">
              <span className="text-[9px] text-zinc-500 block uppercase">CHUNK STREAM</span>
              <strong className="text-sm font-bold text-zinc-200">
                {chunkMeta ? `${chunkMeta.chunk_index + 1} / ${chunkMeta.total_chunks}` : '1 / 1'}
              </strong>
            </div>
            <div className="fx-panel p-3">
              <span className="text-[9px] text-zinc-500 block uppercase">VOXEL SIZE</span>
              <strong className="text-sm font-bold text-zinc-200">
                {lidarData.voxel_size_mm ? `${lidarData.voxel_size_mm} mm` : 'RAW'}
              </strong>
            </div>
            <div className="fx-panel p-3">
              <span className="text-[9px] text-zinc-500 block uppercase">LATENCY</span>
              <strong className="text-sm font-bold text-zinc-200">
                {lidarData.telemetry ? `${lidarData.telemetry.compute_ms} ms` : '—'}
              </strong>
            </div>
          </div>

          {chunkMeta && chunkMeta.total_chunks > 1 && (
            <div className="flex items-center gap-2 text-[10px] tabular-nums">
              <button
                type="button"
                disabled={chunkIndex <= 0 || isScanning}
                onClick={() => runScan(chunkIndex - 1)}
                className="px-2.5 py-1 border border-[#323944] text-zinc-300 disabled:text-zinc-600 rounded-sm cursor-pointer"
              >
                PREV CHUNK
              </button>
              <span className="text-zinc-400">
                Chunk {chunkMeta.chunk_index + 1} of {chunkMeta.total_chunks} ({lidarData.point_cloud_nodes?.length || 0} nodes shown)
              </span>
              <button
                type="button"
                disabled={!chunkMeta.has_more || isScanning}
                onClick={() => runScan(chunkIndex + 1)}
                className="px-2.5 py-1 border border-[#323944] text-zinc-300 disabled:text-zinc-600 rounded-sm cursor-pointer"
              >
                NEXT CHUNK
              </button>
            </div>
          )}

          <div className="fx-panel p-4 space-y-2">
            <div className="fx-section-header flex items-center gap-1.5">
              <Layers className="w-3.5 h-3.5" /> SAMPLE NODES (FIRST 8 IN CHUNK)
            </div>
            <div className="overflow-x-auto">
              <table className="table-dense">
                <thead>
                  <tr>
                    <th>Node</th>
                    <th>X (mm)</th>
                    <th>Y (mm)</th>
                    <th>Z (mm)</th>
                    <th>Class</th>
                    <th>Reflectivity</th>
                  </tr>
                </thead>
                <tbody>
                  {lidarData.point_cloud_nodes?.slice(0, 8).map((pt, idx) => (
                    <tr key={idx}>
                      <td className="text-zinc-100 font-bold">NODE-{String(idx + 1).padStart(4, '0')}</td>
                      <td>{pt.x}</td>
                      <td>{pt.y}</td>
                      <td>{pt.z}</td>
                      <td className="text-zinc-400">{pt.classification}</td>
                      <td>{pt.reflectivity}</td>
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
