import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const scriptDir = path.dirname(fileURLToPath(import.meta.url));
const frontendRoot = path.resolve(scriptDir, '..');

if (process.platform === 'win32' && !process.env.ESBUILD_BINARY_PATH) {
  const esbuildPath = path.join(frontendRoot, 'node_modules', '@esbuild', 'win32-x64', 'esbuild.exe');
  if (fs.existsSync(esbuildPath)) {
    process.env.ESBUILD_BINARY_PATH = esbuildPath;
  }
}

const viteBin = path.join(frontendRoot, 'node_modules', 'vite', 'bin', 'vite.js');
const args = process.argv.slice(2);
const child = spawn(process.execPath, [viteBin, ...args], {
  stdio: 'inherit',
  env: process.env,
});

child.on('exit', (code) => {
  process.exit(code ?? 0);
});
