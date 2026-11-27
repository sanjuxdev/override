import { SceneWrapper } from './SceneWrapper'
import { IsometricTrainSvg } from './IsometricIcons'

export function Train3D({ className = 'h-20 w-24' }: { className?: string }) {
  return (
    <SceneWrapper
      className={className}
      cameraPosition={[3.6, 2.4, 3.6]}
      fallback={<IsometricTrainSvg className="h-12 w-12" />}
    >
      <group rotation={[0, -0.55, 0]} position={[0, -0.25, 0]}>
        {/* Container wagon */}
        <mesh position={[-0.55, 0.48, 0]}>
          <boxGeometry args={[1.35, 0.78, 0.78]} />
          <meshStandardMaterial color="#5B21B6" roughness={0.4} metalness={0.2} />
        </mesh>
        {/* Locomotive body */}
        <mesh position={[0.62, 0.5, 0]}>
          <boxGeometry args={[0.92, 0.82, 0.8]} />
          <meshStandardMaterial color="#4C1D95" roughness={0.35} metalness={0.3} />
        </mesh>
        {/* Aerodynamic nose */}
        <mesh position={[1.15, 0.38, 0]} rotation={[0, 0, -0.35]}>
          <boxGeometry args={[0.32, 0.58, 0.76]} />
          <meshStandardMaterial color="#6D28D9" roughness={0.3} />
        </mesh>
        {/* Cab window */}
        <mesh position={[1.09, 0.66, 0]}>
          <boxGeometry args={[0.04, 0.22, 0.64]} />
          <meshStandardMaterial color="#EDE9FE" roughness={0.15} />
        </mesh>
        {/* Rail bed */}
        <mesh position={[0, 0.04, 0]}>
          <boxGeometry args={[2.8, 0.08, 0.95]} />
          <meshStandardMaterial color="#CBD5E1" roughness={0.8} />
        </mesh>
      </group>
    </SceneWrapper>
  )
}
