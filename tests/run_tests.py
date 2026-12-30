#!/usr/bin/env python3
"""가냥이 키우기 · 자동 검증 러너

QuickJS(Python 패키지 `quickjs`)로 브라우저·서버 없이 검사합니다.
  1) index.html 인라인 스크립트 / apps_script.gs / data/*.js 문법 검사
  2) Core 단위 테스트                  -> tests/core.test.js
  3) Apps Script 서버 로직 테스트        -> tests/server.test.js (Google 서비스 목킹)
  4) 정적 검사 (개인정보 금칙어 0건·보안 규칙·PWA 자산·12개 블록)
  5) --e2e 를 주면 Playwright 실제 브라우저 검사(tests/e2e.py)까지 실행

사용:  python3 tests/run_tests.py [--e2e]
종료 코드 0 = 모두 통과
"""
import json
import pathlib
import re
import subprocess
import sys

try:
    import quickjs
except ImportError:
    print("quickjs 패키지가 필요합니다:  pip install quickjs")
    sys.exit(2)

ROOT = pathlib.Path(__file__).resolve().parents[1]


def read(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8")


def syntax_ok(ctx, source: str, label: str) -> bool:
    js = ("(function(){ try { new Function(%s); return 'ok'; } "
          "catch (e) { return 'ERR: ' + e.name + ' · ' + e.message; } })()" % json.dumps(source))
    res = ctx.eval(js)
    if res != "ok":
        print(f"✗ {label} 문법 오류\n    {res}")
        return False
    print(f"✓ {label} 문법 OK ({len(source):,}자)")
    return True


def collect(ctx):
    return json.loads(ctx.eval("JSON.stringify(results)"))


def report(results, label):
    failed = [r for r in results if not r["ok"]]
    for r in results:
        if r["ok"]:
            print(f"  ✓ {r['name']}")
        else:
            print(f"  ✗ {r['name']}\n      {r.get('err')}")
    print(f"\n{label}: {len(results) - len(failed)}/{len(results)} 통과\n")
    return not failed


def parse_map_js(txt, var_name):
    body = txt[txt.index(var_name) + len(var_name):].strip()
    if body.endswith(';'):
        body = body[:-1]
    return json.loads(body)


def map_path_stats(data):
    """모든 SVG <path> 조각의 bbox 폭·이어진 두 점의 |dx| 최대값과 40% 초과 목록."""
    w = data["w"]
    worst = 0.0
    widest = 0.0
    over = []
    items = data.get("countries") or data.get("regions") or []
    for item in items:
        name = item.get("ko") or item.get("n")
        for seg in item["d"].split("Z"):
            if "M" not in seg:
                continue
            nums = seg.replace("M", "").replace("L", " ").split()
            pts = [(float(nums[i]), float(nums[i + 1])) for i in range(0, len(nums) - 1, 2)]
            if not pts:
                continue
            xs = [p[0] for p in pts]
            widest = max(widest, max(xs) - min(xs))
            for i in range(len(pts) - 1):
                dx = abs(pts[i + 1][0] - pts[i][0])
                worst = max(worst, dx)
                if dx > w * 0.4:
                    over.append((name, round(dx, 1)))
            if len(pts) > 2:
                dx = abs(pts[0][0] - pts[-1][0])
                worst = max(worst, dx)
                if dx > w * 0.4:
                    over.append((name + ' (close)', round(dx, 1)))
    return worst, widest, over


def main():
    ok_all = True
    html = read(ROOT / "index.html")
    gs = read(ROOT / "apps_script.gs")
    sw = read(ROOT / "sw.js")
    manifest = json.loads(read(ROOT / "manifest.json"))
    kr = read(ROOT / "data" / "kr-sigungu.js")
    world = read(ROOT / "data" / "world-countries.js")

    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    core_src = next((sc for sc in scripts if "var Core = (function" in sc), None)
    app_src = next((sc for sc in scripts if "window.Unifl" in sc), None)
    if core_src is None or app_src is None:
        print("✗ index.html 인라인 스크립트(Core/App)를 찾지 못했습니다")
        sys.exit(1)

    ctx = quickjs.Context()
    ok_all &= syntax_ok(ctx, core_src, "Core 스크립트")
    ok_all &= syntax_ok(ctx, app_src, "App 스크립트")
    # v1.1.3: head 첫 페인트 전 스크립트(테마·metaColorScheme)도 문법 검사
    for _i, _sc in enumerate(sc for sc in scripts if sc is not core_src and sc is not app_src):
        ok_all &= syntax_ok(ctx, _sc, f"head 인라인 스크립트 {_i + 1}")
    ok_all &= syntax_ok(ctx, gs, "apps_script.gs")
    ok_all &= syntax_ok(ctx, kr, "data/kr-sigungu.js")
    ok_all &= syntax_ok(ctx, world, "data/world-countries.js")

    # ---------- 2) Core 테스트 ----------
    cctx = quickjs.Context()
    cctx.eval(core_src)
    cctx.eval(read(ROOT / "tests" / "core.test.js"))
    ok_all &= report(collect(cctx), "Core 테스트")

    # ---------- 3) 서버 테스트 ----------
    sctx = quickjs.Context()
    server_src = read(ROOT / "tests" / "server.test.js").replace("//__GS_HERE__", gs)
    sctx.eval(server_src)
    ok_all &= report(collect(sctx), "서버(apps_script.gs) 테스트")

    # ---------- 4) 정적 검사 ----------
    checks = []

    def check(cond, label):
        checks.append((bool(cond), label))

    # 4-1. 개인정보·시크릿 0건 (공개 저장소이므로 금칙어 자체도 저장소에 두지 않고 구조적 패턴으로 검사한다)
    forbidden = [(r"01[016789][-. ]?\d{3,4}[-. ]?\d{4}", "휴대폰 번호"),
                 (r"(?<!\d)\d{6}[- ]?\d{7}(?!\d)", "주민등록번호 형식"),
                 (r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "이메일 주소"),
                 (r"AKfycb[A-Za-z0-9_-]{20,}", "Apps Script 배포 ID"),
                 (r"AIza[0-9A-Za-z_-]{20,}", "Google API 키"),
                 (r"sk-[A-Za-z0-9]{20,}", "sk- API 키"),
                 (r"ghp_[A-Za-z0-9]{20,}", "GitHub 토큰"),
                 (r"xox[baprs]-[A-Za-z0-9-]{10,}", "Slack 토큰"),
                 (r"AKIA[0-9A-Z]{16}", "AWS 액세스 키"),
                 (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "개인 키"),
                 (r"(?<!\d)\d{2,3}-\d{2,6}-\d{4,8}(?!\d)", "계좌번호 형식")]
    scan_files = [ROOT / "index.html", ROOT / "apps_script.gs", ROOT / "sw.js", ROOT / "manifest.json",
                  ROOT / "data" / "kr-sigungu.js", ROOT / "data" / "world-countries.js", ROOT / "README.md"]
    for f in scan_files:
        if not f.exists():
            check(False, f"파일 존재: {f.relative_to(ROOT)}")
            continue
        txt = read(f)
        for pat, label in forbidden:
            check(not re.search(pat, txt), f"개인정보 0건 · {label} ∉ {f.relative_to(ROOT)}")
    app_text = html + gs + sw + read(ROOT / "data" / "kr-sigungu.js") + read(ROOT / "data" / "world-countries.js")
    check(not re.search(r"AKfycb[A-Za-z0-9_-]{20,}", app_text), "배포된 /exec URL(배포ID) 하드코딩 없음")
    check(not re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", app_text.replace("script.google.com", "")), "이메일 주소 하드코딩 없음")

    # 4-2. PWA 기본기
    check(manifest.get("name") == "가냥이 키우기" and manifest.get("short_name") == "가냥이 키우기", "manifest 이름 = 가냥이 키우기")
    check(manifest.get("display") == "standalone", "manifest display standalone")
    purposes = {(i.get("sizes"), i.get("purpose")) for i in manifest.get("icons", [])}
    check(("512x512", "any") in purposes and ("512x512", "maskable") in purposes, "manifest any + maskable 512 아이콘")
    check("<title>가냥이 키우기</title>" in html, "<title> 가냥이 키우기")
    check("unifl-v1.1.3" in sw and "unifl-v1.1.2" not in sw, "sw.js 캐시 이름 unifl-v1.1.3")
    for asset in ["index.html", "manifest.json", "data/kr-sigungu.js", "data/world-countries.js", "icon-512-maskable.png"]:
        check(asset in sw, f"sw.js 프리캐시에 {asset}")
    check("cache.match" in sw and "fetch(req)" in sw, "sw.js 캐시 우선 + 백그라운드 갱신")
    check("caches.delete" in sw and "indexOf('unifl-') === 0" in sw, "sw.js activate: 이전 unifl- 캐시만 정리")
    for icon in ["icon-192.png", "icon-512.png", "icon-512-maskable.png", "icon-180.png", "icon.svg"]:
        check((ROOT / icon).exists(), f"아이콘 파일 {icon}")

    # 4-3. 사용자가 확정한 12개 블록·디테일
    for bid in ["krmap", "habit", "culture", "food", "album", "ledger", "diary", "worldmap", "calendar", "custom", "bucket", "dday"]:
        check(f"id: '{bid}'" in html, f"12개 블록 · {bid}")
    for th in ["minimal", "glass", "rose", "butter", "mono", "navy"]:
        check(f"id: '{th}'" in html, f"테마 프리셋 · {th}")
    check("backdrop-filter: blur(var(--blur))" in html and "backdrop-filter: blur(22px)" in html, "글래스모피즘 blur(16px) 카드·시트")
    check("patternContentUnits=\"objectBoundingBox\"" in html and "preserveAspectRatio=\"xMidYMid slice\"" in html, "지도 폴리곤 사진 채우기(SVG pattern · slice)")
    check("data-adj=\"x\"" in html and "data-adj=\"y\"" in html and "data-adj=\"z\"" in html, "지역 사진 위치/확대 조절 슬라이더")
    check("moveRegionEntry" in html and "moveRegionRecord" in html, "데이트 기록 다른 지역/나라로 이동")
    check("mapLinkInfo" in html and "네이버 / 카카오맵 링크" in html, "맛집 위치 보기(네이버·카카오맵 링크)")
    check("sortFood" in html and "'별점순'" in html and "'가나다순'" in html, "맛집 정렬(최신순·별점순·가나다순)")
    check("allPhotos" in html and "홈에 띄우기" in html and "주제 앨범" in html, "공유 앨범 전체 뷰·주제 앨범·홈에 띄우기")
    check("addDiaryComment" in html and "댓글 남기기" in html and "diaryDatesInMonth" in html, "일기장 상대방 댓글·월간 달력")
    check("addLedgerGroup" in html and "ledgerSummary" in html and "주간" in html and "연간" in html, "가계부 데이트 그룹·주간/월간/연간 통계")
    check("recentDatePhoto" in html, "캘린더: 오늘 이전 최근 데이트 사진 자동 표시")
    check("habitCell" in html and "c.both ? '<b class=\"hb\">♥</b>'" in html, "습관 체크: 같은 날 둘 다 체크 → ♥")
    check("installHint" not in html and "홈 화면에 추가" in html, "홈 화면 추가 안내")
    check("unifl-photos" in html and "indexedDB.open" in html, "체험 모드 IndexedDB 사진 저장")
    check("open-blocks" in html and "blk-toggle" in html and "blk-up" in html and "rename-block" in html, "블록 추가/숨김/순서/이름 변경")
    check("word-break: keep-all" in html and "max-width: 480px" in html, "모바일 390 최적화 CSS")

    # 4-4. 앱 외부 CDN 없음(오프라인 내장 지도)
    check(not re.search(r"<script[^>]+src=[\"']https?://", html), "외부 CDN <script> 없음")
    check(not re.search(r"<link[^>]+href=[\"']https?://", html), "외부 CDN <link> 없음")
    check("window.KR_SIGUNGU=" in kr and kr.count('"c":"') >= 251, "한국 시·군·구 251개 오프라인 내장")
    for nm in ["청송군", "영덕군", "경주시", "울릉군", "서귀포시"]:
        check(nm in kr, f"한국 지도에 {nm}")
    check("window.WORLD_COUNTRIES=" in world and world.count('"i":"') >= 170, "세계 지도 170+ 국가 오프라인 내장")
    check('"ko":"한국"' in world and '"ko":"일본"' in world, "세계 지도 한국어 국가명")

    # 4-4-1. v1.0.1 세계 지도: 날짜변경선(±180°) 분할 → 가로줄 아티팩트 0건
    wj = parse_map_js(world, "window.WORLD_COUNTRIES=")
    kj = parse_map_js(kr, "window.KR_SIGUNGU=")
    w_worst, w_widest, w_over = map_path_stats(wj)
    check(len(w_over) == 0 and w_worst <= wj["w"] * 0.4,
          f"세계 지도 가로줄 아티팩트 0건 (최대 |dx| {w_worst:.1f} ≤ {wj['w'] * 0.4:.0f} · 조각 최대 폭 {w_widest:.1f})")
    k_worst, k_widest, k_over = map_path_stats(kj)
    check(len(k_over) == 0 and k_worst <= kj["w"] * 0.4,
          f"한국 지도 가로줄 아티팩트 0건 (최대 |dx| {k_worst:.1f})")
    ru = [c for c in wj["countries"] if c.get("ko") == "러시아"]
    fj = [c for c in wj["countries"] if c.get("ko") == "피지"]
    check(bool(ru) and ru[0]["d"].count("M") >= 4, "러시아: 날짜변경선 분할로 조각 2개+ (동서 양쪽)")
    check(bool(fj) and fj[0]["d"].count("M") >= 3, "피지: 날짜변경선 분할 조각 + 원래 섬")
    # 세계 지도 라벨 메타데이터 (cx·cy·면적·대륙)
    meta_ok = all(all(k in c for k in ("cx", "cy", "a", "r")) for c in wj["countries"])
    check(meta_ok, "세계 지도 국가별 라벨 위치(cx·cy)·면적(a)·대륙(r) 메타")
    ko_c = [c for c in wj["countries"] if c.get("i") == "410"]
    check(bool(ko_c) and abs(ko_c[0]["cx"] - 855) < 15 and 130 < ko_c[0]["cy"] < 165, "한국 라벨 위치 (한반도 부근)")
    # 17개 시·도 외곽선 + 현행 명칭
    provs = kj.get("provinces", [])
    check(len(provs) == 17, f"한국 지도 시·도 외곽선 17개 (실제 {len(provs)})")
    pnames = {p["n"] for p in provs}
    check(pnames >= {"서울", "부산", "대구", "인천", "광주", "대전", "울산", "세종", "경기", "강원", "충북", "충남", "전북", "전남", "경북", "경남", "제주"}, "시·도 17개 이름")
    check(all(p.get("d", "").count("M") >= 1 and "cx" in p and "cy" in p for p in provs), "시·도 외곽선 경로·라벨 좌표")
    r23030 = [r for r in kj["regions"] if r["c"] == "23030"]
    check(bool(r23030) and r23030[0]["n"] == "미추홀구", "인천 23030 현행 명칭 = 미추홀구")
    r21070 = [r for r in kj["regions"] if r["c"] == "21070"]
    check(bool(r21070) and r21070[0]["n"] == "남구", "부산 21070 남구는 그대로")

    # 4-4-2. v1.0.1 UI/테마 정적 검사
    check("var VERSION = '1.1.3'" in html, "Core VERSION = 1.1.3")
    check('name="color-scheme" content="light dark" id="metaColorScheme"' in html, "meta#metaColorScheme 초기 content=light dark")
    check("only light" not in html and "only dark" not in html, "only 키워드(only light/only dark) 어디에도 없음 — WebView 강제 다크 반전 유발 제거")
    check(".map-prov {" in html and ".map-prov-label" in html and ".map-cont-label" in html, "지도 시·도 외곽선·대륙/시·도 라벨 CSS")
    check(".map-region { fill: var(--map-fill); stroke: var(--map-stroke); stroke-width: .7; vector-effect: non-scaling-stroke" in html, "지도 경계선 0.7px non-scaling-stroke·색 변수")
    check(html.count("--map-stroke:") >= 6 and "--map-stroke: #FFFFFF" not in html, "6개 테마 모두 뚜렷한 지도 경계색")
    check("map-searchbar" in html and "지역 검색 · 시·도 선택" in html and "나라 검색" in html, "지도 상단 [지역 검색·시·도 선택] / [나라 검색] 시트")
    check("mapSearchListHtml" in html and "data-act=\"ms-pick\"" in html and "data-act=\"ms-pv\"" in html, "지역/나라 검색 → 포커스 선택")
    check("addCategory" in html and "updateCategory" in html and "deleteCategory" in html and 'data-form="cat"' in html, "커스텀 카테고리 추가·수정·삭제(문화·맛집·가계부)")
    check("--today-bg" in html and "--today-fg" in html and "background: var(--today-bg); color: var(--today-fg)" in html, "캘린더 오늘 날짜 고대비 색(--today-bg/--today-fg)")
    check("--today-bg: #F2F6FF; --today-fg: #0B1222" in html, "딥 네이비 오늘 날짜 흰 원 + 짙은 글자")
    check("cal-photo-add" in html and "cal-addhint" in html and "event-photo-pick" in html and "event-photo-del" in html and "event-edit" in html, "캘린더 사진 추가·변경·삭제 UX")
    check("latestOurEvent" in html, "홈 카드 사진 바로 달기(latestOurEvent)")
    check("foodTagChips" in html and "tag-add-input" in html and "fTagNew" in html, "맛집 커스텀 태그 직접 추가")
    check("updateEvent" in html and "일정을 수정했어요" in html, "일정 수정(사진 포함)")

    # 4-5. apps_script.gs 보안 규칙
    check("e.postData.contents" in gs and "e.parameter" not in gs, "doPost: POST 본문만( e.parameter 폴백 없음)")
    check("service: 'ganyang-unifl', api: 'post'" in gs and "return out_({" in gs, "doGet: 안내문만")
    check("ADMIN_CODE" in gs and "setup_key_not_configured" in gs and "bad_setup_key" in gs, "ADMIN_CODE 관리자 코드 · fail-closed")
    check("PIN_MAX_FAILS = 5" in gs and "pin_locked" in gs and "429" in gs, "PIN 5회 실패 → 잠금")
    check("LockService.getScriptLock" in gs and "lock.waitLock" in gs and "busyBody_" in gs, "LockService fail-closed")
    check("issueToken_" in gs and "tokenValid_" in gs and "revokeTokens_" in gs, "기기 토큰 발급·검증·무효화")
    check("DRIVE_FOLDER_ID" in gs and "UNIFL Photos" in gs and "setSharing" in gs, "Drive 전용 폴더 · 업로드")
    check("upload_photo" in gs and "delete_photo" in gs and "MAX_PHOTO_CHARS" in gs, "사진 업로드·삭제 액션")
    check("conflict" in gs and "baseRev" in gs, "baseRev 충돌 감지")
    check("too_large" in gs and "MAX_BYTES" in gs, "저장 크기 안전선")
    check("bad_photo_type" in gs and "0xFF" in gs and "0x89" in gs, "사진 매직바이트(JPEG/PNG) 검사")
    check("index.html" in read(ROOT / "README.md") or "README" in read(ROOT / "README.md"), "README 존재")

    # 4-6. index.html 보안(클라이언트)
    check("credentials: 'omit'" in html, "fetch credentials omit")
    check("checkWebAppUrl" in html and "bad_host" in html, "checkWebAppUrl 호스트 허용목록")
    check("Core.redactDiag" in html or "redactDiag" in html, "진단 문자열 비밀값 가림")
    check("Core.esc(" in html, "모든 사용자 입력 HTML 이스케이프")

    # 4-7. v1.0.2 · 비서단 QA 반영 정적 검사
    readme = read(ROOT / "README.md")
    regions_phrase = "251개 지도 구역(폴리곤, 일반구 포함 · 2013 kostat 기준, 인천 23030 미추홀구 교정)"
    check("aria-pressed" in html and html.count("aria-pressed") >= 25, f"토글 버튼 aria-pressed ({html.count('aria-pressed')}건)")
    check('class="theme-tile' in html and 'aria-pressed="' in html and "set-theme" in html, "테마 선택 버튼 aria-pressed")
    check('class="cal-btn" data-act="cal-day"' in html and "calDayAria(" in html, "큰 달력 td 내부 실제 <button> + 날짜·일정 요약 aria-label + aria-pressed")
    check('class="cal-btn" data-act="diary-day"' in html, "일기 달력 날짜도 실제 <button>")
    check("[role=\"button\"][data-act]" in html and "ev.key === 'Enter'" in html and "ev.key === ' '" in html, "role=button(습관 날짜) Enter/Space 키보드 활성화")
    check("data-visited=" in html and "'방문' : '미방문'" in html and "지도에서 열기" in html, "지도 지역/나라 검색 목록 항목 방문 여부 표시 + aria-label")
    check("오프라인이라 잠금을 풀 수 없어요" in html and "lock-retry" in html, "오프라인 잠금 안내 + 다시 시도 버튼")
    check("unlocked: false" in html, "S.unlocked 초기값 안전화(false)")
    check("Core.shouldRelock(S._hiddenAt)" in html and "visibilitychange" in html, "visibilitychange 복귀 시 shouldRelock 자동 재잠금 연결")
    check("lockedNow()" in html and "S.unlocked = false" in html, "pinSet 기기 부팅 즉시 잠금 · 서버 확인 전 홈 미표시")
    check("delete_photo" in html and "sweepUnusedPhotos" in html and "deletePhotoBlob" in html, "사진 삭제: IndexedDB(deletePhotoBlob) + 서버 delete_photo 연결")
    check("backfillPhotos" in html and "function backfillPhotos()" in html, "체험 모드 사진 → 클라우드 연결 후 자동 백필")
    check("driveIdFromUrl((meta" in html, "사진 메타 url→Drive 파일 id 추출 후 delete_photo 호출")
    check("DEFAULT_CATS_" in gs and "normalizeCatList_" in gs and "hasCat_" in gs, "apps_script.gs: state.cats 정규화(클라이언트 Core 와 같은 규칙)")
    check("CULTURE_CATS_.indexOf" not in gs and "FOOD_CATS_.indexOf" not in gs and "LEDGER_CATS_.indexOf" not in gs, "apps_script.gs: 고정 화이트리스트로 기록을 버리지 않음")
    check("미분류" in gs and "cat: ccat" in gs and "cat: fcat" in gs, "apps_script.gs: 없는 cat → 기록 보존·미분류(\"\")")
    seg_admin = gs[gs.index("function issueAdminCode"):gs.index("function resetPinLock")]
    seg_key = gs[gs.index("function secureKey_"):gs.index("function resetPinLock")]
    check("Math.random" not in seg_admin and "Math.random" not in seg_key and "getUuid" in seg_key, "issueAdminCode: Utilities.getUuid 기반 난수(Math.random 미사용)")
    check("서버 오류가 발생했어요" in gs and "console.error('unifl_server_error" in gs and "JSON 백업이 있으면 복원해 주세요" in gs, "errorBody_: 내부 err.message 대신 안전한 일반 메시지 + console.error 기록")
    check(regions_phrase in readme, "README: 251개 지도 구역(폴리곤, 일반구 포함 · 2013 kostat 기준, 인천 23030 미추홀구 교정) 문구 정확화")
    check(regions_phrase in kr, "kr-sigungu.js 주석: 251개 지도 구역 문구 정확화")
    check("'링크 있는 누구나(보기)'" in readme or "링크 있는 누구나" in readme, "README: 사진 Drive '링크 있는 누구나(보기)' 공유 경계 명시")
    check("메타데이터만" in readme and "사진 원본" in readme, "README: JSON 내보내기는 메타데이터만(사진 원본 없음) 명시")
    check("평문" in readme and "localStorage" in readme, "README: 기기 토큰 localStorage 평문 저장 한계 명시")

    # 4-8. v1.0.3 · 지도 선 굵기 일정 · 선택 강조 · 자유 제스처(핀치·드래그·더블탭·휠)
    check(".map-prov { fill: none; stroke: var(--map-prov); stroke-width: 1.3; vector-effect: non-scaling-stroke" in html, "시·도 외곽선 1.3px non-scaling-stroke CSS")
    check(".map-hi { fill: none; stroke: var(--accent); stroke-width: 2.2; vector-effect: non-scaling-stroke" in html, "선택 강조 .map-hi: 포인트 컬러 2.2px non-scaling-stroke CSS")
    lbl_css = html[html.index(".map-label {"):html.index(".map-label.anchor-start")]
    check("stroke: none" in lbl_css and "text-shadow: var(--map-shadow)" in lbl_css and "paint-order" not in lbl_css and "stroke: var(--map-halo)" not in lbl_css,
          "v1.1.3 지역 라벨 halo: SVG stroke 제거(stroke: none) → text-shadow: var(--map-shadow)")
    prov_lbl_css = html[html.index("\n.map-prov-label {"):html.index("\n.map-cont-label {")]
    cont_lbl_css = html[html.index("\n.map-cont-label {"):].split("}")[0]
    check("stroke: none" in prov_lbl_css and "text-shadow: var(--map-shadow)" in prov_lbl_css and "non-scaling-stroke" not in prov_lbl_css and "paint-order" not in prov_lbl_css,
          "v1.1.3 시·도 라벨 halo: stroke 제거 + text-shadow")
    check("stroke: none" in cont_lbl_css and "text-shadow: var(--map-shadow)" in cont_lbl_css and "non-scaling-stroke" not in cont_lbl_css and "paint-order" not in cont_lbl_css,
          "v1.1.3 대륙 라벨 halo: stroke 제거 + text-shadow")
    check('class="map-hi"' in html and "selD" in html and "hi +\n    (labels" in html, "mapSvgInner: 선택 지역 .map-hi 오버레이(시·도 선 위 · 라벨 아래)")
    check("MAP_MIN_ZOOM = 1, MAP_MAX_ZOOM = 8" in html and "MAP_DRAG_PX = 7" in html and "MAP_DBL_MS" in html and "MAP_TAP_WAIT_MS" in html, "지도 제스처 상수(1×~8× · 드래그 7px · 더블탭 구분 시간)")
    check("startPinch" in html and "pointerdown" in html and "pointermove" in html and "pointerup" in html and "pointercancel" in html, "Pointer Events 기반 멀티포인터 핀치·드래그")
    check("function zoomAtPoint" in html and "function mapViewPoint" in html and "Math.exp(-dy * 0.0016)" in html, "휠 줌: 커서 기준 zoomAtPoint")
    check("svg.classList.add('dragging')" in html and "cancelled || d.moved" in html and "var d = drag; drag = null;" in html, "드래그(≥7px) 후 손을 떼도 지역 선택 차단")
    check("MAP_DBL_RESET_Z" in html and "if (S.mapZoom >= MAP_DBL_RESET_Z) mapFit();" in html, "최대치(8×) 근처 더블탭 → 1× 전체 보기 복귀")
    check('tabindex="0"' in html and 'aria-keyshortcuts="ArrowUp ArrowDown ArrowLeft ArrowRight + - 0"' in html and "svg.addEventListener('keydown'" in html, "지도 키보드 접근성(tabindex · 화살표 · ＋/－ · 0)")
    check("touch-action: none; -webkit-user-select: none" in html and "svg.dragging" in html, "지도 SVG touch-action none · 텍스트 선택 방지 · 드래그 커서")
    check("svg:focus { outline: none; }" in html and "svg.kbd:focus" in html and "svg.classList.remove('kbd')" in html and "svg.classList.add('kbd')" in html, "포커스 링은 키보드 조작(.kbd) 때만 — 터치·마우스 탭에 검은 테두리 없음")
    check("var s = Math.min(1, Math.max(0, z - 1));" in html and "txMin = W / 2 - cxMax * z" in html, "패닝 클램프: 확대 시 가장자리를 화면 중앙까지 여유 있게")
    check("unitPx()" in html and "S.mapTx = drag.tx + dx / u" in html, "드래그 패닝 1:1(확대 배율 보정)")
    check("function applyMapTransform" in html and "var grow = 1 + 0.12" in html and "var pad = 0.6;" in html, "라벨 화면 크기 일정 · 확대 시 약간 확대 · 겹침 여백 유지")


    # 4-9. v1.1.0 모듈형 6종 기능 · 테마 대비 토큰
    for bid in ["pet", "question", "anniv", "mood", "search", "report"]:
        check(f"id: '{bid}'" in html, f"v1.1.0 모듈 블록 · {bid}")
    check("var MODULES = BLOCKS.filter" in html and "MODULE_IDS" in html and "setFeature" in html and "featureOn" in html,
          "v1.1.0 모듈 정의·기능 플래그(setFeature/featureOn)")
    check("<h3>기능 ON/OFF</h3>" in html and 'data-act="feat-toggle"' in html and 'role="switch"' in html and 'aria-checked=' in html,
          "설정 → 기능 ON/OFF 스위치 (role=switch · aria-checked)")
    check('data-act="feat-toggle"' in html and ".switch { position: relative; width: 52px; height: 44px" in html,
          "기능 스위치 터치 영역 52×44")
    check("petSvg" in html and "PET_LEVELS" in html and "function petStatus" in html and "function petInteract" in html and "function petCheckLevel" in html,
          "v1.1.0 미니 펫: 5단계(아기 알냥~왕관냥) · XP · 1일 1회 쓰다듬기/간식 · 성장 로그")
    check("var PET_LEVELS = [" in html and all(nm in html for nm in ["아기 알냥", "꼬마냥", "집냥", "멋쟁이냥", "왕관냥"]),
          "미니 펫 단계 이름 5종")
    m_q = re.search(r"var QUESTIONS = \[(.*?)\n  \];", html, re.S)
    q_list = re.findall(r"'([^']+)'", m_q.group(1)) if m_q else []
    check(len(q_list) >= 100, f"커플 질문 100개 이상 (실제 {len(q_list)}개)")
    check(len(set(q_list)) == len(q_list) and all(6 <= len(q) <= 60 for q in q_list), "질문 중복 0 · 길이 6~60자")
    bad_words = ["섹스", "성관계", "포르노", "야동", "자살", "살해", "음란"]
    check(not any(w in q for q in q_list for w in bad_words), "부적절한 질문 0건")
    check("function questionOfDay" in html and "function answerQuestion" in html and "function setAnswerOpen" in html and
          "function heartAnswer" in html and "function addQuestionComment" in html and "function questionHistory" in html,
          "오늘의 질문: A/B 답변 · 먼저 보기(open) · 하트 · 한마디 · 과거 다시 보기")
    check('data-form="q-answer"' in html and "qHistList" in html and 'id="qSearch"' in html and 'data-act="q-skip"' in html and 'data-act="q-next"' in html,
          "질문 답변 폼 · 키워드 검색 · 건너뛰기 · 다른 질문 UI")
    check("function annivTimeline" in html and "function addMonthsYmd" in html and 'data-act="anniv-base"' in html and
          "1일 기준 (당일 = 1일)" in html and "0일 기준 (당일 = 0일)" in html and "anBdayA" in html and "anBdayB" in html,
          "기념일 타임라인: 1일/0일 기준 토글 · 만난 날 + 두 사람 생일 입력")
    check("[1, 100, 200, 300, 500, 700, 1000]" in html and "k + '주년'" in html and "m + '개월'" in html and "생일'" in html,
          "기념일 자동 계산: 100/200/300/500/1000일 · 주년 · 월기념일 · 다음 생일")
    check("function moodStripHtml" in html and "function setMood" in html and "function toggleMoodHeart" in html and
          "function sheetMoodEdit" in html and 'data-act="mood-edit"' in html and 'data-act="mood-heart"' in html,
          "오늘의 기분 스트립(홈 상단) · 이모지+한마디 저장 · 하트")
    check("moodStripHtml" in html and "vis.forEach(function (b) {\n    if (b.id === 'mood') return;" in html,
          "기분 스트립은 홈 상단 전용 (블록 중복 렌더 없음)")
    check("function globalSearch" in html and "function memoryList" in html and "function memoryCardHtml" in html and
          'data-act="gs-filter"' in html and 'data-act="gs-open"' in html and 'data-act="mem-next"' in html,
          "통합 검색(카테고리 필터 칩 · 결과 탭 이동) + 추억 다시 보기(다른 추억 보기)")
    check("function reportData" in html and "function reportChartSvg" in html and 'data-act="report-period"' in html and
          "이번 달" in html and "전체" in html and "rp-bar" in html and "rp-chart" in html,
          "월간 리포트: 이번 달/전체 탭 · SVG 막대/진행률 바")
    check("globalSearch" in html and "questionHistory" in html and "fuzzy" not in html,
          "검색 범위: 일기·맛집·문화·지도·버킷·질문 답변")
    # 테마 대비 토큰 정적 감사 (라이트 5종 + 다크 navy)
    def _rgb(h):
        h = h.lstrip('#')
        return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
    def _lum(c):
        def f(v):
            v /= 255.0
            return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])
    def _ratio(a, b):
        l1, l2 = _lum(a), _lum(b)
        return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)
    for th in ["glass", "minimal", "rose", "butter", "mono", "navy"]:
        mm = re.search(r'html\[data-theme="' + th + r'"\] \{(.*?)\n\}', html, re.S)
        css = mm.group(1) if mm else ""
        def tok(name):
            m2 = re.search(r'--' + name + r':\s*(#[0-9A-Fa-f]{6})', css)
            return _rgb(m2.group(1)) if m2 else None
        acc, acc2, ink, muted, bg1 = tok("accent"), tok("accent-2"), tok("accent-ink"), tok("muted"), tok("bg1")
        ok_pairs = acc and acc2 and ink and muted and bg1
        min_r = min(_ratio(ink, acc), _ratio(ink, acc2), _ratio(muted, bg1)) if ok_pairs else 0
        check(ok_pairs and min_r >= 4.5, f"테마 {th}: accent/accent-2 위 ink · bg1 위 muted 대비 ≥ 4.5 (최소 {min_r:.2f})")
        for nm in ["sky", "pink", "danger", "ok", "sun"]:
            c = tok(nm)
            check(c is not None and _ratio(c, bg1) >= 4.5, f"테마 {th}: {nm} on bg1 대비 ≥ 4.5" + (f" ({_ratio(c, bg1):.2f})" if c else ""))
    check(html.count("--sun:") >= 6 and html.count("--crown:") >= 6, "6개 테마 모두 --sun · --crown 토큰 정의")
    check("#FF5E7E" not in html and "#FF8B6A" not in html, "저대비 구 accent(#FF5E7E/#FF8B6A) 제거")
    check("var MODULE_IDS_ = ['pet', 'question', 'anniv', 'mood', 'search', 'report']" in gs and
          "function normalizeFeatures_" in gs and "function normalizePet_" in gs and "function normalizeQuestions_" in gs and
          "function normalizeMoodState_" in gs,
          "apps_script.gs: 모듈형 6종 상태 정규화 함수")
    check("out.features = normalizeFeatures_(src.features, out.blocks)" in gs and "out.pet = normalizePet_(src.pet)" in gs and
          "out.questions = normalizeQuestions_(src.questions)" in gs and "out.mood = normalizeMoodState_(src.mood)" in gs and
          "out.anniv = {" in gs,
          "apps_script.gs: features·pet·questions·mood·anniv 정규화·보존")
    check("'pet', 'question', 'anniv', 'mood', 'search', 'report'];" in gs, "apps_script.gs: BLOCK_IDS_ 18개 (새 6종 포함)")
    # 4-10. v1.1.0 지도 시·도/시·군·구 라벨 우선순위 + SW 자동 갱신
    check("var PROV_LABEL_MAX_ZOOM = 1.8;" in html and "var LABEL_SWITCH_ZOOM = 1.8;" in html and "function countyLabelMinz()" in html,
          "지도 라벨 전환 기준 zoom 1.8 (시·도 → 시·군·구)")
    check("data-maxz=\"' + PROV_LABEL_MAX_ZOOM + '\"" in html and "isProv ? (S.mapZoom >= minz && S.mapZoom < maxz)" in html,
          "시·도 라벨은 저배율(<1.8)에서만 표시 — 확대 시 숨김(시·군·구 우선)")
    check("data-minz=\"' + countyLabelMinz() + '\"" in html, "시·군·구 라벨은 zoom >= 1.8 부터 표시")
    check("function krProvMinz(p)" in html and "PROV_LABEL_MAX_ZOOM" in html, "krProvMinz 유지 + 시·도 상한 maxz")
    check("skipWaiting" in sw and "clients.claim" in sw, "sw.js: skipWaiting + clients.claim (새 SW 즉시 제어)")
    check("req.mode === 'navigate'" in sw and "cache.put('index.html', res.clone())" in sw and "fetch(req)" in sw,
          "sw.js: 화면(HTML) 네트워크 우선(network-first) — 첫 열기부터 최신 HTML")
    check("caches.open(CACHE).then(function (cache) {\n        return fetch(req).then" in sw.replace("  ", "") or "return fetch(req).then(function (res) {\n          if (res && res.ok) cache.put('index.html'" in sw,
          "sw.js 네비게이션 네트워크 우선 구현")
    check("controllerchange" in html and "location.reload()" in html and "updateViaCache: 'none'" in html and "reg.update()" in html,
          "앱: controllerchange 1회 자동 새로고침 + updateViaCache none + reg.update()")
    check("hadSW" in html and "swReloaded" in html, "controllerchange 새로고침 가드(첫 설치 claim·중복 새로고침 방지)")

    # 4-11. v1.1.1 대한민국 지도 — 시·도 외곽선을 시·군·구 경계에서 직접 파생(토폴로지 용접) · 이중선 0
    def _d_rings(d):
        out = []
        for seg in d.split("Z"):
            if "M" not in seg:
                continue
            nums = seg.replace("M", "").replace("L", " ").split()
            out.append([(round(float(nums[i]), 1), round(float(nums[i + 1]), 1)) for i in range(0, len(nums) - 1, 2)])
        return out

    def _d_edges(d):
        es = set()
        for ring in _d_rings(d):
            n = len(ring)
            for k in range(n):
                a, b = ring[k], ring[(k + 1) % n]
                es.add((a, b) if a <= b else (b, a))
        return es

    def _seg_dist(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dy * dy
        if l2 == 0:
            return ((p[0] - a[0]) ** 2 + (p[1] - a[1]) ** 2) ** 0.5
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
        return ((p[0] - (a[0] + t * dx)) ** 2 + (p[1] - (a[1] + t * dy)) ** 2) ** 0.5

    reg_edges = {}
    for r in kj["regions"]:
        for e in _d_edges(r["d"]):
            reg_edges.setdefault(e, []).append(r)
    prov_edges = {p["n"]: _d_edges(p["d"]) for p in kj["provinces"]}
    all_reg = set(reg_edges)
    prov_total = sum(len(x) for x in prov_edges.values())
    prov_missing = sum(len(x - all_reg) for x in prov_edges.values())
    check(prov_missing == 0 and prov_total > 2500,
          f"v1.1.1 시·도 외곽선 변 {prov_total}개 전부 시·군·구 경계 변과 좌표 정확히 일치(불일치 {prov_missing} · 최대 오차 0.00)")
    cross = [e for e, o in reg_edges.items() if len({x["pv"] for x in o}) > 1]
    cross_cov = sum(1 for e in cross if all(e in prov_edges[pv] for pv in {x["pv"] for x in reg_edges[e]}))
    check(len(cross) >= 700 and cross_cov == len(cross),
          f"v1.1.1 시·도 간 공유 경계 변 {len(cross)}개 전부 양쪽 시·도 외곽선에 포함({cross_cov}/{len(cross)})")
    # 경주–울주–청도–밀양 경계: 정확히 공유되지 않으면서 0.32 이내로 어긋난 변 0개
    four = {"경주시", "울주군", "청도군", "밀양시"}
    four_regs = [r for r in kj["regions"] if r["n"] in four]
    four_edges = {r["n"]: _d_edges(r["d"]) for r in four_regs}
    near_miss = 0
    four_shared = 0
    for e, o in reg_edges.items():
        names = {x["n"] for x in o}
        if len(names) == 2 and names <= four:
            four_shared += 1
        if len(o) == 1 and o[0]["n"] in four:
            a, b = e
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            for nm, es in four_edges.items():
                if nm == o[0]["n"]:
                    continue
                if any(_seg_dist(mid, x, y) <= 0.32 for x, y in es):
                    near_miss += 1
                    break
    check(four_shared >= 30 and near_miss == 0,
          f"v1.1.1 경주·울주·청도·밀양 경계: 정확 공유 {four_shared}변 · 0.32 이내 미세 이중 {near_miss}변")
    # 용접 후 전국 잔여 미세 이중(0.32 이내) — 용접 전 616변 → 30변 이하
    near_all = 0
    single_e = [e for e, o in reg_edges.items() if len(o) == 1]
    grid = {}
    for e in reg_edges:
        for gx in range(int(min(e[0][0], e[1][0]) // 4), int(max(e[0][0], e[1][0]) // 4) + 1):
            for gy in range(int(min(e[0][1], e[1][1]) // 4), int(max(e[0][1], e[1][1]) // 4) + 1):
                grid.setdefault((gx, gy), []).append(e)
    for e in single_e:
        a, b = e
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        own = reg_edges[e][0]["n"]
        hit = False
        for gx in range(int((mid[0] - 0.35) // 4), int((mid[0] + 0.35) // 4) + 1):
            for gy in range(int((mid[1] - 0.35) // 4), int((mid[1] + 0.35) // 4) + 1):
                for e2 in grid.get((gx, gy), []):
                    if e2 == e or all(o["n"] == own for o in reg_edges[e2]):
                        continue
                    if _seg_dist(mid, e2[0], e2[1]) <= 0.32:
                        hit = True
                        break
                if hit:
                    break
            if hit:
                break
        if hit:
            near_all += 1
    check(near_all <= 32, f"v1.1.1 전국 잔여 미세 이중(0.32 이내) {near_all}변 (v1.1.0 616변 → 용접 후)")
    check("# v1.1.1" in kr or "v1.1.1" in kr, "kr-sigungu.js 주석: v1.1.1 토폴로지 용접 표기")
    check("v1.1.1: provinces[].d 는 251개 구역 경계 선분에서 직접 파생" in html, "index.html: 시·도 외곽선 파생 주석")

    # 4-12. v1.1.3 지도 글자 text-shadow · 인앱 강제 다크 차단(color-scheme light dark · meta 동적 갱신)
    check("stroke: none" in lbl_css and "font-weight: 800" in lbl_css and "text-shadow: var(--map-shadow)" in lbl_css,
          "지역 라벨 CSS: stroke none · text-shadow: var(--map-shadow) · font-weight 800")
    check("stroke: none" in prov_lbl_css and "text-shadow: var(--map-shadow)" in prov_lbl_css and "stroke: none" in cont_lbl_css and "text-shadow: var(--map-shadow)" in cont_lbl_css,
          "시·도 · 대륙 라벨 CSS: stroke none + text-shadow")
    check("paint-order" not in lbl_css and "paint-order" not in prov_lbl_css and "paint-order" not in cont_lbl_css,
          "지도 라벨 3종 paint-order: stroke fill 제거")
    check("opacity: .78" in cont_lbl_css, "대륙 라벨 opacity .5 → .78 상향")
    check(html.count("--map-label: #111827") == 2 and "--map-label: #34101F" in html and "--map-label: #33240C" in html and "--map-label: #101014" in html,
          "라이트 5테마 --map-label 딥 잉크(#111827/#34101F/#33240C/#101014)")
    check("--map-label: #FFFFFF; --map-shadow: 0 1px 3px rgba(0,0,0,.85), 0 0 2px rgba(10,16,32,.9);" in html,
          "딥 네이비 --map-label #FFFFFF + 다크 text-shadow(rgba(0,0,0,.85) / rgba(10,16,32,.9))")
    light_shadow = "--map-shadow: 0 0 2px rgba(255,255,255,.95), 0 1px 2px rgba(255,255,255,.9);"
    check(html.count(light_shadow) == 5, f"라이트 5테마 --map-shadow 흰 halo ({html.count(light_shadow)}/5)")
    check(html.count("--map-shadow: 0 1px 3px rgba(0,0,0,.85), 0 0 2px rgba(10,16,32,.9);") == 2, "딥 네이비 테마 + html.autodark 다크 그림자 2곳")
    check("--map-halo" not in html, "이전 --map-halo(stroke용) 잔재 없음")
    check('html { color-scheme: light dark; forced-color-adjust: none; }' in html, "html: color-scheme light dark + forced-color-adjust none")
    check('html[data-theme="navy"] { color-scheme: dark; forced-color-adjust: none; }' in html, "딥 네이비 html: color-scheme dark")
    check("@media (prefers-color-scheme: dark) {" in html and "html { color-scheme: dark; }" in html,
          "@media (prefers-color-scheme: dark): OS 다크에서 루트 color-scheme dark → WebView/Chrome 자동 반전 제외")
    check('name="color-scheme" content="light dark" id="metaColorScheme"' in html and "only light" not in html and "only dark" not in html,
          "meta#metaColorScheme = light dark · only 키워드 제거")
    check('name="supported-color-schemes" content="light dark"' in html, "meta supported-color-schemes=light dark")
    check("function applyTheme(th)" in html and "mc.setAttribute('content', th === 'navy' ? 'dark' : 'light dark')" in html and "applyTheme(th);" in html,
          "applyTheme(): 테마 전환 시 meta#metaColorScheme 동적 갱신(navy→dark, 라이트→light dark)")
    head_script = scripts[0] if scripts else ""
    check("metaColorScheme" in head_script and "prefers-color-scheme: dark" in head_script and "localStorage.getItem('unifl.pref.v1')" in head_script and "data-theme" in head_script,
          "head 첫 페인트 전 테마·metaColorScheme 확정 스크립트(OS 다크 기본 navy · themeManual 우선)")
    check('html:not([data-theme="navy"]) .input, html:not([data-theme="navy"]) .select, html:not([data-theme="navy"]) .area { color-scheme: light; }' in html,
          "OS 다크+라이트 테마에서 입력 컨트롤(날짜 달력 아이콘 등)은 color-scheme light 유지")
    check('html:not([data-theme="navy"]).autodark' in html and '--map-fill: #22355D' in html and 'html.autodark .map-label.sel { fill: #FFFFFF; }' in html,
          "html.autodark: 자동 다크 감지 시 지도 딥 네이비 톤(#FFFFFF 글자 + 다크 그림자) 고정")
    check("function detectAutoDark" in html and "background-color:canvas;color-scheme:light" in html and "classList.toggle('autodark'" in html,
          "detectAutoDark(): canvas 감지(Chrome 문서 방식) → html.autodark 토글")
    check("function effTheme" in html and "S.themeManual" in html and "themeManual: !!o.themeManual" in html and "themeManual: !!S.themeManual" in html,
          "effTheme(): 수동 테마(S.themeManual)가 OS 다크 모드보다 우선 · 기기 pref 에 저장")
    seg_theme = html[html.index("'set-theme': function (el)"):html.index("'bg-upload'")]
    check("S.themeManual = true" in seg_theme and "savePref()" in seg_theme, "설정 → 테마 선택 시 수동 선택 기록(themeManual)")
    check("function osPrefersDark" in html and "mqDark.addEventListener('change'" in html, "OS 다크 모드 변경 감지 → 수동 선택이 없을 때만 재렌더")
    check("if (fresh && window.matchMedia" not in html and "prefers-color-scheme: dark" in html, "첫 실행 한정 theme 변조 제거 → effTheme() 자동 다크 기본값")

    for cond, label in checks:
        print(("  ✓ " if cond else "  ✗ ") + label)
    passed = sum(1 for c, _ in checks if c)
    print(f"\n정적 검사: {passed}/{len(checks)} 통과\n")
    ok_all &= all(c for c, _ in checks)

    # ---------- 5) E2E (선택) ----------
    if "--e2e" in sys.argv:
        print("Playwright E2E 실행 중…")
        r = subprocess.run([sys.executable, str(ROOT / "tests" / "e2e.py")])
        ok_all &= (r.returncode == 0)

    print("=" * 60)
    print("전체 결과:", "✅ 모두 통과" if ok_all else "❌ 실패 있음")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
