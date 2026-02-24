import http from 'node:http';
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const scriptDir = path.dirname(fileURLToPath(import.meta.url));
const frontendRoot = path.resolve(scriptDir, '..');
const port = Number(process.env.PORT || 5173);

const server = http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url || '/', `http://${req.headers.host || 'localhost'}`);
    let pathname = url.pathname;
    if (pathname === '/') {
      pathname = '/index.html';
    }

    const resolvedPath = path.resolve(frontendRoot, `.${pathname}`);
    if (!resolvedPath.startsWith(frontendRoot)) {
      res.writeHead(403, { 'Content-Type': 'text/plain; charset=utf-8' });
      res.end('Forbidden');
      return;
    }

    const data = await fs.readFile(resolvedPath);
    const contentType = resolvedPath.endsWith('.html')
      ? 'text/html; charset=utf-8'
      : resolvedPath.endsWith('.js') || resolvedPath.endsWith('.jsx')
        ? 'application/javascript; charset=utf-8'
        : 'application/octet-stream';
    res.writeHead(200, { 'Content-Type': contentType });
    res.end(data);
  } catch (err) {
    if (err && err.code === 'ENOENT') {
      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
      res.end('Not found');
      return;
    }
    res.writeHead(500, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end('Server error');
  }
});

server.listen(port, () => {
  console.log(`Dev server running at http://localhost:${port}`);
});
