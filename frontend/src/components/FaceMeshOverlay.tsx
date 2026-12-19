import { useMemo } from 'react'
import type { MeshPoint } from '../types'

/** Renders the face mesh as one GPU points object instead of hundreds of meshes. */
export function FaceMeshOverlay({ points }: { points: MeshPoint[] }) {
  const positions = useMemo(() => {
    const arr = new Float32Array(points.length * 3)
    points.forEach((p, i) => {
      arr[i * 3] = (p.x - 0.5) * 4
      arr[i * 3 + 1] = -(p.y - 0.5) * 4
      arr[i * 3 + 2] = -p.z * 10
    })
    return arr
  }, [points])

  if (points.length === 0) return null

  const nose = points[1]

  return (
    <group>
      <points key={positions.length}>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" args={[positions, 3]} />
        </bufferGeometry>
        <pointsMaterial size={0.035} color="#e4e4e7" transparent opacity={0.7} />
      </points>
      {nose && (
        <mesh position={[(nose.x - 0.5) * 4, -(nose.y - 0.5) * 4, -nose.z * 10]}>
          <sphereGeometry args={[0.04, 12, 12]} />
          <meshBasicMaterial color="#3b82f6" />
        </mesh>
      )}
      <gridHelper args={[10, 10, '#3f3f46', '#27272a']} rotation={[Math.PI / 2, 0, 0]} />
    </group>
  )
}
