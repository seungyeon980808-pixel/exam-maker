#!/usr/bin/env node
// 그래프 설계서(JSON) → PNG. 값대로 그리는 평가원식 그래프(AI 없음).
//   node draw.cjs 설계.json 출력.png [설계2.json 출력2.png …] [--keys "정확해야 할 값"] [--check]
//   --keys  : 겹쳐도 빼면 안 되는 눈금 값(설계서 keyText 대신). 예: --keys "(1,700) (2,1400)"
//   --check : 그리지 않고 설계서 검사만
//   --setup : 도구 설치·브라우저 확인만(설치 스크립트·doctor.py가 씀)
// 처음 한 번 ~/.exam-maker/graph 에 katex·playwright-core를 설치한다(EXAM_MAKER_HOME으로 바꿀 수 있음).
// 브라우저는 playwright 자체 Chromium → Chrome → Edge 순으로 찾는다(EXAM_MAKER_BROWSER로 직접 지정 가능).
// 모듈로 쓰기: const G = require('./draw.cjs'); const g = await G.open(); await g.draw(plan, 'out.png'); await g.close();
'use strict';
const fs = require('node:fs'), path = require('node:path'), os = require('node:os');
const { spawnSync } = require('node:child_process');
const { createRequire } = require('node:module');
const { pathToFileURL } = require('node:url');
const GP = require('./plan.cjs');

for (const s of [process.stdout, process.stderr]) try { s.setDefaultEncoding?.('utf8'); } catch {}
const DEPS = { katex: '0.16.11', 'playwright-core': '1.62.1' };
const HOME = process.env.EXAM_MAKER_HOME || path.join(os.homedir(), '.exam-maker');
const DIR = path.join(HOME, 'graph');

// katex·playwright-core 준비(없으면 설치). 설치 안내는 stderr로.
function deps() {
  const want = Object.entries(DEPS);
  const have = name => { try { return JSON.parse(fs.readFileSync(path.join(DIR, 'node_modules', name, 'package.json'), 'utf8')).version; } catch { return null; } };
  if (want.some(([n, v]) => have(n) !== v)) {
    fs.mkdirSync(DIR, { recursive: true });
    if (!fs.existsSync(path.join(DIR, 'package.json'))) fs.writeFileSync(path.join(DIR, 'package.json'), '{"name":"exam-maker-graph","private":true}\n');
    console.error(`[exam-maker] 그래프 도구 준비 중(처음 한 번): ${want.map(([n, v]) => n + '@' + v).join(' ')} → ${DIR}`);
    const r = spawnSync('npm', ['install', '--no-audit', '--no-fund', '--prefix', DIR, ...want.map(([n, v]) => `${n}@${v}`)], {
      stdio: ['ignore', process.stderr, process.stderr], shell: process.platform === 'win32',
    });
    if (r.status !== 0 || want.some(([n, v]) => have(n) !== v)) throw new Error('그래프 도구 설치 실패: Node.js(npm)가 설치되어 있는지, 인터넷이 되는지 확인하세요.');
  }
  return createRequire(path.join(DIR, 'package.json'));
}

// 이 컴퓨터의 Chrome·Edge·Chromium 실행 파일 후보
function browserCandidates() {
  const env = process.env, out = [];
  if (env.EXAM_MAKER_BROWSER) out.push(env.EXAM_MAKER_BROWSER);
  if (process.platform === 'win32') {
    for (const base of [env.PROGRAMFILES, env['PROGRAMFILES(X86)'], env.LOCALAPPDATA].filter(Boolean)) {
      out.push(path.join(base, 'Google', 'Chrome', 'Application', 'chrome.exe'));
      out.push(path.join(base, 'Microsoft', 'Edge', 'Application', 'msedge.exe'));
    }
  } else if (process.platform === 'darwin') {
    for (const app of ['Google Chrome', 'Microsoft Edge', 'Chromium', 'Brave Browser']) {
      out.push(`/Applications/${app}.app/Contents/MacOS/${app}`);
      out.push(path.join(os.homedir(), 'Applications', `${app}.app`, 'Contents', 'MacOS', app));
    }
  } else {
    out.push('/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/usr/bin/microsoft-edge', '/snap/bin/chromium');
  }
  return out;
}

async function launch(chromium) {
  const tried = [];
  if (!process.env.EXAM_MAKER_BROWSER) {
    try { return await chromium.launch(); } catch (e) { tried.push('playwright Chromium(설치 안 됨)'); }
  }
  for (const exe of browserCandidates()) {
    if (!fs.existsSync(exe)) continue;
    try { return await chromium.launch({ executablePath: exe }); } catch (e) { tried.push(`${exe}: ${String(e.message).split('\n')[0]}`); }
  }
  throw new Error('그래프를 그릴 브라우저를 찾지 못했습니다. Chrome이나 Edge를 설치하거나, EXAM_MAKER_BROWSER에 실행 파일 경로를 넣으세요.\n  시도: ' + tried.join('\n  '));
}

async function open() {
  const req = deps();
  const { chromium } = req('playwright-core');
  // page.html을 설치 폴더로 옮겨 쓴다: katex는 그 폴더 node_modules에서, 글꼴은 이 저장소 fonts/에서
  const fontsUrl = pathToFileURL(path.join(__dirname, 'fonts')).href + '/';
  const html = fs.readFileSync(path.join(__dirname, 'page.html'), 'utf8').replace(/url\(fonts\//g, `url(${fontsUrl}`);
  const pageFile = path.join(DIR, 'page.html');
  fs.writeFileSync(pageFile, html);
  const browser = await launch(chromium);
  const pageUrl = pathToFileURL(pageFile).href;
  const first = await browser.newPage();
  await first.goto(pageUrl);
  const ok = await first.evaluate(() => typeof window.katex === 'object'); await first.close();
  if (!ok) throw new Error('katex를 불러오지 못했습니다: ' + DIR);

  // 정리된 설계 → PNG Buffer + 겹침 보고.
  // 그래프마다 새 쪽(page)을 연다. 글자 자리는 draw() 안에서 글자 크기를 재서 정하는데, 수식 글꼴(woff2)은
  // 한 번의 draw() 안에서는 다 불러와지지 않아 늘 대체 글꼴 크기로 잰다. 엔진의 자리 값이 이 상태에 맞춰져 있어서,
  // 같은 쪽에서 둘째 그래프부터(글꼴을 이미 불러온 상태) 글자 상자가 크게 재져 축 이름이 눈금과 겹치던 것을 막는다.
  async function drawPrepared(prepared) {
    const page = await browser.newPage({ viewport: { width: 1600, height: 1200 }, deviceScaleFactor: 2 });
    try {
      await page.goto(pageUrl);
      const r = await page.evaluate(pp => window.draw(pp), prepared);
      await page.evaluate(() => document.fonts.ready);
      const buf = await (await page.$('#stage')).screenshot();
      return { png: buf, collisions: { n: r.n, list: r.report } };
    } finally { await page.close(); }
  }
  // 설계서 → (정리) → PNG 파일. 돌려주는 값: { prepared, collisions, warn }
  async function draw(plan, outPng, { keyValues = '', raw = false } = {}) {
    const { err, warn } = GP.check(plan);
    if (err.length) { const e = new Error('설계서 오류:\n  ' + err.join('\n  ')); e.code = 'GRAPH_PLAN'; throw e; }
    const prepared = raw ? plan : GP.prepare(plan, keyValues);
    const r = await drawPrepared(prepared);
    if (outPng) { fs.mkdirSync(path.dirname(path.resolve(outPng)), { recursive: true }); fs.writeFileSync(outPng, r.png); }
    return { prepared, collisions: r.collisions, warn, png: r.png };
  }
  return { draw, drawPrepared, prepare: GP.prepare, close: () => browser.close() };
}

async function main(argv) {
  const files = [], opt = { keys: '', check: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--keys') opt.keys = argv[++i] || '';
    else if (a === '--check') opt.check = true;
    else if (a === '--setup') opt.setup = true;
    else if (a === '-h' || a === '--help') { console.log(fs.readFileSync(__filename, 'utf8').split('\n').slice(1, 10).join('\n')); return 0; }
    else files.push(a);
  }
  if (opt.setup) {
    const { chromium } = deps()('playwright-core');
    const b = await launch(chromium); const v = b.version(); await b.close();
    console.log(`✅ 그래프 도구 준비됨 (${DIR}, 브라우저 ${v})`); return 0;
  }
  const pairs = [];
  if (opt.check) for (const f of files) pairs.push([f, null]);
  else {
    if (!files.length || files.length % 2) { console.error('쓰는 법: node draw.cjs 설계.json 출력.png [설계2.json 출력2.png …] [--keys "값"] [--check]'); return 2; }
    for (let i = 0; i < files.length; i += 2) pairs.push([files[i], files[i + 1]]);
  }
  const read = f => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch (e) { throw new Error(`${f}: JSON을 읽지 못했습니다(${e.message})`); } };
  let bad = 0;
  if (opt.check) {
    for (const [f] of pairs) {
      const { err, warn } = GP.check(read(f));
      console.log(`${err.length ? '❌' : '✅'} ${f}`); for (const m of err) console.log('  오류: ' + m); for (const m of warn) console.log('  주의: ' + m);
      bad += err.length ? 1 : 0;
    }
    return bad ? 1 : 0;
  }
  const g = await open();
  try {
    for (const [f, out] of pairs) {
      try {
        const r = await g.draw(read(f), out, { keyValues: opt.keys });
        const c = r.collisions;
        console.log(`✅ ${out}  ${c.n ? `겹침 ${c.n}` : '겹침 없음'}${c.list.length ? ' — ' + c.list.join(', ') : ''}`);
        for (const m of r.warn) console.log('  주의: ' + m);
      } catch (e) { bad++; console.error(`❌ ${f}: ${e.message}`); }
    }
  } finally { await g.close(); }
  return bad ? 1 : 0;
}

module.exports = { open, prepare: GP.prepare, check: GP.check, deps, browserCandidates };
if (require.main === module) main(process.argv.slice(2)).then(c => process.exit(c), e => { console.error('❌ ' + e.message); process.exit(1); });
