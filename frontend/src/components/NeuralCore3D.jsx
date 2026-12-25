import React, { useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { Sphere, MeshDistortMaterial, Stars, OrbitControls } from '@react-three/drei';

const CoreVisualizer = ({ state }) => {
    const meshRef = useRef();

    useFrame((stateObj) => {
        if (meshRef.current) {
            meshRef.current.rotation.x = stateObj.clock.elapsedTime * 0.2;
            meshRef.current.rotation.y = stateObj.clock.elapsedTime * 0.3;

            // Pulse effect based on state
            const pulseSpeed = state === 'speaking' ? 3 : (state === 'thinking' ? 5 : 1);
            const scale = 1 + Math.sin(stateObj.clock.elapsedTime * pulseSpeed) * 0.05;
            meshRef.current.scale.set(scale, scale, scale);
        }
    });

    // Colors mapping based on JARVIS state
    const colors = {
        idle: '#00f2ff',
        thinking: '#7000ff',
        speaking: '#0070f3',
        listening: '#ff0080'
    };

    const distortSpeed = state === 'thinking' ? 4 : (state === 'speaking' ? 2 : 1);
    const distortAmount = state === 'speaking' ? 0.6 : 0.3;

    return (
        <>
            <ambientLight intensity={0.5} />
            <directionalLight position={[10, 10, 5]} intensity={1.5} color={colors[state] || colors.idle} />
            <pointLight position={[-10, -10, -5]} intensity={1} color="#ffffff" />

            <Stars radius={50} depth={50} count={2000} factor={4} saturation={0} fade speed={1} />

            <Sphere ref={meshRef} args={[1.5, 64, 64]}>
                <MeshDistortMaterial
                    color={colors[state] || colors.idle}
                    attach="material"
                    distort={distortAmount}
                    speed={distortSpeed}
                    roughness={0.2}
                    metalness={0.8}
                    wireframe={state === 'thinking'}
                    emissive={colors[state] || colors.idle}
                    emissiveIntensity={0.5}
                />
            </Sphere>
            <OrbitControls enableZoom={false} enablePan={false} autoRotate autoRotateSpeed={0.5} />
        </>
    );
};

const NeuralCore3D = ({ state = 'idle' }) => {
    return (
        <div className="w-full h-full min-h-[190px] relative pointer-events-none md:pointer-events-auto filter drop-shadow-[0_0_15px_rgba(0,242,255,0.3)]">
            <Canvas camera={{ position: [0, 0, 5.4], fov: 45 }}>
                <CoreVisualizer state={state} />
            </Canvas>
        </div>
    );
};

export default NeuralCore3D;
