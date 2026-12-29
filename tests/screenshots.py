#!/usr/bin/env python3
"""가냥이 키우기 · 미리보기 스크린샷 (390×844 · dsf 2 · 라이트/다크)

중립적인 데모 데이터(그라데이션 테스트 이미지)만 사용합니다. 실명·실제 날짜·얼굴 사진 없음.
결과: /workspace/screenshots/unifl/v1.0.1/
"""
import base64
import functools
import http.server
import io
import json
import math
import os
import pathlib
import socketserver
import threading
import time

_BL = "/workspace/.browserlibs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_BL) and "LD_LIBRARY_PATH" not in os.environ:
    os.environ["LD_LIBRARY_PATH"] = _BL

from PIL import Image, ImageDraw, ImageFilter
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = pathlib.Path("/workspace/screenshots/unifl/v1.0.1")
OUT.mkdir(parents=True, exist_ok=True)
PORT = 8795


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=str(ROOT))
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


# ---------------------------------------------------------------- 데모 이미지(중립 그라데이션)
def make_img(w, h, top, bottom, kind="hill"):
    img = Image.new("RGB", (w, h), top)
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(top[0] + (bottom[0] - top[0]) * t)
        g = int(top[1] + (bottom[1] - top[1]) * t)
        b = int(top[2] + (bottom[2] - top[2]) * t)
        for x in range(w):
            px[x, y] = (r, g, b)
    d = ImageDraw.Draw(img, "RGBA")
    if kind == "sun":
        cx, cy, rad = int(w * 0.68), int(h * 0.32), int(min(w, h) * 0.13)
        d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(255, 244, 220, 200))
        for k, col in enumerate([(90, 70, 120, 150), (60, 50, 95, 190)]):
            pts = [(0, h)]
            for x in range(0, w + 1, 20):
                yy = h * (0.72 + 0.07 * k) - 60 * math.sin(x / (w * 0.23) + k * 1.3) - 30 * math.sin(x / 60.0 + k)
                pts.append((x, yy))
            pts.append((w, h))
            d.polygon(pts, fill=col)
    elif kind == "sea":
        for k in range(5):
            y0 = h * (0.58 + k * 0.09)
            d.rectangle([0, y0, w, y0 + h * 0.09], fill=(255, 255, 255, 26 + 10 * k))
        d.ellipse([w * 0.15, h * 0.16, w * 0.15 + 90, h * 0.16 + 90], fill=(255, 250, 235, 190))
    elif kind == "night":
        for i in range(70):
            x = (i * 137) % w
            y = (i * 71) % int(h * 0.5)
            d.rectangle([x, y + int(h * 0.45), x + 26, h], fill=(30 + (i * 7) % 40, 34 + (i * 11) % 40, 80 + (i * 13) % 60, 200))
        for i in range(40):
            x = (i * 97) % w
            y = (i * 53) % int(h * 0.4)
            d.ellipse([x, y, x + 4, y + 4], fill=(255, 240, 200, 200))
    elif kind == "mountain":
        for k, col in enumerate([(120, 150, 120, 200), (80, 115, 95, 230), (55, 85, 75, 255)]):
            pts = [(0, h)]
            for x in range(0, w + 1, 16):
                yy = h * (0.52 + 0.12 * k) - (120 - 30 * k) * math.sin(x / (w * 0.17) + k * 0.9) ** 2
                pts.append((x, yy))
            pts.append((w, h))
            d.polygon(pts, fill=col)
    elif kind == "cafe":
        d.rectangle([w * 0.55, h * 0.45, w * 0.95, h * 0.95], fill=(255, 240, 220, 160))
        d.ellipse([w * 0.12, h * 0.52, w * 0.2, h * 0.52 + w * 0.08], fill=(255, 255, 255, 180))
        d.rectangle([w * 0.145, h * 0.53, w * 0.175, h * 0.72], fill=(120, 80, 60, 200))
    elif kind == "flower":
        for i in range(26):
            cx = (i * 131 + 40) % w
            cy = int(h * (0.42 + 0.5 * ((i * 37) % 100) / 100.0))
            r = 14 + (i % 4) * 5
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 190 + (i * 7) % 50, 205, 220))
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=86)
    return buf.getvalue()


def build_photos():
    specs = {
        "ph_demo_bg": make_img(900, 1200, (236, 226, 224), (162, 186, 220), "sun"),
        "ph_demo_p1": make_img(900, 680, (255, 176, 132), (108, 96, 170), "sun"),
        "ph_demo_p2": make_img(900, 680, (146, 204, 236), (38, 92, 150), "sea"),
        "ph_demo_p3": make_img(900, 680, (30, 34, 78), (140, 76, 120), "night"),
        "ph_demo_p4": make_img(900, 680, (196, 226, 214), (52, 96, 88), "mountain"),
        "ph_demo_p5": make_img(900, 680, (250, 232, 210), (120, 96, 80), "cafe"),
        "ph_demo_p6": make_img(900, 680, (250, 214, 226), (130, 150, 110), "flower"),
    }
    return {k: base64.b64encode(v).decode("ascii") for k, v in specs.items()}


def meta(pid, name="demo.jpg", w=900, h=680, at="2026-12-20T10:00:00.000Z"):
    return {"id": pid, "name": name, "w": w, "h": h, "bytes": 120000, "url": "", "viewUrl": "", "at": at}


def seed_state():
    P = meta
    return {
        "rev": 0,
        "settings": {"appName": "가냥이 키우기", "theme": "glass", "names": {"a": "파트너 A", "b": "파트너 B"}, "icons": {"a": "🐱", "b": "🐰"}, "annivDate": "2025-03-01"},
        "bg": {"photo": P("ph_demo_bg", "bg.jpg", 900, 1200), "adj": {"x": 50, "y": 50, "z": 1}},
        "blocks": [{"id": i, "on": True, "title": ""} for i in ["krmap", "habit", "culture", "food", "album", "ledger", "diary", "worldmap", "calendar", "custom", "bucket", "dday"]],
        "ddays": [
            {"id": "dd_1", "title": "우리 1000일", "date": "2027-11-25", "icon": "💯", "repeat": "none"},
            {"id": "dd_2", "title": "파트너 A 생일", "date": "2027-01-06", "icon": "🎂", "repeat": "yearly"},
            {"id": "dd_3", "title": "첫 해외여행", "date": "2027-02-14", "icon": "✈️", "repeat": "none"},
        ],
        "events": [
            {"id": "ev_1", "date": "2026-12-25", "title": "크리스마스 데이트", "who": "both", "memo": "카페 투어 · 영화", "photo": P("ph_demo_p6"), "at": "2026-12-25T10:00:00.000Z"},
            {"id": "ev_2", "date": "2026-12-31", "title": "연말 불꽃놀이", "who": "both", "memo": "강가 공원", "photo": None, "at": "2026-12-28T10:00:00.000Z"},
            {"id": "ev_3", "date": "2027-01-02", "title": "신년 산행", "who": "both", "memo": "가는 길 김밥 포장", "photo": P("ph_demo_p4"), "at": "2026-12-28T11:00:00.000Z"},
            {"id": "ev_4", "date": "2026-12-28", "title": "파트너 A 약속", "who": "a", "memo": "", "photo": None, "at": "2026-12-27T10:00:00.000Z"},
            {"id": "ev_5", "date": "2026-12-30", "title": "파트너 B 모임", "who": "b", "memo": "", "photo": None, "at": "2026-12-27T11:00:00.000Z"},
            {"id": "ev_6", "date": "2026-12-12", "title": "겨울 바다 산책", "who": "both", "memo": "맑고 추웠던 날", "photo": P("ph_demo_p2"), "at": "2026-12-12T10:00:00.000Z"},
        ],
        "habit": {"2026-12-27": {"a": 1, "b": 0}, "2026-12-28": {"a": 1, "b": 1}, "2026-12-29": {"a": 1, "b": 1}},
        "culture": [
            {"id": "cu_1", "cat": "movie", "title": "겨울의 마지막 장면", "date": "2026-12-20", "rating": 5, "review": "여운이 오래 남았다", "photo": P("ph_demo_p3"), "at": "2026-12-20T10:00:00.000Z"},
            {"id": "cu_2", "cat": "exhibit", "title": "빛의 정원 전시", "date": "2026-12-06", "rating": 4.5, "review": "사진이 잘 나오는 곳", "photo": P("ph_demo_p5"), "at": "2026-12-06T10:00:00.000Z"},
            {"id": "cu_3", "cat": "escape", "title": "시계탑의 비밀", "date": "2026-11-22", "rating": 4, "review": "힌트 타이밍이 좋았다", "photo": None, "at": "2026-11-22T10:00:00.000Z"},
        ],
        "food": [
            {"id": "fo_1", "cat": "korean", "name": "동네 국수집", "area": "동네", "date": "2026-12-12", "rating": 5, "memo": "멸치 육수가 진하다 · 정찰제", "link": "https://map.naver.com/p/entry/place/1234567890", "tags": ["또갈집", "분위기"], "photo": P("ph_demo_p6"), "at": "2026-12-12T10:00:00.000Z"},
            {"id": "fo_2", "cat": "cafe", "name": "햇살 카페", "area": "시내", "date": "2026-12-06", "rating": 4.5, "memo": "창가 자리 추천 · 콘센트 많음", "link": "https://map.kakao.com/link/map/1234567890", "tags": ["분위기"], "photo": P("ph_demo_p5"), "at": "2026-12-06T10:00:00.000Z"},
            {"id": "fo_3", "cat": "western", "name": "작은 파스타집", "area": "시내", "date": "2026-11-20", "rating": 4, "memo": "웨이팅 15분", "link": "", "tags": ["또갈집"], "photo": None, "at": "2026-11-20T10:00:00.000Z"},
        ],
        "album": {
            "photos": [
                {"id": "ap_1", "who": "a", "date": "2026-12-25", "memo": "", "photo": P("ph_demo_p1"), "at": "2026-12-25T10:00:00.000Z"},
                {"id": "ap_2", "who": "b", "date": "2026-12-25", "memo": "", "photo": P("ph_demo_p2"), "at": "2026-12-25T10:05:00.000Z"},
                {"id": "ap_3", "who": "a", "date": "2026-12-20", "memo": "", "photo": P("ph_demo_p3"), "at": "2026-12-20T10:00:00.000Z"},
            ],
            "albums": [
                {"id": "al_1", "name": "겨울 여행", "photos": [P("ph_demo_p1"), P("ph_demo_p2"), P("ph_demo_p4")], "at": "2026-12-26T10:00:00.000Z"},
                {"id": "al_2", "name": "카페 투어", "photos": [P("ph_demo_p5")], "at": "2026-12-26T10:00:00.000Z"},
            ],
            "feature": None,
        },
        "ledger": {"groups": [
            {"id": "lg_1", "title": "크리스마스 데이트", "date": "2026-12-25", "at": "2026-12-25T10:00:00.000Z", "items": [
                {"id": "it_1", "title": "점심 파스타", "amount": 42000, "payer": "a", "cat": "food", "date": "2026-12-25", "memo": "", "at": "2026-12-25T10:00:00.000Z"},
                {"id": "it_2", "title": "커피", "amount": 11000, "payer": "b", "cat": "cafe", "date": "2026-12-25", "memo": "", "at": "2026-12-25T10:00:00.000Z"},
                {"id": "it_3", "title": "영화", "amount": 28000, "payer": "both", "cat": "culture", "date": "2026-12-25", "memo": "팝콘 세트", "at": "2026-12-25T10:00:00.000Z"},
            ]},
            {"id": "lg_2", "title": "주말 산책", "date": "2026-12-12", "at": "2026-12-12T10:00:00.000Z", "items": [
                {"id": "it_4", "title": "분식", "amount": 14000, "payer": "b", "cat": "food", "date": "2026-12-12", "memo": "", "at": "2026-12-12T10:00:00.000Z"},
            ]},
        ]},
        "diary": [
            {"id": "di_1", "date": "2026-12-25", "author": "a", "title": "반짝이던 하루", "body": "거리마다 불빛이 켜져 있었다. 따뜻한 커피를 들고 오래 걸었고, 저녁에는 영화관 앞에서 한참 웃었다.", "mood": "🥰", "comments": [{"id": "cm_1", "by": "b", "text": "오늘 너무 좋았어 ♥", "at": "2026-12-25T22:00:00.000Z"}], "at": "2026-12-25T21:00:00.000Z"},
            {"id": "di_2", "date": "2026-12-20", "author": "b", "title": "영화 보던 날", "body": "여운이 오래 남는 영화였다. 나오는 길에 한참 이야기했다.", "mood": "😊", "comments": [], "at": "2026-12-20T22:00:00.000Z"},
        ],
        "bucket": [
            {"id": "bk_1", "text": "제주 한 달 살기", "done": 0, "at": "2026-12-01T10:00:00.000Z"},
            {"id": "bk_2", "text": "함께 마라톤 완주", "done": 1, "at": "2026-12-01T10:00:00.000Z"},
            {"id": "bk_3", "text": "겨울 온천 여행", "done": 0, "at": "2026-12-01T10:00:00.000Z"},
            {"id": "bk_4", "text": "요리 클래스 듣기", "done": 0, "at": "2026-12-01T10:00:00.000Z"},
        ],
        "custom": [
            {"id": "ct_1", "title": "다음에 갈 곳", "body": "바다 보이는 카페 · 필름 사진관", "at": "2026-12-01T10:00:00.000Z"},
            {"id": "ct_2", "title": "기념일 위시", "body": "작은 케이크 + 손편지", "at": "2026-12-01T10:00:00.000Z"},
        ],
        "krmap": {
            "37330": {"vis": 1, "photo": P("ph_demo_p4"), "adj": {"x": 50, "y": 50, "z": 1.4}, "entries": [
                {"id": "en_1", "date": "2026-11-08", "title": "단풍 구경", "memo": "바람이 좋았던 날", "photos": [P("ph_demo_p1"), P("ph_demo_p4")], "at": "2026-11-08T10:00:00.000Z"},
            ]},
            "37020": {"vis": 1, "photo": P("ph_demo_p2"), "adj": {"x": 50, "y": 50, "z": 1.2}, "entries": [
                {"id": "en_2", "date": "2026-10-03", "title": "가을 여행", "memo": "한옥 골목 산책", "photos": [P("ph_demo_p2")], "at": "2026-10-03T10:00:00.000Z"},
            ]},
            "37350": {"vis": 1, "photo": P("ph_demo_p5"), "adj": {"x": 50, "y": 50, "z": 1}, "entries": []},
            "39010": {"vis": 1, "photo": P("ph_demo_p2"), "adj": {"x": 50, "y": 50, "z": 1}, "entries": []},
            "39020": {"vis": 1, "photo": None, "adj": {"x": 50, "y": 50, "z": 1}, "entries": []},
            "21090": {"vis": 1, "photo": P("ph_demo_p1"), "adj": {"x": 50, "y": 50, "z": 1}, "entries": []},
            "11010": {"vis": 1, "photo": None, "adj": {"x": 50, "y": 50, "z": 1}, "entries": []},
            "32030": {"vis": 1, "photo": None, "adj": {"x": 50, "y": 50, "z": 1}, "entries": []},
        },
        "worldmap": {
            "392": {"vis": 1, "photo": P("ph_demo_p6"), "adj": {"x": 50, "y": 50, "z": 1}, "entries": [
                {"id": "en_3", "date": "2026-04-02", "title": "봄 여행", "memo": "벚꽃 산책", "photos": [P("ph_demo_p6")], "at": "2026-04-02T10:00:00.000Z"},
            ]},
            "704": {"vis": 1, "photo": P("ph_demo_p4"), "adj": {"x": 50, "y": 50, "z": 1}, "entries": []},
            "764": {"vis": 1, "photo": None, "adj": {"x": 50, "y": 50, "z": 1}, "entries": []},
            "158": {"vis": 1, "photo": P("ph_demo_p5"), "adj": {"x": 50, "y": 50, "z": 1}, "entries": []},
            "250": {"vis": 1, "photo": None, "adj": {"x": 50, "y": 50, "z": 1}, "entries": []},
        },
        "updated_at": "2026-12-29T08:00:00.000Z",
    }


SEED_JS = """async (payload) => {
  const bin = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
  const db = await new Promise((res, rej) => {
    const rq = indexedDB.open('unifl-photos', 1);
    rq.onupgradeneeded = () => { if (!rq.result.objectStoreNames.contains('photos')) rq.result.createObjectStore('photos'); };
    rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
  });
  for (const p of payload.photos) {
    await new Promise((res, rej) => {
      const tx = db.transaction('photos', 'readwrite');
      tx.objectStore('photos').put(new Blob([bin(p.b64)], { type: 'image/jpeg' }), p.id);
      tx.oncomplete = res; tx.onerror = () => rej(tx.error);
    });
  }
  localStorage.setItem('unifl.state.v1', JSON.stringify(payload.state));
  localStorage.removeItem('unifl.cfg.v1');
  localStorage.setItem('unifl.pref.v1', JSON.stringify({ me: 'a' }));
  return true;
}"""


def click_region(pg, key):
    pt = pg.evaluate("""(key) => {
      const svg = document.getElementById('mapSvg');
      const el = svg.querySelector('.map-region[data-key="' + key + '"]');
      if (!el) return null;
      const b = el.getBBox();
      let hit = null;
      for (let i = 1; i < 14 && !hit; i++) for (let j = 1; j < 14 && !hit; j++) {
        const x = b.x + b.width * i / 14, y = b.y + b.height * j / 14;
        try { if (el.isPointInFill(new DOMPoint(x, y))) hit = { x, y }; } catch (e) {}
      }
      if (!hit) hit = { x: b.x + b.width / 2, y: b.y + b.height / 2 };
      const sp = new DOMPoint(hit.x, hit.y).matrixTransform(svg.getScreenCTM());
      return { x: sp.x, y: sp.y };
    }""", key)
    if not pt:
        return False
    pg.mouse.click(pt["x"], pt["y"])
    pg.wait_for_timeout(450)
    return True


def main():
    serve()
    photos = build_photos()
    state = seed_state()
    errors = []
    overflow_bad = []
    shots = []

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
        pg = ctx.new_page()
        pg.on("console", lambda m: errors.append("console." + m.type + ": " + m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="load")
        pg.wait_for_timeout(400)

        # 사용한 사진 id 모으기
        used = sorted({m["id"] for m in _walk_photos(state)})
        pg.evaluate(SEED_JS, {"photos": [{"id": i, "b64": photos[i]} for i in used if i in photos], "state": state})
        pg.reload()
        pg.wait_for_timeout(1400)

        def shot(name, full=False):
            ov = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
            if ov > 0:
                overflow_bad.append((name, ov))
            path = OUT / name
            pg.screenshot(path=str(path), full_page=full)
            shots.append(name)
            print("  📸", name)

        def home():
            pg.click('#tabBar [data-act="go-tab"][data-v="home"]')
            pg.wait_for_timeout(350)

        # 01 홈 (글래스 · 배경 사진)
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(300)
        shot("01_home_glass_light_390.png")
        shot("01b_home_full_390.png", full=True)

        # 02 홈 아래 카드들
        pg.evaluate("() => { const el = document.querySelector('[data-blk=\"album\"]'); if (el) window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 80); }")
        pg.wait_for_timeout(350)
        shot("02_home_scrolled_390.png")

        # 03 다크(딥 네이비) 홈
        pg.click('#tabBar [data-act="go-tab"][data-v="settings"]')
        pg.wait_for_timeout(350)
        pg.click('[data-act="set-theme"][data-v="navy"]')
        pg.wait_for_timeout(300)
        shot("16b_settings_navy_390.png")
        home()
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(350)
        shot("03_home_dark_navy_390.png")
        # 다크 지도 (시·도 외곽선 · 경계선 · 라벨)
        pg.click('#tabBar [data-act="go-tab"][data-v="map"]')
        pg.wait_for_timeout(500)
        shot("18_kr_map_dark_navy_390.png")
        shot("dark_kr_map_390.png")
        pg.click('[data-act="map-scope"][data-v="world"]')
        pg.wait_for_timeout(500)
        shot("dark_world_map_390.png")
        pg.click('[data-act="map-scope"][data-v="kr"]')
        pg.wait_for_timeout(250)
        pg.click('[data-act="map-fit"]')
        pg.wait_for_timeout(200)
        # 다크 홈: 캘린더(오늘 29 대비) · 문화/맛집 카드
        home()
        pg.evaluate("() => { const el = document.querySelector('[data-blk=\"calendar\"]'); if (el) window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 74); }")
        pg.wait_for_timeout(350)
        shot("dark_calendar_390.png")
        pg.evaluate("() => { const el = document.querySelector('[data-blk=\"culture\"]'); if (el) window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 74); }")
        pg.wait_for_timeout(350)
        shot("dark_culture_food_390.png")
        # 다시 글래스로
        pg.click('#tabBar [data-act="go-tab"][data-v="settings"]')
        pg.wait_for_timeout(300)
        pg.click('[data-act="set-theme"][data-v="glass"]')
        pg.wait_for_timeout(300)
        home()

        # 04 + 블록 시트
        pg.click('[data-act="open-blocks"]')
        pg.wait_for_timeout(350)
        shot("04_block_sheet_plus_390.png")
        pg.click('.sheet [data-act="sheet-close"]')
        pg.wait_for_timeout(250)

        # 05 한국 지도 전체
        pg.click('#tabBar [data-act="go-tab"][data-v="map"]')
        pg.wait_for_timeout(600)
        shot("05_kr_map_full_390.png")
        # 06 청송군 선택 → 사진 채워진 폴리곤 + 하단 카드
        click_region(pg, "37330")
        pg.wait_for_timeout(500)
        shot("06_kr_map_region_photo_390.png")
        pg.click('[data-act="map-deselect"]')
        pg.wait_for_timeout(200)
        pg.click('[data-act="map-fit"]')
        pg.wait_for_timeout(200)
        # 07 세계 지도
        pg.click('[data-act="map-scope"][data-v="world"]')
        pg.wait_for_timeout(500)
        shot("light_world_map_390.png")
        click_region(pg, "392")
        pg.wait_for_timeout(500)
        shot("07_world_map_390.png")
        pg.click('[data-act="map-deselect"]')
        pg.wait_for_timeout(150)
        pg.click('[data-act="map-scope"][data-v="kr"]')
        pg.wait_for_timeout(300)

        # 08~15 상세 화면
        home()
        pg.click('[data-blk="calendar"] .chead')
        pg.wait_for_timeout(400)
        pg.click('[data-act="cal-day"][data-ymd="2026-12-25"]')
        pg.wait_for_timeout(350)
        shot("08_calendar_detail_390.png")
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(300)

        pg.click('[data-blk="habit"] .chead')
        pg.wait_for_timeout(350)
        shot("09_habit_detail_390.png")
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(300)

        pg.click('[data-blk="culture"] .chead')
        pg.wait_for_timeout(350)
        shot("10_culture_detail_390.png")
        pg.click('[data-act="cats-edit"][data-kind="culture"]')
        pg.wait_for_timeout(300)
        shot("20_culture_cat_edit_390.png")
        pg.click('.sheet [data-act="sheet-close"]')
        pg.wait_for_timeout(200)
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(300)

        pg.click('[data-blk="food"] .chead')
        pg.wait_for_timeout(350)
        shot("11_food_detail_390.png")
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(300)

        pg.click('[data-blk="album"] .chead')
        pg.wait_for_timeout(450)
        shot("12_album_all_390.png")
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(300)

        pg.click('[data-blk="ledger"] .chead')
        pg.wait_for_timeout(350)
        shot("13_ledger_detail_390.png")
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(300)

        pg.click('[data-blk="diary"] .chead')
        pg.wait_for_timeout(350)
        pg.click('[data-act="diary-open"]')
        pg.wait_for_timeout(300)
        shot("14_diary_detail_390.png")
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(300)

        pg.click('[data-blk="dday"] .chead')
        pg.wait_for_timeout(350)
        shot("15_dday_detail_390.png")
        pg.click('[data-act="detail-back"]')
        pg.wait_for_timeout(300)

        # 16 설정 · 테마 6종
        pg.click('#tabBar [data-act="go-tab"][data-v="settings"]')
        pg.wait_for_timeout(400)
        shot("16_settings_themes_390.png")
        pg.evaluate("() => { const el = document.querySelector('[data-act=\"set-theme\"]'); if (el) window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 90); }")
        pg.wait_for_timeout(250)
        shot("16c_settings_themes_close_390.png")
        pg.evaluate("window.scrollTo(0, 0)")

        # 17 파스텔 로즈 테마 홈
        pg.click('[data-act="set-theme"][data-v="rose"]')
        pg.wait_for_timeout(350)
        home()
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(300)
        shot("17_home_theme_rose_390.png")
        pg.click('#tabBar [data-act="go-tab"][data-v="settings"]')
        pg.wait_for_timeout(250)
        pg.click('[data-act="set-theme"][data-v="glass"]')
        pg.wait_for_timeout(250)

        b.close()

    print(f"\n스크린샷 {len(shots)}장 → {OUT}")
    print("콘솔·페이지 에러:", len(errors), errors[:5])
    print("가로 넘침:", overflow_bad if overflow_bad else "없음 (0px)")
    if errors or overflow_bad:
        raise SystemExit(1)
    print("✅ 스크린샷 검수 통과 (에러 0 · 가로 넘침 0px)")


def _walk_photos(obj):
    if isinstance(obj, dict):
        if set(obj.keys()) >= {"id", "w", "h", "at"} and "url" in obj:
            yield obj
            return
        for v in obj.values():
            yield from _walk_photos(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk_photos(v)


if __name__ == "__main__":
    main()
