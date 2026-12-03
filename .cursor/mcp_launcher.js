#!/usr/bin/env node
/**
 * Кроссплатформенный launcher для MCP Python серверов.
 * Node.js не зависит от line endings и работает везде, где есть npx.
 * Windows: Python из окружения проекта | Linux/macOS: python3
 */
import { spawn } from 'child_process';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const projectRoot = path.resolve(__dirname, '..');
const wrapperPath = path.join(__dirname, 'mcp_python_wrapper.py');
const pythonCmd = process.platform === 'win32'
  ? path.join(projectRoot, 'virtual_env', 'python', 'Scripts', 'python.exe')
  : 'python3';
const scriptArgs = process.argv.slice(2);

const proc = spawn(pythonCmd, [wrapperPath, ...scriptArgs], {
  cwd: projectRoot,
  stdio: 'inherit',
});

proc.on('error', (err) => {
  console.error(`MCP launcher: failed to run ${pythonCmd}:`, err.message);
  process.exit(1);
});

proc.on('exit', (code, signal) => {
  process.exit(code != null ? code : signal ? 1 : 0);
});
