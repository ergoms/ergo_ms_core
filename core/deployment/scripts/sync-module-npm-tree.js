/**
 * Дерево npm, которое нельзя считать «лишним»: зависимости ядра, workspace
 * и прямые пакеты модулей плюс всё, до чего от них можно дойти в node_modules.
 *
 * `npm prune` этого не умеет — пакеты из `npm install --no-save` он снимает
 * как посторонние, и install:all тогда каждый раз ставит их заново.
 *
 * Актуальность ядра — по версиям, overrides и отпечатку package-lock.json,
 * не по mtime package.json: правка скриптов иначе снова гоняла бы npm install.
 * Недостающие пакеты ядра считает collectMissingCoreInstallSpecs: workspace
 * пакеты в specs не попадают, их ставит полный npm install в npm-root.
 */

import crypto from 'node:crypto'
import fs from 'node:fs'
import { createRequire } from 'node:module'
import path from 'node:path'

const CORE_TREE_STAMP = '.ergo-core-tree-ok'
const KEEP_TREE_STAMP = '.ergo-keep-tree-ok'
const MODULE_SPECS_STAMP = '.ergo-module-specs-ok'

function readPackageJson(filePath) {
  return JSON.parse(fs.readFileSync(filePath, 'utf8'))
}

function depNamesFromPackage(pkg) {
  return [
    ...Object.keys(pkg.dependencies ?? {}),
    ...Object.keys(pkg.devDependencies ?? {}),
    ...Object.keys(pkg.optionalDependencies ?? {}),
    ...Object.keys(pkg.peerDependencies ?? {}),
  ]
}

function addDepVersions(pkg, versions) {
  for (const section of ['dependencies', 'devDependencies', 'optionalDependencies']) {
    const deps = pkg[section] ?? {}
    for (const [name, version] of Object.entries(deps)) {
      if (name && !versions.has(name)) {
        versions.set(name, String(version ?? ''))
      }
    }
  }
}

export function collectWorkspacePackageNames(npmRoot) {
  const names = new Set()
  const rootPkgPath = path.join(npmRoot, 'package.json')
  if (!fs.existsSync(rootPkgPath)) {
    return names
  }

  const rootPkg = readPackageJson(rootPkgPath)
  for (const workspace of rootPkg.workspaces ?? []) {
    if (typeof workspace !== 'string') {
      continue
    }
    const workspacePkgPath = path.resolve(npmRoot, workspace, 'package.json')
    if (!fs.existsSync(workspacePkgPath)) {
      continue
    }
    const workspacePkg = readPackageJson(workspacePkgPath)
    if (workspacePkg.name) {
      names.add(String(workspacePkg.name))
    }
  }

  return names
}

export function collectCorePackageVersions(npmRoot) {
  const versions = new Map()
  const rootPkgPath = path.join(npmRoot, 'package.json')
  if (!fs.existsSync(rootPkgPath)) {
    return versions
  }

  const rootPkg = readPackageJson(rootPkgPath)
  addDepVersions(rootPkg, versions)

  for (const workspace of rootPkg.workspaces ?? []) {
    if (typeof workspace !== 'string') {
      continue
    }
    const workspacePkgPath = path.resolve(npmRoot, workspace, 'package.json')
    if (!fs.existsSync(workspacePkgPath)) {
      continue
    }
    addDepVersions(readPackageJson(workspacePkgPath), versions)
  }

  return versions
}

export function collectCoreDirectNames(npmRoot) {
  const names = new Set(collectCorePackageVersions(npmRoot).keys())
  for (const name of collectWorkspacePackageNames(npmRoot)) {
    names.add(name)
  }
  return names
}

export function nodeModulesIsEmpty(nodeModules) {
  if (!fs.existsSync(nodeModules)) {
    return true
  }
  try {
    return fs.readdirSync(nodeModules).length === 0
  } catch {
    return true
  }
}

// Берём semver из поставки npm. Клиентский node_modules может быть пуст.
const npmCli = process.env.npm_execpath || path.resolve(
  path.dirname(process.execPath),
  process.platform === 'win32' ? '.' : '../lib',
  'node_modules/npm/bin/npm-cli.js',
)
const requireFromNpm = createRequire(npmCli)

export function versionMatches(version, spec) {
  if (!version) return false
  if (!spec || version === spec) return true
  const { validRange, satisfies } = requireFromNpm('semver')
  // Теги и file: не задают диапазон версий. Изменения таких спецификаций
  // модулей по-прежнему проверяются по отпечатку манифеста.
  return validRange(spec) === null || satisfies(version, spec)
}

export function rootOverrides(npmRoot) {
  return readPackageJson(path.join(npmRoot, 'package.json')).overrides ?? {}
}

// Один снимок на проверку. После установки нужен новый снимок даже при том же lock.
export function createPackageCheck(npmRoot, nodeModules) {
  const root = path.resolve(nodeModules)
  const overrides = rootOverrides(npmRoot)
  const manifests = new Map()
  const resolved = new Map()
  function installed(directory) {
    if (!manifests.has(directory)) {
      const file = path.join(directory, 'package.json')
      manifests.set(directory, fs.existsSync(file) ? readPackageJson(file) : null)
    }
    return manifests.get(directory)
  }

  // Вложенное правило действует на всех потомков указанного пакета, включая
  // поднятые npm пакеты и несколько разных копий одного и того же имени.
  function checkChildren(directory, rules, seen) {
    if (seen.has(directory)) return true
    seen.add(directory)
    const pkg = installed(directory)
    if (!resolved.has(directory)) {
      const children = { ...pkg.dependencies, ...pkg.optionalDependencies }
      resolved.set(directory, Object.keys(children).map((name) => [
        name, resolveInstalledDependency(root, directory, name),
      ]))
    }
    for (const [name, child] of resolved.get(directory)) {
      const rule = rules[name]
      if (!child) {
        if ((rule || rules !== overrides) && !pkg.optionalDependencies?.[name]) return false
        continue
      }
      const pin = typeof rule === 'string' ? rule : rule?.['.']
      if (pin && !versionMatches(installed(child).version, pin)) return false
      if (typeof rule === 'object' && !checkChildren(child, rule, new Set())) return false
      if (!checkChildren(child, rules, seen)) return false
    }
    return true
  }

  return (name, spec) => {
    const dir = packageDir(root, name)
    if (!versionMatches(installed(dir)?.version, spec)) return false
    if (!Object.keys(overrides).length) return true
    const scoped = overrides[name]
    if (typeof scoped === 'object' && !checkChildren(dir, scoped, new Set())) return false
    return checkChildren(dir, overrides, new Set())
  }
}

export function collectMissingCoreInstallSpecs(npmRoot, nodeModules, check = createPackageCheck(npmRoot, nodeModules)) {
  const versions = collectCorePackageVersions(npmRoot)
  const specs = []
  for (const [name, version] of versions) {
    if (!check(name, version)) specs.push(version ? `${name}@${version}` : name)
  }
  return specs
}

export function workspaceLinksMissing(npmRoot, nodeModules) {
  for (const name of collectWorkspacePackageNames(npmRoot)) {
    if (!fs.existsSync(path.join(packageDir(nodeModules, name), 'package.json'))) {
      return true
    }
  }
  return false
}

export function collectKeepDirectNames(npmRoot, extraNames = []) {
  const names = collectCoreDirectNames(npmRoot)
  for (const name of extraNames) {
    if (name) {
      names.add(name)
    }
  }
  return names
}

export function listTopLevelPackageNames(nodeModulesDir) {
  const names = []
  if (!fs.existsSync(nodeModulesDir)) {
    return names
  }

  for (const entry of fs.readdirSync(nodeModulesDir, { withFileTypes: true })) {
    if (!entry.isDirectory() || entry.name.startsWith('.')) {
      continue
    }
    if (entry.name.startsWith('@')) {
      const scopeDir = path.join(nodeModulesDir, entry.name)
      for (const pkg of fs.readdirSync(scopeDir, { withFileTypes: true })) {
        if (pkg.isDirectory()) {
          names.push(`${entry.name}/${pkg.name}`)
        }
      }
      continue
    }
    names.push(entry.name)
  }

  return names
}

function packageDir(nodeModulesDir, name) {
  return path.join(nodeModulesDir, name)
}

function readInstalledDepNames(directory) {
  const pkgFile = path.join(directory, 'package.json')
  if (!fs.existsSync(pkgFile)) {
    return []
  }
  return depNamesFromPackage(readPackageJson(pkgFile))
}

function resolveInstalledDependency(nodeModulesDir, fromDirectory, name) {
  let directory = fromDirectory
  while (directory !== nodeModulesDir) {
    if (path.basename(directory) !== 'node_modules') {
      const candidate = path.join(directory, 'node_modules', name)
      if (fs.existsSync(path.join(candidate, 'package.json'))) {
        return candidate
      }
    }
    const parent = path.dirname(directory)
    if (parent === directory) return null
    directory = parent
  }
  const candidate = packageDir(nodeModulesDir, name)
  return fs.existsSync(path.join(candidate, 'package.json')) ? candidate : null
}

export function collectReachableNames(nodeModulesDir, keepDirect) {
  const root = path.resolve(nodeModulesDir)
  const reachable = new Set()
  const visited = new Set()
  const queue = [...keepDirect].filter(Boolean).map((name) => packageDir(root, name))

  while (queue.length > 0) {
    const directory = path.resolve(queue.pop())
    const relative = path.relative(root, directory)
    if (!relative || relative === '..' || relative.startsWith(`..${path.sep}`)
      || path.isAbsolute(relative) || visited.has(directory)) {
      continue
    }
    if (!fs.existsSync(directory)) {
      continue
    }
    visited.add(directory)
    const parts = relative.split(path.sep)
    reachable.add(parts[0].startsWith('@') ? `${parts[0]}/${parts[1]}` : parts[0])
    for (const dep of readInstalledDepNames(directory)) {
      const candidate = resolveInstalledDependency(root, directory, dep)
      if (candidate && !visited.has(candidate)) {
        queue.push(candidate)
      }
    }
  }

  return reachable
}

function removeTopLevelPackage(nodeModulesDir, name) {
  fs.rmSync(packageDir(nodeModulesDir, name), { recursive: true, force: true })
  if (!name.startsWith('@')) {
    return
  }
  const scope = name.slice(0, name.indexOf('/'))
  if (!scope) {
    return
  }
  const scopeDir = path.join(nodeModulesDir, scope)
  if (!fs.existsSync(scopeDir)) {
    return
  }
  const leftover = fs.readdirSync(scopeDir).filter((entry) => !entry.startsWith('.'))
  if (leftover.length === 0) {
    fs.rmSync(scopeDir, { recursive: true, force: true })
  }
}

export function pruneUnreachableTopLevelPackages(nodeModulesDir, keepDirect) {
  if (!fs.existsSync(nodeModulesDir)) {
    return []
  }

  const reachable = collectReachableNames(nodeModulesDir, keepDirect)
  const removed = []

  for (const name of listTopLevelPackageNames(nodeModulesDir)) {
    if (reachable.has(name)) {
      continue
    }
    removeTopLevelPackage(nodeModulesDir, name)
    removed.push(name)
  }

  return removed
}

function lockfileFingerprint(npmRoot) {
  const lockPath = path.join(npmRoot, 'package-lock.json')
  if (!fs.existsSync(lockPath)) {
    return ''
  }
  return crypto.createHash('sha256').update(fs.readFileSync(lockPath)).digest('hex')
}

function coreTreeStampFile(nodeModulesDir) {
  return path.join(nodeModulesDir, CORE_TREE_STAMP)
}

export function writeCoreTreeStamp(npmRoot, nodeModules) {
  fs.mkdirSync(nodeModules, { recursive: true })
  fs.writeFileSync(coreTreeStampFile(nodeModules), `${lockfileFingerprint(npmRoot)}\n`, 'utf8')
}

function keepDirectFingerprint(keepDirect) {
  return crypto.createHash('sha256').update([...keepDirect].sort().join('\n')).digest('hex')
}

export function isKeepTreeCurrent(nodeModules, keepDirect) {
  const stampPath = path.join(nodeModules, KEEP_TREE_STAMP)
  if (!fs.existsSync(stampPath)) {
    return false
  }
  try {
    return fs.readFileSync(stampPath, 'utf8').trim() === keepDirectFingerprint(keepDirect)
  } catch {
    return false
  }
}

export function writeKeepTreeStamp(nodeModules, keepDirect) {
  fs.mkdirSync(nodeModules, { recursive: true })
  fs.writeFileSync(
    path.join(nodeModules, KEEP_TREE_STAMP),
    `${keepDirectFingerprint(keepDirect)}\n`,
    'utf8',
  )
}

export function moduleSpecsObject(moduleDeps) {
  const out = {}
  for (const entry of moduleDeps) {
    if (entry?.depName) {
      out[entry.depName] = String(entry.depVersion ?? '')
    }
  }
  return out
}

export function readModuleSpecsStamp(nodeModules) {
  try {
    return JSON.parse(fs.readFileSync(path.join(nodeModules, MODULE_SPECS_STAMP), 'utf8'))
  } catch {
    return null
  }
}

export function writeModuleSpecsStamp(nodeModules, moduleDeps) {
  const specs = moduleSpecsObject(moduleDeps)
  const keys = Object.keys(specs).sort()
  fs.mkdirSync(nodeModules, { recursive: true })
  fs.writeFileSync(
    path.join(nodeModules, MODULE_SPECS_STAMP),
    `${JSON.stringify(specs, keys)}\n`,
    'utf8',
  )
}

export function isCoreTreeCurrent({ npmRoot, nodeModules, missingSpecs }) {
  if (nodeModulesIsEmpty(nodeModules) || workspaceLinksMissing(npmRoot, nodeModules)) {
    return false
  }

  if ((missingSpecs ?? collectMissingCoreInstallSpecs(npmRoot, nodeModules)).length) return false

  const stampPath = coreTreeStampFile(nodeModules)
  if (!fs.existsSync(stampPath)) {
    return false
  }

  let stamped
  try {
    stamped = fs.readFileSync(stampPath, 'utf8').trim()
  } catch {
    return false
  }

  return stamped === lockfileFingerprint(npmRoot)
}
