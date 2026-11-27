import { SceneWrapper } from './SceneWrapper'
import { IsometricCrateSvg } from './IsometricIcons'

export function ParcelCrate3D({
  className = 'h-20 w-20',
  accentColor = '#D9480F',
}: {
  className?: string
  accentColor?: string
}) {
  return (
    <SceneWrapper
      className={className}
      cameraPosition={[2.8, 2.3, 2.8]}
      fallback={<IsometricCrateSvg className="h-12 w-12" color={accentColor} />}
    >
      <group rotation={[0, -0.5, 0]}>
        <mesh position={[0, 0, 0]}>
          <boxGeometry args={[1.25, 1.15, 1.25]} />
          <meshStandardMaterial color="#E2E8F0" roughness={0.55} metalness={0.05} />
        </mesh>
        {/* Reinforced strapping */}
        <mesh position={[0, 0, 0]}>
          <boxGeometry args={[1.28, 0.14, 1.28]} />
          <meshStandardMaterial color={accentColor} roughness={0.4} />
        </mesh>
        {/* Barcode face */}
        <mesh position={[0.63, 0.25, 0]}>
          <boxGeometry args={[0.02, 0.34, 0.52]} />
          <meshStandardMaterial color="#111318" roughness={0.7} />
        </mesh>
      </group>
    </SceneWrapper>
  )
}
