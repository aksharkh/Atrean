// npm test / npm run evals: runs a backend command with the venv's Python, from the backend folder.
//   npm test                          -> pytest (no API key needed)
//   npm run evals                     -> evals for both prompt versions (calls the Claude API, ~$1.40)
//   npm run evals -- --only q01,q02   -> extra arguments are passed through

import { spawnSync } from 'node:child_process'
import { BACKEND, venvTool } from './paths.mjs'

const COMMANDS = {
  test: ['-m', 'pytest', '-q'],
  evals: ['-m', 'evals.run_evals'],
}

const [name, ...extra] = process.argv.slice(2)
const result = spawnSync(venvTool('python'), [...COMMANDS[name], ...extra], {
  cwd: BACKEND,
  stdio: 'inherit',
  env: { ...process.env, PYTHONIOENCODING: 'utf-8', PYTHONUNBUFFERED: '1' },
})
process.exit(result.status ?? 1)
