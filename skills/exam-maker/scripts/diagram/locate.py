# 수식 글꼴(HYHWPEQ)·브라우저(Chrome·Edge) 찾기. fonttools 없이 돌아서 doctor.py도 쓴다.
import glob, os, sys
from pathlib import Path


def find_hwp_eq_font():
    """이 컴퓨터의 HYHWPEQ.TTF(한컴오피스 수식 글꼴) 경로. 없으면 None"""
    env = os.environ.get("EXAM_MAKER_EQ_FONT")
    if env and env.lower() in ("latin-modern", "lm", "public"):
        return None                       # 공개 글꼴로만(다른 컴퓨터와 같은 모양 확인용)
    if env and Path(env).is_file():
        return Path(env)
    home = Path.home()
    names = ("HYHWPEQ.TTF", "HYHWPEQ.ttf", "hyhwpeq.ttf")
    dirs = [home / "Library/Fonts", Path("/Library/Fonts"), Path("/System/Library/Fonts/Supplementary"),
            Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts",
            Path(os.environ.get("LOCALAPPDATA", home / "AppData/Local")) / "Microsoft/Windows/Fonts",
            home / ".fonts", home / ".local/share/fonts", Path("/usr/share/fonts")]
    for d in dirs:
        for n in names:
            if (d / n).is_file():
                return d / n
    # 한컴오피스 설치 폴더(공용 글꼴): 윈도우 Program Files\HNC\…\Shared\TTF, 맥 Hancom Office 앱 안
    roots = [os.environ.get(k) for k in ("PROGRAMFILES", "PROGRAMFILES(X86)")] + ["/Applications"]
    for r in filter(None, roots):
        for pat in ("HNC/**/HYHWPEQ.TTF", "Hnc/**/HYHWPEQ.TTF", "Hancom*/**/HYHWPEQ.TTF", "*Hancom*.app/**/HYHWPEQ.TTF"):
            hit = glob.glob(os.path.join(r, pat), recursive=True)
            if hit:
                return Path(hit[0])
    return None


def find_browser():
    """Chrome·Edge·Chromium 실행 파일. EXAM_MAKER_BROWSER 가 먼저. 없으면 None"""
    env = os.environ.get("EXAM_MAKER_BROWSER")
    if env and Path(env).is_file():
        return env
    c = []
    if sys.platform == "win32":
        for base in filter(None, (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA"))):
            c += [Path(base) / "Google/Chrome/Application/chrome.exe", Path(base) / "Microsoft/Edge/Application/msedge.exe"]
    elif sys.platform == "darwin":
        for app in ("Google Chrome", "Microsoft Edge", "Chromium", "Brave Browser"):
            c += [Path(f"/Applications/{app}.app/Contents/MacOS/{app}"), Path.home() / f"Applications/{app}.app/Contents/MacOS/{app}"]
    else:
        c += [Path(p) for p in ("/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/microsoft-edge", "/snap/bin/chromium")]
    for p in c:
        if p.is_file():
            return str(p)
    return None
