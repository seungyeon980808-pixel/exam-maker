# 도식 — SVG로 그리고 브라우저로 PNG 뜨기

장치·모형·배치·화살표처럼 **선과 도형으로 정확히 그릴 수 있는 그림**은 Claude가 장면 파일(파이썬)을 써서 직접 그린다.
GPT 그림보다 치수·각도·글자 규칙이 정확하고, 고치기 쉽다. 사진·생물 삽화처럼 손그림 느낌이 필요한 것은 그림 엔진(`5e-figure`)으로.

```
cp <스킬>/scripts/diagram/example.py 작업폴더/그림/도식/draw.py   # 예시를 복사해 장면 함수만 바꾼다
python 작업폴더/그림/도식/draw.py 작업폴더/그림/도식                 # → *.svg, *.png
python <스킬>/scripts/diagram/lib.py                              # 수식 글꼴·브라우저 확인
```
예시 첫머리가 lib.py를 이 파일 옆 → 설치된 플러그인 폴더(`~/.claude/plugins/marketplaces/exam-maker/…/scripts/diagram`) 순으로 찾는다. 다른 곳이면 `EXAM_MAKER_DIAGRAM`에 폴더 경로.
만든 PNG는 반드시 열어(Read) 보고 겹침·과학적 오류·글자 규칙을 확인한다. `gaps(점 목록)`으로 글자 상자와 선 사이 거리를 숫자로도 볼 수 있다.

필요한 것: 파이썬 `fonttools`(`python -m pip install fonttools`), Chrome 또는 Edge(윈도우는 Edge가 늘 있음). 브라우저 위치가 다르면 `EXAM_MAKER_BROWSER`에 실행 파일 경로.

## 도구(`from lib import *`)

| 이름 | 하는 일 |
|---|---|
| `svg(파일, W, H, 조각들)` | 흰 바탕 SVG 저장(좌표 단위 px, 원점 왼쪽 위) |
| `render(파일, W, H, scale=3)` | SVG → 같은 이름 PNG(3배). PNG 경로를 돌려준다 |
| `T(이름, runs, x, y, mode)` | 수식 글자. y는 기준선, mode `left`·`center`·`right` |
| `Tm(…)` / `Tb(…)` | 글자 상자 가운데 / 아래 끝을 y에 맞춤 |
| runs | `[('it','v',17), ('nm','0',10,4)]` — `it` 기울임(물리량 기호), `nm` 정자(이름·숫자·단위·첨자), 크기, 아래로 내림(첨자 dy) |
| `L('A')` | 이름 한 줄(정자 17px) |
| `kr2(글, x, y, anchor, size)` | 한글(맥 Apple SD Gothic Neo, 윈도우 맑은 고딕). `kr()`은 17px 맑은 고딕 |
| `line(x1,y1,x2,y2,w,색,점선)` | 선. 점선은 `'4 3'` |
| `varrow(…)` | 속도 화살표(회색 굵게). 힘은 `varrow(…, 1.2, '#111', 7, 2.5)` |
| `darrow(…)` | 치수선(양쪽 화살촉) |
| `head(…)` | 화살촉만 |
| `ball(x, y, r)` | 입체 공(회색 그러데이션) |
| `DEFS` | 그러데이션 `url(#gg)`(위 진함)·`url(#cg)`(아래 진함)·`url(#bl)`(공) |
| `BB`, `gaps(pts)` | 놓은 글자 상자 모음, 글자와 점들 사이 최소 거리 |

그림 규칙: 흑백(회색 단계만), 그림 안 설명 문장 금지, (가)(나) 장면은 파일을 따로, 수치+단위는 정자로 붙여 씀(`2m`), 물리량 기호는 기울임, 첨자는 정자.

## 수식 글꼴

글자는 글꼴 윤곽을 SVG 경로로 박아 넣으므로 PNG·SVG 모두 어느 컴퓨터에서 열어도 같다.
1. 이 컴퓨터에 한컴 수식 글꼴 **HYHWPEQ.TTF**가 있으면 그것을 쓴다(한글 수식과 같은 모양). 찾는 곳: 사용자·시스템 글꼴 폴더(`~/Library/Fonts`, `C:\Windows\Fonts` 등), 한컴오피스 설치 폴더. `EXAM_MAKER_EQ_FONT`로 경로를 줄 수 있다. 한컴 글꼴이라 저장소에는 넣지 않는다.
2. 없으면 함께 든 공개 글꼴 **Latin Modern**(평가원 수식체 계열, GUST Font License) + 그리스 문자는 **KaTeX Math Italic**(MIT)을 쓴다. `EXAM_MAKER_EQ_FONT=latin-modern`이면 HYHWPEQ가 있어도 공개 글꼴로 그린다(다른 컴퓨터와 같은 모양 확인용).

두 글꼴은 글자 폭이 조금 달라 글자 자리가 1px 안팎 움직인다. 글자를 선에 바싹 붙인 그림은 다른 컴퓨터에서 다시 그리면 `gaps`로 한 번 더 확인한다.

## 한계

- 한글은 `<text>`(시스템 글꼴)라 컴퓨터마다 글꼴이 다를 수 있다(맥·윈도우 모두 고딕 계열로 나옴).
- 곡면·입체·생물 그림처럼 손그림 느낌이 필요한 것은 이 도구로 그리지 않는다.
- 글자 자리는 자동으로 피하지 않는다. 좌표로 놓고 그림을 보며 고친다.
