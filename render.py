"""data.json + page.html -> 한 장짜리 이미지 (사용법: python3 -I render.py data.json out.jpg)"""
import sys, json, re, os, tempfile
from playwright.sync_api import sync_playwright
from PIL import Image
import io

DATA, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(DATA, encoding='utf-8'))
html = open(os.path.join(HERE, 'page.html'), encoding='utf-8').read()
html = re.sub(r'<h1 id="ttl">.*?</h1>', lambda m: '<h1 id="ttl">%s</h1>' % d['title'], html, count=1, flags=re.S)
html = re.sub(r'(id="asof">).*?(</p>)', lambda m: m.group(1) + d['asof'] + m.group(2), html, count=1, flags=re.S)
html = re.sub(r'const T=\[.*?\];\nconst esc', lambda m: 'const T=' + json.dumps(d['T'], ensure_ascii=False) + ';\nconst esc', html, count=1, flags=re.S)
SRC = os.path.join(tempfile.mkdtemp(), 'page.html')
open(SRC, 'w', encoding='utf-8').write(html)
S = 1.5            # 선명도 배율
COLW = 600         # 테마 카드 한 칸의 CSS 너비(모바일 카드 레이아웃이 켜지는 폭)
GUT, PAD = 30, 40  # 이미지 픽셀 단위 여백
W = int(3 * COLW * S + 2 * GUT + 2 * PAD)

def shot(pw_browser, width, selector, index=None):
    pg = pw_browser.new_page(viewport={'width': width, 'height': 900}, device_scale_factor=S)
    pg.goto('file://' + __import__('os').path.abspath(SRC))
    pg.wait_for_timeout(1200)
    loc = pg.locator(selector)
    el = loc.nth(index) if index is not None else loc.first
    im = Image.open(io.BytesIO(el.screenshot()))
    pg.close()
    return im.convert('RGB')

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    head = shot(b, int(W / S), 'header.top')
    n = b.new_page(viewport={'width': COLW, 'height': 900}); n.goto('file://' + __import__('os').path.abspath(SRC)); count = n.locator('.th').count(); n.close()
    themes = [shot(b, COLW, '.th', i) for i in range(count)]
    foot = shot(b, COLW, 'footer.foot')
    b.close()

# 테마를 3열에 순서대로 균형 있게 배치 (마지막 열에는 하단 안내문)
cols = [[], [], []]
per = -(-len(themes) // 3)
for i, t in enumerate(themes):
    cols[min(i // per, 2)].append(t)
cols[2].append(foot)
vgap = 50
heights = [sum(im.height for im in c) + vgap * (len(c) - 1) for c in cols]
H = head.height + PAD + max(heights) + PAD
canvas = Image.new('RGB', (W, H), 'white')
canvas.paste(head, (0, 0))
colw = int(COLW * S)
for ci, c in enumerate(cols):
    x = PAD + ci * (colw + GUT)
    y = head.height + PAD
    for im in c:
        canvas.paste(im, (x, y)); y += im.height + vgap
canvas.save(OUT, quality=92, optimize=True)
print(OUT, canvas.size, 'sum', sum(canvas.size))
