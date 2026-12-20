// Shared paths for the root scripts. The venv puts programs in Scripts\ on Windows and bin/ elsewhere.

import { fileURLToPath } from 'node:url'
import path from 'node:path'

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
export const BACKEND = path.join(ROOT, 'backend')
export const FRONTEND = path.join(ROOT, 'frontend')

const isWindows = process.platform === 'win32'
const venvBin = path.join(BACKEND, '.venv', isWindows ? 'Scripts' : 'bin')

/** A program inside the backend's virtual environment, e.g. venvTool('python'). */
export function venvTool(name) {
  return path.join(venvBin, isWindows ? `${name}.exe` : name)
}

/** npm is npm.cmd on Windows, and a .cmd file can only be started through the shell. */
export const NPM = isWindows ? 'npm.cmd' : 'npm'

/** Use the shell only for npm: other programs are full paths, which may contain spaces. */
export function needsShell(command) {
  return isWindows && command === NPM
}
