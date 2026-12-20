// npm run dev: starts the backend (port 8000) and the frontend (port 5173) in one terminal.
// Each line of output is labelled with where it came from. Ctrl+C stops both.

import { spawn, spawnSync } from 'node:child_process'
import { BACKEND, FRONTEND, NPM, needsShell, venvTool } from './paths.mjs'

const servers = [
  { label: 'api', cwd: BACKEND, command: venvTool('uvicorn'), args: ['app.main:app', '--reload', '--port', '8000'] },
  { label: 'web', cwd: FRONTEND, command: NPM, args: ['run', 'dev'] },
]

const children = servers.map(({ label, cwd, command, args }) => {
  const child = spawn(command, args, { cwd, shell: needsShell(command) })
  const print = (chunk) => {
    for (const line of chunk.toString().split(/\r?\n/)) if (line.trim()) console.log(`[${label}] ${line}`)
  }
  child.stdout.on('data', print)
  child.stderr.on('data', print) // uvicorn writes its normal logs to stderr
  child.on('exit', (code) => {
    console.log(`[${label}] stopped (exit code ${code}). Stopping the other server too.`)
    stopAll()
  })
  return child
})

console.log('Starting... open http://localhost:5173 once both are up. Ctrl+C stops both.')

let stopping = false
function stopAll() {
  if (stopping) return
  stopping = true
  for (const child of children) {
    // On Windows, killing npm's shell would leave Vite running, so end the whole process tree.
    if (process.platform === 'win32') spawnSync('taskkill', ['/pid', String(child.pid), '/T', '/F'], { stdio: 'ignore' })
    else child.kill()
  }
  setTimeout(() => process.exit(0), 500)
}
process.on('SIGINT', stopAll)
process.on('SIGTERM', stopAll)
