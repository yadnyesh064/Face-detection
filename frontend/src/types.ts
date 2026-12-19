export type ConnectionStatus = 'DISCONNECTED' | 'CONNECTING' | 'CONNECTED'

export type MeshPoint = { x: number; y: number; z: number }

export type Telemetry = {
  mode: 'camera' | 'demo'
  /** Fields whose values are simulated rather than measured. */
  simulated: string[]
  fps: number
  faces_detected: number
  threat_score: number
  heart_rate: number
  emotions: { stress: number; focus: number; anxiety: number }
  head_pose: { pitch: number; yaw: number; roll: number }
  mesh_points: MeshPoint[]
  system_error: string | null
}

export type HeartRateDataPoint = { time: string; bpm: number }
export type ThreatDataPoint = { time: string; score: number }

/** Safe defaults: the backend may send a partial payload (e.g. only an error). */
export const EMPTY_TELEMETRY: Telemetry = {
  mode: 'camera',
  simulated: ['heart_rate', 'emotions', 'threat_score'],
  fps: 0,
  faces_detected: 0,
  threat_score: 0,
  heart_rate: 0,
  emotions: { stress: 0, focus: 0, anxiety: 0 },
  head_pose: { pitch: 0, yaw: 0, roll: 0 },
  mesh_points: [],
  system_error: null,
}
