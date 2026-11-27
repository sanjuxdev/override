import { SceneWrapper } from './SceneWrapper'
import { IsometricVesselSvg } from './IsometricIcons'

export function Vessel3D({ className = 'h-20 w-24' }: { className?: string }) {
  return (
    <SceneWrapper
      className={className}
      cameraPosition={[3.6, 2.6, 3.6]}
      fallback={<IsometricVesselSvg className="h-12 w-12" />}
    >
      <group rotation={[0, -0.6, 0]} position={[0, -0.2, 0]}>
        {/* Hull */}
        <mesh position={[0, 0.2, 0]}>
          <boxGeometry args={[2.3, 0.42, 0.85]} />
          <meshStandardMaterial color="#0F766E" roughness={0.45} metalness={0.2} />
        </mesh>
        {/* Bow */}
        <mesh position={[1.28, 0.24, 0]} rotation={[0, Math.PI / 4, 0]}>
          <boxGeometry args={[0.56, 0.44, 0.56]} />
          <meshStandardMaterial color="#115E59" roughness={0.45} />
        </mesh>
        {/* Bridge */}
        <mesh position={[-0.78, 0.68, 0]}>
          <boxGeometry args={[0.42, 0.56, 0.68]} />
          <meshStandardMaterial color="#F8FAFC" roughness={0.3} />
        </mesh>
        {/* TEU Cargo Blocks */}
        <mesh position={[0.15, 0.56, -0.18]}>
          <boxGeometry args={[1.05, 0.32, 0.32]} />
          <meshStandardMaterial color="#D9480F" roughness={0.5} />
        </mesh>
        <mesh position={[0.2, 0.56, 0.18]}>
          <boxGeometry args={[0.95, 0.32, 0.32]} />
          <meshStandardMaterial color="#2563EB" roughness={0.5} />
        </mesh>
        <mesh position={[0.15, 0.88, 0]}>
          <boxGeometry args={[0.75, 0.28, 0.48]} />
          <meshStandardMaterial color="#14B8A6" roughness={0.45} />
        </mesh>
      </group>
    </SceneWrapper>
  )
}
