// npm run setup: installs everything the project needs. Safe to run again.
//   1. a Python virtual environment in backend/.venv with the backend packages
//   2. the frontend's npm packages
//   3. backend/.env copied from .env.example (only if it doesn't exist yet)

import { spawnSync } from 'node:child_process'
import { copyFileSync, existsSync } from 'node:fs'
import path from 'node:path'
import { BACKEND, FRONTEND, NPM, needsShell, venvTool } from './paths.mjs'

function run(command, args, cwd) {
  console.log(`\n> ${path.basename(command)} ${args.join(' ')}`)
  const result = spawnSync(command, args, { cwd, stdio: 'inherit', shell: needsShell(command) })
  if (result.status !== 0) {
    console.error(`\nSetup stopped: "${path.basename(command)} ${args.join(' ')}" failed.`)
    process.exit(1)
  }
}

/** The first of python3 / python / py that runs and is Python 3.11 or newer. */
function findPython() {
  for (const name of ['python3', 'python', 'py']) {
    const check = spawnSync(name, ['-c', 'import sys; print(sys.version_info >= (3, 11))'], {
      encoding: 'utf-8',
    })
    if (check.status === 0 && check.stdout.trim() === 'True') return name
  }
  console.error('Python 3.11 or newer is needed. Install it from https://www.python.org and run this again.')
  process.exit(1)
}

if (!existsSync(venvTool('python'))) {
  run(findPython(), ['-m', 'venv', '.venv'], BACKEND)
}
run(venvTool('python'), ['-m', 'pip', 'install', '--quiet', '-r', 'requirements.txt'], BACKEND)
run(NPM, ['install', '--silent'], FRONTEND)

const envFile = path.join(BACKEND, '.env')
if (!existsSync(envFile)) {
  copyFileSync(path.join(BACKEND, '.env.example'), envFile)
  console.log('\nCreated backend/.env. Paste your ANTHROPIC_API_KEY into it.')
}

console.log('\nSetup done. Start both servers with: npm run dev')
