// All calls to the backend live here, so components never build URLs themselves.

import type { AskResponse, Health, Power, PromptVersion, StepEvent, StreamEvent } from './types'

const API_URL: string = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

async function send(path: string, init?: RequestInit): Promise<Response> {
  let response: Response
  try {
    response = await fetch(`${API_URL}${path}`, init)
  } catch {
    throw new Error(`Can't reach the backend at ${API_URL}. Is it running?`)
  }
  if (!response.ok) throw new Error(`The backend answered with HTTP ${response.status}.`)
  return response
}

export async function getHealth(): Promise<Health> {
  // /info, not /health: ad blockers often block requests to paths named /health.
  return (await send('/info')).json()
}

/**
 * Asks a question and reports each step as the backend works through it.
 * The backend sends one JSON object per line; the last line holds the answer.
 */
export async function askQuestionStream(
  question: string,
  promptVersion: PromptVersion,
  power: Power,
  onStep: (event: StepEvent) => void,
): Promise<AskResponse> {
  const response = await send('/ask/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, prompt_version: promptVersion, power }),
  })
  if (!response.body) throw new Error('The backend sent an empty response.')

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''

  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += value

    // A chunk can hold several lines, or half of one: only handle complete lines.
    let newline = buffer.indexOf('\n')
    while (newline >= 0) {
      const line = buffer.slice(0, newline).trim()
      buffer = buffer.slice(newline + 1)
      if (line) {
        const event = JSON.parse(line) as StreamEvent
        if (event.type === 'result') return event.result
        onStep(event)
      }
      newline = buffer.indexOf('\n')
    }
  }
  throw new Error('The connection closed before the answer arrived.')
}
