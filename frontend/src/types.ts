// Shapes of the JSON the FastAPI backend sends and receives.
// Field names stay snake_case so they match backend/app/api/schemas.py exactly.

export type PromptVersion = 'v1' | 'v2'

/** How hard the agent thinks. The backend maps each level to a Claude model. */
export type Power = 'light' | 'balanced' | 'deep'

/** Where the backend check stands: Render's free server can take a minute to wake up. */
export type BackendState = 'checking' | 'waking' | 'ready' | 'offline'

export type AnswerStatus = 'answered' | 'cannot_answer' | 'error'

export type Cell = string | number | boolean | null

export interface AskResponse {
  question: string
  status: AnswerStatus
  answer: string
  explanation: string
  sql: string
  columns: string[]
  rows: Cell[][]
  sql_attempts: number
  model: string
  prompt_version: string
  latency_ms: number
  input_tokens: number
  output_tokens: number
  cost_usd: number
}

export interface Health {
  status: string
  data_from: string
  data_to: string
  model: string
  prompt_version: PromptVersion
  default_power: Power
}

// Progress lines from POST /ask/stream (see stream_agent in backend/app/api/routes.py).
export type StepName = 'writing_sql' | 'running_sql' | 'sql_failed' | 'query_done' | 'writing_answer'

export interface StepEvent {
  type: 'step'
  step: StepName
  attempt?: number
  sql?: string
  error?: string
  row_count?: number
}

export interface ResultEvent {
  type: 'result'
  result: AskResponse
}

export type StreamEvent = StepEvent | ResultEvent
