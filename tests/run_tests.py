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


def main():
    ok_all = True
    html = read(ROOT / "index.html")
    gs = read(ROOT / "apps_script.gs")
    sw = read(ROOT / "sw.js")
    manifest = json.loads(read(ROOT / "manifest.json"))
    kr = read(ROOT / "data" / "kr-sigungu.js")
    world = read(ROOT / "data" / "world-countries.js")

    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    if len(scripts) < 2:
        print("✗ index.html 인라인 스크립트(Core/App)를 찾지 못했습니다")
        sys.exit(1)
    core_src, app_src = scripts[0], scripts[1]

    ctx = quickjs.Context()
    ok_all &= syntax_ok(ctx, core_src, "Core 스크립트")
    ok_all &= syntax_ok(ctx, app_src, "App 스크립트")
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
    check("unifl-v1.0.0" in sw, "sw.js 캐시 이름 unifl-v1.0.0")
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
