import { SceneWrapper } from './SceneWrapper'
import { IsometricWarehouseSvg } from './IsometricIcons'

export function WarehouseHub3D({
  className = 'h-20 w-24',
  statusColor = '#0E7A45',
}: {
  className?: string
  statusColor?: string
}) {
  return (
    <SceneWrapper
      className={className}
      cameraPosition={[3.4, 2.6, 3.4]}
      fallback={<IsometricWarehouseSvg className="h-12 w-12" />}
    >
      <group rotation={[0, -0.55, 0]} position={[0, -0.2, 0]}>
        {/* Main hub structure */}
        <mesh position={[0, 0.45, 0]}>
          <boxGeometry args={[1.75, 0.85, 1.35]} />
          <meshStandardMaterial color="#334155" roughness={0.45} metalness={0.15} />
        </mesh>
        {/* Roof overhang */}
        <mesh position={[0, 0.92, 0]}>
          <boxGeometry args={[1.9, 0.12, 1.5]} />
          <meshStandardMaterial color="#1E293B" roughness={0.35} metalness={0.25} />
        </mesh>
        {/* Loading bays */}
        {[-0.48, 0, 0.48].map((x, idx) => (
          <mesh key={idx} position={[x, 0.28, 0.69]}>
            <boxGeometry args={[0.32, 0.48, 0.04]} />
            <meshStandardMaterial color="#E2E8F0" roughness={0.4} />
          </mesh>
        ))}
        {/* Status beacon */}
        <mesh position={[0.72, 1.08, 0.52]}>
          <sphereGeometry args={[0.11, 16, 16]} />
          <meshStandardMaterial color={statusColor} roughness={0.25} />
        </mesh>
      </group>
    </SceneWrapper>
  )
}
