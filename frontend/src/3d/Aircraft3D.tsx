import { SceneWrapper } from './SceneWrapper'
import { IsometricAircraftSvg } from './IsometricIcons'

export function Aircraft3D({ className = 'h-20 w-24' }: { className?: string }) {
  return (
    <SceneWrapper
      className={className}
      cameraPosition={[3.4, 2.8, 3.4]}
      fallback={<IsometricAircraftSvg className="h-12 w-12" />}
    >
      <group rotation={[0.08, -0.65, 0.05]} position={[0, 0.1, 0]}>
        {/* Fuselage */}
        <mesh rotation={[0, 0, Math.PI / 2]}>
          <cylinderGeometry args={[0.22, 0.2, 2.2, 20]} />
          <meshStandardMaterial color="#0369A1" roughness={0.3} metalness={0.35} />
        </mesh>
        {/* Nose cone */}
        <mesh position={[1.22, 0, 0]} rotation={[0, 0, -Math.PI / 2]}>
          <coneGeometry args={[0.22, 0.35, 20]} />
          <meshStandardMaterial color="#075985" roughness={0.25} metalness={0.4} />
        </mesh>
        {/* Swept wings */}
        <mesh position={[0.05, -0.02, 0]} rotation={[0, 0.22, 0]}>
          <boxGeometry args={[0.45, 0.05, 2.4]} />
          <meshStandardMaterial color="#38BDF8" roughness={0.35} metalness={0.25} />
        </mesh>
        {/* Tail fin */}
        <mesh position={[-0.92, 0.34, 0]} rotation={[0, 0, 0.3]}>
          <boxGeometry args={[0.34, 0.55, 0.06]} />
          <meshStandardMaterial color="#075985" roughness={0.35} />
        </mesh>
        {/* Twin nacelles */}
        <mesh position={[0.15, -0.1, 0.58]} rotation={[0, 0, Math.PI / 2]}>
          <cylinderGeometry args={[0.08, 0.08, 0.34, 14]} />
          <meshStandardMaterial color="#1E293B" roughness={0.4} metalness={0.4} />
        </mesh>
        <mesh position={[0.15, -0.1, -0.58]} rotation={[0, 0, Math.PI / 2]}>
          <cylinderGeometry args={[0.08, 0.08, 0.34, 14]} />
          <meshStandardMaterial color="#1E293B" roughness={0.4} metalness={0.4} />
        </mesh>
      </group>
    </SceneWrapper>
  )
}
