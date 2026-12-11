# 도식 예시(지어낸 장면): 빗면 위의 수레와 속도·힘 화살표, 치수선, 각도.
# 실행: python example.py [출력 폴더]   → 빗면_예시.svg / .png
# 실제 출제에서는 이 파일을 작업 폴더(그림/도식/)로 복사해 장면 함수만 바꿔 쓴다.
import math, os, sys
# lib.py 자리: 이 파일 옆 → 설치된 exam-maker 플러그인 안. 다른 곳이면 EXAM_MAKER_DIAGRAM 에 폴더 경로.
for _d in (os.environ.get('EXAM_MAKER_DIAGRAM'), os.path.dirname(os.path.abspath(__file__)),
           os.path.join(os.path.expanduser('~'), '.claude', 'plugins', 'marketplaces', 'exam-maker', 'skills', 'exam-maker', 'scripts', 'diagram')):
    if _d and os.path.isfile(os.path.join(_d, 'lib.py')):
        sys.path.insert(0, _d); break
from lib import *


def incline(out):
    BB.clear()
    W, H = 540, 260
    x0, y0, x1 = 40, 220, 470                     # 빗면 아래 왼쪽, 오른쪽 끝
    th = math.radians(25)
    y1 = y0 - (x1 - x0) * math.tan(th)
    els = []
    # 빗면(회색 삼각형)과 바닥
    els.append(f'<polygon points="{x0},{y0} {x1},{y0} {x1},{y1:.1f}" fill="url(#gg)" stroke="#111" stroke-width="1.2"/>')
    els.append(line(20, y0, 500, y0, 1.2))
    # 수레(빗면을 따라 기울인 상자 + 바퀴)
    s = 0.45                                        # 빗면 위 자리(0~1)
    cx, cy = x0 + (x1 - x0) * s, y0 - (x1 - x0) * s * math.tan(th)
    ux, uy = math.cos(th), -math.sin(th)            # 빗면 위쪽 방향
    nx, ny = uy, -ux                                # 빗면에서 위로 수직
    deg = -math.degrees(th)
    els.append(f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({deg:.1f})">'
               f'<rect x="-34" y="-34" width="68" height="26" fill="#d6d6d6" stroke="#111" stroke-width="1.2"/>'
               f'<circle cx="-20" cy="-6" r="6" fill="#fff" stroke="#111" stroke-width="1.2"/>'
               f'<circle cx="20" cy="-6" r="6" fill="#fff" stroke="#111" stroke-width="1.2"/></g>')
    els.append(Tm('A', L('A'), cx + nx * 21, cy + ny * 21, 'center'))
    # 속도(회색, 빗면 위쪽) — 물리량 기호는 기울임, 첨자는 정자
    bx, by = cx + nx * 48 + ux * 10, cy + ny * 48 + uy * 10
    els.append(varrow(bx, by, bx + ux * 70, by + uy * 70))
    els.append(T('v0', [('it', 'v', 17), ('nm', '0', 10, 4)], bx + ux * 74 + 6, by + uy * 74 - 4))
    # 중력(검정, 아래)
    els.append(varrow(cx + nx * 21, cy + ny * 21 + 14, cx + nx * 21, cy + ny * 21 + 70, 1.2, '#111', 7, 2.5))
    els.append(T('mg', [('it', 'mg', 17)], cx + nx * 21 + 8, cy + ny * 21 + 72))
    # 각도 θ
    r = 46
    ax, ay = x0 + r * math.cos(th), y0 - r * math.sin(th)
    els.append(f'<path d="M{x0 + r},{y0} A{r},{r} 0 0 0 {ax:.1f},{ay:.1f}" fill="none" stroke="#111" stroke-width="1"/>')
    els.append(Tm('th', [('it', 'θ', 16)], x0 + r + 14, y0 - 9, 'center'))
    # 높이 치수선과 값(수치+단위는 정자, 붙여 씀)
    els.append(darrow(x1 + 22, y1, x1 + 22, y0))
    els.append(Tm('h', [('nm', '2m', 15)], x1 + 30, (y0 + y1) / 2))
    els.append(kr2('빗면', x0 + 150, y0 + 28, 'middle', 14))
    p = os.path.join(out, '빗면_예시.svg')
    svg(p, W, H, els)
    return render(p, W, H)


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    print('수식 글꼴:', FONT_MODE)
    print(incline(out))
    print('글자 상자와 빗면 사이 거리:', gaps([(40 + (470 - 40) * k / 50, 220 - (470 - 40) * k / 50 * math.tan(math.radians(25))) for k in range(51)]))
