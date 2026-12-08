export type Classification = 'parkinson_associated' | 'comparison_class'

export interface Scores { comparison_class: number; parkinson_associated: number }
export interface ApiErrorBody { code: string; message: string }
export interface OddFeature { feature: string; z: number }

export interface VoiceResult {
  classification: Classification
  scores: Scores
  features: Record<string, number>
  odd_features: OddFeature[]
  audio: { duration_s: number; level_dbfs: number; clipped_fraction: number; converted_to_mp3: boolean; source_format: string; analysed_window_s: number; note: string }
}

export interface WaveResult {
  classification: Classification
  scores: Scores
  image: { width: number; height: number; model_input: [number, number]; ink_fraction: number; cropped_to_drawing: boolean }
}

export interface FusedResult {
  classification: Classification; scores: Scores; voice_weight: number; wave_weight: number
  modality_excluded: 'voice' | 'drawing' | null
  contributions: Record<'comparison_class' | 'parkinson_associated', { voice: number; drawing: number }>
  how_chosen: string; note: string
}

export interface FusionInfo { voice_weight: number; wave_weight: number; modality_excluded?: 'voice' | 'drawing' | null; how_chosen?: string; tied_best_weights?: number[]; validation_accuracy_by_weight?: Record<string, number> }

export interface AnalysisResult {
  voice: VoiceResult | null
  wave: WaveResult | null
  fused: FusedResult | null
  errors: { voice: ApiErrorBody | null; wave: ApiErrorBody | null }
  model: { model_id: string | null; version: string | null }
  timings_s: Record<string, number>
  analysed_at: string
}

export interface DrawingPreview { page_count: number; page: number; width: number; height: number; cropped: boolean; image_data_url: string }

export interface ApiError { code: string; message: string; status: number }

export interface Health {
  status: 'ok' | 'loading' | 'degraded'
  voice: { available: boolean; reason: string | null }
  wave: { available: boolean; reason: string | null }
  audio_tools: boolean
}

export type Outcome<T> = { ok: true; data: T } | { ok: false; error: ApiError }
