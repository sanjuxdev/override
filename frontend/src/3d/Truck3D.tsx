import { SceneWrapper } from './SceneWrapper'
import { IsometricTruckSvg } from './IsometricIcons'

export function Truck3D({ className = 'h-20 w-24' }: { className?: string }) {
  return (
    <SceneWrapper
      className={className}
      cameraPosition={[3.4, 2.4, 3.6]}
      fallback={<IsometricTruckSvg className="h-12 w-12" />}
    >
      <group rotation={[0, -0.55, 0]} position={[0, -0.25, 0]}>
        {/* Freight container */}
        <mesh position={[-0.35, 0.55, 0]}>
          <boxGeometry args={[1.65, 0.92, 0.92]} />
          <meshStandardMaterial color="#334155" roughness={0.45} metalness={0.15} />
        </mesh>
        {/* Ribbed side accent */}
        <mesh position={[-0.35, 0.55, 0.47]}>
          <boxGeometry args={[1.45, 0.72, 0.02]} />
          <meshStandardMaterial color="#475569" roughness={0.4} />
        </mesh>
        {/* Cab */}
        <mesh position={[0.78, 0.42, 0]}>
          <boxGeometry args={[0.62, 0.68, 0.86]} />
          <meshStandardMaterial color="#1E293B" roughness={0.35} metalness={0.25} />
        </mesh>
        {/* Windshield */}
        <mesh position={[1.095, 0.52, 0]}>
          <boxGeometry args={[0.02, 0.3, 0.72]} />
          <meshStandardMaterial color="#E0F2FE" roughness={0.1} metalness={0.4} />
        </mesh>
        {/* Chassis */}
        <mesh position={[0.1, 0.08, 0]}>
          <boxGeometry args={[2.3, 0.14, 0.8]} />
          <meshStandardMaterial color="#111318" roughness={0.7} />
        </mesh>
        {/* Wheels */}
        {[
          [-0.85, -0.02, 0.43],
          [-0.85, -0.02, -0.43],
          [-0.25, -0.02, 0.43],
          [-0.25, -0.02, -0.43],
          [0.78, -0.02, 0.43],
          [0.78, -0.02, -0.43],
        ].map((pos, idx) => (
          <mesh
            key={idx}
            position={pos as [number, number, number]}
            rotation={[Math.PI / 2, 0, 0]}
          >
            <cylinderGeometry args={[0.18, 0.18, 0.12, 18]} />
            <meshStandardMaterial color="#111318" roughness={0.8} />
          </mesh>
        ))}
      </group>
    </SceneWrapper>
  )
}
