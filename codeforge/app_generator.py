"""
Vulcan's real code generator (demo-grade).

Unlike scripts/code-generator.py (which emits TypeScript that imports files it never
creates and therefore cannot compile), this produces a small but *complete and runnable*
Node service with zero third-party dependencies, plus a real test suite that exercises it.
The point: the end-to-end run executes real code and reports measured results.
"""

from __future__ import annotations

from pathlib import Path

SERVER = r'''import { createServer } from 'node:http';

const store = new Map();
let seq = 0;

function send(res, status, body) {
  if (status === 204) { res.writeHead(204); return res.end(); }
  res.writeHead(status, { 'content-type': 'application/json' });
  res.end(JSON.stringify(body));
}

async function readJson(req) {
  const chunks = [];
  for await (const c of req) chunks.push(c);
  return chunks.length ? JSON.parse(Buffer.concat(chunks).toString()) : {};
}

export function createApp() {
  return createServer(async (req, res) => {
    try {
      const url = new URL(req.url, 'http://localhost');
      const parts = url.pathname.split('/').filter(Boolean);

      if (req.method === 'GET' && url.pathname === '/health') {
        return send(res, 200, { status: 'ok' });
      }
      if (parts[0] !== '__RESOURCE__') return send(res, 404, { error: 'not_found' });

      if (parts.length === 1) {
        if (req.method === 'GET') return send(res, 200, { data: [...store.values()] });
        if (req.method === 'POST') {
          const body = await readJson(req);
          if (typeof body.title !== 'string' || body.title.trim() === '') {
            return send(res, 400, { error: 'title_required' });
          }
          const item = { id: ++seq, title: body.title, done: false };
          store.set(item.id, item);
          return send(res, 201, { data: item });
        }
      }
      if (parts.length === 2) {
        const id = Number(parts[1]);
        const item = store.get(id);
        if (!item) return send(res, 404, { error: 'not_found' });
        if (req.method === 'GET') return send(res, 200, { data: item });
        if (req.method === 'DELETE') { store.delete(id); return send(res, 204); }
      }
      return send(res, 405, { error: 'method_not_allowed' });
    } catch (err) {
      return send(res, 400, { error: 'bad_request', detail: String(err.message) });
    }
  });
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const port = process.env.PORT || 3000;
  createApp().listen(port, () => console.log(`listening on ${port}`));
}
'''

TEST = r'''import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { createApp } from './server.mjs';

let server, base;
before(async () => {
  server = createApp();
  await new Promise((r) => server.listen(0, r));
  base = `http://localhost:${server.address().port}`;
});
after(() => server.close());

test('health check returns ok', async () => {
  const res = await fetch(`${base}/health`);
  assert.equal(res.status, 200);
  assert.deepEqual(await res.json(), { status: 'ok' });
});

test('create then fetch a __RESOURCE_SINGULAR__', async () => {
  const created = await fetch(`${base}/__RESOURCE__`, {
    method: 'POST', body: JSON.stringify({ title: 'ship the demo' }),
  });
  assert.equal(created.status, 201);
  const { data } = await created.json();
  assert.equal(data.title, 'ship the demo');
  const got = await fetch(`${base}/__RESOURCE__/${data.id}`);
  assert.equal(got.status, 200);
});

test('rejects an empty title', async () => {
  const res = await fetch(`${base}/__RESOURCE__`, {
    method: 'POST', body: JSON.stringify({ title: '' }),
  });
  assert.equal(res.status, 400);
});

test('404 for a missing __RESOURCE_SINGULAR__', async () => {
  const res = await fetch(`${base}/__RESOURCE__/99999`);
  assert.equal(res.status, 404);
});
'''

PACKAGE_JSON = '''{
  "name": "__NAME__",
  "version": "0.1.0",
  "type": "module",
  "private": true,
  "scripts": {
    "start": "node server.mjs",
    "test": "node --test"
  }
}
'''


def generate(out_dir: str | Path, resource: str = "todos") -> list[Path]:
    """Write a runnable service + test suite. Returns the paths created."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    singular = resource[:-1] if resource.endswith("s") else resource

    files = {
        "server.mjs": SERVER.replace("__RESOURCE__", resource),
        "server.test.mjs": TEST.replace("__RESOURCE__", resource).replace(
            "__RESOURCE_SINGULAR__", singular
        ),
        "package.json": PACKAGE_JSON.replace("__NAME__", f"codeforge-{resource}-api"),
    }
    written = []
    for name, content in files.items():
        path = out / name
        path.write_text(content)
        written.append(path)
    return written


if __name__ == "__main__":
    import sys
    target = sys.argv[1] if len(sys.argv) > 1 else "/tmp/codeforge-app"
    for p in generate(target):
        print("generated", p)
