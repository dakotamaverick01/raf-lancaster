// Claude's review tool: serves the repo locally, opens it in headless Chrome at 844x390 (phone held
// sideways), taps "board", and saves three screenshots (start view, at the door, looking forward
// from the back) with the on-screen readout for each. Headless fps is meaningless; draws/tris are real.
// Not part of the site. One-time setup in a scratch folder (outside the repo, no package.json here):
//   mkdir -p /tmp/w7deps && cd /tmp/w7deps && npm init -y && npm i three@0.169.0 playwright-core
// Usage:  node tools/shoot.mjs <repoDir> <outPrefix> ["?look=b"]     (W7_DEPS overrides /tmp/w7deps)
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
import { createRequire } from 'node:module';
const require = createRequire((process.env.W7_DEPS || '/tmp/w7deps') + '/');
const { chromium } = require('playwright-core');
const [repo, out] = process.argv.slice(2);
const THREE_DIR = (process.env.W7_DEPS || '/tmp/w7deps') + '/node_modules/three';
const types = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.html': 'text/html' };
const srv = http.createServer((req, res) => {
  let u = decodeURIComponent(req.url.split('?')[0]);
  let file = u.startsWith('/three/') ? path.join(THREE_DIR, u.slice(7)) : path.join(repo, u === '/' ? 'index.html' : u);
  if (!fs.existsSync(file)) { res.writeHead(404); return res.end(); }
  let body = fs.readFileSync(file);
  if (file.endsWith('index.html')) body = body.toString()
    .replace("https://cdn.jsdelivr.net/npm/three@0.169.0/build/three.module.js", "/three/build/three.module.js").replace("https://cdn.jsdelivr.net/npm/three@0.169.0/examples/jsm/", "/three/examples/jsm/");
  res.writeHead(200, { 'content-type': types[path.extname(file)] || 'application/octet-stream' }); res.end(body);
}).listen(0);
const port = srv.address().port;
const browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 844, height: 390 } });
page.on('pageerror', (e) => console.log('PAGE ERROR', e.message));
page.on('console', (m) => m.type() === 'error' && !m.text().includes('404') && console.log('CONSOLE', m.text()));
// Each view is a fresh page load with ?cam=x,z,yaw,pitch (see main.js). Extra query from argv[4].
// "trailer" as argv[4] shoots the six fixed TRAILER SHOTS (PLAN.md, "Visual upgrade"): same spots and
// moments every pass, so before/after shows whether a pass really changed the picture.
const TRAILER = {
  t1_aisle: 'story&t=45&look=a',                          // boarding light, front of aisle looking aft at the stick
  t2_faces: 'story&t=60&cam=0.1,-1.6,1.9,-0.12',         // close on seated men, starboard bench
  t3_coast: 'story&t=128&cam=0.25,0.4,1.57,-0.15',       // across the aisle at the port bench and windows, coast below
  t4_flak: 'story&t=165&cam=-0.2,1.0,2.05,-0.05',        // flak, looking aft toward the door
  t5_red: 'story&t=214',                                  // red light, stick standing, from the front
  t6_door: 'story&t=272',                                 // green light: the stick heads for the door
};
const trailer = process.argv[4] === 'trailer';
const extra = ((trailer ? process.argv[5] : process.argv[4]) || '').replace(/^\?/, ''); // trailer: optional 5th arg, e.g. grade=2
const VIEWS = process.env.W7_VIEW ? { custom: process.env.W7_VIEW } : trailer ? TRAILER : {
  start: '',                          // the real starting position: front of the aisle, looking aft
  door: 'cam=-0.2,1.0,2.05,0.08',    // mid-aisle, looking aft at the jump door
  fwd: 'cam=0,3.3,0,0',               // from the back of the aisle, looking forward
};
for (const [name, q] of Object.entries(VIEWS)) {
  const query = [extra, q].filter(Boolean).join('&');
  await page.goto(`http://localhost:${port}/${query ? '?' + query : ''}`);
  await page.waitForSelector('#go');
  await page.click('#go');
  await page.waitForTimeout(4500);
  console.log(name, '|', (await page.textContent('#perf')).replace('\n', ' | '));
  await page.screenshot({ path: `${out}-${name}.png` });
}
await browser.close(); srv.close();
