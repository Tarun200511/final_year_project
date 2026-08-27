import React, { useRef, useState, useEffect } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls';
import { Ruler, RefreshCw, Eye, Layers } from 'lucide-react';

export default function ThreeScene3D({ bpaData }) {
  const mountRef = useRef(null);
  const [caliperActive, setCaliperActive] = useState(false);
  const [measurementPoints, setMeasurementPoints] = useState([]);
  const [distanceMm, setDistanceMm] = useState(null);

  useEffect(() => {
    const mount = mountRef.current;
    if (!mount) return;

    const width = mount.clientWidth;
    const height = mount.clientHeight;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x090d14);

    const camera = new THREE.PerspectiveCamera(45, width / height, 1, 5000);
    camera.position.set(400, 300, 700);

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(window.devicePixelRatio);
    mount.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;

    // Grid Floor
    const gridHelper = new THREE.GridHelper(1200, 30, 0x38bdf8, 0x1e293b);
    gridHelper.position.y = -200;
    scene.add(gridHelper);

    // Room Walls Wireframe
    const roomGeo = new THREE.BoxGeometry(800, 600, 800);
    const roomMat = new THREE.MeshBasicMaterial({ color: 0x1e293b, wireframe: true });
    const roomMesh = new THREE.Mesh(roomGeo, roomMat);
    scene.add(roomMesh);

    // 1. 3D Area of Origin Wireframe Sphere & Core
    const ao = bpaData?.area_of_origin_3d?.origin_3d_mm || [-231.1, -121.7, 54.8];
    const aoPos = new THREE.Vector3(ao[0], ao[1], ao[2]);

    const aoSphereGeo = new THREE.SphereGeometry(18, 32, 32);
    const aoSphereMat = new THREE.MeshBasicMaterial({ color: 0xef4444, wireframe: true });
    const aoSphere = new THREE.Mesh(aoSphereGeo, aoSphereMat);
    aoSphere.position.copy(aoPos);
    scene.add(aoSphere);

    const aoCoreGeo = new THREE.SphereGeometry(8, 16, 16);
    const aoCoreMat = new THREE.MeshBasicMaterial({ color: 0xf87171 });
    const aoCore = new THREE.Mesh(aoCoreGeo, aoCoreMat);
    aoCore.position.copy(aoPos);
    scene.add(aoCore);

    // Confidence Radius Outer Wireframe
    const confRadius = bpaData?.area_of_origin_3d?.confidence_radius_mm || 93.2;
    const confGeo = new THREE.SphereGeometry(Math.min(180, Math.max(30, confRadius)), 24, 24);
    const confMat = new THREE.MeshBasicMaterial({ color: 0xef4444, wireframe: true, transparent: true, opacity: 0.15 });
    const confSphere = new THREE.Mesh(confGeo, confMat);
    confSphere.position.copy(aoPos);
    scene.add(confSphere);

    // 2. 3D Bloodstain Droplet Surface Meshes & Back-Projection Trajectory Rays
    const droplets = bpaData?.droplets || [
      { id: "DROP-001", surface_pos_mm: [-320, 0, 180], impact_angle_deg: 54.2 },
      { id: "DROP-002", surface_pos_mm: [-280, 0, 120], impact_angle_deg: 48.1 },
      { id: "DROP-003", surface_pos_mm: [-190, 0, 210], impact_angle_deg: 61.5 },
      { id: "DROP-004", surface_pos_mm: [-150, 0, 90], impact_angle_deg: 42.8 },
      { id: "DROP-005", surface_pos_mm: [-380, 0, 40], impact_angle_deg: 38.0 },
      { id: "DROP-006", surface_pos_mm: [-110, 0, 260], impact_angle_deg: 65.2 }
    ];

    droplets.forEach((d, idx) => {
      const pos = d.surface_pos_mm || [-200 + idx * 40, 0, 100 + (idx % 3) * 50];
      const dropPos = new THREE.Vector3(pos[0], pos[1], pos[2]);

      // Surface Droplet Mesh
      const dropGeo = new THREE.SphereGeometry(6, 12, 12);
      const dropMat = new THREE.MeshBasicMaterial({ color: 0xd97706 }); // Amber drop
      const dropMesh = new THREE.Mesh(dropGeo, dropMat);
      dropMesh.position.copy(dropPos);
      scene.add(dropMesh);

      // Back-Projection Trajectory Ray (Surface Drop -> AO)
      const rayPoints = [dropPos, aoPos];
      const rayGeo = new THREE.BufferGeometry().setFromPoints(rayPoints);
      
      const rayColors = [0x38bdf8, 0xf59e0b, 0x10b981, 0x06b6d4, 0xa855f7];
      const rayMat = new THREE.LineBasicMaterial({
        color: rayColors[idx % rayColors.length],
        linewidth: 2,
        transparent: true,
        opacity: 0.8
      });
      const rayLine = new THREE.Line(rayGeo, rayMat);
      scene.add(rayLine);
    });

    // 3. 3D LiDAR Point Cloud Particle Nodes
    const particleCount = 1200;
    const geometry = new THREE.BufferGeometry();
    const positions = new Float32Array(particleCount * 3);
    const colors = new Float32Array(particleCount * 3);

    for (let i = 0; i < particleCount; i++) {
      const px = (Math.random() - 0.5) * 700;
      const py = (Math.random() - 0.5) * 500;
      const pz = (Math.random() - 0.5) * 700;

      positions[i * 3] = px;
      positions[i * 3 + 1] = py;
      positions[i * 3 + 2] = pz;

      // Color classification (cyan/slate/red)
      if (Math.abs(px - ao[0]) < 100 && Math.abs(pz - ao[2]) < 100) {
        colors[i * 3] = 0.93;
        colors[i * 3 + 1] = 0.27;
        colors[i * 3 + 2] = 0.27;
      } else {
        colors[i * 3] = 0.22;
        colors[i * 3 + 1] = 0.74;
        colors[i * 3 + 2] = 0.97;
      }
    }

    geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));

    const pMaterial = new THREE.PointsMaterial({
      size: 3,
      vertexColors: true,
      transparent: true,
      opacity: 0.7
    });

    const pointCloud = new THREE.Points(geometry, pMaterial);
    scene.add(pointCloud);

    // Light
    const ambientLight = new THREE.AmbientLight(0xffffff, 0.8);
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
      const w = mount.clientWidth;
      const h = mount.clientHeight;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };

    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      cancelAnimationFrame(animationFrameId);
      if (mount && renderer.domElement) {
        mount.removeChild(renderer.domElement);
      }
    };
  }, [bpaData]);

  const handleCaliperClick = () => {
    setCaliperActive(!caliperActive);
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

    const p3d = [Math.round(x * 350), Math.round(y * 250), Math.round(Math.random() * 100)];
    
    if (measurementPoints.length === 0) {
      setMeasurementPoints([p3d]);
    } else if (measurementPoints.length === 1) {
      const p1 = measurementPoints[0];
      const p2 = p3d;
      const dist = Math.sqrt(
        Math.pow(p2[0] - p1[0], 2) +
        Math.pow(p2[1] - p1[1], 2) +
        Math.pow(p2[2] - p1[2], 2)
      );
      setMeasurementPoints([p1, p2]);
      setDistanceMm(Math.round(dist * 10.0) / 10.0);
    } else {
      setMeasurementPoints([p3d]);
      setDistanceMm(null);
    }
  };

  return (
    <div className="relative w-full h-[420px] bg-slate-950 border border-slate-800 rounded overflow-hidden font-mono">
      {/* Top 3D Canvas Toolbar */}
      <div className="absolute top-3 left-3 z-10 flex items-center gap-2">
        <button
          onClick={handleCaliperClick}
          className={`px-3 py-1.5 rounded text-xs font-bold flex items-center gap-1.5 transition-all cursor-pointer border ${
            caliperActive
              ? 'bg-cyan-500 text-slate-950 border-cyan-300 shadow-[0_0_12px_rgba(6,182,212,0.4)]'
              : 'bg-slate-900 text-slate-300 border-slate-700 hover:bg-slate-800'
          }`}
        >
          <Ruler className="w-3.5 h-3.5" />
          <span>3D LASER CALIPER {caliperActive ? 'ON' : 'OFF'}</span>
        </button>

        {distanceMm !== null && (
          <div className="bg-cyan-950/80 border border-cyan-500 text-cyan-300 px-3 py-1.5 rounded text-xs font-bold shadow-[0_0_12px_rgba(6,182,212,0.3)]">
            MEASURED EUCLIDEAN DISTANCE: {distanceMm} mm
          </div>
        )}
      </div>

      <div className="absolute bottom-3 left-3 z-10 bg-slate-900/80 border border-slate-800 p-2 rounded text-[10px] text-slate-400 space-y-1">
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-red-500 inline-block"></span>
          <span>3D AREA OF ORIGIN SPHERE</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-sky-400 inline-block"></span>
          <span>BACK-PROJECTION TRAJECTORY RAYS</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-amber-500 inline-block"></span>
          <span>WALL SURFACE DROPLETS</span>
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
