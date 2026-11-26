// 그래프 설계서(JSON) 정리: 눈금 글자 고치기·마지막 눈금 뒤 여유·곡선 위에 있지 않은 보조선 버리기(AI 없음).
// 설계서는 대화 중에 Claude가 직접 쓴다. 형식은 README.md.
'use strict';

// 눈금 글자 고치기 — a/b는 가로 분수로, 대문자+아래첨자 하나(E_0)는 점 이름으로 오인돼 바로 서므로 {E}_0로 감싸 기울임 유지
function fixTick(t) {
  let s = String(t ?? '').replace(/−/g, '-').trim();
  const neg = s.startsWith('-') ? (s = s.slice(1).trim(), '−') : '';
  const m = /^(.+?)\s*\/\s*(\d+)$/.exec(s); if (m && !/\\frac/.test(s)) s = `\\frac{${m[1]}}{${m[2]}}`;
  s = s.replace(/^([A-Z])(_\{?\d+\}?)$/, '{$1}$2');
  return neg + s;
}

// 식 글(x에 대한 식) → 함수. 허용 낱말만 Math.로 바꾼다.
function exprFn(expr) {
  const e = String(expr).replace(/\^/g, '**').replace(/\b(sin|cos|tan|exp|log|sqrt|abs|min|max|pow|floor|ceil|sign|PI|pi)\b/g, m => 'Math.' + (m === 'pi' ? 'PI' : m));
  return Function('x', 'return ' + e);
}

// x에서 모든 곡선의 y 값(꺾은선은 선형 보간, 식은 정의역 안에서만)
function curveYs(p, x) {
  const ys = [];
  for (const s of p.series || []) {
    if (s.points && s.points.length > 1) {
      for (let i = 0; i + 1 < s.points.length; i++) { const [a, b] = [s.points[i], s.points[i + 1]]; if ((x - a[0]) * (x - b[0]) <= 0 && a[0] !== b[0]) ys.push(a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])); else if (a[0] === x) ys.push(a[1]); }
    } else if (s.expr) {
      const d = s.domain || [p.xMin, p.xMax]; if (x < d[0] - 1e-9 || x > d[1] + 1e-9) continue;
      try { ys.push(exprFn(s.expr)(x)); } catch {}
    }
  }
  return ys.filter(Number.isFinite);
}

// 설계서 검사: 그릴 수 없는 곳(오류)과 의심스러운 곳(주의)을 한국어로 돌려준다.
function check(p) {
  const err = [], warn = [];
  if (!p || typeof p !== 'object' || Array.isArray(p)) return { err: ['설계서가 JSON 객체가 아닙니다.'], warn };
  for (const k of ['xMin', 'xMax', 'yMin', 'yMax']) if (!Number.isFinite(+p[k])) err.push(`${k}가 숫자가 아닙니다.`);
  if (+p.xMin >= +p.xMax) err.push('xMin이 xMax보다 작아야 합니다.');
  if (+p.yMin >= +p.yMax) err.push('yMin이 yMax보다 작아야 합니다.');
  if (p.xLog && !(+p.xMin > 0)) err.push('xLog일 때 xMin은 0보다 커야 합니다.');
  if (p.yLog && !(+p.yMin > 0)) err.push('yLog일 때 yMin은 0보다 커야 합니다.');
  if (!(p.series || []).length && !(p.marks || []).length) err.push('series(곡선)나 marks(점)가 하나는 있어야 합니다.');
  (p.series || []).forEach((s, i) => {
    if (s.points && s.points.length > 1) return;
    if (!s.expr) { err.push(`series[${i}]에 expr(식)도 points(점 목록)도 없습니다.`); return; }
    try { const f = exprFn(s.expr), d = s.domain || [p.xMin, p.xMax]; if (!Number.isFinite(f((d[0] + d[1]) / 2))) warn.push(`series[${i}] 식 「${s.expr}」이 구간 가운데에서 숫자가 아닙니다.`); }
    catch (e) { err.push(`series[${i}] 식 「${s.expr}」을 읽지 못했습니다(${e.message}).`); }
  });
  const span = (+p.yMax - +p.yMin) || 1;
  for (const m of p.marks || []) {
    if (+m.x < +p.xMin || +m.x > +p.xMax || +m.y < +p.yMin || +m.y > +p.yMax) warn.push(`점 ${m.name || ''}(${m.x}, ${m.y})이 축 범위 밖입니다.`);
  }
  for (const g of p.guides || []) {
    const ys = curveYs(p, +g.x);
    if (ys.length && !ys.some(y => Math.abs(y - g.y) < span * 0.03)) warn.push(`보조선 점 (${g.x}, ${g.y})이 곡선 위에 있지 않아 빠집니다(그 x에서 곡선 값 ${ys.map(y => +y.toFixed(3)).join(', ')}).`);
  }
  return { err, warn };
}

// 그리기 전 정리(AI 없음): 눈금 글자·핵심 값 표시, 마지막 눈금 뒤 여유, 곡선 위에 있지 않은 보조선 버림
// 값 0 눈금은 원점과 겹치므로 버린다(axisAt:'min'이면 0이 축 중간에 오므로 남긴다).
// 눈금 key: 겹쳐도 빼지 않는 값. keyValues(또는 설계서 keyText) 글에 그 눈금 글자가 들어 있거나, 눈금에 "keep": true를 주면 key.
function prepare(p0, keyValues) {
  const p = JSON.parse(JSON.stringify(p0)); delete p.collisions; delete p.verified;
  const clean = s => String(s ?? '').replace(/\\;/g, ' ');
  p.labelX = clean(p.labelX); p.labelY = clean(p.labelY);
  const key = String(keyValues || p.keyText || '').replace(/\s/g, '');
  for (const k of ['xTicks', 'yTicks']) {
    p[k] = (p[k] || []).filter(t => Number.isFinite(+t.value) && (p.axisAt === 'min' || Math.abs(+t.value) > 1e-9)).map(t => ({ ...t, value: +t.value, label: fixTick(t.label) }));
    p[k].forEach(t => { const bare = String(t.label).replace(/\\frac|[{}\\\s]/g, ''); t.key = t.keep === true || (!!bare && key.includes(bare)); });
  }
  const room = (ax, mn, mx) => { const vs = (p[ax] || []).map(t => t.value); const top = Math.max(...vs, -Infinity); if (Number.isFinite(top)) { const span = p[mx] - p[mn]; if (p[mx] < top + span * 0.1) p[mx] = top + span * 0.12; } };
  room('xTicks', 'xMin', 'xMax'); room('yTicks', 'yMin', 'yMax');
  const span = (p.yMax - p.yMin) || 1;
  p.guides = (p.guides || []).filter(g => Number.isFinite(+g.x) && Number.isFinite(+g.y)).filter(g => { const ys = curveYs(p, +g.x); return !ys.length || ys.some(y => Math.abs(y - g.y) < span * 0.03); });
  return p;
}

module.exports = { fixTick, exprFn, curveYs, check, prepare };
