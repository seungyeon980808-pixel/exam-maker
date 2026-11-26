# 도식(장치·모형·배치 그림) 그리기 도구: SVG로 그리고 헤드리스 브라우저(Chrome·Edge)로 PNG를 뜬다.
# 쓰는 법은 README.md. 장면 파일(예: 작업폴더/그림/도식/draw.py)에서 `from lib import *` 로 쓴다.
#
# 수식 글자(기호·숫자·로마자)는 글꼴 윤곽을 SVG 경로로 박아 넣어 어느 컴퓨터에서 열어도 같게 나온다.
#   1) 한컴 수식 글꼴 HYHWPEQ.TTF가 이 컴퓨터에 있으면 그것(한글 수식과 같은 모양)
#   2) 없으면 함께 든 공개 글꼴 Latin Modern(평가원 수식체와 같은 계열) + KaTeX 이탤릭(그리스 문자)
#   EXAM_MAKER_EQ_FONT 에 HYHWPEQ.TTF 경로를 주면 그것을, latin-modern 을 주면 공개 글꼴만 쓴다.
#   (HYHWPEQ는 한컴 글꼴이라 저장소에 넣지 않는다. 그림 PNG에는 글자 모양만 들어간다.)
import logging, math, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen

HERE = Path(__file__).resolve().parent
logging.getLogger("fontTools").setLevel(logging.ERROR)   # KaTeX 글꼴의 만든 날짜 경고 숨김
for _s in (sys.stdout, sys.stderr):  # 윈도우 명령 창(cp949)에서도 한글이 깨지지 않게
    try: _s.reconfigure(encoding="utf-8")
    except Exception: pass


from locate import find_hwp_eq_font, find_browser   # 같은 폴더(locate.py)


class _Font:
    def __init__(self, path):
        self.path = Path(path)
        self.f = TTFont(str(path))
        self.cm = self.f.getBestCmap()
        self.gs = self.f.getGlyphSet()
        self.hm = self.f["hmtx"]
        self.upm = float(self.f["head"].unitsPerEm)


_EQ = find_hwp_eq_font()
if _EQ:
    FONT_MODE = "hwp"
    _F = _Font(_EQ)
    CM, GS, HM, U = _F.cm, _F.gs, _F.hm, _F.upm
else:
    FONT_MODE = "latin-modern"
    _FN = _Font(HERE / "fonts" / "lmroman10-regular.otf")     # 정자
    _FI = _Font(HERE / "fonts" / "lmroman10-italic.otf")      # 기울임
    _FG = _Font(HERE / "fonts" / "KaTeX_Math-Italic.ttf")     # 기울인 그리스 문자(θ 등)
    CM, GS, HM, U = _FN.cm, _FN.gs, _FN.hm, _FN.upm

ITU = {'B': 0xE086}                      # (HYHWPEQ) 전용 이탤릭 대문자 글리프


def cp(kind, ch):
    """(HYHWPEQ) 글자 → 글꼴 안 코드값. 이 글꼴은 로마자·숫자를 사용자 영역(E000~)에 둔다."""
    if ch == 'θ': return 0xE0A4          # 이탤릭 θ
    if ch == '°': return 0xB0
    if kind == 'it':
        if 'a' <= ch <= 'z': return 0xE0E5 + ord(ch) - 97
        if ch in ITU: return ITU[ch]
    if 'A' <= ch <= 'Z': return 0xE000 + ord(ch) - 65
    if 'a' <= ch <= 'z': return 0xE01A + ord(ch) - 97
    if ch == '0': return 0xE03D
    if '1' <= ch <= '9': return 0xE034 + ord(ch) - 49
    if ord(ch) in CM: return ord(ch)
    raise ValueError(ch)


def _glyph(kind, ch):
    """글자 하나 → (글꼴, 글리프 이름, 기울임 sh)"""
    if FONT_MODE == "hwp":
        if kind == 'it' and 'A' <= ch <= 'Z' and ch not in ITU:
            return _F, CM[0xE000 + ord(ch) - 65], 0.231      # 대문자 이탤릭은 정자를 기울여서
        return _F, CM[cp(kind, ch)], 0.0
    if ch == '-': ch = '−'                                   # 빼기 기호
    o = ord(ch)
    italic = kind == 'it' and (ch.isalpha() or ch in 'θ')
    order = ([_FI, _FG] if italic else [_FN]) + [_FN, _FI, _FG]
    for f in order:
        if o in f.cm:
            return f, f.cm[o], 0.0
    raise ValueError("글꼴에 없는 글자: %r (한글은 kr()로 쓴다)" % ch)


def build(runs, x, y, mode='left'):
    """runs: [(kind,text,size[,dy])], kind='it'(이탤릭) 또는 'nm'(로만). 아래첨자는 size 0.5~0.6배, dy +2~5."""
    items = []; tot = 0.0
    for run in runs:
        kind, t, size = run[:3]; dy = run[3] if len(run) > 3 else 0
        for ch in t:
            if ch == ' ': tot += size * 0.3; continue
            f, g, sh = _glyph(kind, ch)
            items.append((f, g, size / f.upm, tot, dy, sh)); tot += f.hm[g][0] * size / f.upm

    def paths(x0):
        ds = []; bb = [1e9, 1e9, -1e9, -1e9]
        for f, g, s, off, dy, sh in items:
            tt = (s, 0, s * sh, -s, x0 + off, y + dy); sp = SVGPathPen(f.gs, lambda v: f'{v:.2f}'); f.gs[g].draw(TransformPen(sp, tt)); ds.append(sp.getCommands())
            bp = BoundsPen(f.gs); f.gs[g].draw(TransformPen(bp, tt))
            if bp.bounds:
                a, b, c, d = bp.bounds; bb = [min(bb[0], a), min(bb[1], b), max(bb[2], c), max(bb[3], d)]
        return ' '.join(ds), bb
    d, bb = paths(0)
    sh = {'left': x - bb[0], 'center': x - (bb[0] + bb[2]) / 2, 'right': x - bb[2]}[mode]
    return paths(sh)


# ---------------------------------------------------------------- 그리기 조각
BB = {}                                  # 글자 상자 모음(겹침 검사용)


def T(tag, runs, x, y, mode='left'):     # y = 기준선
    d, bb = build(runs, x, y, mode); BB[tag] = bb; return f'<path d="{d}" fill="#000"/>'


def Tb(tag, runs, x, ybot, mode='left'):  # 글자 아래 끝을 ybot에
    d, bb = build(runs, x, 0, mode); return T(tag, runs, x, ybot - bb[3], mode)


def Tm(tag, runs, x, ymid, mode='left'):  # 글자 상자 가운데를 ymid에
    d, bb = build(runs, x, 0, mode); return T(tag, runs, x, ymid - (bb[1] + bb[3]) / 2, mode)


def L(t, s=17):                          # 이름(A, B, P …) — 바로 선 글자 한 줄
    return [('nm', t, s)]


def line(x1, y1, x2, y2, w=1.2, c='#111', d=None):
    da = f' stroke-dasharray="{d}"' if d else ''
    return f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{c}" stroke-width="{w}"{da}/>'


def head(px, py, ux, uy, L, hw, c='#111'):   # 끝점 (px,py), 방향 (ux,uy)
    nx, ny = -uy, ux; bx, by = px - ux * L, py - uy * L
    return f'<polygon points="{px:.2f},{py:.2f} {bx+nx*hw:.2f},{by+ny*hw:.2f} {bx-nx*hw:.2f},{by-ny*hw:.2f}" fill="{c}"/>'


def varrow(x1, y1, x2, y2, w=1.6, c='#6b6b6b', L=10, hw=4.2):   # 속도(회색). 힘은 w=1.2,c='#111',L=7,hw=2.5
    dx, dy = x2 - x1, y2 - y1; n = math.hypot(dx, dy); ux, uy = dx / n, dy / n
    return line(x1, y1, x2 - ux * (L - 1), y2 - uy * (L - 1), w, c) + head(x2, y2, ux, uy, L, hw, c)


def darrow(x1, y1, x2, y2, w=1.2):                               # 치수선(양쪽 머리)
    dx, dy = x2 - x1, y2 - y1; n = math.hypot(dx, dy); ux, uy = dx / n, dy / n
    return line(x1 + ux * 5.5, y1 + uy * 5.5, x2 - ux * 5.5, y2 - uy * 5.5, w) + head(x1, y1, -ux, -uy, 6.5, 2.3) + head(x2, y2, ux, uy, 6.5, 2.3)


DEFS = ('<defs><linearGradient id="gg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c4c4c4"/><stop offset="1" stop-color="#f4f4f4"/></linearGradient>'
        '<linearGradient id="cg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f4f4f4"/><stop offset="1" stop-color="#c4c4c4"/></linearGradient>'
        '<radialGradient id="bl" cx="0.36" cy="0.32" r="0.75"><stop offset="0" stop-color="#e0e0e0"/><stop offset="1" stop-color="#686868"/></radialGradient></defs>')
STYLE = '<style>text{fill:#000}.kr{font-family:\'Malgun Gothic\',\'Noto Sans KR\',\'Nanum Gothic\',sans-serif;font-style:normal;font-size:17px}</style>'
KR_FONTS = "'Apple SD Gothic Neo','Malgun Gothic','Noto Sans KR',sans-serif"


def ball(x, y, r=12): return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="url(#bl)" stroke="#444" stroke-width=".9"/>'


def kr(text, x, y, anchor='start'):      # 한글(17px, 윈도우 맑은 고딕) — 인수인계 v4 모양
    return f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}"><tspan class="kr">{text}</tspan></text>'


def kr2(text, x, y, anchor='start', size=16):   # 한글(크기 지정, 맥 Apple SD Gothic Neo·윈도우 맑은 고딕)
    return (f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" style="font-family:{KR_FONTS};'
            f'font-size:{size}px;fill:#000">{text}</text>')


def svg(name, W, H, els, scale=2):
    Path(name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W*scale}" height="{H*scale}">{STYLE}{DEFS}<rect width="{W}" height="{H}" fill="#fff"/>' + ''.join(els) + '</svg>', encoding='utf8')


def gaps(points):                      # 글자 상자와 선 위 점들 사이 최소 거리
    return {k: round(min(math.hypot(max(b[0] - x, 0, x - b[2]), max(b[1] - y, 0, y - b[3])) for x, y in points), 1) for k, b in BB.items()}


# ---------------------------------------------------------------- PNG 뜨기
def render(name, W=None, H=None, scale=3):
    """svg() 로 만든 SVG 파일 → 같은 이름 .png (흰 바탕, scale 배). 만든 PNG 경로를 돌려준다."""
    import re
    s = Path(name).read_text(encoding='utf8')
    if W is None or H is None:
        m = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', s); W, H = float(m.group(1)), float(m.group(2))
    s = re.sub(r'(<svg[^>]*?) width="[\d.]+" height="[\d.]+"', lambda m: f'{m.group(1)} width="{W*scale:g}" height="{H*scale:g}"', s, count=1)
    base = os.path.splitext(name)[0]
    html = base + '.html'
    Path(html).write_text('<!doctype html><meta charset="utf-8"><style>html,body{margin:0;background:#fff}svg{display:block}</style>' + s, encoding='utf8')
    png = os.path.abspath(base + '.png')
    exe = find_browser()
    if not exe:
        raise RuntimeError("PNG를 뜰 브라우저(Chrome·Edge)를 찾지 못했습니다. 설치하거나 EXAM_MAKER_BROWSER에 실행 파일 경로를 넣으세요.")
    r = subprocess.run([exe, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1',
                        f'--window-size={round(W*scale)},{round(H*scale)}', '--default-background-color=ffffffff',
                        f'--screenshot={png}', Path(html).resolve().as_uri()], capture_output=True, timeout=120)
    if r.returncode != 0 or not os.path.exists(png):
        raise RuntimeError("PNG 뜨기 실패: %s" % (r.stderr.decode('utf8', 'replace')[-400:]))
    return png


if __name__ == '__main__':
    print("수식 글꼴:", _EQ if _EQ else "Latin Modern(함께 든 공개 글꼴)", "·", FONT_MODE)
    print("브라우저:", find_browser() or "없음")
