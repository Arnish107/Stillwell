import type { AnalysisResult, ApiError, DrawingPreview, Health, Outcome } from './types'

/** POST multipart with real upload-progress events. Nothing is stored client-side beyond memory. */
function post<T>(url: string, form: FormData, onProgress?: (fraction: number) => void, signal?: AbortSignal): Promise<Outcome<T>> {
  return new Promise((resolve) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', url)
    xhr.responseType = 'json'
    xhr.timeout = 170_000
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) onProgress?.(e.loaded / e.total) }
    const fail = (error: ApiError) => resolve({ ok: false, error })
    xhr.onload = () => {
      const body = xhr.response as { error?: { code: string; message: string } } | null
      if (xhr.status >= 200 && xhr.status < 300 && body) return resolve({ ok: true, data: body as T })
      const tooBig = xhr.status === 413
      fail({
        code: body?.error?.code ?? 'http_' + xhr.status,
        message: body?.error?.message ?? (tooBig ? 'That upload is larger than the 4 MB limit. Please use a smaller file.' : 'Something went wrong. Please try again.'),
        status: xhr.status,
      })
    }
    xhr.onerror = () => fail({ code: 'network', message: 'We could not reach the service. Check your internet connection and try again.', status: 0 })
    xhr.ontimeout = () => fail({ code: 'timeout', message: 'That took too long. Please try again.', status: 0 })
    xhr.onabort = () => fail({ code: 'aborted', message: 'Cancelled.', status: 0 })
    signal?.addEventListener('abort', () => xhr.abort())
    xhr.send(form)
  })
}

export async function getHealth(): Promise<Health | null> {
  try {
    const r = await fetch('/api/health', { cache: 'no-store' })
    return r.ok ? ((await r.json()) as Health) : null
  } catch { return null }
}

export async function getModelInfo(): Promise<unknown | null> {
  try {
    const r = await fetch('/api/model-info', { cache: 'no-store' })
    return r.ok ? await r.json() : null
  } catch { return null }
}

/** One request: the recording (any browser format; the server converts it to MP3) and the drawing (the server converts it to PNG). */
export function analyse(recording: Blob | null, drawing: { file: File; page: number; rotate: number; crop: boolean } | null,
  onProgress?: (f: number) => void, signal?: AbortSignal) {
  const f = new FormData()
  if (recording) f.append('recording', recording, 'recording')
  if (drawing) {
    f.append('drawing', drawing.file, drawing.file.name)
    f.append('page', String(drawing.page)); f.append('rotate', String(drawing.rotate)); f.append('crop', String(drawing.crop))
  }
  return post<AnalysisResult>('/api/analyze', f, onProgress, signal)
}

export function previewDrawing(file: File, page: number, rotate: number, crop: boolean, onProgress?: (f: number) => void) {
  const f = new FormData()
  f.append('file', file, file.name); f.append('page', String(page)); f.append('rotate', String(rotate)); f.append('crop', String(crop))
  return post<DrawingPreview>('/api/preview/drawing', f, onProgress)
}
