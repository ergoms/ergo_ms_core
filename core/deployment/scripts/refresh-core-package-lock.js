/**
 * Пересобирает package-lock.json только для ядра (virtual_env/npm + core/client).
 * Проверяет новый lock в отдельном каталоге до замены рабочего файла.
 */

import fs from 'node:fs'
import path from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { sanitizePackageLockFile } from './sanitize-package-lock.js'
import { runNpm } from './run_npm_spawn.js'

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..')
const NPM_ROOT = path.join(ROOT, 'virtual_env', 'npm')
const PACKAGE_JSON_PATH = path.join(NPM_ROOT, 'package.json')
const CORE_CLIENT_WORKSPACE = '../../core/client'
const VALIDATE_SCRIPT = path.join(ROOT, 'core/deployment/scripts/validate_npm_lock.js')

// Собираем lock без установленного дерева, иначе npm может пропустить
// необязательные бинарные пакеты других платформ. Рабочие модули не трогаем.
function refreshLock(staging) {
  const workspace = path.join(staging, 'virtual_env', 'npm')
  const client = path.resolve(workspace, CORE_CLIENT_WORKSPACE)
  fs.mkdirSync(workspace, { recursive: true })
  fs.mkdirSync(client, { recursive: true })
  const pkg = JSON.parse(fs.readFileSync(PACKAGE_JSON_PATH, 'utf8'))
  pkg.workspaces = [CORE_CLIENT_WORKSPACE]
  fs.writeFileSync(path.join(workspace, 'package.json'), JSON.stringify(pkg))
  fs.copyFileSync(path.join(ROOT, 'core/client/package.json'), path.join(client, 'package.json'))
  const npmrc = path.join(NPM_ROOT, '.npmrc')
  if (fs.existsSync(npmrc)) fs.copyFileSync(npmrc, path.join(workspace, '.npmrc'))

  const nodeRoot = path.join(ROOT, 'virtual_env/packages/nodejs')
  const bin = process.platform === 'win32' ? nodeRoot : path.join(nodeRoot, 'bin')
  const env = { ...process.env, npm_config_cache: path.join(ROOT, 'virtual_env/cache/npm') }
  const pathKey = Object.keys(env).find((key) => key.toUpperCase() === 'PATH') ?? 'PATH'
  env[pathKey] = [bin, env[pathKey]].join(path.delimiter)
  const result = runNpm(
    ['install', '--include-workspace-root', '--ignore-scripts', '--package-lock', '--package-lock-only'],
    { cwd: workspace, env },
  )
  if (result.status !== 0) throw result.error ?? new Error('npm install --package-lock-only')

  const lock = path.join(workspace, 'package-lock.json')
  if (!sanitizePackageLockFile(lock)) throw new Error('npm не создал package-lock.json')
  const validation = spawnSync(process.execPath, [VALIDATE_SCRIPT, lock], { stdio: 'inherit' })
  if (validation.status !== 0) throw validation.error ?? new Error('lock-check')
  fs.copyFileSync(lock, path.join(NPM_ROOT, 'package-lock.json'))
}

const tmp = path.join(ROOT, 'virtual_env/cache/tmp')
fs.mkdirSync(tmp, { recursive: true })
const staging = fs.mkdtempSync(path.join(tmp, 'npm-core-lock-'))
try {
  refreshLock(staging)
  console.log('[npm] package-lock.json обновлён (ядро).')
} finally {
  fs.rmSync(staging, { recursive: true, force: true })
}
