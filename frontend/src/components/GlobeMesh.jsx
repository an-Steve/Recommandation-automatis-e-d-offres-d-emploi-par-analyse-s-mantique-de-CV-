import React, { useEffect, useRef, useState } from "react";
import * as THREE from "three";

export default function GlobeMesh({ className = "" }) {
  const containerRef = useRef(null);
  const [hasError, setHasError] = useState(false);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    let renderer, animationFrameId;

    try {
      const width = container.clientWidth || window.innerWidth;
      const height = container.clientHeight || window.innerHeight;

      // 1. Scène & Caméra
      const scene = new THREE.Scene();
      const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
      camera.position.z = 5.2;

      // 2. Renderer WebGL avec vérification de compatibilité
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
      renderer.setSize(width, height);
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      container.appendChild(renderer.domElement);

    // Groupe racine pour la rotation combinée
    const globeGroup = new THREE.Group();
    scene.add(globeGroup);

    // 3. Sphère Principale Wireframe (Mesh OriginKit)
    const sphereRadius = 1.9;
    const sphereGeometry = new THREE.SphereGeometry(sphereRadius, 36, 28);
    const wireframeMaterial = new THREE.MeshBasicMaterial({
      color: 0x10b981, // Emerald 500
      wireframe: true,
      transparent: true,
      opacity: 0.18,
    });
    const wireframeSphere = new THREE.Mesh(sphereGeometry, wireframeMaterial);
    globeGroup.add(wireframeSphere);

    // 4. Noyau Géodésique Interne (Icosahedron discret)
    const coreGeo = new THREE.IcosahedronGeometry(sphereRadius * 0.96, 2);
    const coreMat = new THREE.MeshBasicMaterial({
      color: 0x059669,
      wireframe: true,
      transparent: true,
      opacity: 0.08,
    });
    const coreMesh = new THREE.Mesh(coreGeo, coreMat);
    globeGroup.add(coreMesh);

    // 5. Nuage de Points / Noeuds Réseau (Villes / Offres d'emploi)
    const pointsCount = 420;
    const pointsPositions = new Float32Array(pointsCount * 3);
    for (let i = 0; i < pointsCount; i++) {
      const phi = Math.acos(-1 + (2 * i) / pointsCount);
      const theta = Math.sqrt(pointsCount * Math.PI) * phi;
      const r = sphereRadius * 1.01;

      pointsPositions[i * 3] = r * Math.cos(theta) * Math.sin(phi);
      pointsPositions[i * 3 + 1] = r * Math.sin(theta) * Math.sin(phi);
      pointsPositions[i * 3 + 2] = r * Math.cos(phi);
    }

    const pointsGeometry = new THREE.BufferGeometry();
    pointsGeometry.setAttribute("position", new THREE.BufferAttribute(pointsPositions, 3));
    const pointsMaterial = new THREE.PointsMaterial({
      color: 0x34d399, // Emerald 400
      size: 0.035,
      transparent: true,
      opacity: 0.85,
    });
    const pointsMesh = new THREE.Points(pointsGeometry, pointsMaterial);
    globeGroup.add(pointsMesh);

    // 6. Arcs de Connexion Sémantiques (Beziers représentant les matches)
    const arcsGroup = new THREE.Group();
    const numArcs = 8;
    for (let i = 0; i < numArcs; i++) {
      const p1Index = Math.floor(Math.random() * pointsCount);
      const p2Index = Math.floor(Math.random() * pointsCount);

      const v1 = new THREE.Vector3(
        pointsPositions[p1Index * 3],
        pointsPositions[p1Index * 3 + 1],
        pointsPositions[p1Index * 3 + 2]
      );
      const v2 = new THREE.Vector3(
        pointsPositions[p2Index * 3],
        pointsPositions[p2Index * 3 + 1],
        pointsPositions[p2Index * 3 + 2]
      );

      // Point médian surélevé pour courber l'arc au-dessus du globe
      const mid = v1.clone().add(v2).multiplyScalar(0.5);
      const distance = v1.distanceTo(v2);
      mid.normalize().multiplyScalar(sphereRadius + distance * 0.35);

      const curve = new THREE.QuadraticBezierCurve3(v1, mid, v2);
      const curvePoints = curve.getPoints(24);
      const arcGeometry = new THREE.BufferGeometry().setFromPoints(curvePoints);
      const arcMaterial = new THREE.LineBasicMaterial({
        color: i % 2 === 0 ? 0x10b981 : 0x06b6d4, // Emerald / Cyan
        transparent: true,
        opacity: 0.45,
      });
      const arcLine = new THREE.Line(arcGeometry, arcMaterial);
      arcsGroup.add(arcLine);
    }
    globeGroup.add(arcsGroup);

    // 7. Anneau Orbital Subtil (Inclinaison à 23.5°)
    const ringGeo = new THREE.RingGeometry(sphereRadius * 1.35, sphereRadius * 1.37, 64);
    const ringMat = new THREE.MeshBasicMaterial({
      color: 0x10b981,
      transparent: true,
      opacity: 0.12,
      side: THREE.DoubleSide,
    });
    const ringMesh = new THREE.Mesh(ringGeo, ringMat);
    ringMesh.rotation.x = Math.PI / 2.3;
    globeGroup.add(ringMesh);

    // Inclinaison de la Terre (23.5°)
    globeGroup.rotation.z = (23.5 * Math.PI) / 180;

    // 8. Gestion de la Souris (Interactivité fluide)
    let mouseX = 0;
    let mouseY = 0;
    let targetRotationX = 0;
    let targetRotationY = 0;

    const handleMouseMove = (event) => {
      const rect = container.getBoundingClientRect();
      const x = (event.clientX - rect.left) / (rect.width || 1);
      const y = (event.clientY - rect.top) / (rect.height || 1);
      mouseX = (x - 0.5) * 2;
      mouseY = (y - 0.5) * 2;
    };

    window.addEventListener("mousemove", handleMouseMove);

    // 9. Boucle d'Animation 60 FPS
    let animationFrameId;
    const animate = () => {
      animationFrameId = requestAnimationFrame(animate);

      // Rotation continue du globe
      globeGroup.rotation.y += 0.0035;

      // Inertie douce sur interaction souris
      targetRotationY += (mouseX * 0.4 - targetRotationY) * 0.05;
      targetRotationX += (mouseY * 0.4 - targetRotationX) * 0.05;
      globeGroup.rotation.x = targetRotationX;

      renderer.render(scene, camera);
    };
    animate();

    // 10. Gestion du Redimensionnement
    const handleResize = () => {
      if (!container) return;
      const newWidth = container.clientWidth || window.innerWidth;
      const newHeight = container.clientHeight || window.innerHeight;
      camera.aspect = newWidth / newHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(newWidth, newHeight);
    };
    window.addEventListener("resize", handleResize);

    // Nettoyage au démontage
    return () => {
      window.removeEventListener("mousemove", handleMouseMove);
      window.removeEventListener("resize", handleResize);
      if (animationFrameId) cancelAnimationFrame(animationFrameId);

      try {
        sphereGeometry?.dispose();
        wireframeMaterial?.dispose();
        coreGeo?.dispose();
        coreMat?.dispose();
        pointsGeometry?.dispose();
        pointsMaterial?.dispose();
        ringGeo?.dispose();
        ringMat?.dispose();
        renderer?.dispose();

        if (renderer?.domElement && container?.contains(renderer.domElement)) {
          container.removeChild(renderer.domElement);
        }
      } catch (e) {
        console.warn("Nettoyage WebGL :", e);
      }
    };
    } catch (err) {
      console.warn("WebGL indisponible, activation du fallback SVG Mesh 3D :", err);
      setHasError(true);
    }
  }, []);

  if (hasError) {
    return (
      <div className={`w-full h-full flex items-center justify-center relative ${className}`}>
        <div className="relative w-64 h-64 rounded-full border border-emerald-500/30 flex items-center justify-center animate-spin" style={{ animationDuration: "25s" }}>
          <div className="absolute inset-4 rounded-full border border-dashed border-emerald-400/40 animate-spin" style={{ animationDuration: "18s", animationDirection: "reverse" }}></div>
          <div className="absolute inset-10 rounded-full border border-dotted border-cyan-400/30"></div>
          <div className="w-4 h-4 rounded-full bg-emerald-400 shadow-lg shadow-emerald-400/50"></div>
        </div>
      </div>
    );
  }

  return <div ref={containerRef} className={`w-full h-full ${className}`} />;
}
