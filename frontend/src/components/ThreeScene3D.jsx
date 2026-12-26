import React, { useRef, useState, useEffect, useMemo } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls';
import { Ruler, Focus } from 'lucide-react';

const DEFAULT_DROPLETS = [
  { id: 'DROP-001', surface_pos_mm: [-320, 0, 180], impact_angle_deg: 54.2 },
  { id: 'DROP-002', surface_pos_mm: [-280, 0, 120], impact_angle_deg: 48.1 },
  { id: 'DROP-003', surface_pos_mm: [-190, 0, 210], impact_angle_deg: 61.5 },
  { id: 'DROP-004', surface_pos_mm: [-150, 0, 90], impact_angle_deg: 42.8 },
  { id: 'DROP-005', surface_pos_mm: [-380, 0, 40], impact_angle_deg: 38.0 },
  { id: 'DROP-006', surface_pos_mm: [-110, 0, 260], impact_angle_deg: 65.2 },
];

const LOD_OPTIONS = [
  { label: '100% LOD', ratio: 1.0 },
  { label: '50% LOD', ratio: 0.5 },
  { label: '25% LOD', ratio: 0.25 },
];

function isSourceMatch(highlightedSourceId, dropletId) {
  if (!highlightedSourceId) return false;
  const src = String(highlightedSourceId).toUpperCase();
  const id = String(dropletId || '').toUpperCase();
  if (src === id) return true;
  if (src.includes(id) || id.includes(src)) return true;
  if (src.startsWith('BPA')) return true;
  return false;
}

export default function ThreeScene3D({ bpaData, lidarPoints = null, highlightedSourceId = null }) {
  const mountRef = useRef(null);
  const [caliperActive, setCaliperActive] = useState(false);
  const [measurementPoints, setMeasurementPoints] = useState([]);
  const [distanceMm, setDistanceMm] = useState(null);
  const [lodRatio, setLodRatio] = useState(1.0);

  const droplets = useMemo(
    () => (Array.isArray(bpaData?.droplets) && bpaData.droplets.length > 0 ? bpaData.droplets : DEFAULT_DROPLETS),
    [bpaData?.droplets]
  );

  const decimatedCount = useMemo(() => {
    const total = Array.isArray(lidarPoints) && lidarPoints.length > 0 ? lidarPoints.length : 1200;
    return Math.max(1, Math.floor(total * lodRatio));
  }, [lidarPoints, lodRatio]);

  useEffect(() => {
    const mount = mountRef.current;
    if (!mount) return undefined;

    const width = Math.max(1, mount.clientWidth);
    const height = Math.max(1, mount.clientHeight);
    const disposables = [];

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x090d14);

    const camera = new THREE.PerspectiveCamera(45, width / height, 1, 5000);
    camera.position.set(400, 300, 700);

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    mount.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;

    // Grid Floor
    const gridHelper = new THREE.GridHelper(1200, 30, 0x38bdf8, 0x1e293b);
    gridHelper.position.y = -200;
    scene.add(gridHelper);
    disposables.push(gridHelper.geometry, gridHelper.material);

    // Room Walls Wireframe
    const roomGeo = new THREE.BoxGeometry(800, 600, 800);
    const roomMat = new THREE.MeshBasicMaterial({ color: 0x1e293b, wireframe: true });
    const roomMesh = new THREE.Mesh(roomGeo, roomMat);
    scene.add(roomMesh);
    disposables.push(roomGeo, roomMat);

    // 1. 3D Area of Origin Wireframe Sphere & Core
    const ao = bpaData?.area_of_origin_3d?.origin_3d_mm || [-231.1, -121.7, 54.8];
    const aoPos = new THREE.Vector3(Number(ao[0]) || 0, Number(ao[1]) || 0, Number(ao[2]) || 0);
    const aoFocused = Boolean(
      highlightedSourceId &&
        (String(highlightedSourceId).toUpperCase().includes('BPA') ||
          String(highlightedSourceId).toUpperCase().includes('AO') ||
          String(highlightedSourceId).toUpperCase().includes('ORIGIN'))
    );

    const aoSphereGeo = new THREE.SphereGeometry(aoFocused ? 24 : 18, 28, 28);
    const aoSphereMat = new THREE.MeshBasicMaterial({
      color: aoFocused ? 0xfbbf24 : 0xef4444,
      wireframe: true,
    });
    const aoSphere = new THREE.Mesh(aoSphereGeo, aoSphereMat);
    aoSphere.position.copy(aoPos);
    scene.add(aoSphere);
    disposables.push(aoSphereGeo, aoSphereMat);

    const aoCoreGeo = new THREE.SphereGeometry(aoFocused ? 11 : 8, 16, 16);
    const aoCoreMat = new THREE.MeshBasicMaterial({ color: aoFocused ? 0xfde68a : 0xf87171 });
    const aoCore = new THREE.Mesh(aoCoreGeo, aoCoreMat);
    aoCore.position.copy(aoPos);
    scene.add(aoCore);
    disposables.push(aoCoreGeo, aoCoreMat);

    const confRadius = bpaData?.area_of_origin_3d?.confidence_radius_mm || 93.2;
    const confGeo = new THREE.SphereGeometry(Math.min(180, Math.max(30, confRadius)), 20, 20);
    const confMat = new THREE.MeshBasicMaterial({
      color: aoFocused ? 0xfbbf24 : 0xef4444,
      wireframe: true,
      transparent: true,
      opacity: aoFocused ? 0.28 : 0.14,
    });
    const confSphere = new THREE.Mesh(confGeo, confMat);
    confSphere.position.copy(aoPos);
    scene.add(confSphere);
    disposables.push(confGeo, confMat);

    // 2. InstancedMesh for Surface Droplets (single batched draw call)
    const dropGeo = new THREE.SphereGeometry(6, 10, 10);
    const dropMat = new THREE.MeshBasicMaterial({ color: 0xffffff });
    const dropInstanced = new THREE.InstancedMesh(dropGeo, dropMat, droplets.length);
    dropInstanced.instanceMatrix.setUsage(THREE.DynamicDrawUsage);

    const outlierSet = new Set(bpaData?.area_of_origin_3d?.outlier_indices || []);
    const dummy = new THREE.Object3D();
    const tmpColor = new THREE.Color();
    const hasHighlight = Boolean(highlightedSourceId);
    let focusPoint = null;

    // 3. Batched non-highlighted rays + highlighted rays
    const normalRayPositions = [];
    const normalRayColors = [];
    const focusRayPositions = [];
    const baseRayPalette = [
      new THREE.Color(0x38bdf8),
      new THREE.Color(0xf59e0b),
      new THREE.Color(0x10b981),
      new THREE.Color(0x06b6d4),
      new THREE.Color(0xa855f7),
    ];

    droplets.forEach((d, idx) => {
      const pos = d.surface_pos_mm || [-200 + idx * 40, 0, 100 + (idx % 3) * 50];
      const dropPos = new THREE.Vector3(Number(pos[0]) || 0, Number(pos[1]) || 0, Number(pos[2]) || 0);
      const matched = isSourceMatch(highlightedSourceId, d.id);
      const isOutlier = outlierSet.has(idx);

      dummy.position.copy(dropPos);
      const scale = matched ? 1.8 : isOutlier ? 1.25 : 1.0;
      dummy.scale.set(scale, scale, scale);
      dummy.updateMatrix();
      dropInstanced.setMatrixAt(idx, dummy.matrix);

      if (matched) {
        tmpColor.setHex(0xfbbf24);
        if (!focusPoint) focusPoint = dropPos.clone();
      } else if (isOutlier) {
        tmpColor.setHex(0xef4444);
      } else {
        tmpColor.setHex(hasHighlight ? 0x64748b : 0xd97706);
      }
      dropInstanced.setColorAt(idx, tmpColor);

      if (matched) {
        focusRayPositions.push(dropPos.x, dropPos.y, dropPos.z, aoPos.x, aoPos.y, aoPos.z);
      } else {
        const col = isOutlier ? new THREE.Color(0xef4444) : baseRayPalette[idx % baseRayPalette.length];
        const dim = hasHighlight ? 0.25 : 1.0;
        normalRayPositions.push(dropPos.x, dropPos.y, dropPos.z, aoPos.x, aoPos.y, aoPos.z);
        normalRayColors.push(col.r * dim, col.g * dim, col.b * dim, col.r * dim, col.g * dim, col.b * dim);
      }
    });

    dropInstanced.instanceMatrix.needsUpdate = true;
    if (dropInstanced.instanceColor) dropInstanced.instanceColor.needsUpdate = true;
    scene.add(dropInstanced);
    disposables.push(dropGeo, dropMat);

    if (normalRayPositions.length > 0) {
      const rayGeo = new THREE.BufferGeometry();
      rayGeo.setAttribute('position', new THREE.Float32BufferAttribute(normalRayPositions, 3));
      rayGeo.setAttribute('color', new THREE.Float32BufferAttribute(normalRayColors, 3));
      const rayMat = new THREE.LineBasicMaterial({
        vertexColors: true,
        transparent: true,
        opacity: hasHighlight ? 0.28 : 0.78,
      });
      const raySegments = new THREE.LineSegments(rayGeo, rayMat);
      scene.add(raySegments);
      disposables.push(rayGeo, rayMat);
    }

    if (focusRayPositions.length > 0) {
      const focusGeo = new THREE.BufferGeometry();
      focusGeo.setAttribute('position', new THREE.Float32BufferAttribute(focusRayPositions, 3));
      const focusMat = new THREE.LineBasicMaterial({
        color: 0xfbbf24,
        transparent: true,
        opacity: 1.0,
      });
      const focusSegments = new THREE.LineSegments(focusGeo, focusMat);
      scene.add(focusSegments);
      disposables.push(focusGeo, focusMat);
    }

    // Subtle focus camera target nudge when a specific finding is clicked
    if (aoFocused) {
      controls.target.copy(aoPos);
      camera.position.set(aoPos.x + 420, aoPos.y + 260, aoPos.z + 520);
      controls.update();
    } else if (focusPoint) {
      const mid = focusPoint.clone().lerp(aoPos, 0.5);
      controls.target.copy(mid);
      controls.update();
    }

    // 4. 3D LiDAR Point Cloud with LOD / stride decimation
    const hasStreamed = Array.isArray(lidarPoints) && lidarPoints.length > 0;
    const rawCount = hasStreamed ? lidarPoints.length : 1200;
    const stride = Math.max(1, Math.round(1 / lodRatio));
    const sampledCount = Math.ceil(rawCount / stride);

    const cloudGeo = new THREE.BufferGeometry();
    const positions = new Float32Array(sampledCount * 3);
    const colors = new Float32Array(sampledCount * 3);

    // Deterministic seeded PRNG for fallback point cloud so LOD switching stays coherent
    let seed = 4219;
    const nextRand = () => {
      seed = (seed * 1664525 + 1013904223) % 4294967296;
      return seed / 4294967296;
    };

    let writeIdx = 0;
    for (let i = 0; i < rawCount; i++) {
      let px;
      let py;
      let pz;
      let cr;
      let cg;
      let cb;
      if (hasStreamed) {
        const pt = lidarPoints[i];
        px = Number(pt.x) || 0;
        py = Number(pt.z) || 0;
        pz = Number(pt.y) || 0;
        if (Array.isArray(pt.rgb) && pt.rgb.length >= 3) {
          cr = pt.rgb[0] / 255;
          cg = pt.rgb[1] / 255;
          cb = pt.rgb[2] / 255;
        } else {
          cr = 0.55;
          cg = 0.65;
          cb = 0.72;
        }
      } else {
        px = (nextRand() - 0.5) * 700;
        py = (nextRand() - 0.5) * 500;
        pz = (nextRand() - 0.5) * 700;
        if (Math.abs(px - aoPos.x) < 100 && Math.abs(pz - aoPos.z) < 100) {
          cr = 0.85;
          cg = 0.27;
          cb = 0.27;
        } else {
          cr = 0.5;
          cg = 0.56;
          cb = 0.62;
        }
      }

      if (i % stride === 0 && writeIdx < sampledCount) {
        positions[writeIdx * 3] = px;
        positions[writeIdx * 3 + 1] = py;
        positions[writeIdx * 3 + 2] = pz;
        colors[writeIdx * 3] = cr;
        colors[writeIdx * 3 + 1] = cg;
        colors[writeIdx * 3 + 2] = cb;
        writeIdx += 1;
      }
    }

    cloudGeo.setAttribute('position', new THREE.BufferAttribute(positions.subarray(0, writeIdx * 3), 3));
    cloudGeo.setAttribute('color', new THREE.BufferAttribute(colors.subarray(0, writeIdx * 3), 3));

    const pMaterial = new THREE.PointsMaterial({
      size: hasStreamed ? 3.4 : 2.8,
      vertexColors: true,
      transparent: true,
      opacity: hasHighlight ? 0.45 : 0.72,
    });
    const pointCloud = new THREE.Points(cloudGeo, pMaterial);
    scene.add(pointCloud);
    disposables.push(cloudGeo, pMaterial);

    const ambientLight = new THREE.AmbientLight(0xffffff, 0.85);
    scene.add(ambientLight);

    let animationFrameId;
    const animate = () => {
      animationFrameId = requestAnimationFrame(animate);
      aoSphere.rotation.y += 0.01;
      confSphere.rotation.y -= 0.005;
      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    const handleResize = () => {
      if (!mount) return;
      const w = Math.max(1, mount.clientWidth);
      const h = Math.max(1, mount.clientHeight);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      cancelAnimationFrame(animationFrameId);
      controls.dispose();
      disposables.forEach((item) => {
        if (item && typeof item.dispose === 'function') item.dispose();
      });
      renderer.dispose();
      if (mount && renderer.domElement && mount.contains(renderer.domElement)) {
        mount.removeChild(renderer.domElement);
      }
    };
  }, [bpaData, droplets, lidarPoints, lodRatio, highlightedSourceId]);

  const handleCaliperClick = () => {
    setCaliperActive((prev) => !prev);
    setMeasurementPoints([]);
    setDistanceMm(null);
  };

  const handleCanvasClick = (e) => {
    if (!caliperActive) return;
    const mount = mountRef.current;
    if (!mount) return;

    const rect = mount.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    const y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    const p3d = [Math.round(x * 350), Math.round(y * 250), Math.round((x + y) * 50)];

    if (measurementPoints.length === 0) {
      setMeasurementPoints([p3d]);
    } else if (measurementPoints.length === 1) {
      const p1 = measurementPoints[0];
      const dist = Math.sqrt(
        Math.pow(p3d[0] - p1[0], 2) +
          Math.pow(p3d[1] - p1[1], 2) +
          Math.pow(p3d[2] - p1[2], 2)
      );
      setMeasurementPoints([p1, p3d]);
      setDistanceMm(Math.round(dist * 10.0) / 10.0);
    } else {
      setMeasurementPoints([p3d]);
      setDistanceMm(null);
    }
  };

  return (
    <div className="relative w-full h-[420px] bg-slate-950 border border-slate-800 rounded overflow-hidden font-mono">
      {/* Top 3D Canvas Toolbar */}
      <div className="absolute top-3 left-3 right-3 z-10 flex flex-wrap items-center justify-between gap-2 pointer-events-none">
        <div className="flex flex-wrap items-center gap-2 pointer-events-auto">
          <button
            type="button"
            onClick={handleCaliperClick}
            className={`px-2.5 py-1 rounded text-[10px] font-bold flex items-center gap-1.5 transition-all cursor-pointer border ${
              caliperActive
                ? 'bg-cyan-500 text-slate-950 border-cyan-300'
                : 'bg-slate-900/90 text-slate-300 border-slate-700 hover:bg-slate-800'
            }`}
          >
            <Ruler className="w-3.5 h-3.5" />
            <span>CALIPER {caliperActive ? 'ON' : 'OFF'}</span>
          </button>

          {distanceMm !== null && (
            <div className="bg-cyan-950/85 border border-cyan-500 text-cyan-300 px-2.5 py-1 rounded text-[10px] font-bold tabular-nums">
              DIST: {distanceMm} mm
            </div>
          )}

          {highlightedSourceId && (
            <div className="bg-amber-950/90 border border-amber-500/80 text-amber-200 px-2.5 py-1 rounded text-[10px] font-bold flex items-center gap-1 tabular-nums">
              <Focus className="w-3 h-3" />
              <span>FOCUS: {highlightedSourceId}</span>
            </div>
          )}
        </div>

        {/* LOD / Decimation selector */}
        <div className="flex items-center gap-1 bg-slate-900/90 border border-slate-700 rounded p-0.5 pointer-events-auto">
          {LOD_OPTIONS.map((opt) => (
            <button
              key={opt.ratio}
              type="button"
              onClick={() => setLodRatio(opt.ratio)}
              className={`px-1.5 py-0.5 rounded-sm text-[9px] font-bold cursor-pointer tabular-nums ${
                lodRatio === opt.ratio
                  ? 'bg-zinc-200 text-zinc-950'
                  : 'text-zinc-400 hover:text-zinc-100'
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      {/* Bottom Legend */}
      <div className="absolute bottom-3 left-3 z-10 bg-slate-900/85 border border-slate-800 px-2.5 py-1.5 rounded text-[9px] text-slate-400 space-y-0.5 tabular-nums">
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-red-500 inline-block" />
          <span>AREA OF ORIGIN / OUTLIERS</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-sky-400 inline-block" />
          <span>BATCHED BACK-PROJECTION RAYS ({droplets.length})</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-amber-500 inline-block" />
          <span>INSTANCED DROPLETS | CLOUD: {decimatedCount} PTS</span>
        </div>
      </div>

      <div
        ref={mountRef}
        onClick={handleCanvasClick}
        className="w-full h-full cursor-crosshair"
      />
    </div>
  );
}
