#!/usr/bin/env python3
"""把 index.html 做成可離線開啟的單一 HTML（offline.html）。

做法：用假的 maplibregl 讓頁面在無地圖下跑完，Chrome headless 輸出渲染後的 DOM，
再拿掉所有 <script>、地圖和搜尋列，把「行前／穿搭／環球」視窗改成頁面下方的段落。
產出的檔案不需要網路、也不需要 JavaScript，手機的檔案預覽也能看。
"""
import re, subprocess, sys, datetime, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
src = (ROOT / 'index.html').read_text()
routes = (ROOT / 'routes.js').read_text()

STUB = """<script>
(function(){
  const h={get:(t,k)=>k===Symbol.toPrimitive?()=>'' : (k==='then'?undefined:P),
           apply:()=>P, construct:()=>P, set:()=>true};
  const P=new Proxy(function(){},h);
  window.maplibregl=P;
})();
</script>"""

page = src
page = re.sub(r'<link rel="stylesheet" href="https://cdn\.jsdelivr\.net/npm/maplibre-gl[^>]*>\n?', '', page)
page = re.sub(r'<script src="https://cdn\.jsdelivr\.net/npm/maplibre-gl[^>]*></script>\n?', STUB + '\n', page)
page = re.sub(r'<script src="routes\.js[^"]*"></script>', lambda m: '<script>\n' + routes + '\n</script>', page)

pass

tmp = pathlib.Path('/tmp/offline_src.html')
tmp.write_text(page)
dom = subprocess.run(
    ['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu',
     '--virtual-time-budget=3000', '--dump-dom', 'file://' + str(tmp)],
    capture_output=True, text=True, timeout=120).stdout
if '<div class="list" id="list">' not in dom or 'D1' not in dom:
    sys.exit('render failed')

dom = re.sub(r'<script\b[^>]*>.*?</script>', '', dom, flags=re.S)
dom = re.sub(r'<div id="mapwrap">.*?</div></div>', '', dom, count=1, flags=re.S)

stamp = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y/%m/%d %H:%M')
CSS = """<style>
  .app{display:block;height:auto}
  aside{overflow:visible;border:none;max-width:760px;margin:0 auto}
  .sticky,.note,.btoolbar,.prep .x,#maperr{display:none!important}
  .prep-bg{position:static!important;display:block!important;background:none;padding:8px 10px 0}
  .prep{max-height:none;box-shadow:none;border:1px solid var(--line);max-width:760px;margin:0 auto}
  .offbar{background:#1f2a2e;color:#fff;font-size:12px;padding:8px 12px;line-height:1.5}
</style>"""
dom = dom.replace('</head>', CSS + '\n</head>', 1)
dom = dom.replace('<div class="app">',
    f'<div class="offbar">離線版（{stamp} 更新）：沒有地圖，其他內容都在。要看地圖或最新版請連網開 ntsns98.github.io/singapore-nye-2027</div>\n<div class="app">', 1)

(ROOT / 'offline.html').write_text(dom)
print('offline.html', len(dom))
