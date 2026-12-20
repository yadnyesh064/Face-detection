/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** WebSocket endpoint of the backend, e.g. ws://127.0.0.1:8000/ws/video */
  readonly VITE_WS_URL?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
