#!/usr/bin/env python3
"""Generate the whole site from src/apps.json.

    python3 src/build.py        # run from the repo root

Writes, at the repo root:
    app-ads.txt              one file, every app, every ad network
    index.html               hub listing the apps
    assets/site.css          the one stylesheet every page uses
    <slug>/index.html        landing page   (only if the app has a "landing" block)
    <slug>/privacy/index.html   privacy policy, Korean + English

Why generated rather than hand-written
--------------------------------------
Google Play rejects a privacy policy that does not identify the app and the
developer exactly as the store listing does. With ~10 apps that is ~20 pages of
near-identical text, and hand-editing them is how the identifiers drift apart —
which is exactly the rejection PaintBoard hit in August 2026 (a single shared
policy page that named no app at all). Here the identifiers live in one place,
`src/apps.json`, and every page is rebuilt from them.

Adding an app: add an entry to src/apps.json, drop its screenshots in
<slug>/assets/, run this script, commit. Then point that app's store listing
privacy-policy URL at https://huhphilgoo.github.io/<slug>/privacy/.
"""
import html
import json
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / 'src' / 'apps.json').read_text(encoding='utf-8'))

DEV = DATA['developer']
SITE = DATA['site']

# Third-party SDK disclosures, keyed by the ids used in apps.json "services".
SERVICES = {
    'admob': {
        'name': 'Google AdMob',
        'ko': ('광고 게재',
               '광고 식별자(AAID/IDFA), 기기 정보(모델·운영체제 버전·언어·국가), '
               'IP 주소 기반의 대략적인 위치, 광고 상호작용 기록',
               '광고 게재, 광고 성과 측정, 광고 사기 방지, 이용자가 동의한 경우 맞춤 광고 제공'),
        'en': ('advertising',
               'advertising identifier (AAID/IDFA), device information (model, OS version, '
               'language, country), approximate location derived from IP address, and ad '
               'interaction data',
               'to serve and measure ads, prevent ad fraud, and — where you have consented — '
               'to personalize ads'),
        'es': ('publicidad',
               'identificador de publicidad (AAID/IDFA), información del dispositivo '
               '(modelo, versión del sistema operativo, idioma, país), ubicación aproximada '
               'derivada de la dirección IP e interacciones con los anuncios',
               'para mostrar y medir anuncios, prevenir el fraude publicitario y, cuando '
               'usted lo haya consentido, personalizar los anuncios'),
        'ja': ('広告の配信',
               '広告識別子（AAID/IDFA）、端末情報（機種・OSバージョン・言語・国）、'
               'IPアドレスから推定されるおおよその位置、広告の操作履歴',
               '広告の配信と効果測定、広告不正の防止、ユーザーが同意した場合のパーソナライズ広告の提供'),
        'url': 'https://policies.google.com/technologies/ads',
    },
    'mlkit': {
        'name': 'Google ML Kit',
        'ko': ('영수증 글자 인식',
               '기기 정보(제조사·모델·운영체제 버전), 앱 패키지 이름과 버전, 기기의 머신러닝 가속 지원 정보 — 영수증 사진과 인식된 글자는 포함되지 않음',
               '기능 진단과 사용 통계'),
        'en': ('receipt text recognition',
               "device information (manufacturer, model, OS version), the app's package name and version, and the device's machine-learning acceleration support — receipt photos and recognized text are not included",
               'for diagnostics and usage analytics'),
        'es': ('reconocimiento de texto de recibos',
               'información del dispositivo (fabricante, modelo, versión del sistema operativo), el nombre de paquete y la versión de la aplicación, y la compatibilidad del dispositivo con la aceleración de aprendizaje automático; no incluye las fotos de recibos ni el texto reconocido',
               'para diagnóstico y análisis de uso'),
        'ja': ('レシートの文字読み取り',
               '端末情報（メーカー・機種・OSバージョン）、アプリのパッケージ名とバージョン、端末の機械学習アクセラレーション対応情報 — レシートの写真と読み取った文字は含まれません',
               '機能の診断と利用状況の分析'),
        'url': 'https://policies.google.com/privacy',
    },
    'firebaseAnalytics': {
        'name': 'Google Firebase Analytics',
        'ko': ('이용 통계',
               '앱 실행 및 사용 이벤트, 기기 및 앱 버전 정보, 대략적인 지역 정보, 앱 인스턴스 ID',
               '앱 안정성 확인 및 기능 개선을 위한 통계 분석'),
        'en': ('usage analytics',
               'app launch and usage events, device and app version information, approximate '
               'region, and app instance ID',
               'for stability monitoring and product improvement'),
        'es': ('análisis de uso',
               'eventos de inicio y uso de la aplicación, información de versión del '
               'dispositivo y de la aplicación, región aproximada e ID de instancia de la '
               'aplicación',
               'para comprobar la estabilidad y mejorar el producto'),
        'ja': ('利用状況の分析',
               'アプリの起動・利用イベント、端末およびアプリのバージョン情報、おおよその地域、'
               'アプリインスタンスID',
               'アプリの安定性の確認と機能改善のための統計分析'),
        'url': 'https://firebase.google.com/support/privacy',
    },
}

E = html.escape


def css_version():
    """A short fingerprint of the stylesheet, appended to its URL — same idea as icon_version.

    Every page shares assets/site.css and GitHub Pages lets browsers cache it for ten
    minutes. After a layout change a visitor could get the new HTML with the old
    stylesheet and see the page scrambled (bshort reel, 2026-10-21). A query string
    that changes with the CSS makes the new one load; unchanged CSS keeps its URL.
    """
    import hashlib
    return hashlib.sha1(CSS.encode('utf-8')).hexdigest()[:8]


def page(title, body, css_depth, favicon='📱', description='', lang='en', head_extra=''):
    """Wrap body content in a full document. css_depth = how many ../ to reach the root."""
    up = '../' * css_depth
    desc = f'\n<meta name="description" content="{E(description)}">' if description else ''
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>{desc}{head_extra}
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>{favicon}</text></svg>">
<link rel="stylesheet" href="{up}assets/site.css?v={css_version()}">
</head>
<body>
{body}
</body>
</html>
"""


# ── stylesheet ────────────────────────────────────────────────────────────────

CSS = """/* Generated by src/build.py — edit the template there, not this file. */
:root{
  --ground:#F1F2F4; --sheet:#FFFFFF; --ink:#14161A; --muted:#5B6371;
  --line:#DCDEE3; --line-soft:#EAEBEF; --accent:#ED1C24; --accent-ink:#FFFFFF;
  --shadow:0 1px 2px rgba(20,22,26,.06), 0 12px 32px -12px rgba(20,22,26,.18);
  --display:ui-rounded,"SF Pro Rounded","Hiragino Maru Gothic ProN","Apple SD Gothic Neo",system-ui,sans-serif;
  --body:system-ui,-apple-system,"Helvetica Neue","Apple SD Gothic Neo",sans-serif;
  --util:ui-monospace,"SF Mono",Menlo,Consolas,monospace;
}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
  --ground:#0E1013; --sheet:#171A1F; --ink:#ECEEF2; --muted:#98A0AE;
  --line:#282C34; --line-soft:#20242A; --accent:#FF4A44; --accent-ink:#14161A;
  --shadow:0 1px 2px rgba(0,0,0,.5), 0 16px 40px -16px rgba(0,0,0,.7);
}}
:root[data-theme="dark"]{
  --ground:#0E1013; --sheet:#171A1F; --ink:#ECEEF2; --muted:#98A0AE;
  --line:#282C34; --line-soft:#20242A; --accent:#FF4A44; --accent-ink:#14161A;
  --shadow:0 1px 2px rgba(0,0,0,.5), 0 16px 40px -16px rgba(0,0,0,.7);
}
*{box-sizing:border-box}
body{margin:0;background:var(--ground);color:var(--ink);font-family:var(--body);
  font-size:17px;line-height:1.6;-webkit-font-smoothing:antialiased}
.wrap{max-width:1080px;margin:0 auto;padding:0 28px}
.narrow{max-width:760px}
section{padding:72px 0;border-top:1px solid var(--line-soft)}
section:first-of-type{border-top:0}
h1,h2,h3{font-family:var(--display);text-wrap:balance;margin:0}
/* keep-all: CJK breaks between any two characters by default, which splits a
   Japanese verb or a Korean word across lines. Break at spaces instead, with
   break-word as the escape hatch for a run wider than the line. */
h1{font-size:clamp(2.4rem,6vw,4.2rem);line-height:1.03;letter-spacing:-.03em;font-weight:800;
  word-break:keep-all;overflow-wrap:break-word}
h2{font-size:clamp(1.5rem,3vw,2rem);line-height:1.16;letter-spacing:-.02em;font-weight:700}
h3{font-size:1.05rem;letter-spacing:-.01em;font-weight:700}
p{margin:0}
a{color:inherit}
.eyebrow{font-family:var(--util);font-size:.7rem;letter-spacing:.16em;
  text-transform:uppercase;color:var(--muted);margin-bottom:18px}
.lede{font-size:1.16rem;color:var(--muted);max-width:62ch}

/* masthead + footer, shared by every page */
.masthead{display:flex;align-items:center;gap:14px;padding:26px 0 0;flex-wrap:wrap}
.masthead a{text-decoration:none;font-family:var(--display);font-weight:700;
  letter-spacing:-.02em;font-size:1.02rem}
.masthead .spacer{flex:1}
.masthead .meta{font-family:var(--util);font-size:.72rem;letter-spacing:.1em;
  text-transform:uppercase;color:var(--muted)}
footer{padding:34px 0 56px;color:var(--muted);font-size:.86rem;display:flex;
  flex-wrap:wrap;gap:8px 22px;align-items:center;border-top:1px solid var(--line-soft)}
footer a{color:var(--muted);text-decoration:none;border-bottom:1px solid var(--line)}
footer a:hover{color:var(--ink)}
footer .spacer{flex:1}

/* hub — a store shelf: one card per app */
.store{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:22px;margin-top:40px}
.tile{position:relative;background:var(--sheet);border:1px solid var(--line);border-radius:18px;
  overflow:hidden;display:flex;flex-direction:column;transition:transform .16s ease, box-shadow .16s ease}
.tile:hover{transform:translateY(-3px);box-shadow:var(--shadow)}
.tile:focus-within{outline:2px solid var(--accent);outline-offset:3px}
/* position the image absolutely: with a normal child, a tall screenshot stretches the
   aspect-ratio box and one card's cover ends up taller than the rest */
.tile .cover{position:relative;aspect-ratio:16/10;overflow:hidden;background:var(--line-soft);
  border-bottom:1px solid var(--line-soft)}
.tile .cover img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;
  object-position:top center;display:block}
/* "hubCover": "framed" — the whole screenshot, smaller, floating as a card of its own.
   For wide or busy shots (PaintBoard is 2.2:1 and saturated) a cropped cover blows one
   corner of the drawing up and hides the app's layout. */
.tile .cover.framed{display:flex;align-items:center;justify-content:center;padding:20px 24px}
.tile .cover.framed img{position:static;width:auto;height:auto;max-width:100%;max-height:100%;
  object-fit:contain;border-radius:8px;border:1px solid var(--line);box-shadow:var(--shadow)}
.tile .body{padding:18px 20px 20px;display:flex;flex-direction:column;gap:12px;flex:1}
.tile .head{display:flex;gap:14px;align-items:center}
.tile .icon{width:64px;height:64px;border-radius:22.5%;flex:none;display:block;
  border:1px solid rgba(120,120,120,.18)}
.tile h3{font-size:1.12rem;line-height:1.25;word-break:keep-all;overflow-wrap:break-word}
/* the whole card opens the app page; store badges sit above this layer */
.tile h3 a{text-decoration:none}
.tile h3 a::after{content:"";position:absolute;inset:0;z-index:1}
.tile h3 a:focus-visible{outline:none}
.tile .sub{font-size:.82rem;color:var(--muted);margin-top:2px}
.tile .cat{display:inline-block;font-family:var(--util);font-size:.66rem;letter-spacing:.1em;
  text-transform:uppercase;color:var(--muted);margin-top:6px}
.tile .summary{font-size:.93rem;color:var(--muted);flex:1;word-break:keep-all;overflow-wrap:break-word}
.tile .badges{display:flex;flex-wrap:wrap;gap:8px;position:relative;z-index:2}
.badge{display:inline-flex;align-items:center;gap:7px;padding:7px 12px;border-radius:10px;
  font-size:.8rem;font-weight:600;text-decoration:none;border:1px solid var(--line);
  background:var(--sheet);color:var(--ink);transition:border-color .14s ease}
.badge svg{width:15px;height:15px;flex:none}
a.badge:hover{border-color:var(--accent)}
/* not `.soon` — that class already styles the landing pages' feature tags */
.badge-soon{border-style:dashed;color:var(--muted);font-weight:400}
.tile .fine{position:relative;z-index:2;font-size:.76rem}
.tile .fine a{color:var(--muted);text-decoration:none;border-bottom:1px solid var(--line)}
.tile .fine a:hover{color:var(--ink)}

/* landing */
.hero{padding-top:52px}
.hero h1{margin-bottom:22px}
.hero-center{text-align:center}
.hero-center .lede{margin-left:auto;margin-right:auto}
.markword{position:relative;display:inline-block;white-space:nowrap}
/* The stroke spans the whole word. Its box keeps the drawing's 340:24 shape until
   it reaches the old .34em cap; past that (a long word) it only stretches sideways.
   It stays centred on the same line either way, so short words render as before. */
.markword svg{position:absolute;left:0;bottom:-.05em;width:100%;height:auto;aspect-ratio:340/24;
  max-height:.34em;transform:translateY(50%);overflow:visible}
.markword path{fill:none;stroke:var(--accent);stroke-width:9;stroke-linecap:round;
  stroke-dasharray:340;stroke-dashoffset:340;animation:draw 1.05s cubic-bezier(.6,.05,.3,1) .35s forwards}
@keyframes draw{to{stroke-dashoffset:0}}
@media (prefers-reduced-motion:reduce){.markword path{animation:none;stroke-dashoffset:0}}
.cta{display:flex;flex-wrap:wrap;gap:12px;margin-top:30px}
.btn{display:inline-flex;align-items:center;gap:9px;padding:12px 20px;border-radius:11px;
  text-decoration:none;font-weight:600;font-size:.95rem;border:1px solid transparent;
  transition:transform .14s ease, box-shadow .14s ease}
.btn-primary{background:var(--accent);color:var(--accent-ink)}
.btn-secondary{background:var(--sheet);color:var(--ink);border-color:var(--line)}
.btn-soon{background:transparent;color:var(--muted);border:1px dashed var(--line);cursor:default}
.btn-soon:hover{transform:none;box-shadow:none}
.cta-groups{display:flex;flex-direction:row;align-items:flex-start;justify-content:center;gap:28px;margin-top:30px;text-align:center}
.cta-card{margin-top:30px;padding:30px 32px 32px;text-align:center}
.cta-card h2{margin:6px 0 24px}
.cta-card .cta-groups{margin-top:0}
.cta-arrow{align-self:center;display:grid;place-items:center;width:38px;height:38px;margin-top:26px;border-radius:50%;background:var(--sheet);border:1px solid var(--line);color:var(--ink);box-shadow:0 1px 2px rgba(20,22,26,.06)}
.cta-arrow svg{width:18px;height:18px}
@media (max-width:760px){.cta-groups{flex-direction:column;align-items:center;gap:14px}.cta-arrow{transform:rotate(90deg);margin-top:0}}
.cta-group{display:flex;flex-direction:column;align-items:center}
.cta-groups .cta{margin-top:8px;justify-content:center}
.cta-agent{display:flex;flex-direction:column;align-items:center;margin-top:8px}
.hero-cta{display:flex;flex-wrap:wrap;align-items:flex-start;justify-content:center;gap:10px 22px;margin-top:30px}
.hero-cta .cta-agent{margin-top:0}
.hero-cta.solo{flex-direction:column;align-items:center;gap:4px}
.hero-cta.solo{gap:10px}
.hero-cta.solo .btn{min-width:min(340px,100%);max-width:100%;height:64px;padding:0 44px;font-size:1.25rem;font-weight:700;border-radius:14px;justify-content:center;box-shadow:0 6px 18px rgba(0,0,0,.14)}
.dl-pair{display:flex;flex-direction:column;gap:14px;align-items:flex-start}
.dl-opt .btn{min-width:260px;justify-content:center}
.dl-opt .cta-note{max-width:46ch;margin-top:8px}
:lang(ko) .dl-opt .cta-note{word-break:keep-all;max-width:none}
.dl-all{display:inline-flex;align-items:center;gap:6px;margin-top:2px;font-size:.8rem;color:var(--muted);text-decoration:none}
.dl-all:hover{color:var(--ink);text-decoration:underline}
.dl-all svg{width:14px;height:14px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round}
.howto{line-height:48px;font-weight:600;color:var(--ink);text-decoration:none}
.howto:hover{text-decoration:underline}
.setup .step{margin:0 0 8px;font-size:.78rem;font-weight:700;letter-spacing:.04em;color:var(--accent)}
.setup .card h3{margin-bottom:0;font-size:1.3rem}
.setup .desc{color:var(--muted);font-size:.95rem;margin:8px 0 22px}
.setup .cta-agent{align-items:flex-start}
.setup .cta{margin-top:0}
.cta:has(.soon-stack){align-items:flex-start}
/* App Store and Google Play the same width and height (owner, 2026-12-13): two equal
   columns as wide as the wider button; one column on a phone. */
.setup .cta:has(.soon-stack){display:inline-grid;grid-template-columns:1fr 1fr;align-self:flex-start;align-items:start}
.setup .cta:has(.soon-stack) .btn{width:100%;box-sizing:border-box;justify-content:center}
.setup .cta:has(.soon-stack) .soon-stack{align-items:stretch;text-align:center}
@media (max-width:520px){.setup .cta:has(.soon-stack){grid-template-columns:1fr}}
.soon-stack{display:inline-flex;flex-direction:column;align-items:center;gap:5px}
.soon-under{font-size:.72rem;line-height:1.3;color:var(--muted)}
.setup .card{display:flex;flex-direction:column}
.cta-agent .btn{min-width:240px;justify-content:center}
.btn-xl{height:48px;padding:0 30px;font-size:1rem;border-radius:10px}
.btn-dark{background:var(--ink);color:var(--sheet)}
.btn-xl.btn-soon{border:1.5px dashed var(--line)}
.soon-pill{margin-left:4px;padding:2px 8px;border-radius:99px;background:var(--line);color:var(--muted);font-size:.7rem;font-weight:600;letter-spacing:.02em}
.cta-alt{margin:8px 0 0;font-size:.82rem;color:var(--muted)}
.cta-alt a{color:var(--ink)}
.cta-alt-soon{color:var(--muted)}
.cta-note{margin:6px 0 0;font-size:.78rem;line-height:1.45;color:var(--muted)}
.win-only{display:none}
.is-win .win-only{display:block}
.hero-cta .cta-note{flex:0 0 100%;box-sizing:border-box;margin:2px 0 0;padding:0 max(0px,calc(50% - 30ch));text-align:center;text-wrap:pretty}
:lang(ko) .hero-cta .cta-note{word-break:keep-all}
.cta-label{margin:0;display:flex;align-items:center;justify-content:center;gap:9px;font-size:.92rem;font-weight:600;color:var(--ink)}
.cta-n{display:inline-grid;place-items:center;width:22px;height:22px;border-radius:50%;
  background:var(--ink);color:var(--sheet);font-family:var(--util);font-size:.72rem;font-weight:700}
.downloads{padding-top:48px}
code.sha{font-size:.72rem;word-break:break-all;color:var(--muted)}
.dl-h{display:flex;align-items:center;gap:9px;margin:28px 0 0;font-size:1.1rem}
.dl-h svg{width:20px;height:20px;flex:none;color:var(--muted)}
.dl-table{overflow-x:auto;margin-top:10px}
.dl-table table{border-collapse:collapse;width:100%;min-width:640px;table-layout:fixed;font-size:.92rem}
.dl-table th:nth-child(1){width:33%}.dl-table th:nth-child(2){width:14%}.dl-table th:nth-child(3){width:11%}.dl-table th:nth-child(4){width:15%}.dl-table th:nth-child(5){width:27%}
.dl-table th,.dl-table td{text-align:left;padding:9px 10px;border-bottom:1px solid var(--line);vertical-align:top}
.dl-table th{font-family:var(--util);font-size:.7rem;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);font-weight:500}
.dl-table td:not(:last-child){white-space:nowrap}
.btn:hover{transform:translateY(-1px);box-shadow:var(--shadow)}
.btn:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
.btn svg{width:17px;height:17px;flex:none}
.shot{margin:52px 0 0;background:var(--sheet);border:1px solid var(--line);
  border-radius:16px;padding:12px;box-shadow:var(--shadow)}
.shot img{width:100%;display:block;border-radius:8px}
.caption{font-family:var(--util);font-size:.72rem;letter-spacing:.08em;
  text-transform:uppercase;color:var(--muted);margin-top:14px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:26px;margin-top:34px}
.card{background:var(--sheet);border:1px solid var(--line);border-radius:14px;padding:26px}
.card h3{margin-bottom:16px}
.list{list-style:none;padding:0;margin:0;display:flex;flex-direction:column;gap:11px;font-size:.97rem}
.list li{display:flex;gap:10px;align-items:baseline}
.tick{font-family:var(--util);color:var(--accent);flex:none;font-size:.9rem}
.cross{font-family:var(--util);color:var(--muted);flex:none;font-size:.9rem}
.gone{color:var(--muted);text-decoration:line-through;text-decoration-color:var(--line)}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:1px;background:var(--line-soft);
  border:1px solid var(--line-soft);border-radius:14px;overflow:hidden;margin-top:34px}
.cell{background:var(--sheet);padding:24px}
.cell h3{margin-bottom:7px}
.cell p{font-size:.92rem;color:var(--muted)}
.soon{display:inline-block;margin-left:8px;padding:1px 7px;border:1px dashed var(--line);border-radius:6px;
  font-family:var(--util);font-size:.68rem;font-weight:400;color:var(--muted);vertical-align:middle;white-space:nowrap}
.swatches{display:grid;grid-template-columns:repeat(18,1fr);gap:6px;margin-top:32px}
.sw{aspect-ratio:1;border-radius:7px;border:1px solid rgba(120,120,120,.28);position:relative;transition:transform .16s ease}
.sw:hover{transform:translateY(-5px) scale(1.06);z-index:2}
.sw::after{content:attr(data-hex);position:absolute;left:50%;top:-26px;transform:translateX(-50%);
  font-family:var(--util);font-size:.62rem;color:var(--muted);background:var(--sheet);
  border:1px solid var(--line);border-radius:5px;padding:2px 6px;opacity:0;
  pointer-events:none;transition:opacity .16s ease;white-space:nowrap}
.sw:hover::after{opacity:1}
.story{display:grid;grid-template-columns:1fr 1fr;gap:44px;align-items:start;margin-top:30px}
.story p{color:var(--muted)}
.story p+p{margin-top:16px}
.story strong{color:var(--ink);font-weight:600}
.rule{display:flex;gap:14px;align-items:baseline;padding:14px 0;border-bottom:1px solid var(--line-soft)}
.rule:last-child{border-bottom:0}
.year{font-family:var(--util);font-size:.78rem;color:var(--accent);letter-spacing:.06em;flex:none;width:44px}
.rule span:last-child{font-size:.95rem;color:var(--muted)}

/* landing — "layout": "showcase" (K-Pockit): one row per feature, picture and
   benefit side by side, alternating sides; then a "who it's for" card grid */
.feat{display:grid;grid-template-columns:1.08fr 1fr;gap:56px;align-items:center;
  padding:64px 0;border-top:1px solid var(--line-soft)}
.feat.flip{grid-template-columns:1fr 1.08fr}
.feat.flip .pic{order:2}
/* grid items default to min-width:auto — a 1200px picture would widen the column
   past the viewport on a phone; let both columns shrink */
.feat>*{min-width:0}
.feat .pic img{width:100%;display:block;border-radius:22px;box-shadow:var(--shadow)}
.feat .tag{display:inline-block;font-family:var(--util);font-size:.68rem;letter-spacing:.12em;
  text-transform:uppercase;color:var(--accent);border:1px solid var(--accent);border-radius:999px;
  padding:3px 10px;margin-bottom:16px}
.feat h2{word-break:keep-all;overflow-wrap:break-word}
.feat .lede{margin-top:14px;word-break:keep-all;overflow-wrap:break-word}
.feat .points{list-style:none;padding:0;margin:22px 0 0;display:flex;flex-direction:column;gap:10px}
.feat .points li{display:flex;gap:10px;align-items:baseline;font-size:.97rem;
  word-break:keep-all;overflow-wrap:break-word}
.hero .heroshot{margin-top:46px}
.hero .heroshot img{width:100%;display:block;border-radius:24px;box-shadow:var(--shadow)}
.who{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px;margin-top:34px}
.who .card{padding:22px}
.who .emoji{font-size:1.8rem;line-height:1;display:block;margin-bottom:14px}
.who h3{margin-bottom:8px;word-break:keep-all;overflow-wrap:break-word}
.who p{font-size:.92rem;color:var(--muted);word-break:keep-all;overflow-wrap:break-word}

/* landing — "layout": "studio" (PaintBoardPro, 2026-10): deliberately NOT the
   showcase zigzag. Centred hero over one big framed screen with floating chips,
   a band of numbers, a tabbed feature tour (CSS-only radios: tabs left, one
   stage right) and a bento grid of smaller wins with tiles of mixed sizes. */
.studio{--tone:#0A84FF;--tone-soft:rgba(10,132,255,.10)}
.studio .hero{text-align:center}
.studio .hero .lede{margin:18px auto 0}
.studio .hero .cta{justify-content:center}
.stagewrap{position:relative;margin:56px auto 0;max-width:940px}
.stagewrap .frame{background:var(--sheet);border:1px solid var(--line);border-radius:28px;
  overflow:hidden;box-shadow:var(--shadow)}
.stagewrap .frame img{width:100%;display:block}
.chips{list-style:none;margin:0;padding:0}
.chips li{position:absolute;display:flex;align-items:center;gap:8px;background:var(--sheet);
  border:1px solid var(--line);border-radius:999px;padding:9px 16px 9px 12px;box-shadow:var(--shadow);
  font-family:var(--display);font-weight:700;font-size:.95rem;white-space:nowrap}
.chips li span{font-size:1.15rem;line-height:1}
.chips li:nth-child(1){left:-46px;top:16%;transform:rotate(-3deg)}
.chips li:nth-child(2){right:-40px;top:9%;transform:rotate(2.5deg)}
.chips li:nth-child(3){left:-30px;bottom:14%;transform:rotate(2deg)}
.chips li:nth-child(4){right:-52px;bottom:22%;transform:rotate(-2deg)}
.numbers{display:grid;grid-template-columns:repeat(5,1fr);gap:0;margin-top:8px;
  background:var(--sheet);border:1px solid var(--line);border-radius:22px;overflow:hidden}
.numbers div{padding:26px 16px;text-align:center;border-left:1px solid var(--line-soft)}
.numbers div:first-child{border-left:0}
.numbers b{display:block;font-family:var(--display);font-size:clamp(2rem,4.4vw,3rem);
  line-height:1;color:var(--tone);letter-spacing:-.03em}
.numbers span{display:block;margin-top:8px;font-size:.9rem;color:var(--muted);word-break:keep-all}
.tour{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1.6fr);gap:34px;
  margin-top:36px;align-items:start}
.tour>input{position:absolute;opacity:0;pointer-events:none}
.tour .tabs{display:flex;flex-direction:column;gap:10px;grid-column:1;grid-row:1}
.tour .tabs label{display:flex;gap:14px;align-items:center;cursor:pointer;padding:16px 18px;
  border:1px solid var(--line);border-radius:16px;background:var(--sheet);
  transition:border-color .15s ease, box-shadow .15s ease, transform .15s ease}
.tour .tabs label:hover{transform:translateX(3px)}
.tour .tabs .n{font-family:var(--util);font-size:.72rem;color:var(--muted);flex:none;width:22px}
.tour .tabs b{display:block;font-family:var(--display);font-size:1.06rem;word-break:keep-all;overflow-wrap:break-word}
.tour .tabs small{display:block;color:var(--muted);font-size:.86rem;word-break:keep-all;margin-top:2px}
.tour .stage{grid-column:2;grid-row:1;background:var(--sheet);border:1px solid var(--line);
  border-radius:24px;padding:14px;box-shadow:var(--shadow)}
.tour .panel{display:none}
.tour .panel img{width:100%;display:block;border-radius:14px;background:var(--ground);aspect-ratio:16/10;object-fit:cover}
.tour .panel .say{padding:20px 10px 8px}
.tour .panel h3{font-size:1.3rem;word-break:keep-all;overflow-wrap:break-word}
.tour .panel p{color:var(--muted);margin-top:8px;word-break:keep-all;overflow-wrap:break-word}
.tour .panel ul{list-style:none;padding:0;margin:14px 0 0;display:flex;flex-wrap:wrap;gap:8px}
.tour .panel li{font-size:.86rem;background:var(--tone-soft);color:var(--ink);border-radius:999px;
  padding:5px 12px;word-break:keep-all}
.tour>input:focus-visible+label{outline:none}
.gallery{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;margin-top:36px}
.gallery figure{margin:0;background:var(--sheet);border:1px solid var(--line);border-radius:20px;
  overflow:hidden;display:flex;flex-direction:column}
.gallery figure:first-child{grid-column:span 2;grid-row:span 2}
.gallery img{width:100%;display:block;aspect-ratio:2556/1868;object-fit:cover;flex:1}
.gallery figcaption{padding:14px 16px 16px;display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.gallery figcaption b{font-family:var(--display);font-size:1rem;margin-right:6px;word-break:keep-all}
.gallery figcaption span{font-size:.78rem;background:var(--tone-soft);border-radius:999px;padding:3px 10px;
  word-break:keep-all}
.studio .lede.center{margin:14px 0 0}
.bento{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-top:36px}
.bento .tile2{grid-column:span 2}
.bento>div{background:var(--sheet);border:1px solid var(--line);border-radius:20px;padding:24px;
  min-width:0}
.bento>div:nth-child(3n+1){background:linear-gradient(160deg,var(--tone-soft),transparent 70%),var(--sheet)}
.bento .emoji{font-size:1.9rem;line-height:1;display:block;margin-bottom:16px}
.bento h3{font-size:1.12rem;margin-bottom:8px;word-break:keep-all;overflow-wrap:break-word}
.bento p{font-size:.93rem;color:var(--muted);word-break:keep-all;overflow-wrap:break-word}
.tour #tour0:checked~.stage .p0{display:block}
.tour #tour0:checked~.tabs label[for="tour0"]{border-color:var(--tone);box-shadow:0 0 0 3px var(--tone-soft)}
.tour #tour0:focus-visible~.tabs label[for="tour0"]{outline:2px solid var(--tone);outline-offset:2px}
.tour #tour1:checked~.stage .p1{display:block}
.tour #tour1:checked~.tabs label[for="tour1"]{border-color:var(--tone);box-shadow:0 0 0 3px var(--tone-soft)}
.tour #tour1:focus-visible~.tabs label[for="tour1"]{outline:2px solid var(--tone);outline-offset:2px}
.tour #tour2:checked~.stage .p2{display:block}
.tour #tour2:checked~.tabs label[for="tour2"]{border-color:var(--tone);box-shadow:0 0 0 3px var(--tone-soft)}
.tour #tour2:focus-visible~.tabs label[for="tour2"]{outline:2px solid var(--tone);outline-offset:2px}
.tour #tour3:checked~.stage .p3{display:block}
.tour #tour3:checked~.tabs label[for="tour3"]{border-color:var(--tone);box-shadow:0 0 0 3px var(--tone-soft)}
.tour #tour3:focus-visible~.tabs label[for="tour3"]{outline:2px solid var(--tone);outline-offset:2px}
.tour #tour4:checked~.stage .p4{display:block}
.tour #tour4:checked~.tabs label[for="tour4"]{border-color:var(--tone);box-shadow:0 0 0 3px var(--tone-soft)}
.tour #tour4:focus-visible~.tabs label[for="tour4"]{outline:2px solid var(--tone);outline-offset:2px}
.tour #tour5:checked~.stage .p5{display:block}
.tour #tour5:checked~.tabs label[for="tour5"]{border-color:var(--tone);box-shadow:0 0 0 3px var(--tone-soft)}
.tour #tour5:focus-visible~.tabs label[for="tour5"]{outline:2px solid var(--tone);outline-offset:2px}
.tour #tour6:checked~.stage .p6{display:block}
.tour #tour6:checked~.tabs label[for="tour6"]{border-color:var(--tone);box-shadow:0 0 0 3px var(--tone-soft)}
.tour #tour6:focus-visible~.tabs label[for="tour6"]{outline:2px solid var(--tone);outline-offset:2px}
.tour #tour7:checked~.stage .p7{display:block}
.tour #tour7:checked~.tabs label[for="tour7"]{border-color:var(--tone);box-shadow:0 0 0 3px var(--tone-soft)}
.tour #tour7:focus-visible~.tabs label[for="tour7"]{outline:2px solid var(--tone);outline-offset:2px}

/* policy */
.policy h2{margin:44px 0 14px}
.policy h2:first-of-type{margin-top:32px}
.policy p{margin:0 0 14px;color:var(--muted)}
.policy ul{margin:0 0 14px;padding-left:1.15rem;color:var(--muted)}
.policy li{margin-bottom:7px}
.policy strong{color:var(--ink);font-weight:600}
.policy a{color:var(--ink)}
.idblock{background:var(--sheet);border:1px solid var(--line);border-radius:14px;
  padding:22px 24px;margin:26px 0 34px}
.idblock dl{margin:0;display:grid;grid-template-columns:auto 1fr;gap:9px 20px;font-size:.95rem}
.idblock dt{color:var(--muted);font-family:var(--util);font-size:.76rem;
  letter-spacing:.08em;text-transform:uppercase;padding-top:3px}
.idblock dd{margin:0;font-weight:600}
.tablewrap{overflow-x:auto;margin:0 0 14px}
table{border-collapse:collapse;width:100%;font-size:.93rem;min-width:32rem}
th,td{text-align:left;padding:11px 14px;border-bottom:1px solid var(--line-soft);vertical-align:top}
th{font-family:var(--util);font-size:.72rem;letter-spacing:.08em;text-transform:uppercase;
  color:var(--muted);font-weight:400}
td{color:var(--muted)}
td:first-child{color:var(--ink);font-weight:600;white-space:nowrap}
.langswitch{display:flex;gap:8px;margin-top:26px}
.langswitch a{font-family:var(--util);font-size:.74rem;letter-spacing:.08em;text-transform:uppercase;
  text-decoration:none;color:var(--muted);border:1px solid var(--line);border-radius:8px;padding:6px 12px}
.langswitch a:hover{color:var(--ink);border-color:var(--accent)}

/* EN / KO switcher in the masthead */
/* landing — "layout": "reel" (bshort, 2026-10): a video app, so the page moves.
   Neither the showcase zigzag nor the studio tabs: a split hero with three phones
   playing real template previews, three numbered steps on real screens, a wall of
   looks grouped by mood, and dark spotlight cards (the app's own night + lime)
   that carry a video or screens each. Media sits in dark bezels; the page around
   it keeps the site's light ground. */
.reel{--lime:#D6FF4A;--night:#0D0E10;--night-2:#17191C;--night-ink:#F4F5F2;--night-muted:rgba(244,245,242,.66)}
.reel .hero{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.04fr);gap:44px;align-items:center}
.reel .hero>*{min-width:0}
.reel .facts{list-style:none;padding:0;margin:24px 0 0;display:flex;flex-wrap:wrap;gap:8px}
.reel .facts li{background:var(--night);color:var(--night-ink);border-radius:999px;padding:6px 14px 6px 12px;
  font-size:.86rem;word-break:keep-all}
.reel .facts li::before{content:"";display:inline-block;width:7px;height:7px;border-radius:50%;
  background:var(--lime);margin-right:8px;vertical-align:1px}
.phones{position:relative;height:560px}
.phone{position:absolute;background:var(--night);border-radius:34px;padding:7px;
  box-shadow:0 30px 60px -24px rgba(13,14,16,.55),0 2px 6px rgba(13,14,16,.18)}
.phone video,.phone img{display:block;width:100%;aspect-ratio:9/16;object-fit:cover;border-radius:27px;background:var(--night-2)}
.phones .phone{width:214px}
.phones .phone:nth-child(1){left:2%;top:74px;transform:rotate(-7deg)}
.phones .phone:nth-child(2){left:50%;top:0;width:250px;transform:translateX(-50%);z-index:2}
.phones .phone:nth-child(3){right:2%;top:96px;transform:rotate(6deg)}
.screen{background:var(--night);border-radius:30px;padding:7px;box-shadow:var(--shadow)}
.screen img{display:block;width:100%;aspect-ratio:1206/2622;object-fit:cover;border-radius:24px}
.steps{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:28px;margin-top:40px;counter-reset:step}
.step .screen{max-width:250px;margin:0 auto}
.step .say{margin-top:22px;display:flex;gap:14px;align-items:flex-start}
.step .n{flex:none;width:34px;height:34px;border-radius:50%;background:var(--lime);color:#000;
  display:grid;place-items:center;font-family:var(--display);font-weight:800;font-size:1rem}
.step h3{font-size:1.12rem;word-break:keep-all}
.step p{color:var(--muted);font-size:.94rem;margin-top:6px;word-break:keep-all;overflow-wrap:break-word}
.looks{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:18px;margin-top:36px}
.looks .mood{background:var(--night);border-radius:22px;padding:10px 10px 14px}
.looks .tiles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}
.looks img{display:block;width:100%;aspect-ratio:9/16;object-fit:cover;border-radius:12px;background:var(--night-2)}
.looks .label{display:flex;justify-content:space-between;align-items:baseline;padding:12px 4px 0;color:var(--night-ink)}
.looks .label b{font-family:var(--display);font-size:1rem}
.looks .label span{font-size:.8rem;color:var(--night-muted)}
.spots{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px;margin-top:36px}
.spot{background:var(--night);color:var(--night-ink);border-radius:30px;overflow:hidden;
  display:flex;flex-direction:column;min-width:0}
.spot .media{padding:30px 30px 0;display:flex;gap:16px;justify-content:center;align-items:flex-end;flex:1}
.spot .media .phone,.spot .media .screen{position:static;width:min(220px,46%);box-shadow:none;background:var(--night-2)}
.spot .media .wideshot{width:100%;display:block;border-radius:18px}
.spot .say{padding:26px 32px 32px}
.spot .tag{display:inline-block;background:var(--lime);color:#000;border-radius:999px;padding:3px 11px;
  font-family:var(--util);font-size:.68rem;letter-spacing:.1em;text-transform:uppercase;margin-bottom:14px}
.spot h3{font-size:1.45rem;letter-spacing:-.02em;word-break:keep-all;overflow-wrap:break-word}
.spot p{color:var(--night-muted);margin-top:10px;word-break:keep-all;overflow-wrap:break-word}
.spot.wide{grid-column:span 2;flex-direction:row;align-items:center}
.spot.wide .media{flex:1.35;padding:30px}
.spot.wide .say{flex:1;padding:30px 40px 30px 10px}
.spot.wide.flip{flex-direction:row-reverse}
.spot.wide.flip .say{padding:30px 10px 30px 40px}
@media (max-width:860px){
  .reel .hero{grid-template-columns:minmax(0,1fr);gap:34px}
  .phones{height:470px;max-width:520px;margin:0 auto;width:100%}
  .phones .phone{width:180px}
  .phones .phone:nth-child(2){width:210px}
  .steps{grid-template-columns:minmax(0,1fr);gap:44px}
  .step .screen{max-width:210px}
  .looks{grid-template-columns:repeat(2,minmax(0,1fr))}
  .spots{grid-template-columns:minmax(0,1fr)}
  .spot.wide,.spot.wide.flip{grid-column:auto;flex-direction:column;align-items:stretch}
  .spot.wide .media{padding:24px 24px 0}
  .spot.wide .say,.spot.wide.flip .say{padding:24px 28px 30px}
}
@media (max-width:520px){
  .phones{height:360px}
  .phones .phone{width:132px;border-radius:24px;padding:5px}
  .phones .phone video{border-radius:19px}
  .phones .phone:nth-child(2){width:158px}
  .phones .phone:nth-child(1){top:58px}
  .phones .phone:nth-child(3){top:72px}
  .looks{gap:12px}
  .spot .media{padding:22px 18px 0}
  .spot .say{padding:22px 22px 26px}
}

.langnav{display:flex;border:1px solid var(--line);border-radius:9px;overflow:hidden;background:var(--sheet)}
.langnav a{font-family:var(--util);font-size:.72rem;letter-spacing:.09em;text-decoration:none;
  color:var(--muted);padding:5px 11px;line-height:1.5}
.langnav a+a{border-left:1px solid var(--line)}
.langnav a:hover{color:var(--ink)}
.langnav a.on{background:var(--accent);color:var(--accent-ink)}
.langnav a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
/* Home button, far left of the masthead on every page but the hub */
.masthead a.home{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--line);
  border-radius:9px;background:var(--sheet);color:var(--ink);padding:4px 12px 4px 10px;
  font-family:var(--body);font-size:.84rem;font-weight:600;letter-spacing:0;line-height:1.5}
.masthead a.home svg{flex:none;color:var(--accent)}
.masthead a.home:hover{border-color:var(--muted)}
.masthead a.home:focus-visible{outline:2px solid var(--accent);outline-offset:2px}

@media (max-width:860px){
  .two,.story{grid-template-columns:1fr}
  .feat,.feat.flip{grid-template-columns:1fr;gap:28px;padding:48px 0}
  .feat.flip .pic{order:0}
  .chips{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin-top:18px}
  .chips li{position:static;transform:none!important;box-shadow:none}
  .numbers{grid-template-columns:repeat(3,1fr)}
  .numbers div:nth-child(4){border-left:0}
  .numbers div:nth-child(n+4){border-top:1px solid var(--line-soft)}
  .tour{grid-template-columns:minmax(0,1fr);gap:18px}
  .tour>*{min-width:0}
  .tour .tabs{flex-direction:row;overflow-x:auto;gap:8px;padding-bottom:4px}
  .tour .tabs label{flex:none;padding:10px 14px}
  .tour .tabs small,.tour .tabs .n{display:none}
  .tour .tabs label:hover{transform:none}
  .tour .stage{grid-column:1;grid-row:2}
  .bento{grid-template-columns:repeat(2,1fr)}
  .gallery{grid-template-columns:repeat(2,minmax(0,1fr))}
  .grid{grid-template-columns:repeat(2,1fr)}
  .swatches{grid-template-columns:repeat(9,1fr)}
  section{padding:56px 0}
}
@media (max-width:520px){
  .bento{grid-template-columns:1fr}
  .gallery{grid-template-columns:minmax(0,1fr)}
  .gallery figure:first-child{grid-column:auto;grid-row:auto}
  .bento .tile2{grid-column:auto}
  .numbers{grid-template-columns:repeat(2,1fr)}
  .numbers div{border-left:0!important;border-top:1px solid var(--line-soft)}
  .numbers div:first-child{grid-column:span 2;border-top:0}
  .grid{grid-template-columns:1fr}
  body{font-size:16px}
  .idblock dl{grid-template-columns:1fr;gap:3px 0}
  .idblock dd{margin-bottom:10px}
}
"""


LANG_LABELS = {'en': 'EN', 'ko': 'KO', 'ja': 'JA', 'es': 'ES'}
DEFAULT_LANGS = ('en', 'ko')


def langs_of(app):
    """Languages an app's LANDING page publishes. English is always first and lives at
    the URL root; every other language gets a `/<code>/` subdirectory. Apps that predate
    the third language simply omit the key and stay bilingual."""
    return tuple(app.get('languages', DEFAULT_LANGS))


def privacy_langs_of(app):
    """Languages the PRIVACY POLICY publishes, which can run ahead of the landing page.

    An app ships a new language as soon as its UI is translated, and both stores demand
    a policy the user can read — but the landing page needs marketing prose that may not
    be written yet. `privacyLanguages` lets the policy cover the app's real locales
    without inventing landing copy; omit it and the two stay in step.
    """
    return tuple(app.get('privacyLanguages', langs_of(app)))


def lang_dir(lang):
    return '' if lang == 'en' else f'{lang}/'


def langnav(current, hrefs):
    """Language switcher. `hrefs` maps a lang code to its URL relative to the current
    page, and its key order decides the order the tabs appear in."""
    out = []
    for code, href in hrefs.items():
        cls = ' class="on"' if code == current else ''
        out.append(f'<a href="{E(href)}" hreflang="{code}"{cls}>{LANG_LABELS[code]}</a>')
    return f'<nav class="langnav" aria-label="Language">{"".join(out)}</nav>'


def rel_hrefs(app, lang, kind='landing'):
    """URLs of every locale of the CURRENT page, relative to it.

    Derived from the app's language list rather than hard-coded, which is what makes
    adding a third locale a data change instead of a code change. Non-English pages sit
    one directory deeper, so they climb once before descending into a sibling locale.
    """
    up = '' if lang == 'en' else '../'
    codes = privacy_langs_of(app) if kind == 'privacy' else langs_of(app)
    return {c: './' if c == lang else (up + lang_dir(c) or './')
            for c in codes}


def name_pair(app, sep=' '):
    """"<Latin name> (<Korean name>)", collapsed to one when an app uses the same
    name in both — "K-Pockit (K-Pockit)" is noise, not an identifier."""
    if app['nameKo'] == app['name']:
        return E(app['name'])
    return f"{E(app['name'])}{sep}({E(app['nameKo'])})"


HOME_LABELS = {'en': 'Home', 'ko': '홈', 'ja': 'ホーム', 'es': 'Inicio'}
HOME_ICON = ('<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" '
             'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
             '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V20h5v-6h4v6h5V9.5"/></svg>')


def masthead(depth, right='', nav='', lang=None):
    """No wordmark: the owner's handle is deliberately kept off the pages.

    Every page but the hub gets a Home button at the far left (owner, 2026-12-08: going
    back through several pages took too many Back presses). It opens the hub in the
    page's language when the hub has one (/ko/), otherwise the English hub at /.
    The hub itself passes lang=None and gets none.
    """
    home = ''
    if lang is not None:
        target = '../' * depth + (lang_dir(lang) if lang in HUB_LANGS else '')
        home = (f'<a class="home" href="{target or "./"}">{HOME_ICON}'
                f'<span>{HOME_LABELS.get(lang, "Home")}</span></a>')
    meta = f'<span class="meta">{right}</span>' if right else ''
    return f'<div class="masthead">{home}<span class="spacer"></span>{nav}{meta}</div>'



def footer(depth, app=None, lang='en'):
    """No package id and no developer name here — both were removed at the owner's
    request. They still appear in the identifier block of each privacy policy, where
    Google requires them; do not strip them from there."""
    up = '../' * depth
    left = name_pair(app) if app else ''
    label = {'en': ('Privacy policy', 'Contact'), 'ko': ('개인정보처리방침', '문의'),
             'ja': ('プライバシーポリシー', 'お問い合わせ'),
             'es': ('Política de privacidad', 'Contacto')}[lang]
    privacy = f'<a href="{up}{app["slug"]}/privacy/">{label[0]}</a>' if app else ''
    return (f'<footer><span>{left}</span><span class="spacer"></span>{privacy}'
            f'<a href="mailto:{E(DEV["email"])}">{label[1]}</a></footer>')


STORE_ICONS = {
    'play': '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M3.6 2.2 13 11.6l-9.4 9.4a1.6 1.6 0 0 1-.5-1.2V3.4c0-.5.2-.9.5-1.2Zm11 7.8L5.9 1.4l9.6 5.5 2 1.2-2.9 1.9Zm2.9 4.1-2-1.2-1.6 1.1 2.6 2.6 3.4-2c.9-.5.9-1.7 0-2.2l-3.4-2-.6.4 1.6 1.1c.9.5.9 1.7 0 2.2ZM5.9 22.6l8.7-8.7 2.9 1.9-11.6 6.8Z"/></svg>',
    'appStore': '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M16.4 12.7c0-2.3 1.9-3.4 2-3.5-1.1-1.6-2.8-1.8-3.4-1.8-1.4-.1-2.8.9-3.5.9-.7 0-1.8-.8-3-.8-1.5 0-2.9.9-3.7 2.3-1.6 2.7-.4 6.8 1.1 9 .8 1.1 1.6 2.3 2.8 2.2 1.1 0 1.6-.7 2.9-.7 1.3 0 1.7.7 2.9.7 1.2 0 2-1.1 2.7-2.2.9-1.2 1.2-2.5 1.2-2.5 0 0-2.3-.9-2.3-3.6ZM14.2 5.4c.6-.8 1-1.9.9-3-.9 0-2 .6-2.7 1.4-.6.7-1.1 1.8-.9 2.9 1 .1 2.1-.5 2.7-1.3Z"/></svg>',
}
STORE_LABELS = {'play': 'Google Play', 'appStore': 'App Store'}

# A desktop companion that is downloaded from the web rather than a store — the Mac
# agent MacroKeyboard needs on the computer it drives. Declared like a store: put
# "macAgent" in `links` (the notarized download, e.g. a GitHub Release asset) or in
# `comingSoon`. Its label is translated, unlike the store names. Apps that declare
# neither render exactly as before.
STORE_ICONS['macAgent'] = ('<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
                           '<path d="M4 4.5A1.5 1.5 0 0 1 5.5 3h13A1.5 1.5 0 0 1 20 4.5V15a1.5 1.5 '
                           '0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 15V4.5Zm2 .5v9.5h12V5H6ZM2 18.5h20'
                           'l-.6 1.3a1.5 1.5 0 0 1-1.4.9H4a1.5 1.5 0 0 1-1.4-.9L2 18.5Z"/></svg>')
# The Windows agent, same idea. A plain monitor — not the Windows logo (no brand marks).
STORE_ICONS['winAgent'] = ('<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
                           '<path d="M3 4.5A1.5 1.5 0 0 1 4.5 3h15A1.5 1.5 0 0 1 21 4.5v10a1.5 1.5 '
                           '0 0 1-1.5 1.5h-6v2.5H16a1 1 0 1 1 0 2H8a1 1 0 1 1 0-2h2.5V16h-6A1.5 1.5 '
                           '0 0 1 3 14.5v-10ZM5 5v9h14V5H5Z"/></svg>')
DESKTOP_LABELS = {'macAgent': {'en': 'Mac agent', 'ko': 'Mac 에이전트',
                               'ja': 'Mac エージェント', 'es': 'Agente para Mac'},
                  'winAgent': {'en': 'Windows agent', 'ko': 'Windows 에이전트',
                               'ja': 'Windows エージェント', 'es': 'Agente para Windows'}}


def store_label(key, lang):
    return DESKTOP_LABELS[key][lang] if key in DESKTOP_LABELS else STORE_LABELS[key]
def soon_label(app, lang):
    """An app may word "coming soon" its own way per language (`soonLabels`) —
    VelozPad says 출시 예정, 2026-11-29. Others use SOON_LABELS."""
    return (app.get('soonLabels') or {}).get(lang) or SOON_LABELS[lang]


SOON_LABELS = {'en': 'Coming soon', 'ko': '곧 출시', 'ja': '近日公開',
               'es': 'Próximamente'}

# A feature that is built but not yet switched on in the app. Mark it by adding a
# trailing "soon" — ["title", "body", "soon"] in features.items, ["text", "soon"]
# in remains — and it renders with a dashed tag instead of reading as shipped.
FEATURE_SOON_LABELS = {'en': 'Coming soon', 'ko': '예정', 'ja': '近日対応',
                       'es': 'Próximamente'}


CTA_GROUP_LABELS = {
    'desktop': {'en': 'Install the agent (PC)', 'ko': '에이전트 설치(PC)',
                'ja': 'エージェントをインストール(PC)', 'es': 'Instala el agente (PC)'},
    'phone': {'en': 'Install the app (phone)', 'ko': 'App 설치(휴대폰)',
              'ja': 'アプリをインストール(スマホ)', 'es': 'Instala la app (teléfono)'},
}
CTA_HOWTO = {'en': 'How to set up', 'ko': '설치 방법 보기', 'ja': 'セットアップ方法', 'es': 'Cómo instalarlo'}
SETUP_CARDS = {
    'en': (('1 · PC', 'The agent', 'Runs the buttons you press on your phone, on this computer. Free.'),
           ('2 · Phone', 'The app', 'The pad itself — buttons and a knob that follow the app in front.')),
    'ko': (('1 · PC', '에이전트', '휴대폰에서 누른 버튼을 이 컴퓨터에서 실행합니다. 무료입니다.'),
           ('2 · 휴대폰', '앱', '버튼과 노브가 있는 매크로패드입니다. 앞에 나온 앱에 맞춰 바뀝니다.')),
    'ja': (('1 · PC', 'エージェント', 'スマホで押したボタンを、このパソコンで実行します。無料です。'),
           ('2 · スマホ', 'アプリ', 'ボタンとノブのあるマクロパッドです。前面のアプリに合わせて切り替わります。')),
    'es': (('1 · PC', 'El agente', 'Ejecuta en este ordenador los botones que pulsas en el teléfono. Gratis.'),
           ('2 · Teléfono', 'La app', 'El teclado de macros: botones y una rueda que siguen a la app en primer plano.')),
}
CTA_DOWNLOAD = {'en': 'Download Free', 'ko': '무료 다운로드', 'ja': '無料ダウンロード', 'es': 'Descargar gratis'}
# Inside the "agent (PC)" group the button only needs the platform.
CTA_DESKTOP_LABELS = {'macAgent': {'en': 'For Mac', 'ko': 'Mac용', 'ja': 'Mac 版', 'es': 'Para Mac'},
                      'winAgent': {'en': 'For Windows', 'ko': 'Windows용', 'ja': 'Windows 版',
                                   'es': 'Para Windows'}}


def _store_button(app, key, lang, primary, short=False):
    soon = app.get('comingSoon', [])
    url = app['links'].get(key) or download_link(app, key, lang)
    cls = 'btn-primary' if primary else 'btn-secondary'
    name = CTA_DESKTOP_LABELS[key][lang] if short else store_label(key, lang)
    if url:
        return f'<a class="btn {cls}" href="{E(url)}">{STORE_ICONS[key]}{name}</a>'
    if key in soon:
        # VelozPad (owner, 2026-12-13): the button says only the store name, about as
        # wide as the App Store one, and "출시 예정" sits under it in small type.
        # Other apps keep "name · soon" inside the button.
        if app.get('soonUnder'):
            return (f'<span class="soon-stack"><span class="btn btn-soon" aria-disabled="true">'
                    f'{STORE_ICONS[key]}{name}</span>'
                    f'<span class="soon-under">{E(soon_label(app, lang))}</span></span>')
        label = f'{name} · {soon_label(app, lang)}'
        return (f'<span class="btn btn-soon" aria-disabled="true">'
                f'{STORE_ICONS[key]}{label}</span>')
    return ''


def agent_download(app, lang, keys, note_inside=True):
    """One "Download" button that picks the visitor's OS, with small per-OS links under it.

    Owner's request (2026-11-29): one button, chosen automatically — Mac gets the Mac
    file, Windows the Windows file — and "Mac · Windows" in small type below for a manual
    pick. Without JavaScript (or on a phone / unknown OS) the button is the Mac file,
    the only one that exists so far. A platform with no file yet shows "Coming soon":
    a Windows visitor sees a disabled button rather than a Mac DMG they cannot use.
    """
    soon = app.get('comingSoon', [])
    urls = {k: app['links'].get(k) or download_link(app, k, lang) for k in keys}
    soon_txt = soon_label(app, lang)
    default = 'macAgent' if 'macAgent' in keys else keys[0]
    icon = STORE_ICONS[default]

    def big(key):
        if urls.get(key):
            return (f'<a class="btn btn-xl btn-dark" data-agent-btn href="{E(urls[key])}">'
                    f'{E(CTA_DOWNLOAD[lang])}</a>')
        return (f'<span class="btn btn-xl btn-soon" data-agent-btn aria-disabled="true">'
                f'{E(CTA_DOWNLOAD[lang])}<span class="soon-pill">{E(soon_txt)}</span></span>')

    small = []
    for k in keys:
        name = E(CTA_DESKTOP_LABELS[k][lang])
        if urls.get(k):
            small.append(f'<a href="{E(urls[k])}">{name}</a>')
        elif k in soon:
            small.append(f'<span class="cta-alt-soon">{name} ({E(soon_txt)})</span>')
    data = ''.join(f' data-{k.lower()}="{E(urls[k] or "")}"' for k in keys)
    labels = ''.join(f' data-{k.lower()}-label="{E(CTA_DESKTOP_LABELS[k][lang])}"' for k in keys)
    # The script only swaps the button when the visitor is on Windows; Mac and everything
    # else keep the server-rendered Mac button.
    script = ('<script>(function(){var b=document.currentScript.parentNode,'
              'p=(navigator.userAgentData&&navigator.userAgentData.platform)||navigator.platform||navigator.userAgent;'
              'if(!/win/i.test(p))return;var u=b.getAttribute("data-winagent");if(u===null)return;'
              'if(u)document.documentElement.classList.add("is-win");'
              'var o=b.querySelector("[data-agent-btn]"),n;'
              f'if(u){{n=document.createElement("a");n.className="btn btn-xl btn-dark";n.href=u;'
              f'n.textContent={json.dumps(CTA_DOWNLOAD[lang])};}}'
              'else{n=document.createElement("span");n.className="btn btn-xl btn-soon";n.setAttribute("aria-disabled","true");'
              f'n.textContent=b.getAttribute("data-winagent-label")+" ";var q=document.createElement("span");'
              f'q.className="soon-pill";q.textContent={json.dumps(soon_txt)};n.appendChild(q);}}'
              'n.setAttribute("data-agent-btn","");o.replaceWith(n);})();</script>')
    # Hidden until the script sees a Windows visitor (`is-win` on <html>); only when a
    # Windows file exists. The hero puts it on its own line below the button row
    # instead ([hero_cta]) — inside the button column its one long line widened the
    # column and pushed "How to set up" to the far edge (Windows, 2026-12-02).
    note = win_note(lang) if note_inside and urls.get('winAgent') else ''
    return (f'<div class="cta-agent"{data}{labels}>{big(default)}'
            f'<p class="cta-alt">{" · ".join(small)}</p>{note}{script}</div>')


def win_note(lang):
    return f'<p class="cta-note win-only" data-win-note>{E(WIN_SMARTSCREEN[lang].replace(chr(10), " "))}</p>'


def has_agent(app):
    """Does this app ship a desktop agent (linked, coming soon, or with downloads)?"""
    keys = ('macAgent', 'winAgent')
    return any(app['links'].get(k) or k in app.get('comingSoon', []) for k in keys) or bool(app.get('downloads'))


# Hero labels for the two things a visitor installs (owner, 2026-12-13: once the iOS app
# is out, the top of the page shows the App Store button AND the agent downloads, so it
# reads at a glance that both are needed).
HERO_GET = {
    'en': ('On your phone', 'On your computer · free', 'Use the phone app and the PC agent together.'),
    'ko': ('휴대폰 앱', 'PC 에이전트 · 무료', '휴대폰 앱과 PC 에이전트를 함께 설치해 씁니다.'),
    'ja': ('スマホのアプリ', 'PC のエージェント · 無料', 'スマホのアプリと PC のエージェントを両方インストールして使います。'),
    'es': ('En el teléfono', 'En el ordenador · gratis', 'Se usan juntos: la app del teléfono y el agente del ordenador.'),
}


def hero_cta(app, lang):
    """Top of an agent app's landing.

    Before any phone store was live: one "Download Free" that glides down to the setup
    cards (owner, 2026-12-02). Once a phone store is linked (App Store, 2026-12-13): two
    panels joined by a "+" — the phone app's store button and the agent's Mac / Windows
    buttons — with "How to set up" under them. The Windows SmartScreen note stays in the
    setup card below, where the 12-02 hero was judged too busy without it."""
    phone = [k for k in ('appStore', 'play') if app['links'].get(k)]
    agents = [(k, app['links'].get(k) or download_link(app, k, lang)) for k in ('macAgent', 'winAgent')]
    agents = [(k, u) for k, u in agents if u]
    if not phone or not agents:
        return (f'<div class="hero-cta solo">'
                f'<a class="btn btn-xl btn-dark" href="#start" data-jump>{E(CTA_DOWNLOAD[lang])}</a>'
                f'{JUMP_SCRIPT}</div>')
    t_phone, t_pc, t_both = HERO_GET[lang]
    p_btns = ''.join(f'<a class="btn btn-xl btn-dark" href="{E(app["links"][k])}">{STORE_ICONS[k]}{E(store_label(k, lang))}</a>'
                     for k in phone)
    a_btns = ''.join(f'<a class="btn btn-xl btn-secondary" href="{E(u)}">{STORE_ICONS[k]}{E(CTA_DESKTOP_LABELS[k][lang])}</a>'
                     for k, u in agents)
    return (f'<div class="hero-get">'
            f'<div class="hg-col"><p class="hg-label">{E(t_phone)}</p><div class="hg-btns">{p_btns}</div></div>'
            f'<span class="hg-plus" aria-hidden="true">+</span>'
            f'<div class="hg-col"><p class="hg-label">{E(t_pc)}</p><div class="hg-btns">{a_btns}</div></div>'
            f'<p class="hg-note">{E(t_both)} <a href="#start" data-jump>{E(CTA_HOWTO[lang])} <span aria-hidden="true">↓</span></a></p>'
            f'{JUMP_SCRIPT}</div>')


# Quick, smooth glide to #start (≈0.4 s; the browser's own smooth scroll is slow on a
# long page). Instant when the visitor asks for reduced motion. Without JavaScript
# the links are plain #start anchors.
# The target is measured again on every frame, and for 2 s after the glide the page is
# kept on it: lazy images above #start that arrive during or after the glide make the
# page taller, and a target measured once at the click left the glide 400–540 px short,
# around the Wi-Fi section (owner, 2026-12-13; Safari has no scroll anchoring to save
# it). Any wheel, touch or key from the visitor stops the holding.
JUMP_SCRIPT = ('<script>(function(){var t=document.getElementById("start");'
               'var still=matchMedia("(prefers-reduced-motion: reduce)").matches,busy=0;'
               'function tgt(){return Math.max(0,t.getBoundingClientRect().top+scrollY-16);}'
               'function quit(){busy=0;}["wheel","touchstart","keydown","mousedown"].forEach(function(e){addEventListener(e,quit,{passive:true});});'
               'document.querySelectorAll("[data-jump]").forEach(function(a){a.addEventListener("click",function(e){'
               't=t||document.getElementById("start");if(!t)return;e.preventDefault();'
               'var y0=scrollY,d=still?0:420,s=performance.now(),id=++busy;'
               'function f(n){if(busy!==id)return;var k=d?Math.min(1,(n-s)/d):1,q=1-Math.pow(1-k,3);scrollTo(0,y0+(tgt()-y0)*q);'
               'if(k<1)requestAnimationFrame(f);else{history.replaceState(null,"","#start");requestAnimationFrame(h);}}'
               'function h(n){if(busy!==id||n-s>d+2000)return;var y=tgt();if(Math.abs(scrollY-y)>1)scrollTo(0,y);requestAnimationFrame(h);}'
               'requestAnimationFrame(f);});});})();</script>')

# The PC card's two buttons. A Windows note sits right under the Windows one.
CTA_PLATFORM_DL = {
    'macAgent': {'en': 'Download for Mac', 'ko': 'Mac용 다운로드', 'ja': 'Mac 版をダウンロード',
                 'es': 'Descargar para Mac'},
    'winAgent': {'en': 'Download for Windows', 'ko': 'Windows용 다운로드', 'ja': 'Windows 版をダウンロード',
                 'es': 'Descargar para Windows'},
}


# Quiet text link under the two buttons to the bare file list (owner, 2026-12-02).
DL_ALL = {'en': 'All versions', 'ko': '모든 버전',
          'ja': 'すべてのバージョン', 'es': 'Todas las versiones'}


def platform_downloads(app, lang):
    """Mac and Windows side by side in the setup card — each its own button, the
    SmartScreen note under Windows (shown to everyone: it belongs to that button)."""
    soon = app.get('comingSoon', [])
    soon_txt = soon_label(app, lang)
    out = []
    for k in ('macAgent', 'winAgent'):
        url = app['links'].get(k) or download_link(app, k, lang)
        if url:
            btn = (f'<a class="btn btn-xl btn-dark" href="{E(url)}">{E(CTA_PLATFORM_DL[k][lang])}</a>')
        elif k in soon:
            btn = (f'<span class="btn btn-xl btn-soon" aria-disabled="true">{E(CTA_PLATFORM_DL[k][lang])}'
                   f'<span class="soon-pill">{E(soon_txt)}</span></span>')
        else:
            continue
        note = (f'<p class="cta-note">{E(WIN_SMARTSCREEN[lang]).replace(chr(10), "<br>")}</p>' if k == 'winAgent' and url else '')
        out.append(f'<div class="dl-opt">{btn}{note}</div>')
    has_file = any(app['links'].get(k) or download_link(app, k, lang) for k in ('macAgent', 'winAgent'))
    more = (f'<a class="dl-all" href="/{app["slug"]}/downloads/">'
            f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h10"/></svg>'
            f'{E(DL_ALL[lang])} <span aria-hidden="true">→</span></a>' if has_file else '')
    return f'<div class="dl-pair">{"".join(out)}{more}</div>'


def setup_cards(app, lang):
    """Closing section of an agent app: two cards in the page's own card style —
    1 the agent on the PC, 2 the app on the phone."""
    (l1, t1, d1), (l2, t2, d2) = SETUP_CARDS[lang]
    order = sorted(('play', 'appStore'), key=lambda k: not app['links'].get(k))
    phone = ''.join(_store_button(app, k, lang, i == 0) for i, k in enumerate(order))
    return (f'<div class="two setup">'
            f'<div class="card"><p class="step">{E(l1)}</p><h3>{E(t1)}</h3><p class="desc">{E(d1)}</p>'
            f'{platform_downloads(app, lang)}</div>'
            f'<div class="card"><p class="step">{E(l2)}</p><h3>{E(t2)}</h3><p class="desc">{E(d2)}</p>'
            f'<div class="cta">{phone}</div></div></div>')


def store_buttons(app, lang='en'):
    """Store buttons for one app.

    A store listed in `comingSoon` renders as a DISABLED button carrying the
    store's icon, so a not-yet-released platform still shows its shape without
    offering a link that goes nowhere. A store that is neither linked nor
    declared coming renders nothing at all.

    An app that also needs a desktop agent (VelozPad) gets two numbered groups —
    "1 on your phone, 2 on your computer" — because one row mixing store badges and
    agent downloads did not say that BOTH are needed (owner, 2026-11-29). Apps without
    an agent render exactly as before.
    """
    phone = [k for k in ('play', 'appStore')]
    desktop = [k for k in ('macAgent', 'winAgent')
               if app['links'].get(k) or download_link(app, k, lang) or k in app.get('comingSoon', [])]
    if not desktop:
        out = [_store_button(app, k, lang, i == 0) for i, k in enumerate(phone)]
        return f'<div class="cta">{"".join(out)}</div>'
    # Agent first (owner, 2026-11-29): the PC side is set up before the phone pairs with it.
    groups = []
    for n, (gid, keys) in enumerate((('desktop', desktop), ('phone', phone)), 1):
        if gid == 'desktop':
            inner = agent_download(app, lang, keys)
        else:
            btns = ''.join(_store_button(app, k, lang, i == 0) for i, k in enumerate(keys))
            inner = f'<div class="cta">{btns}</div>' if btns else ''
        if inner:
            groups.append(f'<div class="cta-group"><p class="cta-label"><span class="cta-n">{n}</span>'
                          f'{E(CTA_GROUP_LABELS[gid][lang])}</p>{inner}</div>')
    arrow = ('<span class="cta-arrow" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" '
             'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
             '<path d="M5 12h13"/><path d="M13 6l6 6-6 6"/></svg></span>')
    return f'<div class="cta-groups">{arrow.join(groups)}</div>'


# ── agent downloads ───────────────────────────────────────────────────────────
#
# A desktop agent is not in a store. People get it from the app's landing page: its
# "Mac agent" button IS the newest file's link, so a click only downloads. The
# /<slug>/downloads/ paths are only WHERE the files live — no page anyone is sent to:
#   /<slug>/downloads/latest/     → the newest file (a stable link to share)
#   /<slug>/downloads/<version>/  → that version's file
#   /<slug>/downloads/            → a bare list of every version, so old ones stay reachable
# The files themselves are GitHub Release assets of `releaseRepo` (tag
# `<slug>-<platform>-<version>`), so this repository does not grow by a DMG per release.
# GitHub Pages cannot send an HTTP redirect; each forwarding page is a meta refresh
# with a visible link as the fallback.
#
# A version is only used once its asset is uploaded: set "published": true AFTER the
# Release exists. With none published nothing is generated and the button stays
# "Coming soon" — a link that 404s is worse than no link.

DL_PLATFORMS = {'macAgent': 'mac', 'winAgent': 'windows'}

# The Windows installer is not code-signed yet, so SmartScreen says "unknown publisher".
# Shown under the agent button to Windows visitors only (2026-12-02, owner). The
# quoted names are the ones on the Windows dialog in each language.
WIN_SMARTSCREEN = {
    'en': 'If Windows shows “Windows protected your PC”, click More info → Run anyway. '
          'It appears because the installer is not code-signed yet.',
    'ko': '“Windows의 PC 보호” 창이 뜨면 ‘추가 정보’ → ‘실행’을 누르세요.\n'
          '설치 파일에 아직 코드 서명이 없어 나오는 안내입니다.',
    'ja': '「WindowsによってPCが保護されました」と表示されたら、「詳細情報」→「実行」を押してください。'
          'インストーラーにまだコード署名がないために出る表示です。',
    'es': 'Si Windows muestra «Windows protegió su PC», pulse «Más información» → «Ejecutar de todas formas». '
          'Aparece porque el instalador aún no tiene firma de código.',
}

# Where each platform's forwarding pages live under /<slug>/downloads/. The Mac ones
# were published first at the top level; Windows gets its own folder so the version
# folders (1.0.0/) never collide.
DL_DIRS = {'mac': '', 'windows': 'windows/'}
# Release tag word per platform: velozpad-mac-1.0.0, velozpad-win-1.0.0.
DL_TAGS = {'mac': 'mac', 'windows': 'win'}
DL_REQUIRES = {'mac': 'macOS', 'windows': 'Windows'}

DL_REDIRECT = {
    'en': 'Your download should start. If it does not, use this link:',
    'ko': '곧 다운로드가 시작됩니다. 시작되지 않으면 이 링크를 누르세요:',
    'ja': 'まもなくダウンロードが始まります。始まらない場合はこちら:',
    'es': 'La descarga debería empezar. Si no empieza, usa este enlace:',
}


def published_downloads(app, platform='mac'):
    """Published versions of one platform, newest first (the list is kept newest first)."""
    dl = app.get('downloads') or {}
    return [v for v in dl.get(platform, []) if v.get('published')]


def download_url(app, platform, v):
    repo = app['downloads']['releaseRepo']
    return (f'https://github.com/{repo}/releases/download/'
            f'{app["slug"]}-{DL_TAGS.get(platform, platform)}-{v["version"]}/{v["file"]}')


def download_link(app, key, lang, prefix=None):
    """Store-button link for a desktop agent: the newest FILE itself, once a version is out.

    The button points straight at the Release asset, not at downloads/latest/ — a click
    should just start the download and leave the visitor on the page (owner's request,
    2026-11-29). GitHub serves assets as attachments, so the browser does not navigate.
    downloads/latest/ still exists as a stable link to share. `lang`/`prefix` are kept
    for callers; the URL is absolute either way."""
    platform = DL_PLATFORMS.get(key)
    versions = published_downloads(app, platform) if platform else []
    if not versions:
        return None
    return download_url(app, platform, versions[0])


def redirect_page(app, url):
    lines = ''.join(f'<p>{E(DL_REDIRECT[c])} <a href="{E(url)}">{E(url.rsplit("/", 1)[1])}</a></p>'
                    for c in ('en', 'ko', 'ja', 'es'))
    return page(app['name'], f'<div class="wrap narrow"><section class="downloads">{lines}</section></div>',
                3, app.get('icon', '⬇️'), lang='en',
                head_extra=f'\n<meta http-equiv="refresh" content="0; url={E(url)}">'
                           f'\n<meta name="robots" content="noindex">')


def downloads_index(app):
    """/<slug>/downloads/ — every published file, newest first. No prose, no buttons."""
    def mb(n):
        return f'{n / 1_000_000:.1f} MB' if n else '—'
    # One table per platform, newest first (owner, 2026-12-02: one table mixing .dmg and
    # .exe was hard to read; cards looked messy once files pile up). On a phone the
    # table scrolls sideways inside its box and the SHA-256 wraps.
    icons = {
        'mac': '<path d="M4 6h16v10H4z"/><path d="M2 19h20"/>',
        'windows': '<path d="M3 4h18v12H3z"/><path d="M8 20h8M12 16v4"/>',
    }
    groups = []
    for plat, title in (('mac', 'Mac'), ('windows', 'Windows')):
        files = sorted(published_downloads(app, plat), key=lambda v: v.get('date', ''), reverse=True)
        if not files:
            continue
        rows = ''.join(
            f'<tr><td><a href="{DL_DIRS[plat]}{E(v["version"])}/">{E(v["file"])}</a></td><td>{E(v["date"])}</td>'
            f'<td>{mb(v.get("bytes"))}</td><td>{DL_REQUIRES[plat]} {E(v.get("minOS", "12"))}+</td>'
            f'<td><code class="sha">{E(v.get("sha256") or "—")}</code></td></tr>'
            for v in files)
        groups.append(
            f'<h2 class="dl-h"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{icons[plat]}</svg>'
            f'{title}</h2><div class="dl-table"><table>'
            f'<thead><tr><th>File</th><th>Date</th><th>Size</th><th>Requires</th><th>SHA-256</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>')
    body = f"""<div class="wrap narrow">
{masthead(2, lang='en')}
<section class="downloads">
  <p class="eyebrow"><a href="../">{E(app['name'])}</a> / downloads</p>
  {''.join(groups)}
</section>
</div>"""
    return page(f'{app["name"]} downloads', body, 2, app.get('icon', '⬇️'), lang='en',
                head_extra='\n<meta name="robots" content="noindex">')


# ── privacy page ──────────────────────────────────────────────────────────────

def privacy_page(app, lang):
    """One locale per URL: English at /<slug>/privacy/, Korean at /<slug>/privacy/ko/.

    The identifier block stays on BOTH pages. Google rejected this app's earlier policy
    precisely because it did not name the app and developer as the store listing does,
    so the block is not optional decoration — do not remove it to tidy the page up.
    """
    p = app['privacy']
    # iOS-only apps have no Play listing; fall back to the Korean App Store name
    store_ko = (app['storeNames'].get('play') or app['storeNames'].get('appStoreKo')
                or app['name'])

    # Ad-ID reset paths differ per platform; naming a store the app isn't on reads as
    # boilerplate, so derive the list from the app's own store links.
    has_play, has_ios = bool(app['links'].get('play')), bool(app['links'].get('appStore'))
    if not (has_play or has_ios):
        has_play = has_ios = True
    adid_ko = ' / '.join(x for x, on in (
        ('Android: 설정 → Google → 광고', has_play),
        ('iOS: 설정 → 개인정보 보호 및 보안 → 추적', has_ios)) if on)
    adid_en = '; '.join(x for x, on in (
        ('Android: Settings → Google → Ads', has_play),
        ('iOS: Settings → Privacy &amp; Security → Tracking', has_ios)) if on)
    adid_ja = ' / '.join(x for x, on in (
        ('Android: 設定 → Google → 広告', has_play),
        ('iOS: 設定 → プライバシーとセキュリティ → トラッキング', has_ios)) if on)
    adid_es = '; '.join(x for x, on in (
        ('Android: Ajustes → Google → Anuncios', has_play),
        ('iOS: Ajustes → Privacidad y seguridad → Rastreo', has_ios)) if on)
    dev_ko, dev_en = DEV['nameKo'], DEV['nameEn']
    upd = app['policyUpdated']

    # The App row names the app as each store lists it. Japanese pages add the JP
    # store name; the ko/en pages are unchanged. This block is what a store review
    # checks the policy against, so it must never lose a name the listing uses.
    app_names = (E(app['name']) if app['nameKo'] == app['name']
                 else f"{E(app['nameKo'])} ({E(app['name'])})")
    alt = {'ja': app['storeNames'].get('appStoreJa') or app.get('nameJa'),
           'es': app['storeNames'].get('appStoreEs') or app.get('nameEs')}.get(lang)
    if alt and alt != app['name']:
        app_names = f"{E(alt)} · {app_names}"
    idblock = f"""<div class="idblock"><dl>
<dt>앱 이름 / App</dt><dd>{app_names}</dd>
<dt>개발자 / Developer</dt><dd>{E(dev_ko)} ({E(dev_en)})</dd>
<dt>패키지명 / Package</dt><dd>{E(app['package'])}</dd>
<dt>문의 / Contact</dt><dd><a href="mailto:{E(DEV['email'])}">{E(DEV['email'])}</a></dd>
</dl></div>"""

    # Korean
    ko = [f'<p>본 개인정보처리방침은 <strong>{E(dev_ko)}</strong>(이하 "개발자")가 개발·게시한 애플리케이션 '
          f'<strong>{E(store_ko)}</strong>(패키지명 <code>{E(app["package"])}</code>, 이하 "본 앱")에 적용됩니다. '
          f'최종 수정일: {E(upd["ko"])}.</p>']
    ko.append('<h2>1. 개발자가 직접 수집하는 정보</h2>')
    ko.append('<p>개발자는 본 앱을 통해 이용자의 개인정보를 <strong>직접 수집하거나 서버에 저장하지 않습니다.</strong> '
              '본 앱은 회원가입, 로그인, 계정 생성을 요구하지 않습니다.</p>')
    ko.append(f'<p>{E(p["storage"]["ko"])}</p>')

    ko.append('<h2>2. 제3자 서비스가 자동으로 수집하는 정보</h2>')
    for sid in p['services']:
        s = SERVICES[sid]
        purpose, collected, why = s['ko']
        ko.append(f'<p><strong>{E(s["name"])} — {E(purpose)}</strong></p><ul>'
                  f'<li>수집 항목: {E(collected)}</li>'
                  f'<li>이용 목적: {E(why)}</li>'
                  f'<li>처리 주체: Google LLC · <a href="{s["url"]}">{s["url"]}</a></li></ul>')
    consent = []
    if p['consent'].get('ump'):
        consent.append('유럽경제지역(EEA)·영국 등 해당 지역 이용자에게는 앱 최초 실행 시 '
                       '<strong>Google UMP(사용자 메시지 플랫폼)</strong>를 통해 광고 개인 맞춤설정 동의 여부를 확인합니다.')
    if p['consent'].get('manage'):
        consent.append(E(p['consent']['manage']['ko']))
    if p['consent'].get('usStates'):
        consent.append('미국 캘리포니아 등 해당 주(州) 이용자에게는 주 개인정보보호법에 따른 고지를 표시하며, '
                       '개인정보의 <strong>판매·공유 거부(Opt-Out)</strong> 선택권을 제공합니다.')
    if p['consent'].get('att'):
        consent.append('iOS에서는 <strong>앱 추적 투명성(ATT)</strong> 권한 요청을 통해 이용자가 추적을 허용하거나 거부할 수 있습니다.')
    if consent:
        ko.append('<p><strong>동의 관리</strong></p><ul>' + ''.join(f'<li>{c}</li>' for c in consent) + '</ul>')
    if p['consent'].get('gdpr'):
        # Opt-in per app: GDPR / UK GDPR detail (legal basis, rights, transfer). Apps
        # without `consent.gdpr` render exactly as before.
        ko.append('<p><strong>유럽경제지역·영국 이용자의 권리 (GDPR·UK GDPR)</strong></p><ul>'
                  '<li><strong>처리의 법적 근거</strong>: 해당 지역에서 광고 목적의 개인정보 처리는 이용자의 '
                  '<strong>동의</strong>를 근거로 합니다.</li>'
                  '<li>이용자는 열람, 정정, 삭제, 처리 제한, 이의 제기, 데이터 이동을 요구하실 수 있고, '
                  '<strong>동의는 언제든 철회하실 수 있습니다.</strong> 철회 전에 이루어진 처리가 소급해 위법해지지는 않습니다.</li>'
                  '<li>개발자는 이용자를 식별할 수 있는 정보를 보관하지 않습니다. 제3자 서비스가 처리하는 정보에 관한 요청은 '
                  f'<a href="mailto:{E(DEV["email"])}">{E(DEV["email"])}</a>으로 연락해 주시면 방법을 안내해 드립니다.</li>'
                  '<li><strong>국외 이전</strong>: 처리 주체인 Google LLC는 미국에 있으며, 정보가 이용자의 국가 밖으로 '
                  '이전될 수 있습니다. 이전에는 Google이 적용하는 표준계약조항 등 법이 정한 보호조치가 적용됩니다.</li>'
                  '<li>거주 국가의 개인정보 감독기관에 민원을 제기하실 권리가 있습니다.</li></ul>')

    rows = ''.join(f'<tr><td>{E(x["ko"][0])}</td><td>{E(x["ko"][1])}</td><td>{E(x["ko"][2])}</td></tr>'
                   for x in p['permissions'])
    ko.append('<h2>3. 기기 권한 사용</h2><div class="tablewrap"><table>'
              '<tr><th>권한</th><th>사용 목적</th><th>비고</th></tr>' + rows + '</table></div>')

    ko.append('<h2>4. 정보의 제3자 제공</h2><p>개발자는 이용자의 개인정보를 제3자에게 판매하거나 대여하지 않습니다. '
              '위 2항에 기재된 제3자 서비스(Google LLC)가 각자의 정책에 따라 정보를 처리하는 경우를 제외하고는 '
              '어떠한 정보도 공유하지 않습니다.</p>')
    ko.append('<h2>5. 데이터 보관 및 삭제</h2><ul>'
              '<li>이용자가 앱에서 만든 데이터와 설정값은 기기 내부에만 저장되며, <strong>앱을 삭제하면 함께 삭제</strong>됩니다.</li>'
              f'<li>광고 식별자의 재설정 및 삭제는 기기 설정에서 하실 수 있습니다. {adid_ko}</li>'
              f'<li>제3자 서비스에 수집된 정보의 삭제를 원하시는 경우 <a href="mailto:{E(DEV["email"])}">{E(DEV["email"])}</a>로 연락해 주시면 안내해 드립니다.</li></ul>')
    ko.append(f'<h2>6. 아동의 개인정보</h2><p>본 앱은 만 {p["minAge"]}세 미만 아동을 대상으로 하지 않으며, '
              '아동으로부터 고의로 개인정보를 수집하지 않습니다.</p>')
    ko.append('<h2>7. 방침의 변경</h2><p>본 방침이 변경되는 경우 본 페이지에 변경 내용과 최종 수정일을 게시합니다.</p>')
    ko.append(f'<h2>8. 문의처</h2><p>개발자 {E(dev_ko)} · {E(store_ko)} (<code>{E(app["package"])}</code>) · '
              f'<a href="mailto:{E(DEV["email"])}">{E(DEV["email"])}</a></p>')

    # English
    store_en = app['storeNames'].get('appStore') or app['name']
    en = [f'<p>This Privacy Policy applies to the mobile application <strong>{E(app["name"])}</strong> '
          f'(listed as “{E(store_en)}”, package <code>{E(app["package"])}</code>), developed and published by '
          f'<strong>{E(dev_en)} ({E(dev_ko)})</strong>. Last updated: {E(upd["en"])}.</p>']
    en.append('<h2>1. Information collected directly by the developer</h2>'
              '<p>The developer does not collect or store any personal information on any server. '
              'The app requires no sign-up, login, or account.</p>')
    en.append(f'<p>{E(p["storage"]["en"])}</p>')
    en.append('<h2>2. Information collected by third-party services</h2>')
    for sid in p['services']:
        s = SERVICES[sid]
        purpose, collected, why = s['en']
        en.append(f'<p><strong>{E(s["name"])} ({E(purpose)})</strong>: {E(collected)} — used {E(why)}. '
                  f'Processed by Google LLC. <a href="{s["url"]}">{s["url"]}</a></p>')
    ce = []
    if p['consent'].get('ump'):
        ce.append('Users in the EEA and the UK are shown a Google UMP consent form on first launch.')
    if p['consent'].get('manage'):
        ce.append(E(p['consent']['manage']['en']))
    if p['consent'].get('usStates'):
        ce.append('Users in applicable US states are shown a state privacy notice and can opt out '
                  'of the sale or sharing of personal information.')
    if p['consent'].get('att'):
        ce.append('On iOS, App Tracking Transparency (ATT) lets you allow or deny tracking.')
    if ce:
        en.append('<p><strong>Consent.</strong> ' + ' '.join(ce) + '</p>')
    if p['consent'].get('gdpr'):
        en.append('<p><strong>Your rights in the EEA and the UK (GDPR / UK GDPR).</strong> '
                  'In these regions the legal basis for processing personal data for advertising is '
                  '<strong>your consent</strong>. You may request access, rectification, erasure, restriction of '
                  'processing, objection and data portability, and you may <strong>withdraw your consent at any '
                  'time</strong>; withdrawal does not make processing carried out before it unlawful. The developer '
                  'keeps nothing that identifies you; for requests about data processed by the third-party services, '
                  f'write to <a href="mailto:{E(DEV["email"])}">{E(DEV["email"])}</a> and we will explain how. '
                  '<strong>International transfer:</strong> the processor, Google LLC, is based in the United States, so '
                  'data may be transferred outside your country under the safeguards Google applies, such as the '
                  'Standard Contractual Clauses. You also have the right to lodge a complaint with your data '
                  'protection supervisory authority.</p>')
    rows_en = ''.join(f'<tr><td>{E(x["en"][0])}</td><td>{E(x["en"][1])}</td><td>{E(x["en"][2])}</td></tr>'
                      for x in p['permissions'])
    en.append('<h2>3. Device permissions</h2><div class="tablewrap"><table>'
              '<tr><th>Permission</th><th>Purpose</th><th>Note</th></tr>' + rows_en + '</table></div>')
    en.append('<h2>4. Sharing of information</h2><p>The developer does not sell or rent your personal '
              'information. No information is shared other than the processing performed by the '
              'third-party services listed in section 2 (Google LLC) under their own policies.</p>')
    en.append('<h2>5. Retention and deletion</h2><p>Your data and settings are stored only on your device '
              'and are removed when you uninstall the app. You can reset or delete your advertising ID in '
              f'your device settings ({adid_en}). '
              f'For deletion requests concerning third-party data, contact '
              f'<a href="mailto:{E(DEV["email"])}">{E(DEV["email"])}</a>.</p>')
    en.append(f'<h2>6. Children’s privacy</h2><p>This app is not directed to children under the age of '
              f'{p["minAge"]}, and the developer does not knowingly collect personal information from them.</p>')
    en.append('<h2>7. Changes to this policy</h2><p>Any changes will be posted on this page with an '
              'updated revision date.</p>')
    en.append(f'<h2>8. Contact</h2><p>{E(dev_en)} ({E(dev_ko)}) · {E(app["name"])} '
              f'(<code>{E(app["package"])}</code>) · <a href="mailto:{E(DEV["email"])}">{E(DEV["email"])}</a></p>')

    # Japanese
    store_ja = (app['storeNames'].get('appStoreJa') or app.get('nameJa') or app['name'])
    ja = [f'<p>本プライバシーポリシーは、<strong>{E(dev_en)}（{E(dev_ko)}）</strong>（以下「開発者」）が'
          f'開発・公開するアプリケーション<strong>{E(store_ja)}</strong>'
          f'（パッケージ名 <code>{E(app["package"])}</code>、以下「本アプリ」）に適用されます。'
          f'最終更新日: {E(upd.get("ja", upd["en"]))}。</p>']
    ja.append('<h2>1. 開発者が直接収集する情報</h2>'
              '<p>開発者は本アプリを通じてユーザーの個人情報を<strong>直接収集したり、'
              'サーバーに保存したりすることはありません。</strong>'
              '本アプリは会員登録、ログイン、アカウント作成を必要としません。</p>')
    ja.append(f'<p>{E(p["storage"].get("ja", p["storage"]["en"]))}</p>')

    ja.append('<h2>2. 第三者サービスが自動的に収集する情報</h2>')
    for sid in p['services']:
        sv = SERVICES[sid]
        purpose, collected, why = sv.get('ja', sv['en'])
        ja.append(f'<p><strong>{E(sv["name"])} — {E(purpose)}</strong></p><ul>'
                  f'<li>収集する項目: {E(collected)}</li>'
                  f'<li>利用目的: {E(why)}</li>'
                  f'<li>処理者: Google LLC · <a href="{sv["url"]}">{sv["url"]}</a></li></ul>')
    cj = []
    if p['consent'].get('ump'):
        cj.append('欧州経済領域（EEA）および英国などの対象地域のユーザーには、初回起動時に'
                  '<strong>Google UMP（ユーザーメッセージングプラットフォーム）</strong>を通じて'
                  '広告のパーソナライズに関する同意を確認します。')
    if p['consent'].get('manage', {}).get('ja'):
        cj.append(E(p['consent']['manage']['ja']))
    if p['consent'].get('usStates'):
        cj.append('米国の対象となる州のユーザーには、州のプライバシー法に基づく通知を表示し、'
                  '個人情報の販売・共有を<strong>オプトアウト</strong>する選択肢を提供します。')
    if p['consent'].get('att'):
        cj.append('iOSでは<strong>アプリのトラッキングの透明性（ATT）</strong>の許可要求により、'
                  'ユーザーがトラッキングを許可または拒否できます。')
    if cj:
        ja.append('<p><strong>同意の管理</strong></p><ul>' + ''.join(f'<li>{c}</li>' for c in cj) + '</ul>')
    if p['consent'].get('gdpr'):
        ja.append('<p><strong>欧州経済領域・英国のユーザーの権利（GDPR・UK GDPR）</strong></p><ul>'
                  '<li><strong>処理の法的根拠</strong>: 対象地域における広告目的での個人データの処理は、'
                  'ユーザーの<strong>同意</strong>を根拠としています。</li>'
                  '<li>ユーザーは、アクセス、訂正、削除、処理の制限、異議申立て、データポータビリティを'
                  '求めることができ、<strong>同意はいつでも撤回できます。</strong>'
                  '撤回前に行われた処理が遡って違法になることはありません。</li>'
                  '<li>開発者はユーザーを識別できる情報を保持していません。第三者サービスが処理する情報に'
                  f'関するご請求は、<a href="mailto:{E(DEV["email"])}">{E(DEV["email"])}</a> まで'
                  'ご連絡いただければ方法をご案内します。</li>'
                  '<li><strong>国外への移転</strong>: 処理者である Google LLC は米国に所在するため、'
                  'データがユーザーの国の外へ移転される場合があります。移転には、Google が適用する'
                  '標準契約条項など、法令が定める保護措置が適用されます。</li>'
                  '<li>お住まいの国のデータ保護監督機関に苦情を申し立てる権利があります。</li></ul>')

    rows_ja = ''.join('<tr><td>{}</td><td>{}</td><td>{}</td></tr>'.format(
                        *(E(v) for v in x.get('ja', x['en'])))
                      for x in p['permissions'])
    ja.append('<h2>3. 端末の権限の利用</h2><div class="tablewrap"><table>'
              '<tr><th>権限</th><th>利用目的</th><th>備考</th></tr>' + rows_ja + '</table></div>')

    ja.append('<h2>4. 第三者への提供</h2><p>開発者はユーザーの個人情報を第三者に販売または貸与しません。'
              '上記2に記載した第三者サービス（Google LLC）が各社のポリシーに基づいて情報を処理する場合を除き、'
              'いかなる情報も共有しません。</p>')
    ja.append('<h2>5. データの保管と削除</h2><ul>'
              '<li>ユーザーが本アプリで作成したデータと設定は端末内にのみ保存され、'
              '<strong>アプリを削除すると一緒に削除されます。</strong></li>'
              f'<li>広告識別子のリセットおよび削除は端末の設定から行えます。{adid_ja}</li>'
              f'<li>第三者サービスが収集した情報の削除をご希望の場合は、'
              f'<a href="mailto:{E(DEV["email"])}">{E(DEV["email"])}</a>までご連絡ください。</li></ul>')
    ja.append(f'<h2>6. 子どものプライバシー</h2><p>本アプリは{p["minAge"]}歳未満の子どもを対象としておらず、'
              '子どもから故意に個人情報を収集することはありません。</p>')
    ja.append('<h2>7. ポリシーの変更</h2>'
              '<p>本ポリシーを変更する場合は、変更内容と最終更新日を本ページに掲載します。</p>')
    ja.append(f'<h2>8. お問い合わせ</h2><p>{E(dev_en)}（{E(dev_ko)}） · {E(store_ja)} '
              f'(<code>{E(app["package"])}</code>) · '
              f'<a href="mailto:{E(DEV["email"])}">{E(DEV["email"])}</a></p>')

    # Spanish
    store_es = (app['storeNames'].get('appStoreEs') or app.get('nameEs') or app['name'])
    es = [f'<p>Esta Política de Privacidad se aplica a la aplicación móvil '
          f'<strong>{E(store_es)}</strong> (paquete <code>{E(app["package"])}</code>), '
          f'desarrollada y publicada por <strong>{E(dev_en)} ({E(dev_ko)})</strong>. '
          f'Última actualización: {E(upd.get("es", upd["en"]))}.</p>']
    es.append('<h2>1. Información recopilada directamente por el desarrollador</h2>'
              '<p>El desarrollador <strong>no recopila ni almacena información personal en '
              'ningún servidor.</strong> La aplicación no requiere registro, inicio de sesión '
              'ni cuenta.</p>')
    es.append(f'<p>{E(p["storage"].get("es", p["storage"]["en"]))}</p>')
    es.append('<h2>2. Información recopilada por servicios de terceros</h2>')
    for sid in p['services']:
        sv = SERVICES[sid]
        purpose, collected, why = sv.get('es', sv['en'])
        es.append(f'<p><strong>{E(sv["name"])} ({E(purpose)})</strong>: {E(collected)} — '
                  f'{E(why)}. Tratados por Google LLC. <a href="{sv["url"]}">{sv["url"]}</a></p>')
    cs = []
    if p['consent'].get('ump'):
        cs.append('A los usuarios del EEE y del Reino Unido se les muestra un formulario de '
                  'consentimiento de Google UMP en el primer inicio.')
    if p['consent'].get('manage', {}).get('es'):
        cs.append(E(p['consent']['manage']['es']))
    if p['consent'].get('usStates'):
        cs.append('A los usuarios de los estados de EE. UU. aplicables se les muestra un aviso de '
                  'privacidad estatal y pueden rechazar la venta o el uso compartido de su '
                  'información personal.')
    if p['consent'].get('att'):
        cs.append('En iOS, la Transparencia de Seguimiento de Apps (ATT) le permite permitir '
                  'o denegar el seguimiento.')
    if cs:
        es.append('<p><strong>Consentimiento.</strong> ' + ' '.join(cs) + '</p>')
    if p['consent'].get('gdpr'):
        es.append('<p><strong>Sus derechos en el EEE y el Reino Unido (RGPD / RGPD del Reino '
                  'Unido).</strong> En estas regiones, la base jurídica del tratamiento de datos '
                  'personales con fines publicitarios es <strong>su consentimiento</strong>. Puede '
                  'solicitar el acceso, la rectificación, la supresión, la limitación del '
                  'tratamiento, la oposición y la portabilidad de los datos, y puede '
                  '<strong>retirar su consentimiento en cualquier momento</strong>; la retirada no '
                  'hace ilícito el tratamiento realizado antes de ella. El desarrollador no '
                  'conserva ningún dato que le identifique; para solicitudes relativas a los datos '
                  'tratados por los servicios de terceros, escriba a '
                  f'<a href="mailto:{E(DEV["email"])}">{E(DEV["email"])}</a> y le indicaremos cómo '
                  'hacerlo. <strong>Transferencias internacionales:</strong> el encargado del '
                  'tratamiento, Google LLC, tiene su sede en los Estados Unidos, por lo que sus '
                  'datos pueden transferirse fuera de su país con las garantías que aplica Google, '
                  'como las Cláusulas Contractuales Tipo. También tiene derecho a presentar una '
                  'reclamación ante su autoridad de control en materia de protección de datos.</p>')
    rows_es = ''.join('<tr><td>{}</td><td>{}</td><td>{}</td></tr>'.format(
                        *(E(v) for v in x.get('es', x['en'])))
                      for x in p['permissions'])
    es.append('<h2>3. Permisos del dispositivo</h2><div class="tablewrap"><table>'
              '<tr><th>Permiso</th><th>Finalidad</th><th>Nota</th></tr>' + rows_es
              + '</table></div>')
    es.append('<h2>4. Comunicación de la información</h2><p>El desarrollador no vende ni '
              'alquila su información personal. No se comparte ninguna información salvo el '
              'tratamiento que realizan los servicios de terceros indicados en el apartado 2 '
              '(Google LLC) conforme a sus propias políticas.</p>')
    es.append('<h2>5. Conservación y eliminación</h2><p>Sus datos y ajustes se guardan '
              'únicamente en su dispositivo y se eliminan al desinstalar la aplicación. Puede '
              'restablecer o eliminar su identificador de publicidad en los ajustes del '
              f'dispositivo ({adid_es}). Para solicitudes de eliminación relativas a datos de '
              f'terceros, escriba a <a href="mailto:{E(DEV["email"])}">{E(DEV["email"])}</a>.</p>')
    es.append(f'<h2>6. Privacidad de los menores</h2><p>Esta aplicación no está dirigida a '
              f'menores de {p["minAge"]} años y el desarrollador no recopila conscientemente '
              f'información personal de ellos.</p>')
    es.append('<h2>7. Cambios en esta política</h2><p>Cualquier cambio se publicará en esta '
              'página junto con la fecha de revisión actualizada.</p>')
    es.append(f'<h2>8. Contacto</h2><p>{E(dev_en)} ({E(dev_ko)}) · {E(store_es)} '
              f'(<code>{E(app["package"])}</code>) · '
              f'<a href="mailto:{E(DEV["email"])}">{E(DEV["email"])}</a></p>')

    # An app may supply its own numbered sections instead of the shared boilerplate.
    # The intro paragraph is kept either way — it carries the app, package and developer
    # names that a store review checks for. Bodies are raw HTML, like the landing prose.
    if p.get('sections'):
        ko, en, ja, es = ko[:1], en[:1], ja[:1], es[:1]
        for n, sec in enumerate(p['sections'], 1):
            mail = f'<a href="mailto:{E(DEV["email"])}">{E(DEV["email"])}</a>'
            for code, bucket in (('ko', ko), ('en', en), ('ja', ja), ('es', es)):
                part = sec.get(code) or sec['en']
                bucket.append(f'<h2>{n}. {E(part["title"])}</h2>'
                              + part['body'].replace('{email}', mail))

    depth = 2 if lang == 'en' else 3
    hrefs = rel_hrefs(app, lang, 'privacy')
    base, slug = SITE['baseUrl'], app['slug']
    alternates = ''.join(
        f'\n<link rel="alternate" hreflang="{c}" href="{base}/{slug}/privacy/{lang_dir(c)}">'
        for c in privacy_langs_of(app))

    name_ja = app.get('nameJa') or app['name']
    if lang == 'ko':
        eyebrow, heading, sections = '개인정보처리방침', app['nameKo'], ko
        title = f'{app["nameKo"]} 개인정보처리방침'
        desc = f'{app["nameKo"]}({app["package"]}) 개인정보처리방침.'
    elif lang == 'ja':
        eyebrow, heading, sections = 'プライバシーポリシー', name_ja, ja
        title = f'{name_ja} プライバシーポリシー'
        desc = f'{name_ja}（{app["package"]}）のプライバシーポリシー。'
    elif lang == 'es':
        name_es = app.get('nameEs') or app['name']
        eyebrow, heading, sections = 'Política de privacidad', name_es, es
        title = f'{name_es} — Política de privacidad'
        desc = f'Política de privacidad de {name_es} ({app["package"]}).'
    else:
        eyebrow, heading, sections = 'Privacy policy', app['name'], en
        title = f'{app["name"]} — Privacy policy'
        pair = (app['name'] if app['nameKo'] == app['name']
                else f'{app["name"]} ({app["nameKo"]})')
        desc = f'Privacy policy for {pair}, {app["package"]}.'

    body = f"""<div class="wrap narrow">
{masthead(depth, E(app['name']), langnav(lang, hrefs), lang)}
<section class="policy">
  <p class="eyebrow">{E(eyebrow)}</p>
  <h1>{E(heading)}</h1>
  {idblock}
  {''.join(sections)}
</section>
{footer(depth, app, lang)}
</div>"""
    return page(title, body, depth, '🔒', desc, lang=lang, head_extra=alternates)


# ── landing page ──────────────────────────────────────────────────────────────


# ── per-app theme ─────────────────────────────────────────────────────────────
#
# An app may carry its own colours (`theme.light` / `theme.dark` in apps.json — CSS
# custom properties). They are emitted in the page head with `html:root`, one notch
# more specific than site.css's `:root`, so they win although site.css loads after.
# The page's wrapper also gets `themed`, which switches on the rules below — they only
# read variables, so every themed app looks like itself. Apps without a theme are
# untouched. (VelozPad first, 2026-11-29: brass like the app, blue like its icon.)

THEMED_CSS = """
html:root body{overflow-x:clip}
.themed .eyebrow{color:var(--accent)}
:lang(ko) .themed .eyebrow,:lang(ja) .themed .eyebrow{letter-spacing:.04em;font-family:inherit;font-size:.8rem;font-weight:600}
:lang(ko) .themed .caption,:lang(ja) .themed .caption{letter-spacing:.02em;font-family:inherit;font-size:.8rem}
.themed .markword path{stroke:var(--accent-mark)}
.themed .langnav a.on{background:var(--ink);color:var(--sheet)}
.themed .shot,.themed .card,.themed .grid{border:1px solid var(--line);border-radius:var(--radius);
  box-shadow:var(--shadow-soft)}
.themed .shot{padding:10px}
.themed .shot img{border-radius:calc(var(--radius) - 8px)}
.themed .grid{background:var(--line-soft);overflow:hidden}
.themed .btn-dark{background:var(--ink);color:var(--sheet)}
.themed .btn-soon{border-color:var(--line-strong)}
.themed .cta-card{background:var(--sheet)}
.themed .cta-n{background:var(--accent);color:var(--accent-ink)}
.themed .cta-arrow{background:var(--accent-soft);border-color:transparent;color:var(--accent);box-shadow:none}
.themed .cta-alt a{color:var(--ink)}
.themed .cell::before{content:"";display:block;width:28px;height:6px;border-radius:3px;
  background:var(--k1);margin-bottom:14px}
.themed .cell:nth-child(3n+2)::before{background:var(--k2)}
.themed .cell:nth-child(3n)::before{background:var(--k3)}
.themed .tick{color:var(--k3)}
.themed .year{color:var(--accent)}
@media (max-width:480px){.themed .masthead .meta{display:none}}
"""


def theme_head(app):
    t = app.get('theme')
    if not t:
        return ''
    def decl(d):
        return ';'.join(f'{k}:{v}' for k, v in d.items())
    css = f'html:root{{{decl(t["light"])}}}'
    if t.get('dark'):
        css += (f'@media (prefers-color-scheme:dark){{html:root:not([data-theme="light"]){{{decl(t["dark"])}}}}}'
                f'html:root[data-theme="dark"]{{{decl(t["dark"])}}}')
    # Per-language overrides — `html:root:lang(ko)` beats the `html:root` above.
    for code, d in t.get('lang', {}).items():
        css += f'html:root:lang({code}){{{decl(d)}}}'
    # Web fonts for machines without the Apple fonts named first in the stacks
    # (VelozPad, 2026-12-02). Only the small stylesheets load everywhere; a font file
    # is fetched only when an earlier family lacks a character — never on a Mac.
    links = ''.join(f'\n<link rel="stylesheet" href="{html.escape(u)}">' for u in t.get('fonts', []))
    return f'{links}\n<style>{css}{THEMED_CSS}</style>'


def landing_page(app, lang):
    """Render one locale of an app's landing page.

    English lives at /<slug>/ and Korean at /<slug>/ko/, so the Korean page sits one
    level deeper — every relative path below is derived from `depth` rather than
    hard-coded, which is the thing that breaks when a locale is added carelessly.
    """
    L = app['landing']
    if L.get('layout') == 'showcase':
        return showcase_page(app, lang)
    if L.get('layout') == 'studio':
        return studio_page(app, lang)
    if L.get('layout') == 'reel':
        return reel_page(app, lang)
    if L.get('layout') == 'deck':
        return deck_page(app, lang)
    T = L[lang]
    depth = 1 if lang == 'en' else 2
    up = '../' * (depth - 1)          # from this page back to the app's own directory
    base = SITE['baseUrl']
    slug = app['slug']

    # Two parts put the underlined word last: ["Your phone as a", "macro pad"].
    # Three parts let it sit mid-sentence: ["A", "macro pad", " that changes with …"]
    # — the third part is written with its own leading space.
    head, mark, *rest = T['headline']
    tail = rest[0] if rest else ''
    shots = L.get('shots', [])

    # The headline's second half normally carries a hand-drawn accent underline.
    # An app can opt out with "markHeadline": false — the words stay, the stroke
    # goes. (Color Express: the screenshots below are already full of colour.)
    underline = ('<svg viewBox="0 0 340 24" preserveAspectRatio="none" aria-hidden="true"><path d="M4 16 '
                 'C58 6, 96 20, 150 12 C204 4, 246 18, 336 9"/></svg>'
                 if app.get('markHeadline', True) else '')

    # Optional demo video (VelozPad, owner 2026-12-01): one silent clip with burned-in English
    # subtitles, played inline under the hero. The file also stands alone at its own URL.
    demo = L.get('demo')
    if demo:
        dtitle, dcap = demo[lang]
        demo_section = (
            f'<section>\n  <h2>{E(dtitle)}</h2>\n'
            f'  <figure class="shot"><video src="{E(up + demo["src"])}" poster="{E(up + demo["poster"])}" '
            f'autoplay muted loop playsinline controls preload="metadata" '
            f'style="width:100%;display:block;border-radius:8px" aria-label="{E(dtitle)}"></video>'
            f'<figcaption class="caption">{E(dcap)}</figcaption></figure>\n</section>\n')
    else:
        demo_section = ''

    def shot(i):
        if i >= len(shots):
            return ''
        s = shots[i]
        alt, cap = s[lang]
        # `src` is either one image shared by every locale, or a map of locale to
        # image for an app whose screenshots are full of translated text.
        src = s['src'][lang] if isinstance(s['src'], dict) else s['src']
        return (f'<figure class="shot"><img src="{E(up + src)}" alt="{E(alt)}" loading="lazy">'
                f'<figcaption class="caption">{E(cap)}</figcaption></figure>')

    left = ''.join(f'<li><span class="cross">—</span><span class="gone">{E(x)}</span></li>'
                   for x in T.get('leftOut', []))
    def soon(parts):
        return (f'<span class="soon">{E(FEATURE_SOON_LABELS[lang])}</span>'
                if parts and parts[-1] == 'soon' else '')

    keep = ''.join(
        f'<li><span class="tick">+</span><span>{E(x[0])}{soon(x[1:])}</span></li>'
        for x in ([x] if isinstance(x, str) else x for x in T.get('remains', [])))
    cells = ''.join(f'<div class="cell"><h3>{E(it[0])}{soon(it[2:])}</h3><p>{E(it[1])}</p></div>'
                    for it in T['features']['items'])
    sw = ''.join(f'<span class="sw" style="background:{c}" data-hex="{c}"></span>'
                 for c in L.get('palette', []))
    # "idea" (left out / kept) and "story" (origin + timeline) are optional — VelozPad dropped
    # both for a feature-first page (owner, 2026-12-03). Other apps keep them unchanged.
    story_t = T.get('story') or {}
    paras = ''.join(f'<p>{t}</p>' for t in story_t.get('paragraphs', []))
    rules = ''.join(f'<div class="rule"><span class="year">{E(y)}</span><span>{E(t)}</span></div>'
                    for y, t in story_t.get('timeline', []))

    palette_section = ''
    if sw:
        ps = T['paletteSection']
        palette_section = f"""<section>
  <p class="eyebrow">{E(ps['eyebrow'])}</p>
  <h2>{E(ps['title'])}</h2>
  <p class="lede" style="margin-top:14px">{ps['lede']}</p>
  <div class="swatches">{sw}</div>
  {shot(1)}
</section>"""

    # Apps without a palette have no home for shot(1); give it to the features section.
    # Shots beyond the third (index 3 onward) follow in the features section, in order —
    # an app with three shots or fewer renders exactly as before.
    feature_shot = ('' if sw else shot(1)) + ''.join(shot(i) for i in range(3, len(shots)))

    sibling = (f'<p class="lede" style="margin-top:18px">{story_t["sibling"]}</p>'
               if story_t.get('sibling') else '')

    privacy_href = f'{up}privacy/'
    privacy_lede = T['privacySection']['lede'].replace(
        '{privacy}', f'<a href="{privacy_href}">{E(T["privacyLinkText"])}</a>')

    # Cross-locale links, plus hreflang so search engines pair the two pages.
    hrefs = rel_hrefs(app, lang)
    alternates = ''.join(
        f'\n<link rel="alternate" hreflang="{c}" href="{base}/{slug}/{lang_dir(c)}">'
        for c in langs_of(app))

    feat, priv, close = T['features'], T['privacySection'], T['close']

    idea_section = ''
    if T.get('idea'):
        idea = T['idea']
        idea_section = f"""<section>
  <p class="eyebrow">{E(idea['eyebrow'])}</p>
  <h2>{E(idea['title'])}</h2>
  <p class="lede" style="margin-top:14px">{idea['lede']}</p>
  <div class="two">
    <div class="card"><h3>{E(T['leftOutTitle'])}</h3><ul class="list">{left}</ul></div>
    <div class="card"><h3>{E(T['remainsTitle'])}</h3><ul class="list">{keep}</ul></div>
  </div>
</section>"""

    story_section = ''
    if story_t:
        story_section = f"""<section>
  <p class="eyebrow">{E(story_t['eyebrow'])}</p>
  <h2>{E(story_t['title'])}</h2>
  <div class="story">
    <div>{paras}</div>
    <div>{rules}</div>
  </div>
  {sibling}
</section>
"""

    # An app with a desktop agent centres its install steps; its headline follows so the
    # two line up (VelozPad, owner's call 2026-11-29). Other apps keep the left-aligned hero.
    hero_cls = 'hero hero-center' if has_agent(app) else 'hero'
    # Same app: the install steps sit BELOW the product image (owner, 2026-11-29) —
    # see what it does first, then how to set it up. Others keep buttons above the image.
    hero_body = (f'{hero_cta(app, lang)}\n  {shot(0)}' if has_agent(app)
                 else f'{store_buttons(app, lang)}\n  {shot(0)}')
    wrap_cls = 'wrap themed' if app.get('theme') else 'wrap'
    body = f"""<div class="{wrap_cls}">
{masthead(depth, T.get('meta', ''), langnav(lang, hrefs), lang)}

<section class="{hero_cls}">
  <h1>{E(head)}
    <span class="markword">{E(mark)}{underline}</span>{E(tail)}.
  </h1>
  <p class="lede">{T['lede']}</p>
  {hero_body}
</section>
{demo_section}
{idea_section}

<section>
  <p class="eyebrow">{E(feat['eyebrow'])}</p>
  <h2>{E(feat['title'])}</h2>
  <div class="grid">{cells}</div>{feature_shot}
</section>

{palette_section}

{story_section}
<section>
  <p class="eyebrow">{E(priv['eyebrow'])}</p>
  <h2>{E(priv['title'])}</h2>
  <p class="lede" style="margin-top:14px">{privacy_lede}</p>
</section>

<section{' id="start"' if has_agent(app) else ''}>
  <h2>{E(close['title'])}</h2>
  <p class="lede" style="margin-top:12px">{close['lede']}</p>
  {setup_cards(app, lang) if has_agent(app) else store_buttons(app, lang)}
  {shot(2)}
</section>

{footer(depth, app, lang)}
</div>"""

    summary = {'ko': app.get('summaryKo'), 'ja': app.get('summaryJa'),
               'es': app.get('summaryEs')}.get(lang) or app['summary']
    return page(app['name'], body, depth, app.get('icon', '🎨'), summary,
                lang=lang, head_extra=alternates + theme_head(app))


# ── landing — "layout": "deck" (VelozPad, 2026-12-03) ─────────────────────────
#
# Owner (12-03): "pockit 을 따라 하지 말고 VelozPad 답게". The page is built from the
# product's own parts — white boards like the app's pad, keycaps for every choice, and
# the real app screens. Its face is the switcher: press an app on the "PC" row and the
# phone below changes to that app's pad, the one thing VelozPad does that others don't.
# Pure CSS (radio buttons), no script. Nothing here borrows the showcase rows, the
# studio chips or the reel steps. The CSS is inline on these pages only, so site.css
# and every other app's page stay byte-for-byte the same.

DECK_SCREENS = ('hero', 'photo', 'browser', 'knob')   # app-<screen>_<lang>.jpg, in apps[] order
DECK_GLYPHS = ('⌘', 'Aa', '↗', '{ }', '▶', '1·2')       # keys.items[] order

_DECK_VARS_DARK = ('--ground:#0F1522;--ground-top:#121A2B;--sheet:#182033;--ink:#E7ECF6;--muted:#A3AEC4;'
                   '--soft:#8D99B0;--line:#2A3550;--line-soft:#2A3550;--accent:#E8B45A;--mark:rgba(232,163,23,.42);'
                   '--btn:#4F82F0;--btn-ink:#FFFFFF;--cap-b:#22304F;--cap-b-line:#34467A;--cap-b-ink:#BFD0FF;'
                   '--cap-a:#4A3812;--cap-a-line:#7A5C1C;--cap-a-ink:#FCE7B8;--cap-g:#173A2E;--cap-g-line:#25624A;'
                   '--cap-g-ink:#A8E6C9;--cap-base:#0A0F1A;--deck-shadow:0 18px 40px rgba(0,0,0,.45);'
                   '--frame:#05080F;--link:#E8B45A')

DECK_CSS = """
html:root{--ground:#E8EFFC;--ground-top:#EEF4FF;--sheet:#FFFFFF;--ink:#16233D;--muted:#4A5873;--soft:#5F6B7E;
  --line:#DCE4F2;--line-soft:#DCE4F2;--accent:#6E4E19;--mark:rgba(232,163,23,.38);--btn:#2559C9;--btn-ink:#FFFFFF;
  --cap-b:#E4EBFA;--cap-b-line:#C9D7F4;--cap-b-ink:#1E4BB0;--cap-a:#FDF1D6;--cap-a-line:#F5DDA6;--cap-a-ink:#3A2A06;
  --cap-g:#E0F2EA;--cap-g-line:#B6E0CD;--cap-g-ink:#17694A;--cap-base:#C3CEE2;
  --deck-shadow:0 18px 40px rgba(30,60,140,.10);--frame:#16233D;--link:#B57A06}
@media (prefers-color-scheme:dark){html:root:not([data-theme="light"]){%DARK%}}
html:root[data-theme="dark"]{%DARK%}
html:root body{background:linear-gradient(180deg,var(--ground-top) 0,var(--ground) 720px) no-repeat,var(--ground)}
.deckpage section{border-top:0;padding:64px 0}
.deckpage h2{text-align:center;font-size:clamp(1.55rem,3.2vw,2.15rem)}
.deckpage .lede{margin:14px auto 0;text-align:center;color:var(--muted);text-wrap:pretty}
.deckpage h1,.deckpage h2,.deckpage h3,.deckpage .lede{word-break:keep-all;overflow-wrap:break-word}
.deckpage .langnav{border:0;background:none;overflow:visible;gap:6px}
.deckpage .langnav a{background:var(--sheet);border:1px solid var(--line);border-bottom:3px solid var(--cap-base);
  border-radius:10px;color:var(--ink);font-weight:600;padding:3px 10px}
.deckpage .langnav a+a{border-left:1px solid var(--line)}
.deckpage .langnav a.on{background:var(--cap-a);border-color:var(--cap-a-line);color:var(--cap-a-ink);
  border-bottom-width:1px;transform:translateY(2px)}
.deckpage .masthead .meta{color:var(--soft)}
.deckpage .masthead a.home{border-bottom:3px solid var(--cap-base);border-radius:10px;padding:3px 12px 3px 10px}
.deckpage .masthead a.home svg{color:var(--btn)}
.deck{background:var(--sheet);border:1px solid var(--line);border-radius:28px;box-shadow:var(--deck-shadow);
  padding:28px;margin-top:34px}
.d-hero{text-align:center;padding-top:60px!important;padding-bottom:30px!important}
.d-hero h1{font-size:clamp(2.2rem,5.4vw,3.7rem);line-height:1.1;margin:0 auto 20px;max-width:18ch}
.d-hero .mk{background:linear-gradient(transparent 64%,var(--mark) 64%,var(--mark) 90%,transparent 90%);
  padding:0 .08em;border-radius:4px}
.deckpage .btn-dark{background:var(--btn);color:var(--btn-ink)}
.deckpage .hero-cta.solo .btn{height:56px;border-radius:16px;box-shadow:0 8px 20px rgba(37,89,201,.25)}
.hero-get{display:flex;flex-wrap:wrap;justify-content:center;align-items:stretch;gap:14px;margin:30px auto 0;max-width:860px}
.hg-col{flex:1 1 300px;max-width:400px;display:flex;flex-direction:column;align-items:center;gap:12px;
  padding:18px 18px 20px;background:var(--sheet);border:1px solid var(--line);border-radius:20px;box-shadow:var(--deck-shadow)}
.hg-label{margin:0;font-size:.86rem;font-weight:700;color:var(--soft)}
.hg-btns{display:flex;flex-wrap:wrap;justify-content:center;gap:10px;width:100%}
.hg-btns .btn{flex:1 1 140px;justify-content:center;height:52px;padding:0 14px;border-radius:14px;font-weight:700;white-space:nowrap}
.hg-btns .btn svg{width:20px;height:20px;flex:none}
.hg-btns .btn-dark{box-shadow:0 8px 20px rgba(37,89,201,.25)}
.hg-plus{align-self:center;font-size:1.6rem;font-weight:800;color:var(--soft);line-height:1}
.hg-note{flex:0 0 100%;margin:4px 0 0;text-align:center;font-size:.9rem;color:var(--muted)}
.hg-note a{color:var(--link);font-weight:600;white-space:nowrap}
:lang(ko) .hg-note{word-break:keep-all}
.deckpage .setup .cta .btn{height:48px;border-radius:10px}
.deckpage .setup .cta .btn-primary{background:var(--btn);color:var(--btn-ink)}
/* Phone width: stack with grid, not a column flexbox — inside a column flexbox Chrome
   sized the agent panel for its two buttons wrapped onto two lines, leaving ~60px empty
   under them (2026-12-13). */
@media (max-width:700px){.hero-get{display:grid;grid-template-columns:minmax(0,1fr)}.hg-col{max-width:none}.hg-plus{justify-self:center}}
/* the switcher */
.d-switch{padding-top:20px!important}
.d-sw{position:relative;max-width:1040px;margin-left:auto;margin-right:auto}
.d-sw input{position:absolute;opacity:0;pointer-events:none}
.sw-label{display:block;text-align:center;font-size:.86rem;font-weight:700;color:var(--soft);margin-bottom:12px}
.caps{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
.cap{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1px;min-height:70px;
  padding:10px 12px;border-radius:18px;background:var(--cap-b);border:1px solid var(--cap-b-line);
  border-bottom:4px solid var(--cap-base);cursor:pointer;font-weight:700;color:var(--ink);text-align:center;
  line-height:1.3;transition:transform .12s ease,background .12s ease,border-color .12s ease;user-select:none}
.cap small{font-weight:500;font-size:.76rem;color:var(--soft)}
.cap:hover{border-color:var(--cap-a-line)}
.sw-arrow{display:flex;flex-direction:column;align-items:center;gap:2px;margin:16px 0 14px;color:var(--soft);
  font-size:.86rem;font-weight:700}
.sw-arrow svg{width:22px;height:22px;stroke:var(--link);fill:none;stroke-width:2.4;stroke-linecap:round;stroke-linejoin:round}
.d-phone{position:relative;max-width:880px;margin:0 auto;border:10px solid var(--frame);border-radius:44px;
  overflow:hidden;background:#DDE8FB}
.d-phone img{display:block;width:100%;height:auto;opacity:0;transition:opacity .2s ease}
.d-phone img+img{position:absolute;inset:0}
/* keys */
.keys{display:grid;grid-template-columns:minmax(0,1fr) 240px;gap:30px;align-items:center}
.kgrid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
.kcap{border-radius:18px;padding:18px 14px 16px;text-align:center;border:1px solid var(--cap-b-line);
  border-bottom:4px solid var(--cap-base);background:var(--cap-b)}
.kcap .ico{display:flex;align-items:center;justify-content:center;width:52px;height:52px;margin:0 auto 10px;
  border-radius:50%;background:var(--sheet);font-weight:800;font-size:1.15rem;color:var(--cap-b-ink);
  font-family:var(--display)}
.kcap.k2{background:var(--cap-a);border-color:var(--cap-a-line)}
.kcap.k2 .ico{color:#B57A06}
.kcap.k3{background:var(--cap-g);border-color:var(--cap-g-line)}
.kcap.k3 .ico{color:var(--cap-g-ink)}
.kcap h3{font-size:1rem}
.kcap p{font-size:.86rem;color:var(--muted);margin-top:4px;line-height:1.45;word-break:keep-all;overflow-wrap:break-word}
.knob{margin:0;text-align:center}
.knob img{display:block;width:100%;max-width:230px;height:auto;margin:0 auto;border-radius:18px}
.knob h3{margin-top:10px;font-size:1.05rem}
.knob p{font-size:.88rem;color:var(--muted);margin-top:4px;line-height:1.5;word-break:keep-all;overflow-wrap:break-word}
.extras{display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:8px;margin-top:22px}
.extras .more{font-size:.86rem;font-weight:700;color:var(--soft);margin-right:4px}
.pill{display:inline-flex;align-items:center;gap:7px;background:var(--sheet);border:1px solid var(--line);
  border-radius:999px;padding:6px 14px;font-size:.88rem;font-weight:600;color:var(--ink)}
.pill svg{width:15px;height:15px;flex:none;stroke:var(--link);fill:none;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}
/* presets */
.pre{max-width:760px;margin-left:auto;margin-right:auto;padding:0;overflow:hidden}
.pre{position:relative}
.pre img{display:block;width:100%;height:auto}
.pre::after{content:"";position:absolute;left:0;right:0;bottom:0;height:22%;background:linear-gradient(rgba(255,255,255,0),var(--sheet));pointer-events:none}
/* demo */
.laptop{max-width:880px;margin:34px auto 0}
.laptop .lid{border:14px solid var(--frame);border-bottom-width:18px;border-radius:22px 22px 6px 6px;
  overflow:hidden;background:#000;box-shadow:var(--deck-shadow)}
.laptop video{display:block;width:100%;aspect-ratio:16/9}
.laptop .base{height:12px;margin:0 -5%;border-radius:0 0 14px 14px;background:var(--cap-base)}
.laptop figcaption{text-align:center;color:var(--soft);font-size:.86rem;margin-top:14px}
/* the wire */
.wire{display:flex;align-items:center;justify-content:center;list-style:none;padding:0;margin:34px 0 0}
.wire li{display:flex}
.wire .dash{flex:0 1 56px;min-width:22px;border-top:2px dashed var(--cap-base);margin:0 6px}
.wire .pill{padding:10px 18px;font-size:.95rem;box-shadow:var(--deck-shadow)}
.safe{list-style:none;padding:0;margin:26px auto 0;max-width:640px;display:grid;gap:8px}
.safe li{display:flex;gap:10px;align-items:flex-start;color:var(--muted);font-size:.94rem;line-height:1.5;word-break:keep-all;overflow-wrap:break-word}
.safe svg{width:17px;height:17px;flex:none;margin-top:3px;stroke:var(--cap-g-ink);fill:none;stroke-width:2.2;
  stroke-linecap:round;stroke-linejoin:round}
/* install + privacy */
.deckpage .setup .card{border-radius:28px;border-color:var(--line);box-shadow:var(--deck-shadow);padding:28px}
.deckpage .setup .step{display:inline-block;align-self:flex-start;background:var(--cap-a);border:1px solid var(--cap-a-line);
  border-bottom-width:3px;border-radius:9px;padding:1px 10px;color:var(--cap-a-ink);letter-spacing:.02em}
.d-privacy .lede{max-width:64ch;font-size:1rem}
.d-privacy .lede a{color:var(--ink)}
.deckpage footer{border-top:1px solid var(--line)}
@media (max-width:860px){
  .keys{grid-template-columns:1fr}
  .kgrid{grid-template-columns:repeat(2,minmax(0,1fr))}
}
@media (max-width:640px){
  .caps{grid-template-columns:repeat(2,minmax(0,1fr))}
  .wire{flex-direction:column}
  .wire .dash{flex:none;height:18px;min-width:0;border-top:0;border-left:2px dashed var(--cap-base);margin:4px 0}
}
@media (max-width:520px){
  .deckpage section{padding:44px 0}
  .deck{padding:16px;border-radius:22px}
  .d-phone{border-width:6px;border-radius:24px}
  .kcap{padding:14px 10px 12px}
  .kcap .ico{width:44px;height:44px}
  .knob img{max-width:170px}
  .laptop .lid{border-width:8px;border-bottom-width:10px;border-radius:14px 14px 4px 4px}
  .deckpage .setup .card{padding:20px}
}
@media (prefers-reduced-motion:reduce){.d-phone img,.cap{transition:none}}
""".replace('%DARK%', _DECK_VARS_DARK)


def _deck_switch_css(n):
    """Per-choice rules for the switcher: the pressed cap and its screen."""
    out = []
    for i in range(n):
        out.append(f'#sw-{i}:checked~.sw-row label[for=sw-{i}]{{background:var(--cap-a);border-color:var(--cap-a-line);'
                   f'border-bottom-width:2px;transform:translateY(2px);color:var(--cap-a-ink)}}'
                   f'#sw-{i}:focus-visible~.sw-row label[for=sw-{i}]{{outline:2px solid var(--btn);outline-offset:3px}}'
                   f'#sw-{i}:checked~.d-phone .s{i}{{opacity:1}}')
    return ''.join(out)


LAZY = ' loading="lazy"'
_ICON_LINK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/></svg>'
_ICON_LOCK = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>'
_ICON_DOWN = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v15M6 13l6 6 6-6"/></svg>'


def deck_page(app, lang):
    """Landing page for apps with `"layout": "deck"` (VelozPad, 2026-12-03). See DECK_CSS."""
    L = app['landing']
    T = L[lang]
    depth = 1 if lang == 'en' else 2
    up = '../' * (depth - 1)
    base, slug = SITE['baseUrl'], app['slug']
    A = f'{up}assets/'

    head, mark, *rest = T['headline']
    tail = rest[0] if rest else ''

    sw = T['switcher']
    radios = ''.join(f'<input type="radio" name="sw" id="sw-{i}"{" checked" if i == 0 else ""}>'
                     for i in range(len(sw['apps'])))
    caps = ''.join(f'<label class="cap" for="sw-{i}">{E(n)}<small>{E(app_name)}</small></label>'
                   for i, (n, app_name) in enumerate(sw['apps']))
    screens = ''.join(f'<img class="s{i}" src="{A}app-{DECK_SCREENS[i]}_{lang}.jpg" '
                      f'alt="{E(sw["alt"].replace("{app}", app_name))}" width="1760" height="810"{"" if i == 0 else LAZY}>'
                      for i, (_, app_name) in enumerate(sw['apps']))

    demo = L.get('demo')
    demo_section = ''
    if demo:
        dtitle, dcap = demo[lang]
        demo_section = (f'<section class="d-demo">\n  <h2>{E(dtitle)}</h2>\n'
                        f'  <figure class="laptop"><div class="lid"><video src="{E(up + demo["src"])}" '
                        f'poster="{E(up + demo["poster"])}" autoplay muted loop playsinline controls preload="metadata" '
                        f'aria-label="{E(dtitle)}"></video></div><div class="base"></div>'
                        f'<figcaption>{E(dcap)}</figcaption></figure>\n</section>\n')

    K = T['keys']
    kcaps = ''.join(f'<div class="kcap k{i % 3 + 1}"><span class="ico" aria-hidden="true">{E(DECK_GLYPHS[i])}</span>'
                    f'<h3>{E(n)}</h3><p>{E(d)}</p></div>' for i, (n, d) in enumerate(K['items']))
    extras = ''.join(f'<span class="pill">{E(x)}</span>' for x in K['extras'])

    P, W = T['presets'], T['wire']
    wire = '<li class="dash" aria-hidden="true"></li>'.join(
        f'<li><span class="pill">{_ICON_LINK}{E(s)}</span></li>' for s in W['steps'])
    safe = ''.join(f'<li>{_ICON_LOCK}<span>{E(s)}</span></li>' for s in W['safety'])

    priv, close = T['privacySection'], T['close']
    privacy_lede = priv['lede'].replace('{privacy}', f'<a href="{up}privacy/">{E(T["privacyLinkText"])}</a>')

    hrefs = rel_hrefs(app, lang)
    alternates = ''.join(f'\n<link rel="alternate" hreflang="{c}" href="{base}/{slug}/{lang_dir(c)}">'
                         for c in langs_of(app))

    body = f"""<div class="wrap themed deckpage">
{masthead(depth, T.get('meta', ''), langnav(lang, hrefs), lang)}

<section class="d-hero">
  <h1>{E(head)} <span class="mk">{E(mark)}</span>{E(tail)}</h1>
  <p class="lede">{T['lede']}</p>
  {hero_cta(app, lang)}
</section>

<section class="d-switch">
  <h2>{E(sw['title'])}</h2>
  <p class="lede">{E(sw['lede'])}</p>
  <div class="deck d-sw">{radios}
    <div class="sw-row"><span class="sw-label">{E(sw['label'])}</span><div class="caps">{caps}</div></div>
    <div class="sw-arrow" aria-hidden="true">{_ICON_DOWN}<span>{E(sw['phone'])}</span></div>
    <div class="d-phone">{screens}</div>
  </div>
</section>

{demo_section}
<section class="d-keys">
  <h2>{E(K['title'])}</h2>
  <p class="lede">{E(K['lede'])}</p>
  <div class="deck keys">
    <div class="kgrid">{kcaps}</div>
    <figure class="knob"><img src="{A}app-knob-crop_{lang}.jpg" alt="{E(K['knobAlt'])}" width="560" height="647" loading="lazy">
      <figcaption><h3>{E(K['knob'][0])}</h3><p>{E(K['knob'][1])}</p></figcaption></figure>
  </div>
  <div class="extras"><span class="more">{E(K['more'])}</span>{extras}</div>
</section>

<section class="d-presets">
  <h2>{E(P['title'])}</h2>
  <p class="lede">{E(P['lede'])}</p>
  <div class="deck pre"><img src="{A}app-presets_{lang}.jpg" alt="{E(P['alt'])}" width="1280" height="880" loading="lazy"></div>
</section>

<section class="d-wire">
  <h2>{E(W['title'])}</h2>
  <ol class="wire">{wire}</ol>
  <ul class="safe">{safe}</ul>
</section>

<section id="start" class="d-start">
  <h2>{E(close['title'])}</h2>
  <p class="lede">{close['lede']}</p>
  {setup_cards(app, lang)}
</section>

<section class="d-privacy">
  <h2>{E(priv['title'])}</h2>
  <p class="lede">{privacy_lede}</p>
</section>

{footer(depth, app, lang)}
</div>"""

    summary = {'ko': app.get('summaryKo'), 'ja': app.get('summaryJa'),
               'es': app.get('summaryEs')}.get(lang) or app['summary']
    style = f'\n<style>{DECK_CSS}{_deck_switch_css(len(sw["apps"]))}</style>'
    return page(app['name'], body, depth, app.get('icon', '🎨'), summary,
                lang=lang, head_extra=alternates + theme_head(app) + style)


def showcase_page(app, lang):
    """Landing page for apps with `"layout": "showcase"` (K-Pockit, 2026-10).

    No origin story, no "left out / kept" lists, no timeline: a hero with one wide
    picture, then one row per feature (picture + benefit + points, sides alternating),
    a "who it's for" grid, a short privacy note and the store buttons again.
    Pictures are per-locale: `src` may hold `{lang}`.
    """
    L = app['landing']
    T = L[lang]
    depth = 1 if lang == 'en' else 2
    up = '../' * (depth - 1)
    base = SITE['baseUrl']
    slug = app['slug']

    def img(src, alt):
        return f'<img src="{E(up + src.replace("{lang}", lang))}" alt="{E(alt)}" loading="lazy">'

    head, mark, *rest = T['headline']
    tail = rest[0] if rest else ''
    underline = ('<svg viewBox="0 0 340 24" preserveAspectRatio="none" aria-hidden="true"><path d="M4 16 '
                 'C58 6, 96 20, 150 12 C204 4, 246 18, 336 9"/></svg>')

    rows = []
    for i, f in enumerate(T['showcase']):
        pts = ''.join(f'<li><span class="tick">+</span><span>{E(x)}</span></li>' for x in f.get('points', []))
        tag = f'<span class="tag">{E(f["tag"])}</span>' if f.get('tag') else ''
        rows.append(f"""<div class="feat{' flip' if i % 2 else ''}">
  <div class="pic">{img(f['img'], f['alt'])}</div>
  <div>{tag}<h2>{E(f['title'])}</h2><p class="lede">{E(f['text'])}</p><ul class="points">{pts}</ul></div>
</div>""")

    who = T['who']
    cards = ''.join(f'<div class="card"><span class="emoji" aria-hidden="true">{e}</span>'
                    f'<h3>{E(t)}</h3><p>{E(d)}</p></div>' for e, t, d in who['items'])

    privacy_href = f'{up}privacy/'
    priv = T['privacySection']
    privacy_lede = priv['lede'].replace(
        '{privacy}', f'<a href="{privacy_href}">{E(T["privacyLinkText"])}</a>')
    hrefs = rel_hrefs(app, lang)
    alternates = ''.join(
        f'\n<link rel="alternate" hreflang="{c}" href="{base}/{slug}/{lang_dir(c)}">'
        for c in langs_of(app))
    close = T['close']

    body = f"""<div class="wrap">
{masthead(depth, T.get('meta', ''), langnav(lang, hrefs), lang)}

<section class="hero">
  <h1>{E(head)}
    <span class="markword">{E(mark)}{underline}</span>{E(tail)}.
  </h1>
  <p class="lede">{T['lede']}</p>
  {store_buttons(app, lang)}
  <div class="heroshot">{img(L['heroImg'], T['heroAlt'])}</div>
</section>

{''.join(rows)}

<section>
  <p class="eyebrow">{E(who['eyebrow'])}</p>
  <h2>{E(who['title'])}</h2>
  <div class="who">{cards}</div>
</section>

<section>
  <p class="eyebrow">{E(priv['eyebrow'])}</p>
  <h2>{E(priv['title'])}</h2>
  <p class="lede" style="margin-top:14px">{privacy_lede}</p>
</section>

<section>
  <h2>{E(close['title'])}</h2>
  <p class="lede" style="margin-top:12px">{close['lede']}</p>
  {store_buttons(app, lang)}
</section>

{footer(depth, app, lang)}
</div>"""

    summary = {'ko': app.get('summaryKo'), 'ja': app.get('summaryJa'),
               'es': app.get('summaryEs')}.get(lang) or app['summary']
    return page(app['name'], body, depth, app.get('icon', '🎨'), summary,
                lang=lang, head_extra=alternates)


def studio_page(app, lang):
    """Landing page for apps with `"layout": "studio"` (PaintBoardPro, 2026-10).

    The owner asked for something that is NOT K-Pockit's zigzag: a centred hero over
    one big framed screen with floating feature chips, a band of numbers, a tabbed
    tour (radio inputs + CSS, no JS: tabs on the left, one stage on the right) and a
    bento grid of smaller wins. Pictures are per-locale: `img` may hold `{lang}`.
    """
    L = app['landing']
    T = L[lang]
    depth = 1 if lang == 'en' else 2
    up = '../' * (depth - 1)
    base = SITE['baseUrl']
    slug = app['slug']

    def img(src, alt, lazy=True):
        loading = ' loading="lazy"' if lazy else ''
        return f'<img src="{E(up + src.replace("{lang}", lang))}" alt="{E(alt)}"{loading}>'

    head, mark, *rest = T['headline']
    tail = rest[0] if rest else ''
    underline = ('<svg viewBox="0 0 340 24" preserveAspectRatio="none" aria-hidden="true"><path d="M4 16 '
                 'C58 6, 96 20, 150 12 C204 4, 246 18, 336 9"/></svg>')

    chips = ''.join(f'<li><span aria-hidden="true">{e}</span>{E(t)}</li>' for e, t in T['chips'])
    chips_html = f'<ul class="chips">{chips}</ul>' if chips else ''

    gal = T.get('gallery')
    gallery = ''
    if gal:
        figs = ''.join(
            f'<figure>{img(g["img"], g["alt"])}<figcaption><b>{E(g["title"])}</b>'
            + ''.join(f'<span>{E(x)}</span>' for x in g['tools']) + '</figcaption></figure>'
            for g in gal['items'])
        gallery = f"""<section>
  <p class="eyebrow">{E(gal['eyebrow'])}</p>
  <h2>{E(gal['title'])}</h2>
  <p class="lede center">{E(gal['lede'])}</p>
  <div class="gallery">{figs}</div>
</section>"""
    nums = ''.join(f'<div><b>{E(n)}</b><span>{E(t)}</span></div>' for n, t in T['numbers'])

    tour = T['tour']
    radios, tabs, panels = [], [], []
    for i, f in enumerate(tour['items']):
        radios.append(f'<input type="radio" name="tour" id="tour{i}"{" checked" if i == 0 else ""}>')
        tabs.append(f'<label for="tour{i}"><span class="n">0{i + 1}</span>'
                    f'<span><b>{E(f["tab"])}</b><small>{E(f["hint"])}</small></span></label>')
        pts = ''.join(f'<li>{E(x)}</li>' for x in f.get('points', []))
        panels.append(f'<div class="panel p{i}">{img(f["img"], f["alt"])}'
                      f'<div class="say"><h3>{E(f["title"])}</h3><p>{E(f["text"])}</p>'
                      f'<ul>{pts}</ul></div></div>')

    bento = T['bento']
    wide_cls = ' class="tile2"'
    tiles = ''.join(f'<div{wide_cls if wide else ""}><span class="emoji" aria-hidden="true">{e}</span>'
                    f'<h3>{E(t)}</h3><p>{E(d)}</p></div>' for e, t, d, wide in bento['items'])

    privacy_href = f'{up}privacy/'
    priv = T['privacySection']
    privacy_lede = priv['lede'].replace(
        '{privacy}', f'<a href="{privacy_href}">{E(T["privacyLinkText"])}</a>')
    hrefs = rel_hrefs(app, lang)
    alternates = ''.join(
        f'\n<link rel="alternate" hreflang="{c}" href="{base}/{slug}/{lang_dir(c)}">'
        for c in langs_of(app))
    close = T['close']

    body = f"""<div class="wrap studio">
{masthead(depth, T.get('meta', ''), langnav(lang, hrefs), lang)}

<section class="hero">
  <h1>{E(head)}
    <span class="markword">{E(mark)}{underline}</span>{E(tail)}.
  </h1>
  <p class="lede">{T['lede']}</p>
  {store_buttons(app, lang)}
  <div class="stagewrap">
    <div class="frame">{img(L['heroImg'], T['heroAlt'], lazy=False)}</div>
    {chips_html}
  </div>
</section>

<section>
  <div class="numbers">{nums}</div>
</section>

{gallery}

<section>
  <p class="eyebrow">{E(tour['eyebrow'])}</p>
  <h2>{E(tour['title'])}</h2>
  <div class="tour">
    {''.join(radios)}
    <div class="tabs">{''.join(tabs)}</div>
    <div class="stage">{''.join(panels)}</div>
  </div>
</section>

<section>
  <p class="eyebrow">{E(bento['eyebrow'])}</p>
  <h2>{E(bento['title'])}</h2>
  <div class="bento">{tiles}</div>
</section>

<section>
  <p class="eyebrow">{E(priv['eyebrow'])}</p>
  <h2>{E(priv['title'])}</h2>
  <p class="lede" style="margin-top:14px">{privacy_lede}</p>
</section>

<section>
  <h2>{E(close['title'])}</h2>
  <p class="lede" style="margin-top:12px">{close['lede']}</p>
  {store_buttons(app, lang)}
</section>

{footer(depth, app, lang)}
</div>"""

    summary = {'ko': app.get('summaryKo'), 'ja': app.get('summaryJa'),
               'es': app.get('summaryEs')}.get(lang) or app['summary']
    return page(app['name'], body, depth, app.get('icon', '🎨'), summary,
                lang=lang, head_extra=alternates)


def reel_page(app, lang):
    """Landing page for apps with `"layout": "reel"` (bshort, 2026-10).

    The owner asked for more pictures and a page that is neither K-Pockit's zigzag
    nor PaintBoardPro's studio. bshort makes videos, so the page plays them: a split
    hero with three phones looping real template previews, three numbered steps on
    real screens, a wall of looks grouped by mood, then dark spotlight cards that each
    carry a video or app screens. No origin story, no timeline, no left-out lists.
    Media paths may hold `{lang}`. Videos are muted, looped and inline so phones
    autoplay them; each has a poster so the page reads before anything plays.
    """
    L = app['landing']
    T = L[lang]
    depth = 1 if lang == 'en' else 2
    up = '../' * (depth - 1)
    base = SITE['baseUrl']
    slug = app['slug']

    def src(path):
        return E(up + path.replace('{lang}', lang))

    def video(path, alt):
        poster = path.rsplit('.', 1)[0] + '.jpg'
        return (f'<video src="{src(path)}" poster="{src(poster)}" autoplay muted loop playsinline '
                f'preload="metadata" aria-label="{E(alt)}"></video>')

    def img(path, alt, cls=''):
        c = f' class="{cls}"' if cls else ''
        return f'<img{c} src="{src(path)}" alt="{E(alt)}" loading="lazy">'

    def media(m):
        """One spotlight/step picture: {"video": …} | {"screen": …} | {"wide": …} | {"wideVideo": …}."""
        if 'video' in m:
            return f'<div class="phone">{video(m["video"], m["alt"])}</div>'
        if 'screen' in m:
            return f'<div class="screen">{img(m["screen"], m["alt"])}</div>'
        if 'wideVideo' in m:
            poster = m['wideVideo'].rsplit('.', 1)[0] + '.jpg'
            return (f'<video class="wideshot" src="{src(m["wideVideo"])}" poster="{src(poster)}" autoplay muted '
                    f'loop playsinline preload="metadata" aria-label="{E(m["alt"])}"></video>')
        return img(m['wide'], m['alt'], 'wideshot')

    head, mark, *rest = T['headline']
    tail = rest[0] if rest else ''
    underline = ('<svg viewBox="0 0 340 24" preserveAspectRatio="none" aria-hidden="true"><path d="M4 16 '
                 'C58 6, 96 20, 150 12 C204 4, 246 18, 336 9"/></svg>')

    facts = ''.join(f'<li>{E(x)}</li>' for x in T['facts'])
    phones = ''.join(f'<div class="phone">{video(v, a)}</div>' for v, a in zip(L['heroVideos'], T['heroAlts']))

    st = T['steps']
    steps = ''.join(
        f'<div class="step"><div class="screen">{img(x["screen"], x["alt"])}</div>'
        f'<div class="say"><span class="n">{i + 1}</span><div><h3>{E(x["title"])}</h3><p>{E(x["text"])}</p></div></div></div>'
        for i, x in enumerate(st['items']))

    lk = T['looks']
    moods = ''.join(
        '<div class="mood"><div class="tiles">'
        + ''.join(img(t, f'{g["name"]} — {g["note"]}') for t in g['tiles'])
        + f'</div><div class="label"><b>{E(g["name"])}</b><span>{E(g["note"])}</span></div></div>'
        for g in lk['moods'])

    sp = T['spots']
    cards = []
    for x in sp['items']:
        cls = 'spot' + (' wide' if x.get('wide') else '') + (' flip' if x.get('flip') else '')
        tag = f'<span class="tag">{E(x["tag"])}</span>' if x.get('tag') else ''
        pics = ''.join(media(m) for m in x['media'])
        cards.append(f'<div class="{cls}"><div class="media">{pics}</div>'
                     f'<div class="say">{tag}<h3>{E(x["title"])}</h3><p>{E(x["text"])}</p></div></div>')

    privacy_href = f'{up}privacy/'
    priv = T['privacySection']
    privacy_lede = priv['lede'].replace(
        '{privacy}', f'<a href="{privacy_href}">{E(T["privacyLinkText"])}</a>')
    hrefs = rel_hrefs(app, lang)
    alternates = ''.join(
        f'\n<link rel="alternate" hreflang="{c}" href="{base}/{slug}/{lang_dir(c)}">'
        for c in langs_of(app))
    close = T['close']

    body = f"""<div class="wrap reel">
{masthead(depth, T.get('meta', ''), langnav(lang, hrefs), lang)}

<section class="hero">
  <div>
    <h1>{E(head)}
      <span class="markword">{E(mark)}{underline}</span>{E(tail)}.
    </h1>
    <p class="lede">{T['lede']}</p>
    {store_buttons(app, lang)}
    <ul class="facts">{facts}</ul>
  </div>
  <div class="phones">{phones}</div>
</section>

<section>
  <p class="eyebrow">{E(st['eyebrow'])}</p>
  <h2>{E(st['title'])}</h2>
  <div class="steps">{steps}</div>
</section>

<section>
  <p class="eyebrow">{E(lk['eyebrow'])}</p>
  <h2>{E(lk['title'])}</h2>
  <p class="lede" style="margin-top:14px">{E(lk['lede'])}</p>
  <div class="looks">{moods}</div>
</section>

<section>
  <p class="eyebrow">{E(sp['eyebrow'])}</p>
  <h2>{E(sp['title'])}</h2>
  <div class="spots">{''.join(cards)}</div>
</section>

<section>
  <p class="eyebrow">{E(priv['eyebrow'])}</p>
  <h2>{E(priv['title'])}</h2>
  <p class="lede" style="margin-top:14px">{privacy_lede}</p>
</section>

<section>
  <h2>{E(close['title'])}</h2>
  <p class="lede" style="margin-top:12px">{close['lede']}</p>
  {store_buttons(app, lang)}
</section>

{footer(depth, app, lang)}
</div>"""

    summary = {'ko': app.get('summaryKo'), 'ja': app.get('summaryJa'),
               'es': app.get('summaryEs')}.get(lang) or app['summary']
    return page(app['name'], body, depth, app.get('icon', '🎬'), summary,
                lang=lang, head_extra=alternates)



# ── hub ───────────────────────────────────────────────────────────────────────

HUB_LANGS = ('en', 'ko')
# The hub's own "not yet on this store" label. Shorter than SOON_LABELS, which the
# landing pages' store buttons keep using, so changing it here touches no app page.
HUB_SOON_LABELS = {'en': 'Coming soon', 'ko': '예정'}
HUB_TEXT = {
    'en': {'privacy': 'Privacy', 'intro': 'intro'},
    'ko': {'privacy': '개인정보처리방침', 'intro': 'introKo'},
}


def icon_version(slug):
    """A short fingerprint of the app's icon file, appended to its URL.

    The file is always <slug>/assets/icon.png, so a browser that saw the old icon
    keeps showing it from cache. A query string that changes with the file's
    contents makes the new one load; an unchanged icon keeps its URL.
    """
    import hashlib
    path = ROOT / slug / 'assets' / 'icon.png'
    return hashlib.sha1(path.read_bytes()).hexdigest()[:8] if path.exists() else '0'


def hub_page(lang='en'):
    """The site root, laid out like a store shelf: one card per app.

    English at /, Korean at /ko/. Each card shows the app's first landing screenshot,
    its real icon (`<slug>/assets/icon.png`, cut from the app project's 1024px icon),
    name, category and summary, and store badges. The whole card opens the app page
    (a stretched link on the title), while the badges and the privacy link sit above
    that layer so they stay separately clickable — nested <a> elements are invalid.

    Only numbers the apps really have are shown: no ratings, no download counts.
    """
    T = HUB_TEXT[lang]
    depth = 0 if lang == 'en' else 1
    up = '../' * depth
    soon = HUB_SOON_LABELS[lang]
    cards = []
    for app in DATA['apps']:
        slug = app['slug']
        name = app['name'] if lang == 'en' else app['nameKo']
        other = app['nameKo'] if lang == 'en' else app['name']
        sub = '' if other == name else f'<p class="sub">{E(other)}</p>'
        summary = app['summary'] if lang == 'en' else app['summaryKo']
        cat = app['category'][lang]
        # Link to the app page in this language when it has one, else its English page.
        detail = f'{up}{slug}/' + (lang_dir(lang) if lang in langs_of(app) else '')

        cover = ''
        shots = (app.get('landing') or {}).get('shots', [])
        if shots:
            s0 = shots[0]
            src = s0['src'].get(lang, s0['src']['en']) if isinstance(s0['src'], dict) else s0['src']
            alt = (s0.get(lang) or s0['en'])[0]
            framed = ' framed' if app.get('hubCover') == 'framed' else ''
            cover = (f'<div class="cover{framed}"><img src="{E(up + slug + "/" + src)}" alt="{E(alt)}" '
                     f'loading="lazy"></div>')

        badges = []
        for key in ('appStore', 'play', 'macAgent', 'winAgent'):
            url = app['links'].get(key) or download_link(app, key, lang, up + app['slug'] + '/')
            if url:
                badges.append(f'<a class="badge" href="{E(url)}">{STORE_ICONS[key]}{store_label(key, lang)}</a>')
            elif key in app.get('comingSoon', []):
                badges.append(f'<span class="badge badge-soon">{STORE_ICONS[key]}{store_label(key, lang)} · {soon}</span>')
        badges_html = f'<div class="badges">{"".join(badges)}</div>' if badges else ''

        cards.append(f"""<article class="tile">
  {cover}
  <div class="body">
    <div class="head">
      <img class="icon" src="{E(up + slug)}/assets/icon.png?v={icon_version(slug)}" alt="" width="64" height="64">
      <div>
        <h3><a href="{E(detail)}">{E(name)}</a></h3>{sub}
        <span class="cat">{E(cat)}</span>
      </div>
    </div>
    <p class="summary">{E(summary)}</p>
    {badges_html}
    <p class="fine"><a href="{E(up + slug)}/privacy/{lang_dir(lang) if lang in privacy_langs_of(app) else ''}">{T['privacy']}</a></p>
  </div>
</article>""")

    hrefs = {c: ('./' if c == lang else (up + lang_dir(c) or './')) for c in HUB_LANGS}
    base = SITE['baseUrl']
    alternates = ''.join(f'\n<link rel="alternate" hreflang="{c}" href="{base}/{lang_dir(c)}">'
                         for c in HUB_LANGS)
    intro = SITE[T['intro']]
    body = f"""<div class="wrap">
{masthead(depth, nav=langnav(lang, hrefs))}
<section>
  <h1>{E(SITE['title'])}</h1>
  <p class="lede" style="margin-top:16px">{E(intro)}</p>
  <div class="store">{''.join(cards)}</div>
</section>
{footer(depth, lang=lang)}
</div>"""
    return page(SITE['title'], body, depth, '📱', intro, lang=lang, head_extra=alternates)


# ── write everything ──────────────────────────────────────────────────────────

def main():
    lines = [f'{n["domain"]}, {n["publisherId"]}, {n["relationship"]}, {n["certId"]}'
             for n in DATA['adNetworks']]
    (ROOT / 'app-ads.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('app-ads.txt')

    (ROOT / 'assets').mkdir(exist_ok=True)
    (ROOT / 'assets' / 'site.css').write_text(CSS, encoding='utf-8')
    print('assets/site.css')

    for lang in HUB_LANGS:
        target = ROOT if lang == 'en' else ROOT / lang
        target.mkdir(parents=True, exist_ok=True)
        (target / 'index.html').write_text(hub_page(lang), encoding='utf-8')
        print(f'{lang_dir(lang)}index.html')

    for app in DATA['apps']:
        d = ROOT / app['slug']
        for lang in privacy_langs_of(app):
            target = d / 'privacy' if lang == 'en' else d / 'privacy' / lang
            target.mkdir(parents=True, exist_ok=True)
            (target / 'index.html').write_text(privacy_page(app, lang), encoding='utf-8')
            print(f'{app["slug"]}/privacy/{"" if lang == "en" else lang + "/"}index.html')
        if app.get('landing'):
            for lang in langs_of(app):
                target = d if lang == 'en' else d / lang
                target.mkdir(parents=True, exist_ok=True)
                (target / 'index.html').write_text(landing_page(app, lang), encoding='utf-8')
                print(f'{app["slug"]}/{"" if lang == "en" else lang + "/"}index.html')
        if any(published_downloads(app, plat) for plat in DL_DIRS):
            dl = d / 'downloads'
            dl.mkdir(parents=True, exist_ok=True)
            (dl / 'index.html').write_text(downloads_index(app), encoding='utf-8')
            print(f'{app["slug"]}/downloads/index.html')
            for plat, sub in DL_DIRS.items():
                versions = published_downloads(app, plat)
                if not versions:
                    continue
                for name, v in [('latest', versions[0])] + [(v['version'], v) for v in versions]:
                    target = dl / sub / name
                    target.mkdir(parents=True, exist_ok=True)
                    (target / 'index.html').write_text(
                        redirect_page(app, download_url(app, plat, v)), encoding='utf-8')
                    print(f'{app["slug"]}/downloads/{sub}{name}/index.html')

    (ROOT / '.nojekyll').touch()


if __name__ == '__main__':
    main()
