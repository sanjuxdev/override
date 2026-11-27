import { Suspense, type ReactNode, useState } from 'react'
import { Canvas } from '@react-three/fiber'
import { useUiStore } from '@/store/uiStore'

interface SceneWrapperProps {
  children: ReactNode
  fallback?: ReactNode
  className?: string
  cameraPosition?: [number, number, number]
}

export function SceneWrapper({
  children,
  fallback,
  className = 'h-24 w-24',
  cameraPosition = [3.6, 2.8, 3.6],
}: SceneWrapperProps) {
  const reducedMotion = useUiStore((s) => s.reducedMotion)
  const [hovered, setHovered] = useState(false)

  if (reducedMotion && fallback) {
    return (
      <div className={`flex items-center justify-center ${className}`}>
        {fallback}
      </div>
    )
  }

  return (
    <div
      className={`relative select-none ${className}`}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        transform: hovered ? 'translateY(-2px)' : 'translateY(0)',
        transition: 'transform 200ms cubic-bezier(0.22, 1, 0.36, 1)',
      }}
    >
      <Suspense
        fallback={
          fallback ?? (
            <div className="skeleton-block h-full w-full rounded-lg" />
          )
        }
      >
        <Canvas
          dpr={[1, 2]}
          camera={{ position: cameraPosition, fov: 32, near: 0.1, far: 50 }}
          gl={{ alpha: true, antialias: true }}
        >
          <ambientLight intensity={0.85} />
          <directionalLight position={[5, 8, 5]} intensity={1.15} />
          <directionalLight position={[-4, 3, -4]} intensity={0.35} />
          <group rotation={[0, hovered ? 0.035 : 0, 0]}>{children}</group>
        </Canvas>
      </Suspense>
    </div>
  )
}
