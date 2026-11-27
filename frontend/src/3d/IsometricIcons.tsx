import type { SVGProps } from 'react'

type IconProps = SVGProps<SVGSVGElement> & { color?: string }

export function IsometricTruckSvg({ color = '#334155', ...props }: IconProps) {
  return (
    <svg viewBox="0 0 48 48" fill="none" aria-hidden="true" {...props}>
      <path d="M8 22L22 14L38 22L24 30L8 22Z" fill={color} fillOpacity="0.18" />
      <path d="M8 22L24 30V37L8 29V22Z" fill={color} fillOpacity="0.85" />
      <path d="M24 30L38 22V29L24 37V30Z" fill={color} />
      <path d="M12 16L24 9L36 15L24 22L12 16Z" fill={color} fillOpacity="0.35" stroke={color} strokeWidth="1.5" />
      <circle cx="15" cy="34" r="2.5" fill="#111318" />
      <circle cx="31" cy="34" r="2.5" fill="#111318" />
    </svg>
  )
}

export function IsometricTrainSvg({ color = '#5B21B6', ...props }: IconProps) {
  return (
    <svg viewBox="0 0 48 48" fill="none" aria-hidden="true" {...props}>
      <path d="M8 25L24 16L40 25L24 34L8 25Z" fill={color} fillOpacity="0.2" />
      <path d="M10 20L24 12L38 20L24 28L10 20Z" fill={color} fillOpacity="0.35" stroke={color} strokeWidth="1.5" />
      <path d="M10 20L24 28V35L10 27V20Z" fill={color} fillOpacity="0.82" />
      <path d="M24 28L38 20V27L24 35V28Z" fill={color} />
      <path d="M14 24L20 27.5" stroke="#FFFFFF" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  )
}

export function IsometricAircraftSvg({ color = '#0369A1', ...props }: IconProps) {
  return (
    <svg viewBox="0 0 48 48" fill="none" aria-hidden="true" {...props}>
      <path d="M24 8L28 21L41 26L28 29L26 39L24 36L22 39L20 29L7 26L20 21L24 8Z" fill={color} fillOpacity="0.88" stroke={color} strokeWidth="1.25" strokeLinejoin="round" />
      <path d="M24 8L28 21L24 23L20 21L24 8Z" fill="#FFFFFF" fillOpacity="0.35" />
    </svg>
  )
}

export function IsometricVesselSvg({ color = '#0F766E', ...props }: IconProps) {
  return (
    <svg viewBox="0 0 48 48" fill="none" aria-hidden="true" {...props}>
      <path d="M6 27L24 18L42 27L35 35H13L6 27Z" fill={color} />
      <rect x="16" y="15" width="8" height="7" rx="1" fill={color} fillOpacity="0.55" stroke="#FFFFFF" strokeWidth="1" />
      <rect x="24" y="17" width="7" height="6" rx="1" fill={color} fillOpacity="0.75" stroke="#FFFFFF" strokeWidth="1" />
      <path d="M10 38C15 36.5 20 39.5 24 38C28 36.5 33 39.5 38 38" stroke={color} strokeOpacity="0.45" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  )
}

export function IsometricCrateSvg({ color = '#D9480F', ...props }: IconProps) {
  return (
    <svg viewBox="0 0 48 48" fill="none" aria-hidden="true" {...props}>
      <path d="M24 8L39 16.5L24 25L9 16.5L24 8Z" fill={color} fillOpacity="0.22" stroke={color} strokeWidth="1.5" strokeLinejoin="round" />
      <path d="M9 16.5L24 25V40L9 31.5V16.5Z" fill={color} fillOpacity="0.55" stroke={color} strokeWidth="1.5" strokeLinejoin="round" />
      <path d="M24 25L39 16.5V31.5L24 40V25Z" fill={color} fillOpacity="0.85" stroke={color} strokeWidth="1.5" strokeLinejoin="round" />
      <path d="M16.5 12.25L31.5 20.75" stroke={color} strokeWidth="1.25" />
    </svg>
  )
}

export function IsometricWarehouseSvg({ color = '#1E293B', ...props }: IconProps) {
  return (
    <svg viewBox="0 0 48 48" fill="none" aria-hidden="true" {...props}>
      <path d="M24 9L41 18L24 27L7 18L24 9Z" fill={color} fillOpacity="0.25" stroke={color} strokeWidth="1.5" strokeLinejoin="round" />
      <path d="M7 18L24 27V39L7 30V18Z" fill={color} fillOpacity="0.72" stroke={color} strokeWidth="1.5" strokeLinejoin="round" />
      <path d="M24 27L41 18V30L24 39V27Z" fill={color} fillOpacity="0.92" stroke={color} strokeWidth="1.5" strokeLinejoin="round" />
      <rect x="28" y="27" width="4" height="6" fill="#FFFFFF" fillOpacity="0.85" />
      <rect x="34" y="24" width="4" height="6" fill="#FFFFFF" fillOpacity="0.85" />
    </svg>
  )
}
