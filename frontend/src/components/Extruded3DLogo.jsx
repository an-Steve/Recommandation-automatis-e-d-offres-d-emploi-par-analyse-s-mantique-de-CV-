import React, { useState, useRef, useEffect } from 'react';
import sparkleSvg from '../assets/framer/sparkle.svg';

export default function Extruded3DLogo({
  depth = 26,
  layerSpacing = 1.3,
  perspective = 2500,
  speed = 8,
  dragSensitivity = 0.45,
  size = 180,
  className = ""
}) {
  const [isDragging, setIsDragging] = useState(false);
  const containerRef = useRef(null);
  const stageRef = useRef(null);
  const coordsRef = useRef({
    lastX: 0,
    lastY: 0,
    rotX: 12,
    rotY: -20
  });

  // Generate extrusion layers with subtle luminance shading
  const layers = Array.from({ length: depth }, (_, i) => {
    const progress = i / (depth - 1);
    const z = (i - depth / 2) * layerSpacing;
    // Shading from dark interior to bright outer face
    const brightness = Math.round(200 + progress * 55);
    const color = `rgb(${brightness}, ${brightness}, ${brightness})`;
    return { z, color };
  });

  const updateTransform = () => {
    if (stageRef.current) {
      const { rotX, rotY } = coordsRef.current;
      stageRef.current.style.transform = `rotateX(${rotX}deg) rotateY(${rotY}deg)`;
    }
  };

  const handlePointerDown = (e) => {
    e.currentTarget.setPointerCapture?.(e.pointerId);
    setIsDragging(true);
    coordsRef.current.lastX = e.clientX;
    coordsRef.current.lastY = e.clientY;
  };

  const handlePointerMove = (e) => {
    if (!isDragging) return;
    const dx = e.clientX - coordsRef.current.lastX;
    const dy = e.clientY - coordsRef.current.lastY;
    coordsRef.current.lastX = e.clientX;
    coordsRef.current.lastY = e.clientY;
    coordsRef.current.rotY += dx * dragSensitivity;
    coordsRef.current.rotX = Math.max(-60, Math.min(60, coordsRef.current.rotX - dy * dragSensitivity));
    updateTransform();
  };

  const handlePointerUp = (e) => {
    if (isDragging) {
      setIsDragging(false);
      e.currentTarget.releasePointerCapture?.(e.pointerId);
    }
  };

  useEffect(() => {
    updateTransform();
  }, []);

  return (
    <div
      ref={containerRef}
      className={`relative select-none touch-none cursor-grab active:cursor-grabbing flex items-center justify-center ${className}`}
      style={{
        perspective: `${perspective}px`,
        width: `${size}px`,
        height: `${size}px`
      }}
      onPointerDown={handlePointerDown}
      onPointerMove={handlePointerMove}
      onPointerUp={handlePointerUp}
      onPointerCancel={handlePointerUp}
    >
      <style>{`
        @keyframes extruded-auto-spin {
          from { transform: rotateY(0deg) rotateX(10deg); }
          to { transform: rotateY(360deg) rotateX(10deg); }
        }
        .extruded-spinning {
          animation: extruded-auto-spin ${speed}s linear infinite;
        }
      `}</style>

      <div
        className="w-full h-full flex items-center justify-center"
        style={{ transformStyle: 'preserve-3d' }}
      >
        <div
          ref={stageRef}
          className={`relative w-3/4 h-3/4 ${!isDragging ? 'extruded-spinning' : ''}`}
          style={{ transformStyle: 'preserve-3d' }}
        >
          {layers.map((layer, idx) => (
            <div
              key={idx}
              className="absolute inset-0 pointer-events-none"
              style={{
                transform: `translateZ(${layer.z}px)`,
                backgroundColor: layer.color,
                WebkitMaskImage: `url(${sparkleSvg})`,
                maskImage: `url(${sparkleSvg})`,
                WebkitMaskSize: 'contain',
                maskSize: 'contain',
                WebkitMaskRepeat: 'no-repeat',
                maskRepeat: 'no-repeat',
                WebkitMaskPosition: 'center',
                maskPosition: 'center',
                filter: idx === layers.length - 1 ? 'drop-shadow(0 0 12px rgba(0, 255, 225, 0.6))' : 'none',
                opacity: 0.95
              }}
            />
          ))}
        </div>
      </div>
    </div>
  );
}
