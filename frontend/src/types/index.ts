export type DownloadState = 'idle' | 'loading' | 'stopping' | 'success' | 'error'

export interface DownloadResult {
  fileId: string
  filename: string
  thumbnail: string
  title: string
  uploader: string
  duration: number
  fileSize?: number
}

export interface SSEProgressEvent {
  progress: number
  status: 'pending' | 'downloading' | 'completed' | 'cancelled' | 'error'
  filename?: string
  thumbnail?: string
  title?: string
  uploader?: string
  duration?: number
  fileSize?: number
  speed?: number
  eta?: number | null
  error?: string
}

export interface FormatOption {
  id: string
  label: string
  height: number | null
  ext: string
  filesize: number | null
  is_default: boolean
}

export interface FormatsResponse {
  title: string
  thumbnail: string
  duration: number
  uploader: string
  formats: FormatOption[]
}
