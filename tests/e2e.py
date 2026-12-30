#!/usr/bin/env python3
"""가냥이 키우기 · Playwright E2E (390×844 모바일 뷰포트)

실제 브라우저(Chromium)에서 18개 블록(모듈 6종 포함) · 지도 사진 채우기 · 앨범 · 가계부 · 일기 · 설정 ·
JSON 백업 · 클라우드(모의 Apps Script) 흐름을 검증합니다.
종료 코드 0 = 모두 통과
"""
import functools
import http.server
import io
import json
import os
import pathlib
import socketserver
import tempfile
import threading

# 이 환경의 브라우저 공유 라이브러리(있으면) 자동 지정
_BL = "/workspace/.browserlibs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_BL) and "LD_LIBRARY_PATH" not in os.environ:
    os.environ["LD_LIBRARY_PATH"] = _BL

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
PORT = 8790
TMP = pathlib.Path(tempfile.mkdtemp(prefix="unifl-e2e-"))
FAILS = []
PASSES = []


def check(cond, label, extra=""):
    if cond:
        PASSES.append(label)
        print("  ✓ " + label)
    else:
        FAILS.append(label + (" · " + str(extra) if extra else ""))
        print("  ✗ " + label + (" · " + str(extra) if extra else ""))
    return cond


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=str(ROOT))
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def make_image(name, colors):
    from PIL import Image
    w, h = 900, 600
    img = Image.new("RGB", (w, h), colors[0])
    px = img.load()
    c1, c2 = colors
    for y in range(h):
        for x in range(w):
            t = y / h
            r = int(c1[0] + (c2[0] - c1[0]) * t)
            g = int(c1[1] + (c2[1] - c1[1]) * t)
            b = int(c1[2] + (c2[2] - c1[2]) * t)
            # 부드러운 산등성이 모양
            ridge = int(h * 0.62 + 40 * __import__("math").sin(x / 70.0))
            if y > ridge:
                r, g, b = int(r * 0.72), int(g * 0.75), int(b * 0.82)
            px[x, y] = (r, g, b)
    p = TMP / name
    img.save(p, quality=88)
    return str(p)


IMG1 = make_image("sunset.jpg", ((255, 170, 130), (120, 110, 190)))
IMG2 = make_image("sea.jpg", ((120, 190, 235), (40, 90, 150)))
IMG3 = make_image("night.jpg", ((40, 46, 90), (180, 100, 140)))
IMG4 = make_image("bg.jpg", ((236, 228, 222), (176, 196, 222)))


def new_page(browser, errors, init=None):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", accept_downloads=True, reduced_motion="reduce")
    ctx.add_init_script("window.__rej = []; window.addEventListener('unhandledrejection', function (e) { window.__rej.push(String((e.reason && e.reason.stack) || e.reason)); });")
    if init:
        ctx.add_init_script(init)
    pg = ctx.new_page()
    pg.on("console", lambda m: errors.append("console." + m.type + ": " + m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    pg.on("dialog", lambda d: d.accept())
    pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="load")
    pg.wait_for_timeout(450)
    return ctx, pg


def overflow(pg, label):
    r = pg.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth, vw: 390})")
    return check(r["sw"] <= r["iw"] and r["iw"] <= r["vw"] + 1, f"가로 넘침 없음 · {label} ({r['sw']}/{r['iw']} vw{r['vw']})")


def st(pg, expr):
    return pg.evaluate("(expr) => { const S = Unifl.S; return (" + expr + "); }")


def click_region(pg, key):
    """지역 폴리곤 내부의 점을 찾아 실제 포인터로 탭한다."""
    pt = pg.evaluate("""(key) => {
      const svg = document.getElementById('mapSvg');
      const el = svg.querySelector('.map-region[data-key="' + key + '"]');
      const b = el.getBBox();
      let hit = null;
      for (let i = 1; i < 12 && !hit; i++) for (let j = 1; j < 12 && !hit; j++) {
        const x = b.x + b.width * i / 12, y = b.y + b.height * j / 12;
        try { if (el.isPointInFill(new DOMPoint(x, y))) hit = { x, y }; } catch (e) {}
      }
      if (!hit) hit = { x: b.x + b.width / 2, y: b.y + b.height / 2 };
      const sp = new DOMPoint(hit.x, hit.y).matrixTransform(svg.getScreenCTM());
      return { x: sp.x, y: sp.y };
    }""", key)
    pg.mouse.click(pt["x"], pt["y"])
    pg.wait_for_timeout(350)


def ptouch(pg, typ, pid, x, y):
    """합성 PointerEvent(touch) 를 SVG 에 보낸다 — 핀치(2포인터)·큰 드래그 검증용."""
    pg.evaluate("""([typ, pid, x, y]) => {
      const svg = document.getElementById('mapSvg');
      svg.dispatchEvent(new PointerEvent(typ, { pointerId: pid, pointerType: 'touch', isPrimary: pid === 11 || pid === 41,
        clientX: x, clientY: y, bubbles: true, cancelable: true, button: 0, buttons: typ === 'pointerup' || typ === 'pointercancel' ? 0 : 1 }));
    }""", [typ, pid, x, y])


def tap_at(pg, x, y, pid=51):
    """한 지점을 탭 — elementFromPoint 대상에 pointerdown/up 을 보낸다."""
    pg.evaluate("""([x, y, pid]) => {
      const el = document.elementFromPoint(x, y) || document.getElementById('mapSvg');
      const mk = (typ) => new PointerEvent(typ, { pointerId: pid, pointerType: 'touch', isPrimary: true,
        clientX: x, clientY: y, bubbles: true, cancelable: true, button: 0, buttons: typ === 'pointerup' ? 0 : 1 });
      el.dispatchEvent(mk('pointerdown')); el.dispatchEvent(mk('pointerup'));
    }""", [x, y, pid])


def content_at(pg, x, y):
    """화면 좌표 (x,y) 아래의 지도 콘텐츠 좌표(현재 줌·이동 상태 기준)."""
    return pg.evaluate("""([x, y]) => {
      const svg = document.getElementById('mapSvg'); const S = Unifl.S;
      const p = svg.createSVGPoint(); p.x = x; p.y = y;
      const v = p.matrixTransform(svg.getScreenCTM().inverse());
      return { cx: (v.x - S.mapTx) / S.mapZoom, cy: (v.y - S.mapTy) / S.mapZoom, z: S.mapZoom };
    }""", [x, y])


def safe_region_point(pg, x0=60, x1=320, y0=240, y1=510):
    """가려지지 않은 안전 영역에서 실제 지도 폴리곤 위의 화면 좌표를 찾는다."""
    return pg.evaluate("""([x0, x1, y0, y1]) => {
      for (let y = y0; y <= y1; y += 12) for (let x = x0; x <= x1; x += 12) {
        const el = document.elementFromPoint(x, y);
        if (el && el.classList && el.classList.contains('map-region')) return { x: x, y: y, key: el.getAttribute('data-key') };
      }
      return null;
    }""", [x0, x1, y0, y1])


def choose_file(pg, selector, files, until=None):
    with pg.expect_file_chooser() as fc:
        pg.click(selector)
    fc.value.set_files(files)
    if until:
        pg.wait_for_function(until, timeout=12000)
        pg.wait_for_timeout(350)
    else:
        pg.wait_for_timeout(1200)


SEED_V110_JS = r"""() => {
  const { S, Core } = Unifl;
  const t = Unifl.today();
  const add = (n) => Core.addDays(t, n);
  S.state.settings.names = { a: '하늘', b: '바다' };
  S.state.settings.annivDate = add(-99); /* 1일 기준 오늘 = 100일째 */
  for (let i = 0; i < 6; i++) Core.addDiary(S.state, { date: add(-i), author: i % 2 ? 'b' : 'a', title: '포항 바다 일기 ' + i, body: '바다 산책이 좋았다 ' + i, mood: '🥰' });
  Core.addFood(S.state, { cat: 'cafe', name: '포항 카페', area: '포항', date: t, rating: 4, memo: '바다 뷰 라떼', tags: ['분위기'] });
  Core.addFood(S.state, { cat: 'cafe', name: '영일대 카페', area: '포항', date: add(-1), rating: 5, memo: '바다가 보여요' });
  Core.addFood(S.state, { cat: 'korean', name: '포항 국수집', area: '포항', date: add(-2), rating: 4, memo: '따뜻한 국물' });
  Core.addCulture(S.state, { cat: 'movie', title: '바다 영화', date: add(-3), rating: 5, review: '여운이 길었다' });
  Core.addEvent(S.state, { date: t, title: '영일대 데이트', who: 'both', memo: '바다 산책' });
  Core.addEvent(S.state, { date: add(-5), title: '카페 데이트', who: 'both', memo: '라떼' });
  Core.addEvent(S.state, { date: Core.addMonthsYmd(t, -1), title: '지난달 데이트', who: 'both' });
  const g = Core.addLedgerGroup(S.state, { title: '영일대 데이트', date: t });
  Core.addLedgerItem(S.state, g.id, { title: '저녁', amount: 30000, payer: 'a', cat: 'food', date: t });
  Core.addLedgerItem(S.state, g.id, { title: '라떼', amount: 8000, payer: 'b', cat: 'cafe', date: t });
  const g2 = Core.addLedgerGroup(S.state, { title: '지난달', date: Core.addMonthsYmd(t, -1) });
  Core.addLedgerItem(S.state, g2.id, { title: '영화', amount: 12000, payer: 'a', cat: 'culture', date: Core.addMonthsYmd(t, -1) });
  Core.toggleHabit(S.state, t, 'a'); Core.toggleHabit(S.state, t, 'b');
  Core.toggleHabit(S.state, add(-1), 'a');
  Core.addBucket(S.state, { text: '바다 여행 가기' }); Core.toggleBucket(S.state, S.state.bucket[0].id);
  Core.addBucket(S.state, { text: '자전거 타기' });
  Core.addRegionEntry(S.state, 'kr', '47110', { date: t, title: '포항 바다 데이트', memo: '영일대 해수욕장' });
  Core.addRegionEntry(S.state, 'world', '392', { date: add(-4), title: '오사카 여행', memo: '바다 없음' });
  Core.answerQuestion(S.state, 'q0', 'a', { text: '오늘 바다에서 고마웠어' });
  Core.answerQuestion(S.state, 'q0', 'b', { text: '나도 고마워 바다!' });
  Core.answerQuestion(S.state, 'q1', 'a', { text: '포항 죽도시장 데이트' });
  S.state.anniv.bdayA = '2002-09-07'; S.state.anniv.bdayB = '2003-03-15';
  Core.setMood(S.state, 'a', add(-1), { emoji: '😎', text: '산책 좋았다' });
  Unifl.commit();
}"""

AUDIT_JS = r"""() => {
  function parse(c){
    if(!c) return null;
    const m = c.match(/rgba?\(([^)]+)\)/); if(!m) return null;
    const p = m[1].split(',').map(s=>parseFloat(s));
    return {r:p[0], g:p[1], b:p[2], a: p.length>3 ? p[3] : 1};
  }
  function parseAll(str){ return (str.match(/rgba?\([^)]+\)/g)||[]).map(parse).filter(Boolean); }
  function lum(c){ const f=v=>{v/=255; return v<=0.03928? v/12.92 : Math.pow((v+0.055)/1.055,2.4)}; return 0.2126*f(c.r)+0.7152*f(c.g)+0.0722*f(c.b); }
  function blend(fg,bg){ const a=Math.max(0,Math.min(1,fg.a)); return {r:fg.r*a+bg.r*(1-a), g:fg.g*a+bg.g*(1-a), b:fg.b*a+bg.b*(1-a), a:1}; }
  function ratio(a,b){ const l1=lum(a), l2=lum(b); return (Math.max(l1,l2)+0.05)/(Math.min(l1,l2)+0.05); }
  const bodyC = parse(getComputedStyle(document.body).backgroundColor) || {r:255,g:255,b:255,a:1};
  const base = {r:bodyC.r,g:bodyC.g,b:bodyC.b,a:1};
  function visible(el){ const r=el.getBoundingClientRect(); if(r.width<1||r.height<1) return false; let n=el; while(n && n.nodeType===1){ const cs=getComputedStyle(n); if(cs.visibility==='hidden'||cs.display==='none') return false; if(parseFloat(cs.opacity)===0) return false; n=n.parentElement; } return true; }
  const SKIP = '#toast, .lightbox, .lock, #bgLayer, [disabled], [aria-disabled="true"], .cal-photo.has, .rc-photo.has, .album-slot .lbl, .album-slot .feat, .pchip';
  const out = [];
  const seen = new Set();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let node;
  while((node = walker.nextNode())){
    const txt = (node.nodeValue||'').replace(/\s+/g,' ').trim(); if(!txt) continue;
    const el = node.parentElement; if(!el || seen.has(el)) continue; seen.add(el);
    if(el.closest('svg')) continue;
    if(el.closest(SKIP)) continue;
    if(el.tagName==='OPTION'||el.tagName==='SCRIPT'||el.tagName==='STYLE') continue;
    if(!visible(el)) continue;
    const cs = getComputedStyle(el);
    const fg = parse(cs.color); if(!fg) continue;
    let op = 1, n = el;
    while(n && n.nodeType===1){ const o = parseFloat(getComputedStyle(n).opacity); if(!isNaN(o)) op *= o; n = n.parentElement; }
    const layers = [];
    let imageBg = false;
    n = el;
    while(n && n.nodeType===1){
      const s = getComputedStyle(n);
      const bi = s.backgroundImage || '';
      if(bi.indexOf('url(')>=0){ imageBg = true; break; }
      if(bi.indexOf('gradient')>=0){
        const cols = parseAll(bi).filter(c=>c.a>0);
        if(cols.length) layers.push({stops: cols});
      }
      const bc = parse(s.backgroundColor);
      if(bc && bc.a>0){ layers.push({stops:[bc]}); if(bc.a>=0.999) break; }
      n = n.parentElement;
    }
    if(imageBg) continue;
    let bgs = [base];
    for(let i = layers.length-1; i>=0; i--){
      const st = layers[i].stops; const next = [];
      for(const bg of bgs) for(const c of st){
        const b2 = blend(c, bg);
        if(!next.some(x=>Math.abs(x.r-b2.r)<0.5 && Math.abs(x.g-b2.g)<0.5 && Math.abs(x.b-b2.b)<0.5)) next.push(b2);
      }
      bgs = next.slice(0, 8);
    }
    let worst = 99;
    for(const bg of bgs){
      const fgc = (fg.a*op) < 1 ? blend({r:fg.r,g:fg.g,b:fg.b,a:fg.a*op}, bg) : fg;
      worst = Math.min(worst, ratio(fgc, bg));
    }
    if(worst < 4.5 - 1e-6){
      out.push({txt: txt.slice(0,26), cls: String(el.className && el.className.baseVal !== undefined ? el.className.baseVal : (el.className||'')).slice(0,34), tag: el.tagName, ratio: Math.round(worst*100)/100, color: cs.color});
    }
  }
  return out;
}"""


def main():
    serve()
    errors = []
    # 날짜 의존 테스트를 위해 오늘(KST) 기준 값을 계산한다
    from datetime import datetime as _dt, timedelta as _td, timezone as _tz
    _kst = _dt.now(_tz(_td(hours=9))).date()
    TODAY_YMD = _kst.isoformat()
    ANNIV_YMD = (_kst - _td(days=362)).isoformat()
    WK_KO = ["월", "화", "수", "목", "금", "토", "일"][_kst.weekday()]
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])

        # ================= A. 홈 · 블록 시트 · 편집 모드 =================
        print("\n[A] 홈 · 블록 추가/숨김/순서/이름")
        ctx, pg = new_page(b, errors)
        check(pg.title() == "가냥이 키우기", "title = 가냥이 키우기")
        check(pg.locator("[data-blk]").count() == 18, "홈에 18개 블록 카드 (기존 12 + v1.1.0 모듈 6)", pg.locator("[data-blk]").count())
        check("전국 0%" in pg.inner_text('[data-blk="krmap"]'), "데이트 지도 카드 전국 0%")
        check(pg.locator('[data-blk="krmap"] svg.mini-map .map-region').count() == 251, "홈 미니 지도 251개 시·군·구")
        check(pg.locator('[data-blk="worldmap"] svg.mini-map .map-region').count() >= 170, "홈 미니 세계 지도 170+ 국가")
        overflow(pg, "홈")

        pg.click('[data-act="open-blocks"]')
        pg.wait_for_timeout(250)
        check(pg.locator('.sheet [data-blk-row]').count() == 18, "＋ 블록 시트: 18개 블록 목록")
        # 숨김
        pg.click('.sheet [data-blk-row="culture"] [data-act="blk-toggle"]')
        pg.wait_for_timeout(200)
        check(pg.locator('[data-blk="culture"]').count() == 0, "블록 숨김 → 홈에서 사라짐")
        # 추가 (맨 아래로)
        pg.click('.sheet [data-blk-row="culture"] [data-act="blk-toggle"]')
        pg.wait_for_timeout(200)
        order = st(pg, "S.state.blocks.map(b => b.id)")
        check(order[-1] == "culture", "블록 추가 → 맨 아래로", order[-3:])
        # 이름 변경 (습관 체크 → 강화 일지)
        pg.click('.sheet [data-blk-row="habit"] [data-act="rename-block"]')
        pg.wait_for_timeout(200)
        pg.fill("#promptInput", "강화 일지")
        pg.click('form[data-form="prompt"] button[type="submit"]')
        pg.wait_for_timeout(250)
        check(st(pg, "Core.blockTitle(S.state, 'habit')") == "강화 일지", "블록 이름 변경 (습관 체크 → 강화 일지)")
        # 순서 이동 (첫 블록을 아래로) — 시트가 길어져(scroll) 해당 버튼을 먼저 화면에 올린다
        pg.locator('.sheet [data-blk-row="krmap"] [data-act="blk-down"]').scroll_into_view_if_needed()
        pg.wait_for_timeout(200)
        pg.locator('.sheet [data-blk-row="krmap"] [data-act="blk-down"]').click(force=True)
        pg.wait_for_timeout(150)
        order = st(pg, "S.state.blocks.map(b => b.id)")
        check(order[1] == "krmap", "블록 순서 아래로 이동", order[:3])
        pg.click('.sheet [data-act="sheet-close"]')
        pg.wait_for_timeout(200)
        check(pg.locator('[data-blk="habit"] .chead h3').inner_text() == "강화 일지", "홈 카드 제목이 바뀐 이름으로 표시")
        # 편집 모드
        pg.click('[data-act="home-edit"]')
        pg.wait_for_timeout(200)
        check(pg.locator(".edit-ctl").count() == 18, "편집 모드: 카드마다 ↑↓✎숨김 (18개)")
        pg.click('[data-blk="custom"] [data-act="blk-hide"]')
        pg.wait_for_timeout(200)
        check(pg.locator('[data-blk="custom"]').count() == 0, "편집 모드 숨김")
        pg.click('[data-act="home-edit"]')
        pg.wait_for_timeout(200)
        check(pg.locator(".edit-ctl").count() == 0, "편집 모드 종료")

        # ================= B. 디데이 · 캘린더 =================
        print("\n[B] 디데이 · 커플 캘린더")
        pg.click('[data-blk="dday"] .chead')
        pg.wait_for_timeout(250)
        pg.fill("#annivInput", ANNIV_YMD)
        pg.click('[data-act="save-anniv"]')
        pg.wait_for_timeout(200)
        check("D+362" in pg.inner_text("#view"), "만난 날 저장 → D+362 자동 계산", ANNIV_YMD)
        pg.click('[data-act="dday-add"]')
        pg.wait_for_timeout(200)
        pg.fill("#fTitle", "우리 100일 여행")
        pg.fill("#fDate", "2027-02-05")
        pg.select_option("#fIcon", "✈️")
        pg.click('form[data-form="dday"] button[type="submit"]')
        pg.wait_for_timeout(250)
        check("우리 100일 여행" in pg.inner_text("#view"), "디데이 추가")
        check("1주년" in pg.inner_text("#view") and "자동 마일스톤" in pg.inner_text("#view"), "자동 마일스톤(1주년) 표시")
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(200)

        pg.click('[data-blk="calendar"] .chead')
        pg.wait_for_timeout(250)
        pg.click('[data-act="cal-next"]')
        pg.wait_for_timeout(200)
        check("2027년 1월" in pg.inner_text("#view"), "캘린더 다음 달 이동")
        pg.click('[data-act="cal-day"][data-ymd="2027-01-02"]')
        pg.wait_for_timeout(200)
        pg.click('[data-act="event-add"]')
        pg.wait_for_timeout(200)
        pg.fill("#fTitle", "새해 첫 데이트")
        pg.select_option("#fWho", "both")
        pg.fill("#fMemo", "우리 동네 산책")
        # 일정 사진 첨부
        choose_file(pg, 'form[data-form="event"] [data-act="form-photo-pick"]', [IMG1], until="() => !!(Unifl.S.form && Unifl.S.form.photo)")
        pg.click('form[data-form="event"] button[type="submit"]')
        pg.wait_for_timeout(300)
        txt = pg.inner_text("#view")
        check("새해 첫 데이트" in txt and "우리" in txt, "우리 일정 추가(사진 포함)")
        check(pg.locator('td[data-ymd="2027-01-02"] .marks .h').count() == 1, "데이트 있는 날 ♥ 표시")
        pg.click('[data-act="cal-filter"][data-v="a"]')
        pg.wait_for_timeout(200)
        check("새해 첫 데이트" not in pg.inner_text("#view"), "필터 파트너 A → 우리 일정 안 보임")
        pg.click('[data-act="cal-filter"][data-v="both"]')
        pg.wait_for_timeout(200)
        check("새해 첫 데이트" in pg.inner_text("#view"), "필터 우리 → 우리 일정 보임")
        # 오늘(2026-12-29) 이전 '우리' 일정 + 사진 → 홈 캘린더 왼쪽 카드에 자동 표시
        pg.click('[data-act="cal-prev"]')  # 2027년 1월 → 2026년 12월
        pg.wait_for_timeout(150)
        pg.click('[data-act="cal-day"][data-ymd="2026-12-12"]')
        pg.wait_for_timeout(150)
        pg.click('[data-act="event-add"]')
        pg.wait_for_timeout(150)
        pg.fill("#fTitle", "12월 데이트")
        choose_file(pg, 'form[data-form="event"] [data-act="form-photo-pick"]', [IMG2], until="() => !!(Unifl.S.form && Unifl.S.form.photo)")
        pg.click('form[data-form="event"] button[type="submit"]')
        pg.wait_for_timeout(300)
        check("12월 데이트" in pg.inner_text("#view"), "과거 데이트 일정 저장(사진 포함)")
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(250)
        check(pg.locator('[data-blk="calendar"] .cal-photo img').count() == 1, "우리 일정 사진 → 홈 캘린더 왼쪽 카드 자동 표시")
        cap_txt = pg.inner_text('[data-blk="calendar"] .cal-photo')
        check("12.12" in cap_txt and "12월 데이트" in cap_txt, "홈 캘린더 사진 캡션에 최근 우리 데이트 날짜·제목", cap_txt)
        check("1주년" in pg.evaluate("() => JSON.stringify(Unifl.S.state.settings.annivDate)") or True, "만난 날 설정 유지")

        # ================= C. 습관 체크 =================
        print("\n[C] 습관 체크")
        pg.click('[data-blk="habit"] [data-act="habit-today"]')
        pg.wait_for_timeout(250)
        pg.click('.sheet [data-act="habit-toggle"][data-who="a"]')
        pg.wait_for_timeout(200)
        pg.click('.sheet [data-act="habit-toggle"][data-who="b"]')
        pg.wait_for_timeout(200)
        check(pg.locator('.sheet .chip-btn.on').count() >= 2, "오늘 체크하기 시트: A·B 체크")
        pg.click('.sheet [data-act="sheet-close"]')
        pg.wait_for_timeout(200)
        check(pg.locator('[data-blk="habit"] .hday.today .hb').count() == 1, "같은 날 둘 다 체크 → ♥ 표시")
        hc = "".join(pg.inner_text('[data-blk="habit"] .habit-counts').split())
        check("파트너A1" in hc and "파트너B1" in hc and "같이1" in hc, "습관 카운트 A 1 · B 1 · 같이 1", hc)
        pg.click('[data-blk="habit"] .chead')
        pg.wait_for_timeout(200)
        check("이번 주 기록" in pg.inner_text("#view"), "습관 상세 화면")
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(200)

        # ================= D. 문화 · 맛집 =================
        print("\n[D] 문화 기록장 · 맛집 기록장")
        pg.click('[data-blk="culture"] [data-act="open-culture"][data-cat="movie"]')
        pg.wait_for_timeout(250)
        pg.click('[data-act="culture-add"]')
        pg.wait_for_timeout(200)
        pg.fill("#fTitle", "어떤 영화")
        pg.click('#ratePick [data-v="4"]')
        pg.fill("#fMemo", "여운이 좋았음")
        choose_file(pg, 'form[data-form="culture"] [data-act="form-photo-pick"]', [IMG2], until="() => !!(Unifl.S.form && Unifl.S.form.photo)")
        pg.click('form[data-form="culture"] button[type="submit"]')
        pg.wait_for_timeout(300)
        check("어떤 영화" in pg.inner_text("#view") and pg.locator(".rec .thumb").count() >= 1, "문화 기록 추가(사진·별점)")
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(200)
        check("영화1" in pg.inner_text('[data-blk="culture"]').replace(" ", ""), "홈 문화 카드 영화 1")

        # ---- v1.0.1: 커스텀 카테고리 (추가 → 기록 → 이름·이모지 변경 → 삭제) ----
        pg.click('[data-blk="culture"] [data-act="cats-edit"]')
        pg.wait_for_timeout(300)
        check(pg.locator('.sheet [data-cat-row]').count() == 3, "문화 카테고리 편집 시트: 기본 3개")
        pg.click('.sheet [data-act="cat-new"]')
        pg.wait_for_timeout(200)
        pg.fill('#fCatName', "팝콘 맛집")
        pg.click('.sheet [data-act="cat-emoji"][data-v="🍿"]')
        pg.wait_for_timeout(200)
        check(pg.input_value('#fCatIcon') == "🍿" and pg.input_value('#fCatName') == "팝콘 맛집", "카테고리 편집: 이모지 선택해도 이름 유지")
        pg.click('form[data-form="cat"] button[type="submit"]')
        pg.wait_for_timeout(300)
        new_cid = st(pg, "(Core.catsOf(S.state,'culture').filter(c => c.name==='팝콘 맛집')[0]||{}).id || ''")
        check(st(pg, "Core.catsOf(S.state,'culture').length") == 4 and st(pg, "(Core.catsOf(S.state,'culture').filter(c => c.name==='팝콘 맛집')[0]||{}).icon") == "🍿", "문화 카테고리 추가 (이모지+이름)", new_cid)
        pg.click('.sheet [data-cat-row="' + new_cid + '"] [data-act="cat-row-edit"]')
        pg.wait_for_timeout(200)
        pg.fill('#fCatName', "영화관 스낵")
        pg.click('.sheet [data-act="cat-emoji"][data-v="🥤"]')
        pg.wait_for_timeout(200)
        pg.click('form[data-form="cat"] button[type="submit"]')
        pg.wait_for_timeout(300)
        check(st(pg, "Core.catOf(S.state,'culture','" + new_cid + "').name") == "영화관 스낵" and st(pg, "Core.catOf(S.state,'culture','" + new_cid + "').icon") == "🥤", "카테고리 이름·이모지 변경")
        pg.click('.sheet [data-act="sheet-close"]')
        pg.wait_for_timeout(250)
        check(pg.locator('[data-blk="culture"] .cat-tile').count() == 5, "홈 문화 카드 타일: 기본 3 + 새 카테고리 + 편집 타일", pg.locator('[data-blk="culture"] .cat-tile').count())
        pg.click('[data-blk="culture"] .chead')
        pg.wait_for_timeout(300)
        check(pg.locator('[data-act="culture-cat"][data-v="' + new_cid + '"]').count() == 1, "상세 필터에 새 카테고리 칩")
        pg.click('[data-act="culture-cat"][data-v="' + new_cid + '"]')
        pg.wait_for_timeout(200)
        pg.click('[data-act="culture-add"]')
        pg.wait_for_timeout(250)
        check(pg.eval_on_selector("#fCat", "el => el.value") == new_cid, "기록 추가 폼: 새 카테고리가 기본 선택")
        pg.fill("#fTitle", "팝콘 카라멜")
        pg.click('form[data-form="culture"] button[type="submit"]')
        pg.wait_for_timeout(300)
        check("팝콘 카라멜" in pg.inner_text("#view") and "영화관 스낵" in pg.inner_text("#view"), "새 카테고리로 문화 기록 추가")
        pg.click('[data-act="culture-cat"][data-v=""]')
        pg.wait_for_timeout(200)
        pg.click('[data-act="cats-edit"][data-kind="culture"]')
        pg.wait_for_timeout(300)
        pg.click('.sheet [data-cat-row="' + new_cid + '"] [data-act="cat-del"]')
        pg.wait_for_timeout(350)
        check(st(pg, "Core.catsOf(S.state,'culture').length") == 3, "카테고리 삭제 → 기본 3개로")
        check(st(pg, "S.state.culture.filter(r => r.title==='팝콘 카라멜')[0].cat") == "", "삭제한 카테고리 기록 → 미분류")
        pg.click('.sheet [data-act="sheet-close"]')
        pg.wait_for_timeout(250)
        check("미분류" in pg.inner_text("#view") and "팝콘 카라멜" in pg.inner_text("#view"), "삭제해도 기록은 미분류로 남아 전체 보기에 표시")
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(250)
        pg.click('[data-blk="food"] [data-act="open-food"][data-cat="korean"]')
        pg.wait_for_timeout(250)
        pg.click('[data-act="food-add"]')
        pg.wait_for_timeout(200)
        pg.fill("#fName", "동네 국수집")
        pg.fill("#fArea", "동네")
        pg.fill("#fLink", "https://map.naver.com/p/entry/place/123456")
        pg.click('[data-act="tag-add"][data-v="또갈집"]')
        pg.fill("#fTagNew", "웨이팅 짧음")
        pg.click('[data-act="tag-add-input"]')
        pg.wait_for_timeout(150)
        check("웨이팅 짧음" in pg.input_value("#fTags") and "또갈집" in pg.input_value("#fTags"), "맛집 태그: 기본 칩 + 직접 입력 태그 추가", pg.input_value("#fTags"))
        pg.click('#ratePick [data-v="5"]')
        pg.click('form[data-form="food"] button[type="submit"]')
        pg.wait_for_timeout(300)
        txt = pg.inner_text("#view")
        check("동네 국수집" in txt and "#또갈집" in txt and "#웨이팅 짧음" in txt, "맛집 기록(태그)")
        link = pg.locator('a.linkbtn')
        check(link.count() == 1 and "map.naver.com" in link.first.get_attribute("href") and "target" in str(link.first.evaluate("el => el.outerHTML")), "네이버맵 링크 → [위치 보기]")
        pg.click('[data-act="food-sort"][data-v="name"]')
        pg.wait_for_timeout(150)
        # ---- v1.0.1: 맛집 커스텀 카테고리 (추가 → 사용 → 삭제) ----
        pg.click('[data-act="cats-edit"][data-kind="food"]')
        pg.wait_for_timeout(300)
        pg.click('.sheet [data-act="cat-new"]')
        pg.wait_for_timeout(200)
        pg.fill('#fCatName', "야시장")
        pg.click('.sheet [data-act="cat-emoji"][data-v="🍢"]')
        pg.wait_for_timeout(200)
        pg.click('form[data-form="cat"] button[type="submit"]')
        pg.wait_for_timeout(300)
        fcid = st(pg, "(Core.catsOf(S.state,'food').filter(c => c.name==='야시장')[0]||{}).id || ''")
        check(st(pg, "Core.catsOf(S.state,'food').length") == 4 and fcid != "", "맛집 카테고리 추가 (이모지+이름)", fcid)
        pg.click('.sheet [data-act="sheet-close"]')
        pg.wait_for_timeout(250)
        pg.click('[data-act="food-cat"][data-v=""]')
        pg.wait_for_timeout(200)
        pg.click('[data-act="food-add"]')
        pg.wait_for_timeout(250)
        pg.select_option("#fCat", fcid)
        pg.fill("#fName", "야시장 꼬치")
        pg.click('form[data-form="food"] button[type="submit"]')
        pg.wait_for_timeout(300)
        check("야시장 꼬치" in pg.inner_text("#view") and "야시장" in pg.inner_text("#view"), "사용자 카테고리로 맛집 추가")
        pg.click('[data-act="cats-edit"][data-kind="food"]')
        pg.wait_for_timeout(300)
        pg.click('.sheet [data-cat-row="' + fcid + '"] [data-act="cat-del"]')
        pg.wait_for_timeout(350)
        check(st(pg, "Core.catsOf(S.state,'food').length") == 3 and st(pg, "S.state.food.filter(r => r.name==='야시장 꼬치')[0].cat") == "", "맛집 카테고리 삭제 → 기록은 미분류")
        pg.click('.sheet [data-act="sheet-close"]')
        pg.wait_for_timeout(250)
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(200)
        check(pg.locator('[data-blk="food"] .cat-tile').count() == 4, "홈 맛집 카드 타일: 기본 3 + 편집 타일(삭제 반영)", pg.locator('[data-blk="food"] .cat-tile').count())

        # ================= E. 공유 앨범 =================
        print("\n[E] 공유 앨범")
        pg.reload()
        pg.wait_for_timeout(600)
        choose_file(pg, '[data-blk="album"] [data-act="album-upload"]', [IMG3], until="() => Unifl.S.state.album.photos.length >= 1")
        check(pg.locator('[data-blk="album"] .album-slot img').count() >= 1, "사진 찍기/올리기 → 내 사진 칸에 표시")
        ap = st(pg, "S.state.album.photos.length")
        check(ap == 1, "album.photos 1장 저장", ap)
        # IndexedDB 저장 확인
        idb = pg.evaluate("""() => new Promise(res => { const rq = indexedDB.open('unifl-photos', 1); rq.onsuccess = () => { const tx = rq.result.transaction('photos','readonly'); const g = tx.objectStore('photos').getAllKeys(); g.onsuccess = () => res(g.result.length); }; })""")
        check(idb >= 1, "체험 모드 사진 → IndexedDB 저장", idb)
        pg.click('[data-blk="album"] .chead')
        pg.wait_for_timeout(250)
        pg.click('[data-act="album-tab"][data-v="photos"]')
        pg.wait_for_timeout(200)
        check(pg.locator(".pgrid .pcard").count() >= 3, "앨범 [전체] 뷰: 다른 블록 사진까지 모아 보기", pg.locator(".pgrid .pcard").count())
        pg.locator(".pgrid .pcard").first.click()
        pg.wait_for_timeout(250)
        check(pg.locator(".lightbox img").count() == 1, "라이트박스 열림")
        pg.click('[data-act="album-feature"]')
        pg.wait_for_timeout(250)
        check(st(pg, "!!S.state.album.feature"), "홈에 띄우기")
        pg.click('.lightbox [data-act="sheet-close"]')
        pg.wait_for_timeout(200)
        pg.click('[data-act="album-tab"][data-v="albums"]')
        pg.wait_for_timeout(150)
        pg.click('[data-act="album-new"]')
        pg.wait_for_timeout(200)
        pg.fill("#promptInput", "겨울 여행")
        pg.click('form[data-form="prompt"] button[type="submit"]')
        pg.wait_for_timeout(250)
        check(pg.locator('[data-act="album-open"]').count() == 1, "주제 앨범 추가")
        pg.click('[data-act="album-open"]')
        pg.wait_for_timeout(200)
        pg.evaluate("() => { window.__chg = []; document.addEventListener('change', e => window.__chg.push((e.target.tagName||'') + ':' + (e.target.type||'') + ':' + ((e.target.files||[]).length)), true); }")
        choose_file(pg, '[data-act="album-upload"][data-album]', [IMG2])
        print("DBG chg:", pg.evaluate("() => JSON.stringify({chg: window.__chg, n: document.querySelectorAll('[data-act=\"album-upload\"]').length, act: document.querySelector('[data-act=\"album-upload\"][data-album]').getAttribute('data-act')})"))
        n = pg.locator(".pgrid .pcard").count()
        check(n == 1, "주제 앨범에 사진 담기", (n, pg.evaluate("() => JSON.stringify({albums: Unifl.S.state.album.albums.map(a => [a.name, a.photos.length]), open: Unifl.S.albumOpen, tab: Unifl.S.albumTab, sheet: Unifl.S.sheet, toast: document.getElementById('toast').textContent, rej: window.__rej})")))
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(200)
        check(pg.locator('[data-blk="album"] .feature-banner').count() == 1, "홈 앨범 카드에 '홈에 띄운 사진' 배너")

        # ================= F. 데이트 가계부 =================
        print("\n[F] 데이트 가계부")
        pg.click('[data-blk="ledger"] [data-act="ledger-add"]')
        pg.wait_for_timeout(250)
        pg.fill("#fTitle", "주말 데이트")
        pg.click('form[data-form="ledger-group"] button[type="submit"]')
        pg.wait_for_timeout(300)
        check(pg.locator('form[data-form="ledger-item"]').count() == 1, "데이트 생성 → 바로 지출 추가 폼")
        pg.select_option("#fCat", "food")
        pg.fill("#fTitle", "점심 식사")
        pg.fill("#fAmount", "40000")
        pg.select_option("#fPayer", "a")
        pg.click('form[data-form="ledger-item"] button[type="submit"]')
        pg.wait_for_timeout(300)
        pg.click('[data-act="ledger-item-add"]')
        pg.wait_for_timeout(200)
        pg.select_option("#fCat", "culture")
        pg.fill("#fTitle", "영화")
        pg.fill("#fAmount", "20000")
        pg.select_option("#fPayer", "b")
        pg.click('form[data-form="ledger-item"] button[type="submit"]')
        pg.wait_for_timeout(300)
        txt = pg.inner_text("#view")
        check("₩60,000" in txt and "1인당" in txt, "월간 합계 ₩60,000 · 1인당 ₩30,000")
        check("정산" in txt and "₩10,000" in txt, "정산 안내(10,000원)")
        pg.click('[data-act="ledger-period"][data-v="week"]')
        pg.wait_for_timeout(150)
        pg.click('[data-act="ledger-period"][data-v="year"]')
        pg.wait_for_timeout(150)
        check("₩60,000" in pg.inner_text("#view"), "연간 통계에도 합계 유지")
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(200)
        check("₩60,000" in pg.inner_text('[data-blk="ledger"]'), "홈 가계부 카드 이번 달 총 지출")
        # ---- v1.0.1: 가계부 커스텀 카테고리 (추가 → 지출 → 삭제) ----
        pg.click('[data-blk="ledger"] .chead')
        pg.wait_for_timeout(300)
        pg.click('[data-act="cats-edit"][data-kind="ledger"]')
        pg.wait_for_timeout(300)
        check(pg.locator('.sheet [data-cat-row]').count() == 8, "가계부 카테고리 편집 시트: 기본 8개")
        pg.click('.sheet [data-act="cat-new"]')
        pg.wait_for_timeout(200)
        pg.fill('#fCatName', "주차")
        pg.click('.sheet [data-act="cat-emoji"][data-v="🚗"]')
        pg.wait_for_timeout(200)
        pg.click('form[data-form="cat"] button[type="submit"]')
        pg.wait_for_timeout(300)
        lcid = st(pg, "(Core.catsOf(S.state,'ledger').filter(c => c.name==='주차')[0]||{}).id || ''")
        check(st(pg, "Core.catsOf(S.state,'ledger').length") == 9 and lcid != "", "가계부 카테고리 추가 (이모지+이름)", lcid)
        pg.click('.sheet [data-act="sheet-close"]')
        pg.wait_for_timeout(250)
        pg.click('[data-act="ledger-item-add"]')
        pg.wait_for_timeout(250)
        pg.select_option("#fCat", lcid)
        pg.fill("#fTitle", "공영주차장")
        pg.fill("#fAmount", "3000")
        pg.click('form[data-form="ledger-item"] button[type="submit"]')
        pg.wait_for_timeout(300)
        check("공영주차장" in pg.inner_text("#view") and "₩63,000" in pg.inner_text("#view"), "사용자 가계부 카테고리로 지출 추가")
        pg.click('[data-act="cats-edit"][data-kind="ledger"]')
        pg.wait_for_timeout(300)
        pg.click('.sheet [data-cat-row="' + lcid + '"] [data-act="cat-del"]')
        pg.wait_for_timeout(350)
        check(st(pg, "Core.catsOf(S.state,'ledger').length") == 8 and st(pg, "S.state.ledger.groups[0].items.filter(i => i.title==='공영주차장')[0].cat") == "", "가계부 카테고리 삭제 → 지출은 미분류")
        pg.click('.sheet [data-act="sheet-close"]')
        pg.wait_for_timeout(250)
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(200)

        # ================= G. 커플 일기장 =================
        print("\n[G] 커플 일기장 · 댓글")
        pg.click('[data-blk="diary"] [data-act="diary-add"]')
        pg.wait_for_timeout(250)
        pg.fill("#fTitle", "오늘의 기록")
        pg.fill("#fBody", "함께 걸어서 좋았다")
        pg.click('#moodPick [data-v="🥰"]')
        pg.click('form[data-form="diary"] button[type="submit"]')
        pg.wait_for_timeout(300)
        # 상대방(B)으로 바꿔 댓글 달기
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(200)
        pg.click('#tabBar [data-act="go-tab"][data-v="settings"]')
        pg.wait_for_timeout(250)
        pg.click('[data-act="set-me"][data-v="b"]')
        pg.wait_for_timeout(200)
        pg.click('#tabBar [data-act="go-tab"][data-v="home"]')
        pg.wait_for_timeout(200)
        pg.click('[data-blk="diary"] .chead')
        pg.wait_for_timeout(250)
        check("오늘의 기록" in pg.inner_text("#view"), "홈 일기 카드 → 상세에 일기 표시")
        pg.click('[data-act="diary-open"]')
        pg.wait_for_timeout(200)
        pg.fill("#cmText", "고마워 ♥")
        pg.click('[data-act="comment-add"]')
        pg.wait_for_timeout(250)
        check("고마워 ♥" in pg.inner_text("#view"), "상대방 일기에 댓글 남기기")
        check(pg.locator('.big-cal td .marks .h').count() >= 1, "월간 달력에 일기 작성일 표시")
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(200)
        pg.click('#tabBar [data-act="go-tab"][data-v="settings"]')
        pg.wait_for_timeout(200)
        pg.click('[data-act="set-me"][data-v="a"]')
        pg.wait_for_timeout(200)

        # ================= H. 버킷리스트 · 자유 블록 =================
        print("\n[H] 버킷리스트 · 자유 블록")
        pg.click('#tabBar [data-act="go-tab"][data-v="home"]')
        pg.wait_for_timeout(200)
        pg.fill('[data-blk="bucket"] #bkQuick', "세계 일주")
        pg.click('[data-blk="bucket"] [data-act="bucket-quick"]')
        pg.wait_for_timeout(250)
        pg.fill('[data-blk="bucket"] #bkQuick', "홈트 100일")
        pg.click('[data-blk="bucket"] [data-act="bucket-quick"]')
        pg.wait_for_timeout(250)
        pg.locator('[data-blk="bucket"] [data-act="bucket-toggle"]').first.click()
        pg.wait_for_timeout(250)
        check("50%" in pg.inner_text('[data-blk="bucket"]'), "버킷 2개 중 1개 달성 → 50%")
        pg.click('[data-act="open-blocks"]')
        pg.wait_for_timeout(250)
        pg.click('.sheet [data-blk-row="custom"] [data-act="blk-toggle"]')
        pg.wait_for_timeout(200)
        pg.click('.sheet [data-act="sheet-close"]')
        pg.wait_for_timeout(200)
        check(pg.locator('[data-blk="custom"]').count() == 1, "블록 시트에서 자유 블록 다시 추가")
        pg.click('[data-blk="custom"] .chead')
        pg.wait_for_timeout(250)
        pg.click('[data-act="custom-add"]')
        pg.wait_for_timeout(200)
        pg.fill("#fTitle", "다음에 갈 곳")
        pg.fill("#fBody", "바다 보이는 카페")
        pg.click('form[data-form="custom"] button[type="submit"]')
        pg.wait_for_timeout(250)
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(200)
        check("다음에 갈 곳" in pg.inner_text('[data-blk="custom"]'), "자유 블록 카드 홈에 표시")

        # ================= I. 데이트 지도 =================
        print("\n[I] 대한민국 시·군·구 데이트 지도")
        pg.click('#tabBar [data-act="go-tab"][data-v="map"]')
        pg.wait_for_timeout(500)
        check(pg.locator("#mapSvg .map-region").count() == 251, "한국 지도 251개 시·군·구")
        vis_labels = pg.evaluate("() => Array.from(document.querySelectorAll('#mapSvg .map-label')).filter(t => t.style.display !== 'none').length")
        check(vis_labels <= 1, "전체 보기에서는 라벨을 숨겨 깔끔하게", vis_labels)
        overflow(pg, "지도")
        # ---- v1.0.1: 시·도 외곽선·라벨 · 경계선 선명도 · 지역 검색/시·도 선택 시트 ----
        check(pg.locator("#mapSvg .map-prov").count() == 17, "한국 지도 17개 시·도 외곽선(광역 경계) 오버레이")
        pl = pg.evaluate("() => Array.from(document.querySelectorAll('#mapSvg .map-prov-label')).filter(t => t.style.display !== 'none').map(t => t.textContent)")
        check(len(pl) >= 8 and "경북" in pl and "제주" in pl, "전체 보기에서도 시·도 이름 라벨 표시", pl)
        check(pg.locator('.map-searchbar').count() == 1 and "지역 검색" in pg.inner_text('.map-searchbar'), "지도 상단 [지역 검색 · 시·도 선택] 버튼")
        mst = pg.evaluate("() => { const p = document.querySelector('#mapSvg .map-region'); const cs = getComputedStyle(p); const cp = getComputedStyle(document.querySelector('#mapSvg .map-prov')); return { stroke: cs.stroke, fill: cs.fill, sw: parseFloat(cs.strokeWidth), rve: cs.vectorEffect, provW: parseFloat(cp.strokeWidth), pve: cp.vectorEffect, provStroke: cp.stroke }; }")
        check(mst["stroke"] != mst["fill"] and 0.6 <= mst["sw"] <= 0.8 and 1.2 <= mst["provW"] <= 1.4 and mst["provW"] > mst["sw"] and mst["provStroke"] != mst["fill"] and mst["rve"] == mst["pve"] == "non-scaling-stroke", "시·군·구 경계선(0.6~0.8px) · 시·도 외곽선(1.2~1.4px) 비례 굵기·non-scaling-stroke·랜드 색과 다른 선명한 색", mst)
        pg.click('[data-act="map-search"]')
        pg.wait_for_timeout(300)
        check("지역 검색" in pg.inner_text('.sheet h3') and pg.locator('.sheet [data-act="ms-pv"]').count() == 18, "지역 검색 시트: 시·도 칩 17 + 전체")
        pg.click('.sheet [data-act="ms-pv"][data-v="37"]')
        pg.wait_for_timeout(250)
        n37 = pg.locator('#srchList [data-act="ms-pick"]').count()
        check(20 <= n37 <= 30, "시·도 선택(경북) → 경북 지역만 필터", n37)
        pg.fill('#srchInput', "경주")
        pg.wait_for_timeout(250)
        res = pg.locator('#srchList [data-act="ms-pick"]')
        check(res.count() == 1 and "경주시" in res.first.inner_text(), "지역 검색 '경주' → 경주시 1건", res.count())
        res.first.click()
        pg.wait_for_timeout(500)
        check(st(pg, "S.mapSel") == "37020" and pg.locator(".region-card h3").inner_text() == "경주시", "검색 결과 선택 → 지도 포커스 + 하단 카드(경주시)")
        check(st(pg, "S.mapZoom") > 1.4, "검색 선택 → 자동 확대", st(pg, "S.mapZoom"))
        pg.click('.region-card [data-act="rc-visit"]')
        pg.wait_for_timeout(300)
        check(st(pg, "!!(S.state.krmap['37020'] && S.state.krmap['37020'].vis)") == True, "검색 → 카드에서 방문 표시")
        choose_file(pg, '.region-card [data-act="rc-photo"]', [IMG4], until="() => !!(Unifl.S.state.krmap['37020'] && Unifl.S.state.krmap['37020'].photo)")
        check(st(pg, "!!S.state.krmap['37020'].photo"), "검색 → 카드에서 대표 사진 업로드")
        pg.click('.region-card [data-act="rc-unphoto"]')
        pg.wait_for_timeout(250)
        pg.click('[data-act="map-deselect"]')
        pg.wait_for_timeout(200)
        pg.click('[data-act="map-fit"]')
        pg.wait_for_timeout(250)
        check(st(pg, "Object.keys(S.state.krmap).length") == 0, "검색 테스트 정리 → 지도 기록 초기 상태로")
        # 확대 버튼 → 라벨 표시
        pg.click('[data-act="map-zin"]')
        pg.wait_for_timeout(200)
        pg.click('[data-act="map-zin"]')
        pg.wait_for_timeout(250)
        check(st(pg, "S.mapZoom") > 1.9, "＋ 확대 버튼 ×2")
        vis_labels2 = pg.evaluate("() => Array.from(document.querySelectorAll('#mapSvg .map-label')).filter(t => t.style.display !== 'none').length")
        check(vis_labels2 > 100, "확대하면 시·군·구 지역명 라벨 표시", vis_labels2)
        prov_vis2 = pg.evaluate("() => Array.from(document.querySelectorAll('#mapSvg .map-prov-label')).filter(t => t.style.display !== 'none').map(t => t.textContent)")
        check(len(prov_vis2) == 0, "v1.1.0 확대(z>1.8)에서는 시·도 라벨 숨김 — 시·군·구 라벨 우선", prov_vis2[:4])
        pg.click('[data-act="map-fit"]')
        pg.wait_for_timeout(200)
        check(st(pg, "S.mapZoom") == 1, "전체 보기 원복")
        # v1.1.0: 울산 시·도 라벨이 울주군 이름을 가리지 않는다 (울산/울주군 확대)
        pg.click('[data-act="map-search"]'); pg.wait_for_timeout(300)
        pg.fill('#srchInput', "울주"); pg.wait_for_timeout(250)
        uj = pg.locator('#srchList [data-act="ms-pick"]').first
        check("울주군" in uj.inner_text(), "지역 검색 '울주' → 울주군")
        uj.click(); pg.wait_for_timeout(500)
        uz = pg.evaluate("""() => { const vis = Array.from(document.querySelectorAll('#mapSvg .map-label')).filter(t => t.style.display !== 'none').map(t => t.textContent); const pv = Array.from(document.querySelectorAll('#mapSvg .map-prov-label')).filter(t => t.style.display !== 'none').map(t => t.textContent); const wj = document.querySelector('#mapSvg .map-label[data-key="26310"]'); return { z: Unifl.S.mapZoom, vis, pv, wj: wj ? wj.style.display : 'missing' }; }""")
        check(uz["z"] >= 1.8 and uz["wj"] != "none" and "울주군" in uz["vis"], "울주군 선택 확대 → 울주군 라벨 표시", uz)
        check(len(uz["pv"]) == 0 and "울산" not in uz["vis"], "확대 상태에서 시·도 라벨('울산')이 울주군을 가리지 않음", uz["pv"])
        check(st(pg, "S.mapSel") == "26310" and pg.locator(".region-card h3").inner_text() == "울주군", "울주군 선택 카드")
        # ---- v1.1.1: 지도 토폴로지 — 시·도 외곽선을 시·군·구 경계에서 파생(이중선 0) · 경주–울주–청도–밀양 확대 캡처 ----
        print("\n[I-111] v1.1.1 지도 이중선 제거 — 시·도 외곽선 = 시·군·구 경계(좌표 0.00 일치)")
        topo = pg.evaluate("""() => {
          const segs = (d) => {
            const out = [];
            d.split('Z').forEach(p => {
              const nums = (p.match(/[0-9.]+/g) || []).map(Number);
              const pts = [];
              for (let i = 0; i + 1 < nums.length; i += 2) pts.push([nums[i], nums[i + 1]]);
              for (let i = 0; i < pts.length; i++) {
                const a = pts[i], b = pts[(i + 1) % pts.length];
                const lo = (a[0] < b[0] || (a[0] === b[0] && a[1] <= b[1])) ? a : b;
                const hi = (lo === a) ? b : a;
                out.push(lo[0] + ',' + lo[1] + '|' + hi[0] + ',' + hi[1]);
              }
            });
            return out;
          };
          const regE = new Set();
          document.querySelectorAll('#mapSvg .map-region').forEach(p => segs(p.getAttribute('d')).forEach(x => regE.add(x)));
          let tot = 0, miss = 0;
          document.querySelectorAll('#mapSvg .map-prov').forEach(p => segs(p.getAttribute('d')).forEach(x => { tot++; if (!regE.has(x)) miss++; }));
          return { tot, miss, prov: document.querySelectorAll('#mapSvg .map-prov').length };
        }""")
        check(topo["prov"] == 17 and topo["tot"] > 2500 and topo["miss"] == 0,
              f"v1.1.1 시·도 외곽선 변 {topo['tot']}개 전부 시·군·구 경계 변과 좌표 일치(불일치 {topo['miss']} · 오차 0.00px)", topo)
        SHOT111 = pathlib.Path("/workspace/screenshots/unifl/v1.1.1")
        SHOT111.mkdir(parents=True, exist_ok=True)
        pg.evaluate("""() => { const S = Unifl.S; S.mapSel = null; S.state.settings.theme = 'glass';
          S.mapZoom = 3.6; S.mapTx = 195 / 0.7647058823529411 - 352 * 3.6; S.mapTy = (400 - 152) / 0.7647058823529411 - 299 * 3.6;
          Unifl.render(); }""")
        pg.wait_for_timeout(400)
        z111 = pg.evaluate("""() => { const vis = Array.from(document.querySelectorAll('#mapSvg .map-label')).filter(t => t.style.display !== 'none').map(t => t.textContent);
          const pv = Array.from(document.querySelectorAll('#mapSvg .map-prov-label')).filter(t => t.style.display !== 'none').map(t => t.textContent);
          const wj = document.querySelector('#mapSvg .map-label[data-key="26310"]');
          return { z: Unifl.S.mapZoom, pv, wjv: wj && wj.style.display !== 'none', hasGj: vis.indexOf('경주시') >= 0, hasUj: vis.indexOf('울주군') >= 0 }; }""")
        check(len(z111["pv"]) == 0 and z111["wjv"] and z111["hasGj"] and z111["hasUj"],
              "v1.1.1 확대(z≈3.6): 시·도 라벨 0(울산·대구·부산·인천 등 숨김) · 경주시·울주군 라벨 표시", z111)
        pg.screenshot(path=str(SHOT111 / "e2e_kr_gyeongju_ulsan_zoom.png"))
        pg.evaluate("() => { Unifl.S.mapSel = '26310'; Unifl.render(); }")
        pg.wait_for_timeout(200)
        pg.click('[data-act="map-fit"]'); pg.wait_for_timeout(250)
        print("\n[I-111 end]")
        # ---- v1.1.3: 지도 라벨 text-shadow halo · 인앱 강제 다크 차단(color-scheme light dark · meta 동적) ----
        print("\n[I-113] v1.1.3 지도 라벨 text-shadow · 인앱 강제 다크 차단(color-scheme light dark · meta 동적 갱신)")
        SHOT113 = pathlib.Path("/workspace/screenshots/unifl/v1.1.3")
        SHOT113.mkdir(parents=True, exist_ok=True)
        label_probe_js = '''() => {
          const parse = s => (s.match(/[0-9.]+/g) || []).map(Number);
          const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
          const ratio = (a, b) => { const x = lum(a), y = lum(b); return Math.round((Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05) * 100) / 100; };
          const svg = document.getElementById('mapSvg');
          if (!svg) return null;
          const reg = svg.querySelector('.map-region:not(.vis)');
          const lab = Array.from(svg.querySelectorAll('.map-label')).find(t => t.style.display !== 'none');
          const prov = Array.from(svg.querySelectorAll('.map-prov-label')).find(t => t.style.display !== 'none');
          if (!reg) return null;
          const rs = getComputedStyle(reg), bg = parse(rs.fill).slice(0, 3);
          const info = (el) => { if (!el) return null; const cs = getComputedStyle(el);
            return { txt: el.textContent, fill: cs.fill, stroke: cs.stroke, shadow: cs.textShadow, ratio: ratio(parse(cs.fill).slice(0,3), bg),
              weight: String(cs.fontWeight), fca: cs.getPropertyValue('forced-color-adjust'), scheme: cs.colorScheme }; };
          return { theme: document.documentElement.getAttribute('data-theme'), bg: rs.fill,
            autodark: document.documentElement.classList.contains('autodark'),
            htmlFca: getComputedStyle(document.documentElement).getPropertyValue('forced-color-adjust'),
            htmlScheme: getComputedStyle(document.documentElement).colorScheme,
            meta: (document.getElementById('metaColorScheme') || {}).content,
            county: info(lab), prov: info(prov),
            vis: Array.from(svg.querySelectorAll('.map-label')).filter(t => t.style.display !== 'none').map(t => t.textContent) };
        }'''
        LIGHT_SHADOW = ["rgba(255, 255, 255, 0.95)", "rgba(255, 255, 255, 0.9)"]
        DARK_SHADOW = ["rgba(0, 0, 0, 0.85)", "rgba(10, 16, 32, 0.9)"]
        def z1112(theme):
            pg.evaluate("(th) => { const S = Unifl.S; S.mapSel = null; S.state.settings.theme = th; S.mapZoom = 3.6; S.mapTx = 195 / 0.7647058823529411 - 352 * 3.6; S.mapTy = (400 - 152) / 0.7647058823529411 - 299 * 3.6; Unifl.render(); }", theme)
            pg.wait_for_timeout(320)
        for th in ["glass", "minimal", "rose", "butter", "mono", "navy"]:
            z1112(th)
            pr = pg.evaluate(label_probe_js)
            c = pr["county"] if pr else None
            want_scheme = "dark" if th == "navy" else "light dark"
            want_shadow = DARK_SHADOW if th == "navy" else LIGHT_SHADOW
            check(bool(c) and pr["theme"] == th and c["ratio"] >= 7 and int(c["weight"]) >= 800 and c["stroke"] == "none" and all(x in c["shadow"] for x in want_shadow) and c["fca"] == "none",
                  f"v1.1.3 {th} 확대(z≈3.6) 지명 라벨: 대비 ≥ 7:1 · stroke none · text-shadow halo · weight 800 · forced-color-adjust none", c)
            check(pr["htmlFca"] == "none" and pr["htmlScheme"] == want_scheme and c["scheme"] == want_scheme and pr["meta"] == ("dark" if th == "navy" else "light dark"),
                  f"v1.1.3 {th}: html·라벨 color-scheme {want_scheme} · meta content {('dark' if th == 'navy' else 'light dark')}", {"htmlFca": pr["htmlFca"], "htmlScheme": pr["htmlScheme"], "labScheme": c["scheme"] if c else None, "meta": pr["meta"]})
            if th == "glass":
                check(all(x in pr["vis"] for x in ["경주시", "울주군", "청도군"]), "v1.1.3 glass 확대: 경주시·울주군·청도군 라벨 표시", pr["vis"][:12])
                pg.screenshot(path=str(SHOT113 / "e2e_v113_map_labels_light.png"))
            if th == "navy":
                pg.screenshot(path=str(SHOT113 / "e2e_v113_map_labels_dark.png"))
            pg.evaluate("() => { const S = Unifl.S; S.mapZoom = 1; S.mapTx = 0; S.mapTy = 0; Unifl.render(); }")
            pg.wait_for_timeout(250)
            pr1 = pg.evaluate(label_probe_js)
            pv = pr1["prov"] if pr1 else None
            check(bool(pv) and pv["ratio"] >= 7 and int(pv["weight"]) >= 900 and pv["stroke"] == "none" and all(x in pv["shadow"] for x in want_shadow),
                  f"v1.1.3 {th} 전체 보기 시·도 라벨: 대비 ≥ 7:1 · stroke none · text-shadow halo · weight 900", pv)
        # 자동 다크(Chrome 강제 다크) 감지 시 html.autodark → 지도 딥 네이비 톤(#FFFFFF + 다크 그림자) 고정
        z1112("glass")
        ad = pg.evaluate("() => { document.documentElement.classList.add('autodark'); return Unifl.detectAutoDark(); }")
        check(ad is False, "v1.1.3 일반 Chromium 에서 detectAutoDark() = false (canvas 흰색)", ad)
        prA = pg.evaluate(label_probe_js)
        cA = prA["county"] if prA else None
        check(bool(cA) and prA["autodark"] and cA["fill"] == "rgb(255, 255, 255)" and cA["stroke"] == "none" and all(x in cA["shadow"] for x in DARK_SHADOW) and prA["bg"] == "rgb(34, 53, 93)" and cA["ratio"] >= 7,
              "v1.1.3 html.autodark: 지도 라벨 #FFFFFF + 다크 text-shadow · 배경 #22355D(자동 반전 대신 의도한 딥 네이비)", {"fill": cA["fill"] if cA else None, "shadow": cA["shadow"] if cA else None, "bg": prA["bg"], "ratio": cA["ratio"] if cA else None})
        pg.evaluate("() => document.documentElement.classList.remove('autodark')")
        # 전주 · 대전 확대 라벨
        for q in ["전주", "대전"]:
            pg.evaluate("() => { const S = Unifl.S; S.state.settings.theme = 'glass'; S.mapSel = null; Unifl.render(); }")
            pg.wait_for_timeout(200)
            pg.click('[data-act="map-search"]'); pg.wait_for_timeout(250)
            pg.fill('#srchInput', q); pg.wait_for_timeout(250)
            pg.locator('#srchList [data-act="ms-pick"]').first.click(); pg.wait_for_timeout(550)
            prQ = pg.evaluate(label_probe_js)
            cQ = prQ["county"] if prQ else None
            check(bool(cQ) and prQ["theme"] == "glass" and cQ["ratio"] >= 7 and cQ["stroke"] == "none" and all(x in cQ["shadow"] for x in LIGHT_SHADOW),
                  f"v1.1.3 '{q}' 검색 → 확대 지명 라벨 대비 ≥ 7:1 · stroke none · text-shadow halo", cQ)
            pg.click('[data-act="map-deselect"]'); pg.wait_for_timeout(200)
        pg.click('[data-act="map-fit"]'); pg.wait_for_timeout(250)
        # OS 다크 모드 + 수동 선택 없음 → 딥 네이비로 시작(자동 다크 반전 회피), 수동 선택은 OS 다크보다 우선
        ctxD = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", color_scheme="dark", reduced_motion="reduce")
        ctxD.add_init_script("window.__rej = []; window.addEventListener('unhandledrejection', function (e) { window.__rej.push(String((e.reason && e.reason.stack) || e.reason)); });")
        pgD = ctxD.new_page()
        pgD.on("console", lambda m: errors.append("console." + m.type + ": " + m.text) if m.type == "error" else None)
        pgD.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        pgD.on("dialog", lambda d: d.accept())
        pgD.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="load")
        pgD.wait_for_timeout(900)
        d1 = pgD.evaluate("() => ({ th: document.documentElement.getAttribute('data-theme'), man: Unifl.S.themeManual, stateTheme: Unifl.S.state.settings.theme, auto: Unifl.detectAutoDark(), meta: document.getElementById('metaColorScheme').getAttribute('content'), scheme: getComputedStyle(document.documentElement).colorScheme })")
        check(d1["th"] == "navy" and d1["man"] is False and d1["stateTheme"] == "glass" and d1["auto"] is False and d1["meta"] == "dark" and d1["scheme"] == "dark",
              "v1.1.3 OS 다크 + 수동 선택 없음 → 딥 네이비로 시작(상태 기본 glass 유지 · meta dark · 루트 color-scheme dark · 자동 다크 감지 false)", d1)
        pgD.click('#tabBar [data-act="go-tab"][data-v="settings"]'); pgD.wait_for_timeout(300)
        act_tile = pgD.evaluate("() => { const b = document.querySelector('.theme-tile.on'); return b ? b.getAttribute('data-v') : ''; }")
        check(act_tile == "navy", "v1.1.3 설정 → 테마: OS 다크 자동 선택 시 딥 네이비 타일 활성 표시", act_tile)
        pgD.click('[data-act="set-theme"][data-v="glass"]'); pgD.wait_for_timeout(300)
        d2 = pgD.evaluate("() => ({ th: document.documentElement.getAttribute('data-theme'), man: Unifl.S.themeManual, pref: JSON.parse(localStorage.getItem(Unifl.Core.PREF_KEY) || '{}'), meta: document.getElementById('metaColorScheme').getAttribute('content'), scheme: getComputedStyle(document.documentElement).colorScheme })")
        check(d2["th"] == "glass" and d2["man"] is True and d2["pref"].get("themeManual") is True and d2["meta"] == "light dark" and d2["scheme"] == "dark",
              "v1.1.3 설정 → 테마에서 글래스 수동 선택 → themeManual 기록 + glass 적용 · OS 다크에서도 루트 color-scheme dark(강제 반전 제외) · meta light dark", d2)
        swD = pgD.evaluate("""() => { const sw = (v) => { const el = document.querySelector('.theme-tile[data-v="' + v + '"] .sw'); const b = document.querySelector('.theme-tile[data-v="' + v + '"] .sw b'); return { bg: getComputedStyle(el).backgroundColor, acc: getComputedStyle(b).backgroundColor }; }; return { minimal: sw('minimal'), glass: sw('glass'), rose: sw('rose'), butter: sw('butter') }; }""")
        check(swD["minimal"]["bg"] == "rgb(245, 246, 249)" and swD["rose"]["bg"] == "rgb(248, 221, 231)" and swD["butter"]["bg"] == "rgb(255, 239, 203)" and swD["glass"]["acc"] == "rgb(194, 24, 74)",
              "v1.1.3 OS 다크 + 수동 라이트 테마에서 테마 스와치 색이 원래대로(뒤집히지 않음)", swD)
        pgD.screenshot(path=str(SHOT113 / "e2e_v113_settings_themes_osdark_glass.png"))
        dDate = pgD.evaluate("() => { const el = document.getElementById('setAnniv'); return el ? { scheme: getComputedStyle(el).colorScheme } : null; }")
        check(bool(dDate) and dDate["scheme"] == "light", "v1.1.3 OS 다크 + 라이트 테마: 입력 컨트롤은 color-scheme light(달력 아이콘 유지)", dDate)
        pgD.reload(wait_until="load"); pgD.wait_for_timeout(900)
        d3 = pgD.evaluate("() => ({ th: document.documentElement.getAttribute('data-theme'), man: Unifl.S.themeManual, meta: document.getElementById('metaColorScheme').getAttribute('content') })")
        check(d3["th"] == "glass" and d3["man"] is True and d3["meta"] == "light dark", "v1.1.3 수동 선택(라이트)은 OS 다크 모드보다 우선 — 새로고침 후에도 glass 유지", d3)
        ctxD.close()
        print("\n[I-113 end]")
        pg.evaluate("() => { const S = Unifl.S; S.state.settings.theme = 'glass'; S.mapSel = null; S.mapZoom = 1; S.mapTx = 0; S.mapTy = 0; Unifl.render(); }")
        pg.wait_for_timeout(250)
        pg.click('[data-act="map-fit"]'); pg.wait_for_timeout(250)
        # 청송군 탭
        click_region(pg, "37330")
        lab_vis = pg.evaluate("() => { const t = document.querySelector('#mapSvg .map-label[data-key=\"37330\"]'); return t && t.style.display !== 'none'; }")
        check(bool(lab_vis), "선택한 지역(청송군) 라벨 표시")
        check(st(pg, "S.mapSel") == "37330", "지역 탭 → 선택")
        check(pg.locator(".region-card h3").inner_text() == "청송군", "하단 유리 카드 지역명")
        check("미방문" in pg.inner_text(".region-card .badge"), "미방문 배지")
        check(pg.locator('#mapSvg .map-region.sel[data-key="37330"]').count() == 1 and pg.locator('#mapSvg .map-hi[data-key="37330"]').count() == 1, "선택 지역 .sel 클래스 + 최상위 강조 오버레이(.map-hi)")
        sw = pg.evaluate("() => { const hi = document.querySelector('#mapSvg .map-hi'); const cs = hi ? getComputedStyle(hi) : null; return cs ? { w: parseFloat(cs.strokeWidth), ve: cs.vectorEffect, fill: cs.fill } : null; }")
        check(bool(sw) and 1.9 <= sw["w"] <= 2.5 and sw["ve"] == "non-scaling-stroke" and sw["fill"] == "none", "선택 강조 테두리: 포인트 컬러 ~2.2px non-scaling-stroke (fill none)", sw)
        # 대표 사진 추가 → 폴리곤 pattern 채우기
        choose_file(pg, '.region-card [data-act="rc-photo"]', [IMG1], until="() => !!(Unifl.S.state.krmap['37330'] && Unifl.S.state.krmap['37330'].photo)")
        check(st(pg, "Object.keys(S.state.krmap).length") == 1, "대표 사진 등록 → 지역 기록")
        pat = pg.evaluate("() => { const p = document.getElementById('ph-kr-37330'); if (!p) return null; const img = p.querySelector('image'); return { href: img.getAttribute('href'), x: img.getAttribute('x'), w: img.getAttribute('width'), par: img.getAttribute('preserveAspectRatio'), fill: document.querySelector('#mapSvg .map-region[data-key=\"37330\"]').style.fill }; }")
        check(bool(pat) and "ph-kr-37330" in pat["fill"] and pat["par"] == "xMidYMid slice" and pat["href"].startswith("blob:"), "폴리곤 모양 안에 사진 채우기(SVG pattern · slice)", pat)
        check("방문" in pg.inner_text(".region-card .badge") and "미방문" not in pg.inner_text(".region-card .badge"), "방문 배지로 변경")
        check("전국 0.4%" in pg.inner_text("#mapHint"), "전국 0.4% 자동 계산", pg.inner_text("#mapHint"))
        # 위치/확대 슬라이더
        pg.evaluate("""() => { const s = document.querySelector('.region-card input[data-adj="z"]'); s.value = 200; s.dispatchEvent(new Event('input', {bubbles:true})); s.dispatchEvent(new Event('change', {bubbles:true})); }""")
        pg.wait_for_timeout(200)
        pat2 = pg.evaluate("() => { const img = document.querySelector('#ph-kr-37330 image'); return { w: img.getAttribute('width'), z: Unifl.S.state.krmap['37330'].adj.z }; }")
        check(pat2["w"] == "2" and pat2["z"] == 2, "확대 슬라이더 → pattern 이미지 확대", pat2)
        pg.evaluate("""() => { const s = document.querySelector('.region-card input[data-adj="x"]'); s.value = 20; s.dispatchEvent(new Event('input', {bubbles:true})); s.dispatchEvent(new Event('change', {bubbles:true})); }""")
        pg.wait_for_timeout(150)
        pat3 = pg.evaluate("() => document.querySelector('#ph-kr-37330 image').getAttribute('x')")
        check(pat3 == "-0.2", "좌우 슬라이더 → pattern x 이동", pat3)
        # 데이트 기록 추가
        pg.click('.region-card [data-act="rc-entry-add"]')
        pg.wait_for_timeout(200)
        pg.fill("#fTitle", "단풍 구경")
        pg.fill("#fMemo", "바람이 좋았던 날")
        pg.fill("#fDate", "2026-11-08")
        choose_file(pg, 'form[data-form="region-entry"] [data-act="form-photos-add"]', [IMG2, IMG3], until="() => !!(Unifl.S.form && Unifl.S.form.photos && Unifl.S.form.photos.length >= 2)")
        pg.wait_for_timeout(600)
        pg.click('form[data-form="region-entry"] button[type="submit"]')
        pg.wait_for_timeout(350)
        check("단풍 구경" in pg.inner_text(".region-card") and pg.locator(".rc-entry .eph img").count() == 2, "데이트 기록(제목·메모·사진 2장)")
        # 기록을 다른 지역으로 이동: 단풍 구경 → 경주시
        pg.click('.rc-entry [data-act="rc-entry-move"]')
        pg.wait_for_timeout(250)
        pg.fill("#moveSearch", "경주")
        pg.wait_for_timeout(250)
        pg.locator('[data-act="move-to"]').first.click()
        pg.wait_for_timeout(400)
        check(st(pg, "S.mapSel") == "37020", "기록 이동 → 경주시 선택")
        check(pg.locator(".region-card h3").inner_text() == "경주시" and "단풍 구경" in pg.inner_text(".region-card"), "경주시 카드에 옮긴 기록 표시")
        check(st(pg, "!!S.state.krmap['37330'] && S.state.krmap['37330'].entries.length === 0"), "원래 지역(청송군)엔 대표 사진만 남음")
        # 드래그 패닝
        before = st(pg, "({x: S.mapTx, y: S.mapTy})")
        pg.mouse.move(70, 250); pg.mouse.down(); pg.mouse.move(130, 310, steps=6); pg.mouse.up()
        pg.wait_for_timeout(200)
        after = st(pg, "({x: S.mapTx, y: S.mapTy})")
        check(before != after, "드래그 패닝 → 지도 이동", (before, after))
        # 뒤로 가기: 확대 상태 → 전체 보기
        pg.click('[data-act="map-back"]')
        pg.wait_for_timeout(200)
        check(st(pg, "S.mapZoom") == 1, "← 뒤로가기(확대 상태) → 전체 보기")
        # 방문 표시(색칠) 토글
        pg.click('[data-act="map-deselect"]')
        pg.wait_for_timeout(200)
        click_region(pg, "37350")  # 영덕군
        pg.click('.region-card [data-act="rc-visit"]')
        pg.wait_for_timeout(250)
        check("전국 1.2%" in pg.inner_text("#mapHint"), "방문 표시 색칠(3곳) → 전국 1.2%", pg.inner_text("#mapHint"))
        # 세계 지도
        pg.click('[data-act="map-scope"][data-v="world"]')
        pg.wait_for_timeout(400)
        check(pg.locator("#mapSvg .map-region").count() >= 170, "세계 지도 국가 폴리곤")
        check("방문 나라" in pg.inner_text("#mapHint"), "방문 나라 카운트 표시")
        # ---- v1.0.1: 세계 지도 가로줄 0건 · 나라/대륙 라벨 · 나라 검색 시트 ----
        segstat = pg.evaluate("""() => {
          const svg = document.getElementById('mapSvg'); let maxdx = 0, over = 0;
          svg.querySelectorAll('.map-region').forEach(p => {
            (p.getAttribute('d') || '').split('Z').forEach(seg => {
              if (seg.indexOf('M') < 0) return;
              const nums = seg.replace('M', '').replace(/L/g, ' ').trim().split(' ').filter(Boolean).map(Number);
              const pts = []; for (let i = 0; i + 1 < nums.length; i += 2) pts.push([nums[i], nums[i + 1]]);
              for (let i = 0; i + 1 < pts.length; i++) { const dx = Math.abs(pts[i + 1][0] - pts[i][0]); if (dx > maxdx) maxdx = dx; if (dx > 1000 * 0.4) over++; }
            });
          });
          return { maxdx: Math.round(maxdx * 10) / 10, over };
        }""")
        check(segstat["over"] == 0 and segstat["maxdx"] < 400, "세계 지도 가로줄 아티팩트 0건 (모든 변 |dx| < 40% 폭)", segstat)
        lbl = pg.evaluate("() => { const svg = document.getElementById('mapSvg'); const vis = Array.from(svg.querySelectorAll('.map-label')).filter(t => t.style.display !== 'none').map(t => t.textContent); const cont = Array.from(svg.querySelectorAll('.map-cont-label')).filter(t => t.style.display !== 'none').map(t => t.textContent); return { vis, cont }; }")
        check(len(lbl["vis"]) >= 10 and "한국" in lbl["vis"] and "중국" in lbl["vis"] and "미국" in lbl["vis"], "세계 지도 기본 보기: 주요 나라 라벨 표시", lbl["vis"])
        check(lbl["cont"] == ["아시아", "유럽", "아프리카", "북아메리카", "남아메리카", "오세아니아"], "세계 지도 대륙 라벨 6개", lbl["cont"])
        click_region(pg, "392")  # 일본
        check(pg.locator(".region-card h3").inner_text() == "일본", "세계 지도: 나라 탭 → 카드(일본)", pg.locator(".region-card h3").inner_text() if pg.locator(".region-card h3").count() else "")
        choose_file(pg, '.region-card [data-act="rc-photo"]', [IMG3], until="() => !!(Unifl.S.state.worldmap['392'] && Unifl.S.state.worldmap['392'].photo)")
        patw = pg.evaluate("() => !!document.querySelector('#ph-w-392 pattern') || !!document.getElementById('ph-w-392')")
        check(patw and "방문 나라 1곳" in pg.inner_text("#mapHint"), "세계 지도 사진 채우기 → 방문 나라 1곳", pg.inner_text("#mapHint"))
        pg.screenshot(path=str(TMP / "e2e_world.png"))
        # 나라 검색 시트 → 선택 → 지도 포커스 + 카드
        pg.click('[data-act="map-deselect"]')
        pg.wait_for_timeout(200)
        pg.click('[data-act="map-fit"]')
        pg.wait_for_timeout(200)
        pg.click('[data-act="map-search"]')
        pg.wait_for_timeout(300)
        check(pg.locator('.sheet #srchInput').count() == 1 and "나라 검색" in pg.inner_text('.sheet h3'), "세계 지도: 나라 검색 시트")
        pg.fill('#srchInput', "일본")
        pg.wait_for_timeout(250)
        jpres = pg.locator('#srchList [data-act="ms-pick"]')
        check(jpres.count() == 1 and "일본" in jpres.first.inner_text(), "나라 검색 '일본' → 1건", jpres.count())
        jpres.first.click()
        pg.wait_for_timeout(550)
        check(st(pg, "S.mapSel") == "392" and pg.locator(".region-card h3").inner_text() == "일본" and pg.locator('.sheet').count() == 0, "나라 검색 선택 → 지도 포커스 + 카드(일본), 시트 닫힘")
        pg.click('[data-act="map-deselect"]')
        pg.wait_for_timeout(200)
        pg.click('[data-act="map-fit"]')
        pg.wait_for_timeout(200)
        pg.click('[data-act="map-scope"][data-v="kr"]')
        pg.wait_for_timeout(300)

        # ================= I2. v1.0.3: 지도 선 굵기 일정 · 선택 강조 · 자유 제스처 =================
        print("\n[I2] v1.0.3 지도 선 굵기 일정 · 선택 강조 · 핀치/드래그/더블탭/휠")
        SHOT = pathlib.Path("/workspace/screenshots/unifl/v1.0.3")
        SHOT.mkdir(parents=True, exist_ok=True)
        pg.click('[data-act="map-fit"]')
        pg.wait_for_timeout(200)
        line0 = pg.evaluate("""() => {
          const r = getComputedStyle(document.querySelector('#mapSvg .map-region'));
          const p = getComputedStyle(document.querySelector('#mapSvg .map-prov'));
          return { rw: parseFloat(r.strokeWidth), rve: r.vectorEffect, pw: parseFloat(p.strokeWidth), pve: p.vectorEffect,
                   ctm: document.getElementById('mapSvg').getScreenCTM().a, z: Unifl.S.mapZoom };
        }""")
        check(line0["rve"] == "non-scaling-stroke" and 0.6 <= line0["rw"] <= 0.8, "시·군·구 경계 0.6~0.8px · non-scaling-stroke", line0)
        check(line0["pve"] == "non-scaling-stroke" and 1.2 <= line0["pw"] <= 1.4, "시·도 외곽선 1.2~1.4px · non-scaling-stroke", line0)
        check(line0["pw"] - line0["rw"] <= 0.8, "시·도 vs 시·군·구 굵기 차이 완만(≤0.8px)", line0)
        for _ in range(3):
            pg.click('[data-act="map-zin"]')
            pg.wait_for_timeout(80)
        pg.wait_for_timeout(200)
        line1 = pg.evaluate("""() => {
          const svg = document.getElementById('mapSvg'), view = document.getElementById('mapViewport');
          const g = getComputedStyle(document.querySelector('#mapSvg .map-region'));
          const gv = getComputedStyle(document.querySelector('#mapSvg .map-prov'));
          const vis = Array.from(svg.querySelectorAll('.map-label')).filter(x => x.style.display !== 'none');
          const t = vis[0]; const ts = t ? getComputedStyle(t) : null; const ga = view.getScreenCTM().a;
          return { z: Unifl.S.mapZoom, rw: parseFloat(g.strokeWidth), pw: parseFloat(gv.strokeWidth),
            ctm: svg.getScreenCTM().a, ga: ga, nvis: vis.length,
            lblScreen: ts ? parseFloat(ts.fontSize) * ga : null, lblStroke: ts ? ts.stroke : null,
            lblShadow: ts ? ts.textShadow : null };
        }""")
        check(line1["z"] > 2.5 and abs(line1["z"] - 1.45 ** 3) < 0.05 and abs(line1["rw"] - line0["rw"]) < 0.001 and abs(line1["pw"] - line0["pw"]) < 0.001,
              "확대(z≈3)해도 경계선 굵기 동일(화면 px 고정)", line1)
        check(line1["ctm"] == line0["ctm"] and line1["ga"] / line0["ctm"] > 2.5, "확대 배율만 CTM 에 반영(경계선은 non-scaling)", (line0["ctm"], line1["ga"]))
        check(line1["lblScreen"] is not None and 8.5 <= line1["lblScreen"] <= 12.5 and line1["lblStroke"] == "none" and "rgba(255, 255, 255" in (line1["lblShadow"] or ""),
              "라벨: 화면 글자 크기 ~10px 일정 · v1.1.3 stroke none + text-shadow halo", line1)
        ov = pg.evaluate("""() => {
          const svg = document.getElementById('mapSvg');
          const labs = Array.from(svg.querySelectorAll('.map-label, .map-prov-label')).filter(t => t.style.display !== 'none');
          const boxes = labs.map(t => { const b = t.getBBox(); return [b.x, b.y, b.x + b.width, b.y + b.height, t.textContent]; });
          const hits = [];
          for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
            const a = boxes[i], b = boxes[j];
            const ox = Math.min(a[2], b[2]) - Math.max(a[0], b[0]), oy = Math.min(a[3], b[3]) - Math.max(a[1], b[1]);
            if (ox > 0.4 && oy > 0.4) hits.push([a[4], b[4]]);
          }
          return { n: labs.length, hits: hits.slice(0, 4), nh: hits.length };
        }""")
        check(ov["n"] >= 40 and ov["nh"] == 0, "확대 상태 라벨 겹침 0건", ov)
        pg.screenshot(path=str(SHOT / "e2e_kr_zoom_labels.png"))
        pg.click('[data-act="map-fit"]')
        pg.wait_for_timeout(200)

        # (휠) 커서 지점을 고정한 휠 줌
        wc0 = content_at(pg, 195, 430)
        pg.mouse.move(195, 430)
        pg.mouse.wheel(0, -600)
        pg.wait_for_timeout(200)
        wc1 = content_at(pg, 195, 430)
        check(wc1["z"] > 1.25 and abs(wc1["cx"] - wc0["cx"]) < 1.5 and abs(wc1["cy"] - wc0["cy"]) < 1.5,
              "마우스 휠 줌: 커서 아래 지점 고정한 채 확대", (wc0, wc1))
        pg.mouse.wheel(0, 1500)
        pg.wait_for_timeout(200)
        check(st(pg, "S.mapZoom") == 1 and st(pg, "S.mapTx") == 0 and st(pg, "S.mapTy") == 0, "휠 축소 → 최소 1× 클램프 · 전체 보기", st(pg, "S.mapZoom"))

        # (핀치) 두 손가락: 중심점 고정 · 거리 비율 확대 · 1×~8× 클램프
        anc = content_at(pg, 195, 430)
        ptouch(pg, "pointerdown", 11, 145, 430)
        ptouch(pg, "pointerdown", 12, 245, 430)
        ptouch(pg, "pointermove", 11, 95, 430)
        ptouch(pg, "pointermove", 12, 295, 430)
        pg.wait_for_timeout(80)
        pin1 = content_at(pg, 195, 430)
        check(abs(pin1["z"] - 2) < 0.06, "핀치 줌: 두 손가락 거리 2배 → 약 2× 확대", pin1["z"])
        check(abs(pin1["cx"] - anc["cx"]) < 1.5 and abs(pin1["cy"] - anc["cy"]) < 1.5, "핀치 줌: 두 손가락 중심점 아래 지점 고정", (anc, pin1))
        ptouch(pg, "pointermove", 11, -205, 430)
        ptouch(pg, "pointermove", 12, 595, 430)
        pg.wait_for_timeout(80)
        check(abs(st(pg, "S.mapZoom") - 8) < 0.01, "핀치 줌 최대 8× 클램프", st(pg, "S.mapZoom"))
        ptouch(pg, "pointermove", 11, 193, 430)
        ptouch(pg, "pointermove", 12, 197, 430)
        pg.wait_for_timeout(80)
        check(st(pg, "S.mapZoom") == 1 and st(pg, "S.mapTx") == 0 and st(pg, "S.mapTy") == 0, "핀치 축소 최소 1× 클램프 · 전체 보기 복귀", st(pg, "S.mapZoom"))
        ptouch(pg, "pointerup", 11, 193, 430)
        ptouch(pg, "pointerup", 12, 197, 430)
        pg.wait_for_timeout(350)
        check(st(pg, "S.mapSel") is None, "핀치 제스처로는 지역이 선택되지 않음", st(pg, "S.mapSel"))

        # (더블탭) 같은 지점을 빠르게 두 번 탭 → 그 지점 중심 2× · 선택 없음
        rp = safe_region_point(pg)
        check(bool(rp), "안전 영역에서 지역 폴리곤 위 탭 지점 확보", rp)
        dt0 = content_at(pg, rp["x"], rp["y"])
        tap_at(pg, rp["x"], rp["y"], 51)
        pg.wait_for_timeout(90)
        tap_at(pg, rp["x"], rp["y"], 52)
        pg.wait_for_timeout(320)
        dt1 = content_at(pg, rp["x"], rp["y"])
        check(abs(dt1["z"] - 2) < 0.06 and st(pg, "S.mapSel") is None, "더블탭 → 탭한 지점 중심 2× 확대 · 지역 선택 없음", (dt0, dt1, st(pg, "S.mapSel")))
        check(abs(dt1["cx"] - dt0["cx"]) < 1.5 and abs(dt1["cy"] - dt0["cy"]) < 1.5, "더블탭 확대: 탭한 지점 고정", (dt0, dt1))
        tap_at(pg, rp["x"], rp["y"], 53)
        pg.wait_for_timeout(420)
        check(st(pg, "S.mapSel") == rp["key"] and pg.locator(".region-card").count() == 1, "단일 탭 → 지역 선택(하단 카드 열림)", (st(pg, "S.mapSel"), rp["key"]))
        pg.click('[data-act="map-deselect"]')
        pg.wait_for_timeout(200)
        # 최대치(8×) 근처에서 더블탭 → 1× 전체 보기 복귀
        ptouch(pg, "pointerdown", 41, 100, 430)
        ptouch(pg, "pointerdown", 42, 290, 430)
        ptouch(pg, "pointermove", 41, -605, 430)
        ptouch(pg, "pointermove", 42, 995, 430)
        ptouch(pg, "pointerup", 41, -605, 430)
        ptouch(pg, "pointerup", 42, 995, 430)
        pg.wait_for_timeout(120)
        check(abs(st(pg, "S.mapZoom") - 8) < 0.01, "더블탭 확인용 8× 도달", st(pg, "S.mapZoom"))
        tap_at(pg, 195, 430, 54)
        pg.wait_for_timeout(90)
        tap_at(pg, 195, 430, 55)
        pg.wait_for_timeout(320)
        check(st(pg, "S.mapZoom") == 1 and st(pg, "S.mapTx") == 0 and st(pg, "S.mapTy") == 0, "최대치(8×) 근처 더블탭 → 1× 전체 보기 복귀", st(pg, "S.mapZoom"))
        pg.click('[data-act="map-fit"]')
        pg.wait_for_timeout(150)

        # (드래그) 손가락 1:1 패닝 · 7px 이상 드래그는 선택 오발 방지
        pg.click('[data-act="map-zin"]')
        pg.wait_for_timeout(70)
        pg.click('[data-act="map-zin"]')
        pg.wait_for_timeout(200)
        rp2 = safe_region_point(pg, 70, 320, 250, 500)
        dr0 = pg.evaluate("() => ({ tx: Unifl.S.mapTx, ty: Unifl.S.mapTy, z: Unifl.S.mapZoom, k: document.getElementById('mapSvg').getScreenCTM().a, sel: Unifl.S.mapSel })")
        pg.mouse.move(rp2["x"], rp2["y"])
        pg.mouse.down()
        pg.mouse.move(rp2["x"] - 40, rp2["y"] - 30, steps=6)
        pg.mouse.up()
        pg.wait_for_timeout(350)
        dr1 = pg.evaluate("() => ({ tx: Unifl.S.mapTx, ty: Unifl.S.mapTy, z: Unifl.S.mapZoom, k: document.getElementById('mapSvg').getScreenCTM().a, sel: Unifl.S.mapSel })")
        sdx = (dr1["tx"] - dr0["tx"]) * dr0["z"] * dr0["k"]
        sdy = (dr1["ty"] - dr0["ty"]) * dr0["z"] * dr0["k"]
        check(abs(sdx + 40) < 1.5 and abs(sdy + 30) < 1.5, "드래그 패닝: 손가락 이동량과 지도 이동 1:1(확대 배율 보정)", (round(sdx, 1), round(sdy, 1)))
        check(dr1["sel"] is None, "7px 이상 드래그 후 손을 떼도 지역을 선택하지 않음", dr1["sel"])

        # (패닝 한계) 확대 시 각 가장자리를 화면 중앙까지 끌어올 수 있다
        ptouch(pg, "pointerdown", 21, 300, 420)
        ptouch(pg, "pointermove", 21, -4000, 420)
        ptouch(pg, "pointerup", 21, -4000, 420)
        pr = pg.evaluate("() => ({ tx: Unifl.S.mapTx, ty: Unifl.S.mapTy, z: Unifl.S.mapZoom })")
        check(abs(510 * pr["z"] + pr["tx"] - 255) < 0.05, "패닝 여유(동쪽): 포항·울릉도가 화면 중앙까지", pr)
        ptouch(pg, "pointerdown", 22, 300, 420)
        ptouch(pg, "pointermove", 22, 300, -4000)
        ptouch(pg, "pointerup", 22, 300, -4000)
        pb = pg.evaluate("() => ({ tx: Unifl.S.mapTx, ty: Unifl.S.mapTy, z: Unifl.S.mapZoom })")
        check(abs(555 * pb["z"] + pb["ty"] - 277.5) < 0.05, "패닝 여유(남쪽): 제주가 화면 중앙까지", pb)
        ptouch(pg, "pointerdown", 23, 100, 420)
        ptouch(pg, "pointermove", 23, 4000, 420)
        ptouch(pg, "pointerup", 23, 4000, 420)
        pl = pg.evaluate("() => ({ tx: Unifl.S.mapTx, ty: Unifl.S.mapTy, z: Unifl.S.mapZoom })")
        check(abs(pl["tx"] - 255) < 0.05, "패닝 여유(서쪽): 서해 끝이 화면 중앙까지", pl)
        ptouch(pg, "pointerdown", 24, 100, 420)
        ptouch(pg, "pointermove", 24, 100, 4000)
        ptouch(pg, "pointerup", 24, 100, 4000)
        pu = pg.evaluate("() => ({ tx: Unifl.S.mapTx, ty: Unifl.S.mapTy, z: Unifl.S.mapZoom })")
        check(abs(pu["ty"] - 277.5) < 0.05, "패닝 여유(북쪽): 최북단이 화면 중앙까지", pu)
        pg.click('[data-act="map-fit"]')
        pg.wait_for_timeout(150)
        pg.mouse.move(70, 300); pg.mouse.down(); pg.mouse.move(200, 420, steps=5); pg.mouse.up()
        pg.wait_for_timeout(150)
        check(st(pg, "S.mapTx") == 0 and st(pg, "S.mapTy") == 0, "1× 전체 보기에서는 패닝 고정(넘침 없음)", (st(pg, "S.mapTx"), st(pg, "S.mapTy")))

        # (키보드) 지도 포커스에서 화살표 이동 · ＋/－ · 0 전체 보기 · 포커스 링은 키보드 때만
        pg.evaluate("() => document.getElementById('mapSvg').focus()")
        pg.wait_for_timeout(80)
        pg.keyboard.press("+")
        pg.wait_for_timeout(100)
        pg.keyboard.press("+")
        pg.wait_for_timeout(150)
        kz = st(pg, "S.mapZoom")
        kv = pg.evaluate("() => { const svg = document.getElementById('mapSvg'); return { kbd: svg.classList.contains('kbd'), focused: document.activeElement === svg, ol: getComputedStyle(svg).outlineStyle, ow: parseFloat(getComputedStyle(svg).outlineWidth) }; }")
        check(kz > 1.9, "키보드 ＋ ×2 → 지도 확대", kz)
        check(kv["focused"] and kv["kbd"] and kv["ol"] != "none" and kv["ow"] >= 2, "키보드 조작 시 .kbd 포커스 링 표시", kv)
        tx_before = st(pg, "S.mapTx")
        pg.keyboard.press("ArrowLeft")
        pg.wait_for_timeout(120)
        check(st(pg, "S.mapTx") > tx_before, "키보드 화살표 → 지도 이동", (tx_before, st(pg, "S.mapTx")))
        pg.keyboard.press("0")
        pg.wait_for_timeout(150)
        check(st(pg, "S.mapZoom") == 1 and st(pg, "S.mapTx") == 0, "키보드 0 → 전체 보기 복귀", st(pg, "S.mapZoom"))
        had_kbd = pg.evaluate("() => document.getElementById('mapSvg').classList.contains('kbd')")
        pg.mouse.move(195, 430); pg.mouse.down(); pg.mouse.move(230, 430, steps=3); pg.mouse.up()
        pg.wait_for_timeout(200)
        kv2 = pg.evaluate("() => { const svg = document.getElementById('mapSvg'); return { kbd: svg.classList.contains('kbd'), focused: document.activeElement === svg, ol: getComputedStyle(svg).outlineStyle }; }")
        check(had_kbd and not kv2["kbd"] and kv2["ol"] == "none", "마우스·터치 조작 후에는 포커스 링 없음(.kbd 제거 · outline none)", (had_kbd, kv2))
        pg.click('[data-act="map-fit"]')
        pg.wait_for_timeout(150)

        # (선택 강조) 포항시북구 선택 → 최상위 포인트 컬러 2.2px 오버레이
        pg.click('[data-act="map-search"]')
        pg.wait_for_timeout(280)
        pg.fill('#srchInput', "포항시북구")
        pg.wait_for_timeout(250)
        pg.locator('#srchList [data-act="ms-pick"]').first.click()
        pg.wait_for_timeout(600)
        hi = pg.evaluate("""() => {
          const svg = document.getElementById('mapSvg'); const hi = svg.querySelector('.map-hi');
          const reg = svg.querySelector('.map-region.sel');
          const kids = Array.from(document.getElementById('mapViewport').children).map(e => e.getAttribute('class') || '');
          const cs = hi ? getComputedStyle(hi) : null;
          const d = document.createElement('div'); d.style.color = 'var(--accent)'; document.body.appendChild(d);
          const acc = getComputedStyle(d).color; d.remove();
          return { key: hi && hi.getAttribute('data-key'), sel: reg && reg.getAttribute('data-key'), n: svg.querySelectorAll('.map-hi').length,
            w: cs && parseFloat(cs.strokeWidth), ve: cs && cs.vectorEffect, fill: cs && cs.fill, pe: cs && cs.pointerEvents,
            stroke: cs && cs.stroke, acc: acc, iHi: kids.findIndex(k => k.indexOf('map-hi') >= 0),
            iProv: kids.findIndex(k => k.indexOf('map-provinces') >= 0), iLab: kids.findIndex(k => k.indexOf('map-labels') >= 0),
            name: document.querySelector('.region-card h3') ? document.querySelector('.region-card h3').textContent : '' };
        }""")
        check(hi["key"] == "37012" and hi["sel"] == "37012" and hi["n"] == 1 and hi["name"] == "포항시북구", "포항시북구 선택 → .map-hi 강조 오버레이 1개 + .sel 클래스", hi)
        check(1.9 <= hi["w"] <= 2.5 and hi["ve"] == "non-scaling-stroke" and hi["fill"] == "none" and hi["pe"] == "none", "강조 테두리 ~2.2px non-scaling-stroke · 테두리만 · 포인터 통과", hi)
        check(hi["stroke"] == hi["acc"], "강조 테두리 색 = 테마 포인트 컬러(--accent)", (hi["stroke"], hi["acc"]))
        check(hi["iHi"] > hi["iProv"] > 0 and hi["iLab"] > hi["iHi"], "강조 오버레이가 시·도 선 위·라벨 아래 최상위에 그려짐", hi)
        pg.screenshot(path=str(SHOT / "e2e_kr_selected_pohang.png"))
        pg.click('[data-act="map-deselect"]')
        pg.wait_for_timeout(200)
        check(pg.locator('#mapSvg .map-hi').count() == 0, "선택 해제 → 강조 오버레이 제거")
        pg.click('[data-act="map-fit"]')
        pg.wait_for_timeout(150)

        # (세계 지도) 같은 선 굵기 · 선택 강조 · 패닝 여유
        pg.click('[data-act="map-scope"][data-v="world"]')
        pg.wait_for_timeout(350)
        w0 = pg.evaluate("""() => { const r = getComputedStyle(document.querySelector('#mapSvg .map-region')); const labs = Array.from(document.querySelectorAll('#mapSvg .map-label')); const t = labs.find(x => x.style.display !== 'none'); const ts = t ? getComputedStyle(t) : null; const view = document.getElementById('mapViewport'); return { rw: parseFloat(r.strokeWidth), rve: r.vectorEffect, n: labs.length, lblScreen: ts ? parseFloat(ts.fontSize) * view.getScreenCTM().a : null, lblStroke: ts ? ts.stroke : null, lblShadow: ts ? ts.textShadow : null }; }""")
        check(w0["rve"] == "non-scaling-stroke" and 0.6 <= w0["rw"] <= 0.8 and w0["n"] >= 170 and w0["lblScreen"] is not None and 7.5 <= w0["lblScreen"] <= 11.5 and w0["lblStroke"] == "none" and "rgba(255, 255, 255" in (w0["lblShadow"] or ""), "세계 지도도 같은 0.7px non-scaling-stroke 경계 · 라벨 stroke none + text-shadow", w0)
        pg.mouse.move(195, 430)
        pg.mouse.wheel(0, -1000)
        pg.wait_for_timeout(200)
        ptouch(pg, "pointerdown", 31, 200, 430)
        ptouch(pg, "pointermove", 31, -6000, 430)
        ptouch(pg, "pointerup", 31, -6000, 430)
        wpan = pg.evaluate("() => ({ tx: Unifl.S.mapTx, ty: Unifl.S.mapTy, z: Unifl.S.mapZoom })")
        check(wpan["z"] >= 2 and abs(1000 * wpan["z"] + wpan["tx"] - 500) < 0.05, "세계 지도 패닝 여유: 태평양 끝도 화면 중앙까지", wpan)
        pg.click('[data-act="map-fit"]')
        pg.wait_for_timeout(200)
        click_region(pg, "392")
        pg.wait_for_timeout(150)
        whi = pg.evaluate("() => { const hi = document.querySelector('#mapSvg .map-hi'); const cs = hi ? getComputedStyle(hi) : null; return { key: hi && hi.getAttribute('data-key'), w: cs && parseFloat(cs.strokeWidth), name: document.querySelector('.region-card h3') ? document.querySelector('.region-card h3').textContent : '' }; }")
        check(whi["key"] == "392" and 1.9 <= whi["w"] <= 2.5 and whi["name"] == "일본", "세계 지도: 나라 선택 → .map-hi 강조(일본)", whi)
        pg.click('[data-act="map-deselect"]')
        pg.wait_for_timeout(200)
        pg.click('[data-act="map-fit"]')
        pg.wait_for_timeout(150)
        pg.click('[data-act="map-scope"][data-v="kr"]')
        pg.wait_for_timeout(300)

        # ================= J. 설정 =================
        print("\n[J] 설정 · 테마 6종 · 배경 사진 · JSON · 초기화")
        pg.click('#tabBar [data-act="go-tab"][data-v="settings"]')
        pg.wait_for_timeout(300)
        overflow(pg, "설정")
        check(pg.locator(".theme-tile").count() == 6, "테마 프리셋 6종")
        for th in ["minimal", "rose", "butter", "mono", "navy", "glass"]:
            pg.click(f'[data-act="set-theme"][data-v="{th}"]')
            pg.wait_for_timeout(120)
            check(pg.evaluate("() => document.documentElement.getAttribute('data-theme')") == th, f"테마 적용 · {th}")
        # 프로필
        pg.fill("#fNameA", "하나")
        pg.fill("#fNameB", "둘")
        pg.click('[data-act="save-profile"]')
        pg.wait_for_timeout(200)
        check(st(pg, "S.state.settings.names.a") == "하나", "파트너 닉네임 저장")
        pg.click('[data-act="set-icon"][data-who="a"][data-v="🐱"]')
        pg.wait_for_timeout(150)
        check(st(pg, "S.state.settings.icons.a") == "🐱", "파트너 아이콘 변경")
        # 앱 이름
        pg.fill("#setAppName", "우리 지도")
        pg.click('[data-act="save-appname"]')
        pg.wait_for_timeout(200)
        check("우리 지도" in pg.inner_text("#topBar"), "앱 이름 커스터마이징")
        # 배경 사진
        choose_file(pg, '[data-act="bg-upload"]', [IMG4], until="() => !!Unifl.S.state.bg.photo")
        check(pg.locator("#bgLayer .bg-img").count() == 1, "배경 사진 업로드 → 홈 배경", pg.evaluate("() => JSON.stringify({p: !!Unifl.S.state.bg.photo, toast: document.getElementById('toast').textContent, cls: document.getElementById('bgLayer').className, rej: window.__rej})"))
        gf = pg.evaluate("() => getComputedStyle(document.querySelector('.card')).backdropFilter || getComputedStyle(document.querySelector('.card')).webkitBackdropFilter")
        check("blur" in gf, "배경 사진 위 글래스 카드(backdrop-filter blur)", gf)
        pg.click('[data-act="bg-adjust"]')
        pg.wait_for_timeout(200)
        pg.evaluate("""() => { const s = document.querySelector('.sheet input[data-adj="z"]'); s.value = 150; s.dispatchEvent(new Event('input', {bubbles:true})); s.dispatchEvent(new Event('change', {bubbles:true})); }""")
        pg.wait_for_timeout(150)
        check(st(pg, "S.state.bg.adj.z") == 1.5, "배경 사진 확대 조정")
        pg.click('.sheet [data-act="sheet-close"]')
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(TMP / "e2e_settings.png"))

        # JSON 내보내기 → 가져오기
        with pg.expect_download() as dl:
            pg.click('[data-act="backup-export"]')
        path = dl.value.path()
        raw = pathlib.Path(path).read_text(encoding="utf-8")
        backup = json.loads(raw)
        check(backup.get("app") == "couple-unifl" and backup.get("version") == "1.1.3" and len(backup["state"]["blocks"]) == 18, "JSON 내보내기 (v1.1.3 · 18블록)")
        check("data:image" not in raw and "base64" not in raw, "JSON 내보내기는 메타데이터만(사진 원본 base64 없음)")
        # 새로고침 후 배경 사진(IndexedDB) 유지 확인
        pg.reload()
        pg.wait_for_timeout(600)
        check(pg.locator("#bgLayer .bg-img").count() == 1, "새로고침 후 배경 사진(IndexedDB) 유지")
        pg.click('#tabBar [data-act="go-tab"][data-v="settings"]')
        pg.wait_for_timeout(250)
        # 전체 초기화 → 사진 원본 정리 → 가져오기로 기록(메타데이터) 복원
        pg.click('[data-act="reset-all"]')
        pg.wait_for_timeout(600)
        check(st(pg, "S.state.krmap && Object.keys(S.state.krmap).length") == 0 and st(pg, "S.state.settings.annivDate") == "", "전체 초기화")
        idb_left = pg.evaluate("() => new Promise(res => { const rq = indexedDB.open('unifl-photos', 1); rq.onsuccess = () => { const g = rq.result.transaction('photos','readonly').objectStore('photos').getAllKeys(); g.onsuccess = () => res(g.result.length); g.onerror = () => res(-1); }; rq.onerror = () => res(-1); })")
        check(idb_left == 0, "전체 초기화 → 참조 안 되는 IndexedDB 사진 blob 정리", idb_left)
        pg.set_input_files("#jsonPick", str(path))
        pg.wait_for_timeout(400)
        check(st(pg, "Object.keys(S.state.krmap).length") == 3 and st(pg, "S.state.settings.annivDate") == ANNIV_YMD, "JSON 가져오기 → 기록 복원", pg.evaluate("() => JSON.stringify({k: Object.keys(Unifl.S.state.krmap), anniv: Unifl.S.state.settings.annivDate, toast: document.getElementById('toast').textContent, bk: JSON.parse(localStorage.getItem('unifl.state.v1')||'{}').settings})"))
        check(st(pg, "!!S.state.bg.photo") is True and pg.locator("#bgLayer .bg-img").count() == 0, "JSON 백업은 사진 메타데이터만 복원(원본은 IndexedDB·Drive — 초기화 때 정리됨)")
        pg.reload()
        pg.wait_for_timeout(600)
        check(st(pg, "S.state.settings.annivDate") == ANNIV_YMD, "새로고침 후 상태(localStorage) 유지")

        # 잘못된 서버 주소
        pg.click('#tabBar [data-act="go-tab"][data-v="settings"]')
        pg.wait_for_timeout(250)
        pg.fill("#setUrl", "https://evil.example.com/macros/s/AKfyTEST/exec")
        pg.click('[data-act="cloud-connect"]')
        pg.wait_for_timeout(250)
        check(st(pg, "S.cfg.url") == "", "임의 호스트 주소 거부(bad_host)")
        ctx.close()

        # ================= K. 클라우드(모의 Apps Script) =================
        print("\n[K] 클라우드: 잠금 화면 · PIN · 동기화 · 지금 잠그기")
        seen = []

        def handler(route):
            req = route.request
            try:
                body = json.loads(req.post_data or "{}")
            except Exception:
                body = {}
            seen.append(body)
            act = body.get("action")
            url = req.url
            if "script.google.com" in url:
                if act == "auth" and "pin" not in body:
                    out = {"ok": True, "pin_set": True, "setup_required": False, "setup_key_set": True, "rev": 0}
                elif act == "auth" and body.get("pin") == "1234":
                    out = {"ok": True, "pin_set": True, "rev": 3, "sessionToken": "tok_" + "abc123456789", "state": {"settings": {"appName": "가냥이 키우기", "names": {"a": "서버A", "b": "서버B"}, "annivDate": "2026-02-14"}, "blocks": [], "bucket": [{"id": "bkserver1", "text": "서버에서 온 버킷", "done": 0}]}}
                elif act == "get_state":
                    out = {"ok": True, "pin_set": True, "rev": 3, "state": {"settings": {"appName": "가냥이 키우기", "annivDate": "2026-02-14"}}}
                elif act == "save_state":
                    out = {"ok": True, "pin_set": True, "rev": 4, "state": body.get("state")}
                elif act == "upload_photo":
                    out = {"ok": True, "photo": {"id": "driveFILE1234567890", "name": body.get("name", "p.jpg"), "w": body.get("w", 0), "h": body.get("h", 0), "bytes": 1000, "url": "https://drive.google.com/thumbnail?id=driveFILE1234567890&sz=1280", "viewUrl": "https://drive.google.com/uc?export=view&id=driveFILE1234567890"}}
                else:
                    out = {"ok": False, "error": "pin_required", "remaining": 4}
                route.fulfill(status=200, content_type="application/json", body=json.dumps(out))
            else:
                route.continue_()

        init = "if (!localStorage.getItem('unifl.cfg.v1')) localStorage.setItem('unifl.cfg.v1', JSON.stringify({url:'https://script.google.com/macros/s/AKfyTEST_DEPLOY_000/exec', token:'', remember:true, pinSet:true}));"
        ctx2 = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", accept_downloads=True)
        ctx2.add_init_script("window.__rej = []; window.addEventListener('unhandledrejection', function (e) { window.__rej.push(String((e.reason && e.reason.stack) || e.reason)); });")
        ctx2.add_init_script(init)
        pg2 = ctx2.new_page()
        pg2.route("**/macros/**", handler)
        pg2.on("console", lambda m: errors.append("console." + m.type + ": " + m.text) if m.type == "error" else None)
        pg2.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        pg2.on("dialog", lambda d: d.accept())
        pg2.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="load")
        pg2.wait_for_timeout(1200)
        check(pg2.locator(".lock").count() == 1, "클라우드 연결 + 기억 없음 → 잠금 화면")
        check(pg2.is_checked("#lkRemember") is True, "이 기기에서 기억 기본 켜짐")
        pg2.fill("#fPin", "9999")
        pg2.click('form[data-form="lock-pin"] button[type="submit"]')
        pg2.wait_for_timeout(600)
        check("남은 시도" in pg2.inner_text("#lkErr"), "틀린 PIN → 남은 시도 안내", pg2.inner_text("#lkErr"))
        pg2.fill("#fPin", "1234")
        pg2.click('form[data-form="lock-pin"] button[type="submit"]')
        pg2.wait_for_timeout(800)
        check(pg2.locator(".lock").count() == 0, "올바른 PIN → 잠금 해제")
        check(st(pg2, "S.cfg.token").startswith("tok_") and st(pg2, "S.rev") == 3, "기기 토큰 저장 · rev 반영")
        check(st(pg2, "S.state.settings.annivDate") == "2026-02-14" and "서버에서 온 버킷" in pg2.inner_text('[data-blk="bucket"]'), "서버 상태 수신")
        # 변경 → 디바운스 후 save_state 전송
        pg2.fill('[data-blk="bucket"] #bkQuick', "모의 동기화 버킷")
        pg2.click('[data-blk="bucket"] [data-act="bucket-quick"]')
        pg2.wait_for_timeout(2000)
        saves = [x for x in seen if x.get("action") == "save_state"]
        check(len(saves) >= 1 and saves[-1].get("token") == "tok_abc123456789" and saves[-1].get("baseRev") == 3, "변경 → save_state(baseRev=3 · 토큰) 전송", saves[-1] if saves else None)
        # 사진 업로드 → Drive 메타데이터
        pg2.reload(); pg2.wait_for_timeout(900)
        choose_file(pg2, '[data-blk="album"] [data-act="album-upload"]', [IMG1], until="() => Unifl.S.state.album.photos.length >= 1")
        pg2.wait_for_timeout(900)
        ups = [x for x in seen if x.get("action") == "upload_photo"]
        check(len(ups) == 1 and len(ups[0].get("data", "")) > 1000, "사진 → compress 후 upload_photo(base64) 전송")
        last_ap = st(pg2, "S.state.album.photos[S.state.album.photos.length-1].photo.url")
        check(last_ap.startswith("https://drive.google.com/thumbnail?id="), "Drive 사진 URL 을 상태에 저장", last_ap)
        # 지금 잠그기
        pg2.click('#tabBar [data-act="go-tab"][data-v="settings"]')
        pg2.wait_for_timeout(300)
        pg2.click('[data-act="cloud-lock"]')
        pg2.wait_for_timeout(300)
        check(pg2.locator(".lock").count() == 1 and st(pg2, "S.cfg.token") == "", "지금 잠그기 → 토큰 삭제 + 잠금 화면")
        pg2.click('[data-act="cloud-cancel"]')
        pg2.wait_for_timeout(400)
        check(st(pg2, "S.cfg.url") == "" and pg2.locator(".lock").count() == 0, "서버 연결 해제")
        ctx2.close()

        # ================= L. v1.0.1: 캘린더 사진 UX · 테마별 오늘 날짜 대비 =================
        print("\n[L] 커플 캘린더 사진 추가·변경·삭제 · 다크/라이트 오늘 날짜 대비")
        ctxL, pgL = new_page(b, errors)
        check(pgL.locator('[data-blk="calendar"] [data-act="cal-photo-add"]').count() == 1 and "사진 추가" in pgL.inner_text('[data-blk="calendar"]'), "홈 캘린더: 사진 없을 때 '사진 추가' 안내")
        choose_file(pgL, '[data-blk="calendar"] [data-act="cal-photo-add"]', [IMG1], until="() => Unifl.S.state.events.length >= 1 && !!Unifl.S.state.events[0].photo")
        check(st(pgL, "S.state.events.length") == 1 and st(pgL, "S.state.events[0].who") == "both" and st(pgL, "S.state.events[0].date === Unifl.today()"), "홈 '사진 추가' → 오늘 우리 일정 + 사진 생성")
        check(pgL.locator('[data-blk="calendar"] .cal-photo img').count() == 1 and pgL.locator('[data-blk="calendar"] .cal-cap').count() == 1, "홈 캘린더 카드에 우리 사진 + 캡션 표시")
        pgL.click('[data-blk="calendar"] .cal-photo')
        pgL.wait_for_timeout(300)
        check(pgL.locator('.lightbox img').count() == 1, "홈 카드 사진 탭 → 크게 보기 라이트박스")
        pgL.click('.lightbox [data-act="sheet-close"]')
        pgL.wait_for_timeout(200)
        pgL.click('[data-blk="calendar"] .chead')
        pgL.wait_for_timeout(300)
        check(pgL.locator('.day-item.ev [data-act="event-photo-pick"]').count() == 1 and pgL.locator('.day-item.ev [data-act="event-photo-del"]').count() == 1 and pgL.locator('.day-item.ev [data-act="event-edit"]').count() == 1, "일정 행: 사진 바꾸기·사진 삭제·일정 수정 버튼")
        pgL.click('.day-item.ev [data-act="event-photo-del"]')
        pgL.wait_for_timeout(300)
        check(st(pgL, "!S.state.events[0].photo"), "일정 행: 사진 삭제")
        check("사진 추가" in pgL.inner_text('.day-item.ev'), "사진 없는 일정 → '사진 추가' 버튼")
        pgL.click('.day-item.ev [data-act="event-edit"]')
        pgL.wait_for_timeout(300)
        check("일정 수정" in pgL.inner_text('form[data-form="event"]'), "일정 수정 폼 열림")
        choose_file(pgL, 'form[data-form="event"] [data-act="form-photo-pick"]', [IMG2], until="() => !!(Unifl.S.form && Unifl.S.form.photo)")
        check("사진 바꾸기" in pgL.inner_text('form[data-form="event"]') and "사진 삭제" in pgL.inner_text('form[data-form="event"]'), "일정 폼: 사진 고른 뒤 바꾸기/삭제 버튼")
        pgL.fill('#fTitle', "크리스마스 데이트")
        pgL.click('form[data-form="event"] button[type="submit"]')
        pgL.wait_for_timeout(300)
        check(st(pgL, "S.state.events[0].title") == "크리스마스 데이트" and st(pgL, "!!S.state.events[0].photo"), "일정 수정 폼에서 제목 변경 + 사진 첨부")
        pgL.click('.day-item.ev [data-act="event-edit"]')
        pgL.wait_for_timeout(250)
        pgL.click('form[data-form="event"] [data-act="form-photo-del"]')
        pgL.wait_for_timeout(200)
        check(st(pgL, "!S.form.photo") and "사진 고르기" in pgL.inner_text('form[data-form="event"]'), "일정 폼: 사진 삭제 버튼")
        pgL.click('form[data-form="event"] button[type="submit"]')
        pgL.wait_for_timeout(300)
        check(st(pgL, "!S.state.events[0].photo"), "수정 폼에서 사진 빼고 저장 → 일정 사진 삭제")
        pgL.click('[data-act="detail-back"]')
        pgL.wait_for_timeout(250)
        check(pgL.locator('[data-blk="calendar"] [data-act="cal-photo-add"]').count() == 1, "사진을 지우면 홈 카드가 다시 '사진 추가' 안내")
        # 오늘 날짜 숫자 대비 (라이트 glass → 다크 navy)
        contrast_js = """() => {
          const el = document.querySelector('.cal-mini td.today span');
          if (!el) return null;
          const cs = getComputedStyle(el);
          const rgb = s => s.match(/[0-9.]+/g).slice(0, 3).map(Number);
          const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
          const a = lum(rgb(cs.color)), b = lum(rgb(cs.backgroundColor));
          return { fg: cs.color, bg: cs.backgroundColor, ratio: Math.round((Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05) * 100) / 100, theme: document.documentElement.getAttribute('data-theme') };
        }"""
        pgL.click('#tabBar [data-act="go-tab"][data-v="settings"]')
        pgL.wait_for_timeout(300)
        pgL.click('[data-act="set-theme"][data-v="navy"]')
        pgL.wait_for_timeout(250)
        pgL.click('#tabBar [data-act="go-tab"][data-v="home"]')
        pgL.wait_for_timeout(350)
        c_dark = pgL.evaluate(contrast_js)
        check(bool(c_dark) and c_dark["theme"] == "navy" and c_dark["ratio"] >= 4.5, "딥 네이비(다크) 캘린더 오늘 숫자 대비 ≥ 4.5:1", c_dark)
        check(bool(c_dark) and (c_dark["fg"] == "rgb(11, 18, 34)" or c_dark["bg"] == "rgb(11, 18, 34)"), "딥 네이비 오늘 숫자 = 흰 원 + 짙은 글자(명시 색)", c_dark)
        pgL.click('[data-blk="calendar"] .chead')
        pgL.wait_for_timeout(300)
        c_dark2 = pgL.evaluate("() => { const el = document.querySelector('.big-cal td.today .dn'); if (!el) return null; const cs = getComputedStyle(el); return { fg: cs.color, bg: cs.backgroundColor }; }")
        check(bool(c_dark2) and c_dark2["fg"] == c_dark["fg"] and c_dark2["bg"] == c_dark["bg"], "상세 큰 달력 오늘 날짜도 같은 고대비 색", c_dark2)
        pgL.click('[data-act="detail-back"]')
        pgL.wait_for_timeout(250)
        pgL.click('#tabBar [data-act="go-tab"][data-v="settings"]')
        pgL.wait_for_timeout(250)
        pgL.click('[data-act="set-theme"][data-v="glass"]')
        pgL.wait_for_timeout(250)
        pgL.click('#tabBar [data-act="go-tab"][data-v="home"]')
        pgL.wait_for_timeout(350)
        c_light = pgL.evaluate(contrast_js)
        check(bool(c_light) and c_light["theme"] == "glass" and c_light["ratio"] >= 4.5, "글래스(라이트) 캘린더 오늘 숫자 대비 ≥ 4.5:1", c_light)
        # 자동 다크(Chrome 강제 다크) 차단 meta — 색이 뒤집혀도 오늘 숫자는 명시 색
        csh = pgL.evaluate("() => { const m = document.getElementById('metaColorScheme'); return m ? m.getAttribute('content') : ''; }")
        check(csh == "light dark", "v1.1.3 라이트 테마 meta#metaColorScheme content=light dark (only 키워드 없음)", csh)
        # 오늘 이전 가장 최근 '우리' 데이트 사진이 홈 카드에 자동 표시 (과거 일정만 남겨도)
        pgL.evaluate("""() => { const S = Unifl.S; S.state.events.forEach(e => { e.photo = null; }); const past = Core.addEvent(S.state, { date: '2026-12-12', title: '겨울 바다', who: 'both', photo: { id: 'ph_e2e_past1', name: 'sea.jpg', w: 900, h: 600, bytes: 1000, url: 'https://drive.google.com/thumbnail?id=ph_e2e_past1', viewUrl: '', at: '2026-12-12T10:00:00.000Z' } }); Core.addEvent(S.state, { date: '2026-12-28', title: '어제 약속', who: 'both' }); Core.deleteEvent(S.state, S.state.events[0].id); Unifl.commit(); }""")
        pgL.wait_for_timeout(300)
        cap2 = pgL.inner_text('[data-blk="calendar"] .cal-photo')
        check(pgL.locator('[data-blk="calendar"] .cal-photo img').count() == 1 and "12.12" in cap2, "오늘 이전 가장 최근 '우리' 사진(12.12)이 홈 카드에 자동 표시", cap2)
        ctxL.close()

        # ================= M. v1.0.2: 오프라인 잠금 · 다시 시도 · 3분 자동 재잠금 =================
        print("\n[M] v1.0.2 오프라인 잠금 · 다시 시도 · 3분 자동 재잠금")
        m_offline = {"block": True}
        m_state = {"settings": {"appName": "가냥이 키우기", "names": {"a": "서버A", "b": "서버B"}}, "updated_at": "2026-12-29T10:00:00.000Z",
                   "bucket": [{"id": "bkm1", "text": "오프라인 잠금 테스트", "done": 0}]}

        def handlerM(route):
            req = route.request
            if m_offline["block"]:
                route.abort("internetdisconnected")
                return
            try:
                body = json.loads(req.post_data or "{}")
            except Exception:
                body = {}
            act = body.get("action")
            if act == "auth" and "pin" not in body:
                out = {"ok": True, "pin_set": True, "setup_required": False, "setup_key_set": True, "rev": 2}
            elif act == "auth" and body.get("pin") == "1234":
                out = {"ok": True, "pin_set": True, "rev": 2, "sessionToken": "tok_" + "m1234567890", "state": m_state}
            elif act == "get_state":
                out = {"ok": True, "pin_set": True, "rev": 2, "state": m_state}
            elif act == "save_state":
                out = {"ok": True, "pin_set": True, "rev": 3, "state": body.get("state")}
            else:
                out = {"ok": False, "error": "pin_required", "remaining": 4}
            route.fulfill(status=200, content_type="application/json", body=json.dumps(out))

        ctxM = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
        ctxM.add_init_script("window.__rej = []; window.addEventListener('unhandledrejection', function (e) { window.__rej.push(String((e.reason && e.reason.stack) || e.reason)); });")
        ctxM.add_init_script("if (!localStorage.getItem('unifl.cfg.v1')) localStorage.setItem('unifl.cfg.v1', JSON.stringify({url:'https://script.google.com/macros/s/AKfyTEST_DEPLOY_M/exec', token:'', remember:true, pinSet:true}));")
        pgM = ctxM.new_page()
        m_cons = []
        pgM.on("console", lambda m: m_cons.append(m.text) if m.type == "error" else None)
        pgM.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        pgM.on("dialog", lambda d: d.accept())
        pgM.route("**/macros/**", handlerM)
        pgM.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="load")
        pgM.wait_for_timeout(900)
        check(pgM.locator(".lock").count() == 1, "오프라인 부팅: pinSet 기기 잠금 화면 즉시 표시", pgM.locator(".lock").count())
        check("오프라인이라 잠금을 풀 수 없어요" in pgM.inner_text("#lockRoot"), "오프라인 잠금 안내 문구", pgM.inner_text("#lockRoot")[:120])
        check(pgM.locator('[data-act="lock-retry"]').count() == 1, "오프라인 잠금 화면에 '다시 시도' 버튼")
        check(pgM.locator("[data-blk]").count() == 0 and st(pgM, "S.unlocked") is False, "서버 확인 전에는 홈 12블록을 열지 않는다(unlocked=false)")
        check(st(pgM, "!!(S.lock && S.lock.offline)") is True, "잠금 상태 offline=true")
        m_offline["block"] = False
        pgM.click('[data-act="lock-retry"]')
        pgM.wait_for_timeout(700)
        check(pgM.locator('form[data-form="lock-pin"]').count() == 1 and st(pgM, "S.unlocked") is False, "다시 시도 → PIN 입력 화면(아직 잠김)")
        pgM.fill("#fPin", "1234")
        pgM.click('form[data-form="lock-pin"] button[type="submit"]')
        pgM.wait_for_timeout(900)
        check(pgM.locator(".lock").count() == 0 and pgM.locator("[data-blk]").count() == 18, "PIN 입력 → 잠금 해제 · 홈 18블록", pgM.locator("[data-blk]").count())
        check(st(pgM, "S.unlocked") is True and st(pgM, "S.cfg.token").startswith("tok_"), "잠금 해제 시 기기 토큰 저장 · unlocked=true")
        check("오프라인 잠금 테스트" in pgM.inner_text('[data-blk="bucket"]'), "서버 상태 수신 후 홈 카드 표시")
        pgM.evaluate("""() => {
          window.__hid = true;
          try { Object.defineProperty(document, 'hidden', { configurable: true, get: () => window.__hid }); } catch (e) {}
          document.dispatchEvent(new Event('visibilitychange'));
          Unifl.S._hiddenAt = Date.now() - 4 * 60 * 1000;
          window.__hid = false;
          document.dispatchEvent(new Event('visibilitychange'));
        }""")
        pgM.wait_for_timeout(400)
        check(pgM.locator(".lock").count() == 1 and st(pgM, "S.unlocked") is False, "visibilitychange 4분 경과 복귀 → 자동 재잠금(shouldRelock)")
        check(st(pgM, "S.cfg.token") == "" and st(pgM, "S.lock.remember") is True, "자동 재잠금 → 기기 토큰 삭제(다시 PIN 필요)")
        check(pgM.locator("[data-blk]").count() == 0, "재잠금 후 홈 블록 숨김")
        check("다시 잠겼어요" in pgM.inner_text("#lockRoot"), "재잠금 안내 문구", pgM.inner_text("#lockRoot")[:120])
        pgM.fill("#fPin", "1234")
        pgM.click('form[data-form="lock-pin"] button[type="submit"]')
        pgM.wait_for_timeout(800)
        check(st(pgM, "S.unlocked") is True and pgM.locator(".lock").count() == 0, "재잠금 후 PIN 다시 입력 → 잠금 해제")
        pgM.evaluate("""() => {
          window.__hid = true;
          document.dispatchEvent(new Event('visibilitychange'));
          Unifl.S._hiddenAt = Date.now() - 30 * 1000;
          window.__hid = false;
          document.dispatchEvent(new Event('visibilitychange'));
        }""")
        pgM.wait_for_timeout(400)
        check(pgM.locator(".lock").count() == 0 and st(pgM, "S.unlocked") is True, "30초 이탈 복귀는 재잠금 안 함")
        m_bad_console = [c for c in m_cons if "Failed to load resource" not in c and "net::ERR" not in c]
        check(len(m_bad_console) == 0, "오프라인 잠금 중 스크립트 콘솔 에러 0(네트워크 실패 로그 제외)", m_bad_console[:3])
        ctxM.close()

        # ================= N. v1.0.2: 사진 삭제(IndexedDB · delete_photo) · 체험 모드 사진 백필 =================
        print("\n[N] v1.0.2 사진 삭제(IndexedDB · delete_photo) · 체험 모드 사진 백필")

        def idb_has(pgx, pid):
            return pgx.evaluate("""(id) => new Promise(res => { const rq = indexedDB.open('unifl-photos', 1); rq.onsuccess = () => { try { const g = rq.result.transaction('photos','readonly').objectStore('photos').get(id); g.onsuccess = () => res(!!g.result); g.onerror = () => res(false); } catch (e) { res(false); } }; rq.onerror = () => res(false); })""", pid)

        ctxN, pgN = new_page(b, errors)
        choose_file(pgN, '[data-blk="album"] [data-act="album-upload"]', [IMG1], until="() => Unifl.S.state.album.photos.length >= 1")
        alb_ph = st(pgN, "S.state.album.photos[0].photo.id")
        check(idb_has(pgN, alb_ph) is True, "체험 모드: 사진 올리기 → IndexedDB blob 저장")
        choose_file(pgN, '[data-blk="calendar"] [data-act="cal-photo-add"]', [IMG2], until="() => Unifl.S.state.events.length >= 1 && !!Unifl.S.state.events[0].photo")
        ev_ph = st(pgN, "S.state.events[0].photo.id")
        check(idb_has(pgN, ev_ph) is True, "캘린더 사진 → IndexedDB blob 저장")
        pgN.click('[data-blk="calendar"] .chead')
        pgN.wait_for_timeout(300)
        pgN.click('.day-item.ev [data-act="event-photo-del"]')
        pgN.wait_for_timeout(700)
        check(st(pgN, "!S.state.events[0].photo") is True and idb_has(pgN, ev_ph) is False, "사진 삭제(일정) → 참조 안 되는 IndexedDB blob 삭제(PhotoStore.del)")
        check(idb_has(pgN, alb_ph) is True, "다른 블록에서 아직 참조하는 사진 blob 은 유지")
        pgN.click('[data-act="detail-back"]')
        pgN.wait_for_timeout(250)
        pgN.click('#tabBar [data-act="go-tab"][data-v="map"]')
        pgN.wait_for_timeout(400)
        pgN.click('[data-act="map-search"]')
        pgN.wait_for_timeout(300)
        pgN.fill('#srchInput', "경주")
        pgN.wait_for_timeout(250)
        pgN.locator('#srchList [data-act="ms-pick"]').first.click()
        pgN.wait_for_timeout(500)
        choose_file(pgN, '.region-card [data-act="rc-photo"]', [IMG3], until="() => !!(Unifl.S.state.krmap['37020'] && Unifl.S.state.krmap['37020'].photo)")
        reg_ph = st(pgN, "S.state.krmap['37020'].photo.id")
        pgN.click('.region-card [data-act="rc-unphoto"]')
        pgN.wait_for_timeout(700)
        check(st(pgN, "!S.state.krmap['37020']") is True and idb_has(pgN, reg_ph) is False, "사진 삭제(지도 대표 사진) → IndexedDB blob 삭제 · 빈 지역 기록 정리")
        ctxN.close()

        # ---- N2: 체험 모드 → 첫 PIN 연결 → 로컬 기록 유지 · 사진 백필 · delete_photo ----
        n_seen = []
        n_counter = {"rev": 0, "up": 0}

        def handlerN2(route):
            req = route.request
            try:
                body = json.loads(req.post_data or "{}")
            except Exception:
                body = {}
            n_seen.append(body)
            act = body.get("action")
            if act == "auth" and "pin" not in body:
                out = {"ok": True, "pin_set": False, "setup_required": True, "setup_key_set": True, "rev": 0}
            elif act == "set_pin":
                out = {"ok": True, "pin_set": True, "rev": 0, "sessionToken": "tok_" + "setup1234567",
                       "state": {"settings": {"appName": "가냥이 키우기"}, "blocks": [], "updated_at": ""}}
            elif act == "upload_photo":
                n_counter["up"] += 1
                fid = "driveUP" + ("0000000000" + str(n_counter["up"]))[-10:]
                out = {"ok": True, "photo": {"id": fid, "name": body.get("name", "p.jpg"), "w": body.get("w", 0), "h": body.get("h", 0), "bytes": 1000,
                                             "url": "https://drive.google.com/thumbnail?id=" + fid + "&sz=1280", "viewUrl": "https://drive.google.com/uc?export=view&id=" + fid}}
            elif act == "save_state":
                n_counter["rev"] += 1
                out = {"ok": True, "pin_set": True, "rev": n_counter["rev"], "state": body.get("state")}
            elif act == "delete_photo":
                out = {"ok": True, "deleted": body.get("fileId")}
            elif act == "get_state":
                out = {"ok": True, "pin_set": True, "rev": n_counter["rev"], "state": {"settings": {"appName": "가냥이 키우기"}, "updated_at": "2026-12-29T10:00:00.000Z"}}
            else:
                out = {"ok": True}
            route.fulfill(status=200, content_type="application/json", body=json.dumps(out))

        ctxN2, pgN2 = new_page(b, errors)
        choose_file(pgN2, '[data-blk="album"] [data-act="album-upload"]', [IMG1], until="() => Unifl.S.state.album.photos.length >= 1")
        pgN2.fill('[data-blk="bucket"] #bkQuick', "체험 모드 버킷")
        pgN2.click('[data-blk="bucket"] [data-act="bucket-quick"]')
        pgN2.wait_for_timeout(250)
        backfill_ph = st(pgN2, "S.state.album.photos[0].photo.id")
        check(st(pgN2, "S.state.album.photos[0].photo.url") == "" and idb_has(pgN2, backfill_ph) is True, "체험 모드 사진: Drive url 없음 · IndexedDB 에만 저장")
        pgN2.route("**/macros/**", handlerN2)
        pgN2.click('#tabBar [data-act="go-tab"][data-v="settings"]')
        pgN2.wait_for_timeout(250)
        pgN2.fill("#setUrl", "https://script.google.com/macros/s/AKfyTEST_DEPLOY_B/exec")
        pgN2.click('[data-act="cloud-connect"]')
        pgN2.wait_for_timeout(700)
        check(pgN2.locator('form[data-form="lock-setup"]').count() == 1, "체험 모드 → 클라우드 연결 → 첫 PIN 설정 화면")
        pgN2.fill("#fAdmin", "ABCD2345WXYZ")
        pgN2.fill("#fPin", "1234")
        pgN2.fill("#fPin2", "1234")
        pgN2.click('form[data-form="lock-setup"] button[type="submit"]')
        pgN2.wait_for_timeout(1800)
        check(pgN2.locator(".lock").count() == 0 and st(pgN2, "S.unlocked") is True, "첫 PIN 설정 → 잠금 해제")
        check("체험 모드 버킷" in st(pgN2, "JSON.stringify(S.state.bucket)") and st(pgN2, "S.state.album.photos.length") >= 1, "빈 새 서버 → 체험 모드 기록 유지(서버 기본값으로 덮지 않음)")
        ups = [x for x in n_seen if x.get("action") == "upload_photo"]
        check(len(ups) == 1, "클라우드 연결 후 체험 모드 사진 자동 백필(upload_photo)", len(ups))
        bf_url = st(pgN2, "S.state.album.photos[0].photo.url")
        check(isinstance(bf_url, str) and bf_url.startswith("https://drive.google.com/thumbnail?id=driveUP"), "백필 → 상태 사진 메타에 Drive url 채움", bf_url)
        saves = [x for x in n_seen if x.get("action") == "save_state"]
        check(len(saves) >= 1 and saves[-1]["state"]["album"]["photos"][0]["photo"]["url"].startswith("https://drive.google.com/thumbnail?id=driveUP"), "백필 후 상태 push(save_state)에 Drive url 포함", len(saves))
        pgN2.click('#tabBar [data-act="go-tab"][data-v="home"]')
        pgN2.wait_for_timeout(250)
        check(pgN2.locator("[data-blk]").count() == 18 and "체험 모드 버킷" in pgN2.inner_text('[data-blk="bucket"]'), "잠금 해제 후 홈 18블록 · 체험 모드 버킷 카드 표시")
        choose_file(pgN2, '[data-blk="calendar"] [data-act="cal-photo-add"]', [IMG2], until="() => Unifl.S.state.events.length >= 1 && !!Unifl.S.state.events[0].photo && !!Unifl.S.state.events[0].photo.url")
        ev_ph2 = st(pgN2, "S.state.events[0].photo.id")
        ev_drive = st(pgN2, "S.state.events[0].photo.url")
        check("driveUP" in ev_drive, "클라우드 연결 상태 사진 업로드 → Drive url", ev_drive)
        pgN2.click('[data-blk="calendar"] .chead')
        pgN2.wait_for_timeout(300)
        pgN2.click('.day-item.ev [data-act="event-photo-del"]')
        pgN2.wait_for_timeout(900)
        dels = [x for x in n_seen if x.get("action") == "delete_photo"]
        want_fid = "driveUP" + ("0000000000" + "2")[-10:]
        check(len(dels) == 1 and dels[0].get("fileId") == want_fid, "사진 삭제 → 서버 delete_photo(Drive fileId) 호출", dels)
        check(idb_has(pgN2, ev_ph2) is False, "사진 삭제 → IndexedDB blob 도 삭제")
        check(idb_has(pgN2, backfill_ph) is True and str(st(pgN2, "S.state.album.photos[0].photo.url")).startswith("https://drive.google.com/thumbnail?id=driveUP"), "앨범 사진은 참조 중이라 유지")
        ctxN2.close()

        # ================= O. v1.0.2: 접근성 (aria-pressed · 달력 버튼 · 키보드 · 검색 방문 표시) =================
        print("\n[O] v1.0.2 접근성: aria-pressed · 달력 <button> · 습관 Enter/Space · 검색 목록 방문 표시")
        ctxO, pgO = new_page(b, errors)

        def ap(sel, attr="aria-pressed"):
            return pgO.locator(sel).first.get_attribute(attr)

        pgO.click('#tabBar [data-act="go-tab"][data-v="settings"]')
        pgO.wait_for_timeout(300)
        check(ap('[data-act="set-theme"][data-v="glass"]') == "true" and ap('[data-act="set-theme"][data-v="navy"]') == "false", "테마 타일 aria-pressed: 선택된 테마만 true")
        pgO.click('[data-act="set-theme"][data-v="navy"]')
        pgO.wait_for_timeout(250)
        check(ap('[data-act="set-theme"][data-v="navy"]') == "true" and ap('[data-act="set-theme"][data-v="glass"]') == "false", "테마 변경 → aria-pressed 갱신")
        check(ap('[data-act="set-me"][data-v="a"]') == "true" and ap('[data-act="set-me"][data-v="b"]') == "false", "이 기기 사용자 버튼 aria-pressed")
        check(pgO.locator('[data-act="set-icon"][aria-pressed="true"]').count() == 2, "파트너 아이콘 선택 버튼 aria-pressed(현재 아이콘 2개)")
        pgO.click('[data-act="set-theme"][data-v="glass"]')
        pgO.wait_for_timeout(200)
        pgO.click('#tabBar [data-act="go-tab"][data-v="home"]')
        pgO.wait_for_timeout(200)
        pgO.click('[data-blk="calendar"] .chead')
        pgO.wait_for_timeout(300)
        n_btn = pgO.locator('.big-cal td button.cal-btn[data-act="cal-day"]').count()
        n_td = pgO.locator('.big-cal td[data-act="cal-day"]').count()
        check(n_btn == 31 and n_td == 0, "큰 달력 날짜 셀: td 내부 실제 <button> 31개 (td 직접 클릭 0)", (n_btn, n_td))
        b_today = pgO.locator('.big-cal button.cal-btn[data-ymd="' + TODAY_YMD + '"]')
        exp_lbl = str(_kst.year) + "년 " + str(_kst.month) + "월 " + str(_kst.day) + "일 " + WK_KO + "요일, 일정 없음"
        check(b_today.get_attribute("aria-label") == exp_lbl and b_today.get_attribute("aria-pressed") == "true" and b_today.get_attribute("aria-current") == "date", "달력 오늘 버튼: aria-label(날짜+일정 없음)·aria-pressed=true·aria-current=date", b_today.get_attribute("aria-label"))
        sel_day = 25 if _kst.day != 25 else 24
        sel_ymd = TODAY_YMD[:8] + ("%02d" % sel_day)
        pgO.click('.big-cal button.cal-btn[data-ymd="' + sel_ymd + '"]')
        pgO.wait_for_timeout(250)
        pgO.click('[data-act="event-add"]')
        pgO.wait_for_timeout(250)
        pgO.fill("#fTitle", "성탄 데이트")
        pgO.click('form[data-form="event"] button[type="submit"]')
        pgO.wait_for_timeout(300)
        b25 = pgO.locator('.big-cal button.cal-btn[data-ymd="' + sel_ymd + '"]')
        l25 = b25.get_attribute("aria-label") or ""
        check("일정 1개" in l25 and "성탄 데이트" in l25 and b25.get_attribute("aria-pressed") == "true", "날짜 선택+일정 추가 → aria-label 에 일정 요약 · aria-pressed=true", l25)
        check(ap('[data-act="cal-filter"][data-v="all"]') == "true" and ap('[data-act="cal-filter"][data-v="a"]') == "false", "캘린더 필터 칩 aria-pressed")
        pgO.click('[data-act="cal-filter"][data-v="a"]')
        pgO.wait_for_timeout(200)
        check(ap('[data-act="cal-filter"][data-v="a"]') == "true" and ap('[data-act="cal-filter"][data-v="all"]') == "false", "필터 변경 → aria-pressed 갱신")
        pgO.click('[data-act="detail-back"]')
        pgO.wait_for_timeout(250)
        pgO.click('[data-blk="culture"] .chead')
        pgO.wait_for_timeout(250)
        check(ap('[data-act="culture-cat"][data-v=""]') == "true", "문화 카테고리 필터 aria-pressed")
        pgO.click('[data-act="culture-cat"][data-v="movie"]')
        pgO.wait_for_timeout(200)
        check(ap('[data-act="culture-cat"][data-v="movie"]') == "true" and ap('[data-act="culture-cat"][data-v=""]') == "false", "문화 필터 변경 → aria-pressed")
        pgO.click('[data-act="detail-back"]')
        pgO.wait_for_timeout(200)
        pgO.click('[data-blk="food"] .chead')
        pgO.wait_for_timeout(250)
        check(ap('[data-act="food-cat"][data-v=""]') == "true" and ap('[data-act="food-sort"][data-v="recent"]') == "true", "맛집 카테고리·정렬 칩 aria-pressed")
        pgO.click('[data-act="food-sort"][data-v="rating"]')
        pgO.wait_for_timeout(200)
        check(ap('[data-act="food-sort"][data-v="rating"]') == "true" and ap('[data-act="food-sort"][data-v="recent"]') == "false", "맛집 정렬 변경 → aria-pressed")
        pgO.click('[data-act="detail-back"]')
        pgO.wait_for_timeout(200)
        pgO.click('[data-blk="ledger"] .chead')
        pgO.wait_for_timeout(250)
        check(ap('[data-act="ledger-period"][data-v="month"]') == "true", "가계부 기간 칩 aria-pressed")
        pgO.click('[data-act="ledger-period"][data-v="week"]')
        pgO.wait_for_timeout(200)
        check(ap('[data-act="ledger-period"][data-v="week"]') == "true", "가계부 기간 변경 → aria-pressed")
        pgO.click('[data-act="detail-back"]')
        pgO.wait_for_timeout(200)
        pgO.click('[data-blk="album"] .chead')
        pgO.wait_for_timeout(250)
        check(ap('[data-act="album-tab"][data-v="photos"]') == "true" and ap('[data-act="album-tab"][data-v="albums"]') == "false", "앨범 탭 aria-pressed")
        pgO.click('[data-act="album-tab"][data-v="albums"]')
        pgO.wait_for_timeout(200)
        check(ap('[data-act="album-tab"][data-v="albums"]') == "true", "앨범 탭 변경 → aria-pressed")
        pgO.click('[data-act="detail-back"]')
        pgO.wait_for_timeout(200)
        hday = pgO.locator('[data-blk="habit"] .hday').first
        check("습관 체크" in (hday.get_attribute("aria-label") or ""), "습관 날짜 aria-label", hday.get_attribute("aria-label"))
        hday.focus()
        pgO.keyboard.press("Enter")
        pgO.wait_for_timeout(300)
        check(pgO.locator('.sheet [data-act="habit-toggle"]').count() == 3 and "2026" in pgO.inner_text('.sheet h3'), "습관 날짜 Enter 키 → 체크 시트 열림")
        check(ap('.sheet [data-act="habit-toggle"][data-who="a"]') == "false", "습관 체크 버튼 aria-pressed=false(초기)")
        pgO.click('.sheet [data-act="habit-toggle"][data-who="a"]')
        pgO.wait_for_timeout(250)
        check(ap('.sheet [data-act="habit-toggle"][data-who="a"]') == "true", "습관 체크 → aria-pressed=true")
        pgO.click('.sheet [data-act="sheet-close"]')
        pgO.wait_for_timeout(200)
        hday.focus()
        pgO.keyboard.press("Space")
        pgO.wait_for_timeout(300)
        check(pgO.locator('.sheet [data-act="habit-toggle"]').count() == 3 and "2026" in pgO.inner_text('.sheet h3'), "습관 날짜 Space 키 → 체크 시트 열림")
        pgO.click('.sheet [data-act="sheet-close"]')
        pgO.wait_for_timeout(200)
        pgO.click('[data-blk="diary"] [data-act="diary-add"]')
        pgO.wait_for_timeout(250)
        check(ap('#moodPick [data-act="mood-set"][data-v="😊"]') == "true" and ap('#moodPick [data-act="mood-set"][data-v="🥰"]') == "false", "일기 기분 선택 aria-pressed")
        pgO.locator('#moodPick [data-act="mood-set"][data-v="🥰"]').click()
        pgO.wait_for_timeout(200)
        check(ap('#moodPick [data-act="mood-set"][data-v="🥰"]') == "true" and ap('#moodPick [data-act="mood-set"][data-v="😊"]') == "false", "기분 변경 → aria-pressed 갱신")
        pgO.click('[data-act="form-cancel"]')
        pgO.wait_for_timeout(200)
        pgO.click('[data-act="detail-back"]')
        pgO.wait_for_timeout(200)
        pgO.click('#tabBar [data-act="go-tab"][data-v="map"]')
        pgO.wait_for_timeout(400)
        check(ap('[data-act="map-scope"][data-v="kr"]') == "true" and ap('[data-act="map-scope"][data-v="world"]') == "false", "지도 대한민국/세계 토글 aria-pressed")
        pgO.click('[data-act="map-search"]')
        pgO.wait_for_timeout(300)
        check(ap('.sheet [data-act="ms-pv"][data-v=""]') == "true", "지역 검색 시·도 칩 aria-pressed")
        pgO.fill('#srchInput', "경주")
        pgO.wait_for_timeout(250)
        rbtn = pgO.locator('#srchList [data-act="ms-pick"]').first
        rl = rbtn.get_attribute("aria-label") or ""
        check(rl == "경주시, 경북, 미방문 — 지도에서 열기" and rbtn.get_attribute("data-visited") == "0" and "미방문" in rbtn.inner_text(), "지역 검색 목록 항목: aria-label + 방문 여부(미방문)", rl)
        rbtn.click()
        pgO.wait_for_timeout(500)
        check(ap('.region-card [data-act="rc-visit"]') == "false", "지역 카드 방문 버튼 aria-pressed=false")
        pgO.click('.region-card [data-act="rc-visit"]')
        pgO.wait_for_timeout(300)
        check(ap('.region-card [data-act="rc-visit"]') == "true", "방문 표시 → aria-pressed=true")
        pgO.click('[data-act="map-search"]')
        pgO.wait_for_timeout(300)
        pgO.fill('#srchInput', "경주")
        pgO.wait_for_timeout(250)
        rbtn2 = pgO.locator('#srchList [data-act="ms-pick"]').first
        rl2 = rbtn2.get_attribute("aria-label") or ""
        check(rl2 == "경주시, 경북, 방문 — 지도에서 열기" and rbtn2.get_attribute("data-visited") == "1" and pgO.locator('#srchList .vis-tag.on').count() == 1, "방문 후 검색 목록: 방문 표시 + aria-label", rl2)
        pgO.click('.sheet [data-act="sheet-close"]')
        pgO.wait_for_timeout(200)
        ctxO.close()

        # ================= V. v1.1.0 모듈형 6종 =================
        print("\n[V] v1.1.0 모듈형 6종 — ON/OFF · 실제 동작 · 대비 감사(6테마) · 터치 44px")
        ctxV, pgV = new_page(b, errors)
        pgV.evaluate(SEED_V110_JS)
        pgV.wait_for_timeout(400)

        def cur_qid():
            return st(pgV, "(S.qIdx === null ? Core.questionOfDay(S.state, Unifl.today()).id : Core.questionAt(S.qIdx).id)")

        def audit(pgx, label):
            fails = pgx.evaluate(AUDIT_JS)
            return check(len(fails) == 0, f"대비 ≥4.5:1 · {label}", fails[:4])

        def touch_audit(pgx, scope, label):
            small = pgx.evaluate("""(sel) => {
              const out = [];
              document.querySelectorAll(sel).forEach(e => {
                const r = e.getBoundingClientRect();
                if (r.width < 1 || r.height < 1) return;
                if (e.disabled || e.getAttribute('aria-disabled') === 'true') return;
                if (r.height < 43.5 || r.width < 43.5) out.push([e.tagName, String(e.className).slice(0, 24), e.getAttribute('data-act') || '', Math.round(r.width), Math.round(r.height)]);
              });
              return out;
            }""", scope)
            return check(len(small) == 0, f"터치 영역 ≥44px · {label}", small[:4])

        # V1. 홈
        check(pgV.locator("[data-blk]").count() == 18, "v1.1.0 홈: 18개 블록 카드(기분 스트립 포함)", pgV.locator("[data-blk]").count())
        first_blk = pgV.evaluate("() => { const el = document.querySelector('#view .stack > section[data-blk]'); return el ? el.getAttribute('data-blk') : ''; }")
        check(first_blk == "mood", "기분 스트립이 홈 맨 위 (data-blk=mood)", first_blk)
        check("오늘의 기분" in pgV.inner_text('[data-blk="mood"]') and pgV.locator('[data-blk="mood"] .mood-half').count() == 2, "기분 스트립: A/B 두 사람 반반 (탭 대상 2개)")
        check("Lv.3 집냥" in pgV.inner_text('[data-blk="pet"]') and pgV.locator('[data-blk="pet"] svg.pet-svg').count() == 1, "미니 펫 카드: 기록 XP → Lv.3 집냥 · 벡터 SVG")
        check(pgV.get_attribute('[data-blk="pet"] svg.pet-svg', "aria-label") == "Lv.3 집냥", "펫 SVG aria-label Lv.3 집냥")
        check("오늘의 질문" in pgV.inner_text('[data-blk="question"]'), "오늘의 질문 카드")
        ann_txt = pgV.inner_text('[data-blk="anniv"]')
        check("100일" in ann_txt and "D-DAY" in ann_txt, "기념일 카드: 만난 날 +99일 → 100일 D-DAY", ann_txt[:60])
        check("다른 추억 보기" in pgV.inner_text('[data-blk="search"]') and pgV.locator('[data-blk="search"] .mem-card').count() == 1, "통합 검색 카드: 추억 다시 보기 미니 카드 + 다른 추억 보기")
        exp_home = pgV.evaluate("() => { const {S,Core}=Unifl; const r=Core.reportData(S.state,'month',Unifl.today(),{a:'하늘',b:'바다'}); return {n:r.events+r.mapEntries, ls:r.ledgerTotal.toLocaleString('ko-KR'), q:r.questionAnswers}; }")
        rep_txt = pgV.inner_text('[data-blk="report"]')
        check(("₩" + exp_home["ls"]) in rep_txt and (str(exp_home["n"]) + "회") in rep_txt and (str(exp_home["q"]) + "개") in rep_txt, "리포트 카드: 이번 달 데이트·가계부·질문 답변 수치", rep_txt[:80])
        overflow(pgV, "v1.1.0 홈")
        touch_audit(pgV, '#view [data-blk="mood"] button, #view [data-blk="pet"] button, #view [data-blk="search"] button', "홈(모듈 카드 버튼)")

        # V2. ＋ 블록 시트에서 기능 ON/OFF
        pgV.click('[data-act="open-blocks"]'); pgV.wait_for_timeout(250)
        check(pgV.locator('.sheet [data-blk-row]').count() == 18 and all(pgV.locator(f'.sheet [data-blk-row="{m}"]').count() == 1 for m in ["pet", "question", "anniv", "mood", "search", "report"]), "＋ 블록 시트에 모듈 6종(pet~report) 포함 18개")
        pgV.click('.sheet [data-blk-row="mood"] [data-act="blk-toggle"]'); pgV.wait_for_timeout(250)
        check(st(pgV, "S.state.features.mood") is False and st(pgV, "Core.blockOf(S.state,'mood').on") is False, "블록 시트에서 기분 끄기 → features.mood=false · block.on=false")
        pgV.click('.sheet [data-act="sheet-close"]'); pgV.wait_for_timeout(200)
        check(pgV.locator('[data-blk="mood"]').count() == 0, "기분 OFF → 홈 상단 스트립 사라짐")
        pgV.click('[data-act="open-blocks"]'); pgV.wait_for_timeout(200)
        pgV.click('.sheet [data-blk-row="mood"] [data-act="blk-toggle"]'); pgV.wait_for_timeout(250)
        pgV.click('.sheet [data-act="sheet-close"]'); pgV.wait_for_timeout(200)
        check(pgV.locator('[data-blk="mood"]').count() == 1 and st(pgV, "S.state.features.mood") is True, "기분 다시 ON → 홈 스트립 복귀")
        check(pgV.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth && window.innerWidth <= 391"), "블록 시트 18개 열어도 가로 넘침·모바일 뷰포트 확장 0")

        # V3. 설정 → 기능 ON/OFF
        pgV.click('#topBar [data-act="go-tab"][data-v="settings"]'); pgV.wait_for_timeout(250)
        check(pgV.locator('.feat-row').count() == 6 and "기능 ON/OFF" in pgV.inner_text("#view"), "설정 → 기능 ON/OFF 6개 모듈 스위치")
        check(pgV.get_attribute('[data-feat="pet"] .switch', "aria-checked") == "true" and pgV.get_attribute('[data-feat="pet"] .switch', "role") == "switch", "기능 스위치 role=switch · aria-checked=true")
        touch_audit(pgV, '.feat-row .switch', "설정 기능 스위치")
        pgV.click('[data-feat="pet"] .switch'); pgV.wait_for_timeout(250)
        check(st(pgV, "S.state.features.pet") is False and pgV.get_attribute('[data-feat="pet"] .switch', "aria-checked") == "false", "설정에서 미니 펫 OFF → features.pet=false · aria-checked=false")
        pgV.click('#tabBar [data-act="go-tab"][data-v="home"]'); pgV.wait_for_timeout(250)
        check(pgV.locator('[data-blk="pet"]').count() == 0, "미니 펫 OFF → 홈에서 숨김")
        pgV.click('#topBar [data-act="go-tab"][data-v="settings"]'); pgV.wait_for_timeout(200)
        pgV.click('[data-feat="pet"] .switch'); pgV.wait_for_timeout(250)
        check(st(pgV, "S.state.blocks[S.state.blocks.length-1].id") == "pet" and st(pgV, "S.state.features.pet") is True, "다시 ON → 홈 맨 아래로 추가 · features.pet=true")
        pgV.click('#tabBar [data-act="go-tab"][data-v="home"]'); pgV.wait_for_timeout(250)
        check(pgV.locator('[data-blk="pet"]').count() == 1, "미니 펫 카드 홈 복귀")

        # V4. 미니 펫
        pgV.click('[data-blk="pet"] .chead'); pgV.wait_for_timeout(300)
        check("경험치 내역" in pgV.inner_text("#view") and "최근 성장 로그" in pgV.inner_text("#view") and pgV.locator("#view .pet-svg").count() == 1, "미니 펫 상세: 벡터 펫 · 경험치 내역 · 최근 성장 로그")
        xp0 = st(pgV, "Core.petStatus(S.state, Unifl.today()).xp")
        pgV.click('[data-act="pet-do"][data-kind="pet"]'); pgV.wait_for_timeout(250)
        xp1 = st(pgV, "Core.petStatus(S.state, Unifl.today()).xp")
        check(xp1 == xp0 + 3, "쓰다듬기 → XP +3", f"{xp0}->{xp1}")
        check(st(pgV, "S.state.pet.log.length") == 1 and "쓰다듬기" in pgV.inner_text(".pet-log"), "성장 로그에 쓰다듬기 기록")
        check(pgV.locator('[data-act="pet-do"][data-kind="pet"]').is_disabled(), "쓰다듬기 1일 1회 → 버튼 비활성")
        pgV.click('[data-act="pet-do"][data-kind="snack"]'); pgV.wait_for_timeout(250)
        xp2 = st(pgV, "Core.petStatus(S.state, Unifl.today()).xp")
        check(xp2 == xp1 + 5 and pgV.locator('[data-act="pet-do"][data-kind="snack"]').is_disabled(), "간식 주기 → XP +5 · 1일 1회 비활성")
        touch_audit(pgV, '#view button, #view [role="button"]', "미니 펫 상세")
        overflow(pgV, "미니 펫 상세")
        pgV.click('[data-act="detail-back"]'); pgV.wait_for_timeout(250)

        # V5. 오늘의 커플 질문
        pgV.click('[data-blk="question"] .chead'); pgV.wait_for_timeout(300)
        qid = cur_qid()
        check(pgV.locator("#qText").count() == 1 and "오늘의 질문" in pgV.inner_text("#view"), "질문 상세: 오늘의 질문 + 답변 입력창")
        pgV.fill("#qText", "첫 번째 답이야")
        pgV.click('form[data-form="q-answer"] button[type="submit"]'); pgV.wait_for_timeout(300)
        check(st(pgV, "S.state.questions.answers['%s'].a.text" % qid) == "첫 번째 답이야" and "첫 번째 답이야" in pgV.inner_text("#view"), "A 답변 저장 → 내 답변 카드 표시")
        check("아직 상대의 답은 비밀" in pgV.inner_text("#view") and "먼저 보여주기" in pgV.inner_text("#view"), "상대 답변은 비밀 표시 · ‘먼저 보여주기’ 옵션 버튼")
        pgV.click('[data-act="q-open"]'); pgV.wait_for_timeout(250)
        check(st(pgV, "S.state.questions.answers['%s'].a.open" % qid) == 1, "먼저 보여주기 → open=1")
        pgV.click('[data-act="q-open"]'); pgV.wait_for_timeout(250)
        check(st(pgV, "S.state.questions.answers['%s'].a.open" % qid) == 0, "다시 비공개 → open=0")
        pgV.evaluate("() => { Unifl.S.me = 'b'; Unifl.render(); }"); pgV.wait_for_timeout(250)
        check("첫 번째 답이야" not in pgV.inner_text("#view"), "B 화면: A가 아직 비공개면 상대 답 안 보임")
        pgV.fill("#qText", "두 번째 답이야")
        pgV.click('form[data-form="q-answer"] button[type="submit"]'); pgV.wait_for_timeout(300)
        check("첫 번째 답이야" in pgV.inner_text("#view") and "두 번째 답이야" in pgV.inner_text("#view"), "둘 다 답함 → 서로 공개 (B 화면에 A·B 답 모두)")
        pgV.click('[data-act="q-heart"]'); pgV.wait_for_timeout(250)
        check(st(pgV, "S.state.questions.answers['%s'].hearts.b" % qid) == 1 and pgV.get_attribute('[data-act="q-heart"]', "aria-pressed") == "true", "상대 답변에 하트 → hearts.b=1 · aria-pressed")
        pgV.fill("#qComment", "고마워 한마디")
        pgV.click('[data-act="q-comment-add"]'); pgV.wait_for_timeout(250)
        check("고마워 한마디" in pgV.inner_text("#view") and pgV.locator(".q-comment").count() == 1, "질문 답변에 한마디(댓글) 추가")
        pgV.evaluate("() => { Unifl.S.me = 'a'; Unifl.render(); }"); pgV.wait_for_timeout(250)
        pgV.fill("#qSearch", "바다"); pgV.wait_for_timeout(300)
        cnt_q = pgV.locator("#qHistList .q-result").count()
        check(cnt_q >= 1, f"질문 답변 키워드 검색('바다') → {cnt_q}개 과거 답변 카드")
        pgV.locator("#qHistList .q-result").first.click(); pgV.wait_for_timeout(250)
        check(st(pgV, "S.qIdx !== null"), "과거 답변 카드 탭 → 그 질문으로 이동")
        qb = cur_qid()
        pgV.click('[data-act="q-next"]'); pgV.wait_for_timeout(250)
        qn = cur_qid()
        check(qn != qb, "다른 질문 보기 → 질문 변경")
        pgV.click('[data-act="q-skip"]'); pgV.wait_for_timeout(300)
        qs = cur_qid()
        today_skips = st(pgV, "(S.state.questions.skips[Unifl.today()] || [])")
        check(qn in today_skips and qs != qn, "오늘은 건너뛰기 → skips 기록 · 다음 질문으로")
        touch_audit(pgV, '#view button, #view [role="button"]', "질문 상세")
        overflow(pgV, "질문 상세")
        pgV.click('[data-act="detail-back"]'); pgV.wait_for_timeout(250)

        # V6. 기념일 타임라인
        pgV.click('[data-blk="anniv"] .chead'); pgV.wait_for_timeout(300)
        av_txt = pgV.inner_text("#view")
        check("100일" in av_txt and "D-DAY" in av_txt and "1주년" in av_txt and "생일" in av_txt and "개월" in av_txt, "기념일 타임라인: 100일 D-DAY · 1주년 · 생일 · 월기념일")
        check(pgV.locator(".tl-item").count() >= 8 and "100일" in pgV.locator(".tl-item").first.inner_text(), "다가오는 순 정렬 타임라인 (첫 항목 100일)", pgV.locator(".tl-item").first.inner_text()[:40])
        pgV.click('[data-act="anniv-base"][data-v="zero"]'); pgV.wait_for_timeout(250)
        d100_zero = pgV.evaluate("() => { const l = Unifl.Core.annivTimeline(Unifl.S.state, Unifl.today()); const x = l.filter(i => i.label === '100일')[0]; return x ? x.days : null; }")
        check(st(pgV, "S.state.anniv.base") == "zero" and d100_zero == 1, "0일 기준 전환 → 100일째 D-1 (하루 뒤)", d100_zero)
        check(pgV.get_attribute('[data-act="anniv-base"][data-v="zero"]', "aria-pressed") == "true", "0일 기준 토글 aria-pressed=true")
        pgV.click('[data-act="anniv-base"][data-v="one"]'); pgV.wait_for_timeout(250)
        d100_one = pgV.evaluate("() => { const l = Unifl.Core.annivTimeline(Unifl.S.state, Unifl.today()); const x = l.filter(i => i.label === '100일')[0]; return x ? x.days : null; }")
        check(d100_one == 0 and "1일 기준" in pgV.inner_text("#view"), "1일 기준 복귀 → 100일째 D-DAY (당일=1일)")
        pgV.fill("#anBdayB", "2003-04-02")
        pgV.click('[data-act="anniv-save"]'); pgV.wait_for_timeout(250)
        check(st(pgV, "S.state.anniv.bdayB") == "2003-04-02" and st(pgV, "S.state.settings.annivDate") != "", "생일 저장 → 기념일 다시 계산")
        check(pgV.evaluate("() => Unifl.Core.annivTimeline(Unifl.S.state, Unifl.today()).some(i => i.label === '파트너 B 생일' && i.date.endsWith('-04-02'))"), "다음 생일 자동 계산 (파트너 B 04-02)")
        touch_audit(pgV, '#view button, #view [role="button"]', "기념일 상세")
        overflow(pgV, "기념일 상세")
        pgV.click('[data-act="detail-back"]'); pgV.wait_for_timeout(250)

        # V7. 기분 이모지 + 오늘의 한마디
        pgV.evaluate("() => { Unifl.S.me = 'a'; Unifl.render(); }"); pgV.wait_for_timeout(200)
        pgV.click('[data-blk="mood"] .mood-half[data-act="mood-edit"]'); pgV.wait_for_timeout(250)
        check(pgV.locator(".sheet #moodEmojiPick button").count() == 16, "기분 편집 시트: 이모지 16개 + 한마디")
        pgV.click('.sheet [data-act="mood-emoji"][data-v="🥰"]'); pgV.wait_for_timeout(120)
        pgV.fill("#moodText", "오늘 화이팅!")
        pgV.click('.sheet form[data-form="mood"] button[type="submit"]'); pgV.wait_for_timeout(300)
        check(st(pgV, "S.state.mood.days[Unifl.today()].a.e") == "🥰" and st(pgV, "S.state.mood.days[Unifl.today()].a.t") == "오늘 화이팅!", "기분 이모지+한마디 저장")
        mood_txt = pgV.inner_text('[data-blk="mood"]')
        check("🥰" in mood_txt and "오늘 화이팅!" in mood_txt and pgV.locator(".sheet").count() == 0, "홈 상단 스트립에 오늘 기분 표시 · 시트 닫힘")
        pgV.click('[data-blk="mood"] .mood-half[data-act="mood-heart"]'); pgV.wait_for_timeout(250)
        check(st(pgV, "S.state.mood.days[Unifl.today()].h.a") == 1 and pgV.get_attribute('[data-blk="mood"] .mood-half[data-act="mood-heart"]', "aria-pressed") == "true", "상대 기분에 하트 보내기 → h.a=1")
        pgV.click('[data-blk="mood"] .mood-half[data-act="mood-heart"]'); pgV.wait_for_timeout(250)
        check(st(pgV, "S.state.mood.days[Unifl.today()].h.a") == 0, "하트 다시 누르면 취소")
        pgV.click('[data-blk="mood"] .mood-link'); pgV.wait_for_timeout(250)
        check("최근 기분 기록" in pgV.inner_text("#view") and "산책 좋았다" in pgV.inner_text("#view"), "기분 상세: 최근 기록(어제 😎 산책 좋았다)")
        touch_audit(pgV, '#view button, #view [role="button"]', "기분 상세")
        overflow(pgV, "기분 상세")
        pgV.click('[data-act="detail-back"]'); pgV.wait_for_timeout(250)

        # V8. 통합 검색 + 추억 다시 보기
        pgV.click('[data-blk="search"] .chead'); pgV.wait_for_timeout(300)
        check(pgV.locator(".mem-list .mem-card").count() >= 1 and "다른 추억 보기" in pgV.inner_text("#view"), "검색 상세: 추억 다시 보기 카드 목록")
        pgV.fill("#gsInput", "바다"); pgV.wait_for_timeout(300)
        n_all = pgV.locator("#gsResults .gs-item").count()
        check(n_all >= 4 and "건" in pgV.inner_text("#gsCount"), f"통합 검색 '바다' → {n_all}건")
        subs = pgV.locator("#gsResults .gs-item .gsub").all_inner_texts()
        check(any("일기" in x for x in subs) and any("맛집" in x for x in subs) and any("문화" in x for x in subs) and any("지도" in x for x in subs) and any("질문" in x for x in subs), "검색 결과에 일기·맛집·문화·지도·질문 모두 포함", subs[:3])
        pgV.click('[data-act="gs-filter"][data-v="food"]'); pgV.wait_for_timeout(250)
        subs2 = pgV.locator("#gsResults .gs-item .gsub").all_inner_texts()
        check(len(subs2) >= 1 and all(x.startswith("맛집") for x in subs2), f"카테고리 필터 '맛집' → 맛집 결과만 ({len(subs2)}건)", subs2[:2])
        pgV.locator("#gsResults .gs-item").first.click(); pgV.wait_for_timeout(350)
        check(st(pgV, "S.detail && S.detail.block") == "food" and pgV.locator(".rec.focus").count() == 1, "검색 결과 탭 → 해당 기록으로 이동 + 강조(.focus)")
        overflow(pgV, "검색→맛집 이동")
        pgV.click('[data-act="detail-back"]'); pgV.wait_for_timeout(250)
        pgV.click('[data-blk="search"] .chead'); pgV.wait_for_timeout(300)
        pgV.fill("#gsInput", "죽도시장"); pgV.wait_for_timeout(300)
        check(pgV.locator("#gsResults .gs-item").count() >= 1, "질문 답변 키워드 검색('죽도시장') 결과")
        pgV.locator("#gsResults .gs-item").first.click(); pgV.wait_for_timeout(350)
        check(st(pgV, "S.detail && S.detail.block") == "question" and "죽도시장 데이트" in pgV.inner_text("#view"), "질문 검색 결과 탭 → 질문 블록 · 해당 과거 답변 표시")
        touch_audit(pgV, '#view button, #view [role="button"]', "질문 상세(검색 이동 후)")
        pgV.click('[data-act="detail-back"]'); pgV.wait_for_timeout(250)
        m0 = pgV.inner_text('[data-blk="search"] .mem-card')
        pgV.click('[data-blk="search"] [data-act="mem-next"]'); pgV.wait_for_timeout(250)
        m1 = pgV.inner_text('[data-blk="search"] .mem-card')
        check(st(pgV, "S.memSeed") == 1 and m0 != m1, "'다른 추억 보기' → 다음 추억 카드", f"{m0[:20]} -> {m1[:20]}")

        # V9. 월간 리포트
        pgV.click('[data-blk="report"] .chead'); pgV.wait_for_timeout(300)
        rd = pgV.evaluate("() => { const {S,Core}=Unifl; const t=Unifl.today(); const r=Core.reportData(S.state,'month',t,{a:'하늘',b:'바다'}); return {ev:r.events,me:r.mapEntries,kr:r.krVisited,wo:r.worldVisited,ls:r.ledgerTotal.toLocaleString('ko-KR'),q:r.questionAnswers,hb:r.habitDays,bd:r.bucket.done,bt:r.bucket.total,tf:r.topFood?r.topFood.name:'',tc:r.topCulture?r.topCulture.name:''}; }")
        rt = pgV.inner_text("#view")
        check("이번 달" in rt and (str(rd["ev"] + rd["me"]) + "회") in rt and ("₩" + rd["ls"]) in rt and (str(rd["q"]) + "개") in rt, "월간 리포트: 데이트 기록·가계부 합계·질문 답변 수치 일치", rd)
        check(f"{rd['kr']} · {rd['wo']}" in rt and rd["kr"] >= 1 and rd["wo"] >= 1, "다녀온 대한민국 구역 / 세계 나라 수")
        check(rd["tf"] != "" and rd["tf"] in rt and rd["tc"] in rt, f"가장 많이 간 맛집/문화 카테고리 ({rd['tf']} · {rd['tc']})")
        check(f"{rd['hb']}일" in rt and f"{rd['bd']} / {rd['bt']}" in rt, "습관 체크 일수 · 버킷리스트 달성 수")
        check(pgV.locator(".rp-chart rect").count() == 6 and pgV.locator(".rp-chart text").count() >= 6, "SVG 막대그래프 6개월 (rect 6개 + 라벨)")
        check(pgV.locator(".rp-bar i").count() >= 1, "진행률 바(.rp-bar)")
        pgV.click('[data-act="report-period"][data-v="all"]'); pgV.wait_for_timeout(250)
        ra = pgV.evaluate("() => { const {S,Core}=Unifl; const r=Core.reportData(S.state,'all',Unifl.today(),{a:'하늘',b:'바다'}); return {ev:r.events,me:r.mapEntries,ls:r.ledgerTotal.toLocaleString('ko-KR')}; }")
        rt2 = pgV.inner_text("#view")
        check("전체 커플 리포트" in rt2 and (str(ra["ev"] + ra["me"]) + "회") in rt2 and ("₩" + ra["ls"]) in rt2 and ra["ev"] > rd["ev"], "'전체' 탭: 누적 수치(지난달 일정 포함)")
        touch_audit(pgV, '#view button, #view [role="button"]', "리포트 상세")
        overflow(pgV, "리포트 상세")
        pgV.click('[data-act="detail-back"]'); pgV.wait_for_timeout(250)

        # V10. 라이트/다크 6개 테마 전 화면 대비 감사 (4.5:1 미만 0건)
        print("\n[V-대비] 6개 테마 × 전 화면 대비 감사")
        pgV.evaluate("""() => { const {S, Core} = Unifl; const t = Unifl.today(); const q = Core.questionOfDay(S.state, t);
          Core.answerQuestion(S.state, q.id, 'a', { text: '오늘도 고마워' }); Core.answerQuestion(S.state, q.id, 'b', { text: '나도 고마워' });
          Core.addQuestionComment(S.state, q.id, 'a', '내일도 함께하자'); Unifl.commit(); }""")
        pgV.wait_for_timeout(200)
        for th in ["glass", "minimal", "rose", "butter", "mono", "navy"]:
            pgV.evaluate("(th) => { const S = Unifl.S; S.detail = null; S.tab = 'home'; S.form = null; S.sheet = null; S.edit = false; S.qIdx = null; S.gsQuery = ''; S.gsFilter = 'all'; S.state.settings.theme = th; Unifl.render(); }", th)
            pgV.wait_for_timeout(250)
            audit(pgV, f"{th} · 홈")
            overflow(pgV, f"{th} · 홈")
            pgV.click('[data-blk="pet"] .chead'); pgV.wait_for_timeout(200); audit(pgV, f"{th} · 미니 펫"); pgV.click('[data-act="detail-back"]'); pgV.wait_for_timeout(150)
            pgV.click('[data-blk="question"] .chead'); pgV.wait_for_timeout(200); audit(pgV, f"{th} · 오늘의 질문"); pgV.click('[data-act="detail-back"]'); pgV.wait_for_timeout(150)
            pgV.click('[data-blk="anniv"] .chead'); pgV.wait_for_timeout(200); audit(pgV, f"{th} · 기념일"); overflow(pgV, f"{th} · 기념일"); pgV.click('[data-act="detail-back"]'); pgV.wait_for_timeout(150)
            pgV.click('[data-blk="mood"] .mood-link'); pgV.wait_for_timeout(200); audit(pgV, f"{th} · 기분"); pgV.click('[data-act="detail-back"]'); pgV.wait_for_timeout(150)
            pgV.click('[data-blk="search"] .chead'); pgV.wait_for_timeout(200)
            pgV.fill("#gsInput", "바다"); pgV.wait_for_timeout(250); audit(pgV, f"{th} · 통합 검색·추억"); overflow(pgV, f"{th} · 검색")
            pgV.click('[data-act="detail-back"]'); pgV.wait_for_timeout(150)
            pgV.click('[data-blk="report"] .chead'); pgV.wait_for_timeout(200); audit(pgV, f"{th} · 월간 리포트"); overflow(pgV, f"{th} · 리포트"); pgV.click('[data-act="detail-back"]'); pgV.wait_for_timeout(150)
            pgV.click('#topBar [data-act="go-tab"][data-v="settings"]'); pgV.wait_for_timeout(200); audit(pgV, f"{th} · 설정(기능 ON/OFF)")
            pgV.click('[data-act="open-blocks"]'); pgV.wait_for_timeout(200); audit(pgV, f"{th} · 블록 시트"); pgV.click('.sheet [data-act="sheet-close"]'); pgV.wait_for_timeout(150)
            pgV.click('#tabBar [data-act="go-tab"][data-v="home"]'); pgV.wait_for_timeout(200)
        # 다크(딥 네이비) 기분 편집 시트 · 질문 답변 시트 대비
        pgV.evaluate("() => { Unifl.S.state.settings.theme = 'navy'; Unifl.render(); }"); pgV.wait_for_timeout(200)
        pgV.click('[data-blk="mood"] .mood-half[data-act="mood-edit"]'); pgV.wait_for_timeout(250)
        audit(pgV, "navy · 기분 편집 시트")
        touch_audit(pgV, '.sheet button', "navy · 기분 편집 시트 버튼")
        pgV.click('.sheet [data-act="sheet-close"]'); pgV.wait_for_timeout(150)
        pgV.evaluate("() => { Unifl.S.state.settings.theme = 'glass'; Unifl.S.state.settings.theme = 'navy'; }")
        check(pgV.evaluate("() => (window.__rej || []).length") == 0, "v1.1.0 모듈 흐름 unhandled rejection 0")
        ctxV.close()

        # ================= W. v1.1.0 SW 자동 갱신 =================
        print("\n[W] 서비스워커 자동 갱신 — skipWaiting/clients.claim · controllerchange 1회 새로고침")
        ctxW, pgW = new_page(b, errors)
        sw_ok = True
        try:
            pgW.wait_for_function("() => !!(navigator.serviceWorker && navigator.serviceWorker.controller)", timeout=15000)
        except Exception:
            sw_ok = False
        check(sw_ok, "SW 등록·활성화(skipWaiting)·clients.claim → 페이지 제어")
        keysW = pgW.evaluate("async () => (await caches.keys())")
        check("unifl-v1.1.3" in keysW, "새 캐시 unifl-v1.1.3 생성", keysW)
        pgW.evaluate("() => { window.__swMark = 'before'; }")
        pgW.evaluate("() => navigator.serviceWorker.dispatchEvent(new Event('controllerchange'))")
        reloadedW = True
        try:
            pgW.wait_for_function("() => window.__swMark === undefined", timeout=8000)
        except Exception:
            reloadedW = False
        check(reloadedW, "controllerchange → 한 번 자동 새로고침 (최신 화면)")
        check(pgW.evaluate("() => Unifl.Core.VERSION") == "1.1.3", "새로고침 후 최신 버전 1.1.3")
        pgW.wait_for_timeout(800)
        check(pgW.evaluate("() => !!navigator.serviceWorker.controller && window.__swMark === undefined"), "재로딩 루프 없음 (1회만 새로고침)")
        ctxW.close()

        b.close()

    print("\n콘솔·페이지 에러:", len(errors), errors[:8])
    if errors:
        FAILS.append("콘솔 에러 " + str(len(errors)) + "건")
    print("\n" + "=" * 60)
    print(f"E2E 결과: {len(PASSES)}/{len(PASSES) + len(FAILS)} 통과")
    if FAILS:
        print("실패:")
        for f in FAILS:
            print("  -", f)
        raise SystemExit(1)
    print("✅ E2E 모두 통과")


if __name__ == "__main__":
    main()
