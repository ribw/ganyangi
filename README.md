# 가냥이 키우기 🐱💗 · 커플 무료 홈 · 여행 지도 PWA (v1.0.0)

둘만의 홈 보드(**글래스모피즘 12개 블록**), **대한민국 시·군·구 251개 데이트 지도**, **세계 지도**, 사진 앨범, 가계부, 일기장을
전부 무료로 쓰는 커플 특화 PWA입니다. 유료 블록 과금이 없고, 앱은 이 폴더(`couple-unifl-app/`)만의 독립 프로젝트예요.

- 체험 모드(기본): 서버 설정 없이 **이 기기(IndexedDB · localStorage)** 에서 바로 쓸 수 있어요.
- 클라우드 모드(선택): 내 Google Apps Script 무료 서버 + **Google Drive 전용 폴더**로 두 폰이 같은 기록·사진을 동기화해요.
- 지도는 **오프라인 내장 SVG**(`data/`)라 인터넷·CDN 없이도 즉시 그려지고, 앱·지도·아이콘·매니페스트는 `sw.js` 프리캐시로 오프라인에서도 열려요.

## 핵심 기능

| # | 블록 | 내용 |
|---|------|------|
| 🗺️ | **데이트 지도** | 대한민국 **시·군·구 251개 폴리곤** · 확대/드래그 패닝 · 지역명 라벨 · 탭 시 진네이비 테두리 + 하단 유리 카드 · **대표 사진을 폴리곤 모양 안에 `<pattern>`으로 채우기** (좌우/상하/확대 슬라이더) · 데이트 기록(날짜·제목·메모·여러 장 사진) · **기록/지역을 다른 지역·나라로 이동** · `전국 N.N%` 자동 계산 | 
| 🌍 | **세계 지도** | 176개국 오프라인 SVG · 나라 탭 → 방문/사진 채우기/기록 · `방문 나라 N곳` |
| 📆 | **디데이** | 만난 날 `D+N` · 기념일·생일·여행 추가/편집/삭제 · 100일 단위·주년 자동 마일스톤 |
| 📅 | **커플 캘린더** | 오늘 요일·큰 날짜·**가장 최근 '우리' 데이트 사진 카드** · 이달 달력 · 필터 `전체/파트너 A/파트너 B/우리` · 데이트 날 ♥ · 디데이 자동 연동 · 일정에 사진 |
| 🔥 | **습관 체크** | 제목 커스터마이징 · `파트너 A N · 파트너 B N · 같이 N` · 주간 7일(오늘 테두리) · **같은 날 둘 다 체크하면 ♥** · `오늘 체크하기` 원탭 |
| 📜 | **문화 기록장** | 🎬 영화 · 🖼️ 전시 · 🔑 방탈출 칸 + 건수 · 제목·날짜·별점·한줄평·사진 |
| 🍜 | **맛집 기록장** | 🍴 양식/기타 · ☕ 카페 · 🍚 한식 · 가게명·지역·날짜·별점·메모·사진 · **네이버/카카오맵 링크 → [위치 보기]** · 태그(`분위기`, `또갈집` + 직접 추가) · 정렬(최신순·별점순·가나다순) |
| 📸 | **공유 앨범** | 상대방 사진 vs 내 사진 2칸 · `사진 찍기 / 올리기` · **[전체] 뷰**(지도·맛집·문화·일기장 등 모든 블록 사진 모아보기) · **주제별 앨범** · **홈에 띄우기** · 라이트박스 |
| 💰 | **데이트 가계부** | **데이트(그룹) → 지출 여러 건**(항목·금액·결제자 나/상대/함께·카테고리 이모지) · 이번 달 총/1인당 · 정산 안내 · **주간·월간·연간 통계** |
| ✍🏻 | **커플 일기장** | 날짜·작성자·제목·본문·기분 이모지 · **월간 달력에 작성일 표시** · **상대방 일기에 댓글** |
| 🪣 | **버킷리스트** | `N개 달성` + `%` 진행 바 · 원형 체크 · 추가/삭제 |
| 📝 | **자유 블록** | 제목·내용 자유 카드 여러 개 |

- **홈 편집**: 상단 `✎` 편집 모드에서 ↑↓ 순서·✎ 이름·숨김 / 상단 `＋` 블록 시트에서 12개 블록 추가·숨김·순서·이름 변경 / 상세 화면 제목 옆 ✎ 로도 이름 변경.
- **테마 6종**: 미니멀 라이트 · 글래스 포토 · 파스텔 로즈 · 크림 버터 · 시크 모노 · 딥 네이비.
- **배경 사진**: 설정에서 커플 배경 사진을 올리면 홈 전체에 깔리고 카드가 글래스(`backdrop-filter: blur(16px)`)로 떠요. 위치·확대 조정 가능.
- **설정**: 파트너 A/B 닉네임·아이콘, 이 기기 사용자 전환, 앱 이름, 만난 날, 홈 블록 관리, 클라우드 연결(URL·관리자 코드·PIN·`이 기기에서 기억` 기본 ON·`지금 잠그기`·PIN 변경), JSON 내보내기/가져오기, 전체 초기화, 홈 화면 추가 안내.
- **개인정보 0건**: 코드에 실명·전화번호·주소·실제 기념일·PIN·배포 URL·API 키를 넣지 않았어요. 기본 닉네임은 `파트너 A` / `파트너 B`, 데이터는 기기와 본인 서버에만 저장돼요.

## 파일 구조

```
couple-unifl-app/
├── index.html              앱 셸 + CSS + Core(순수 로직) + App(화면)
├── manifest.json           PWA 매니페스트 (standalone · any/maskable 512)
├── sw.js                   서비스워커 unifl-v1.0.0 (캐시 우선 + 백그라운드 갱신)
├── apps_script.gs          Google Apps Script 백엔드 (PIN·토큰·Drive 사진)
├── data/
│   ├── kr-sigungu.js       대한민국 시·군·구 251개 오프라인 SVG 경로
│   └── world-countries.js  세계 176개국 오프라인 SVG 경로 (한국어 국가명)
├── icon-180/192/512.png · icon-512-maskable.png · icon.svg
├── tests/
│   ├── run_tests.py        자동 검증 러너 (QuickJS · 정적 검사 · --e2e)
│   ├── core.test.js        Core 단위 테스트 (날짜·D-day·정복률·12블록 CRUD·보안…)
│   ├── server.test.js      apps_script.gs 테스트 (Google 서비스 목킹)
│   ├── e2e.py              Playwright 실제 브라우저 검사 (390×844)
│   └── screenshots.py      미리보기 스크린샷 생성 (screenshots/unifl/v1.0.0/)
└── README.md
```

## 로컬에서 열기

```bash
cd couple-unifl-app
python3 -m http.server 8080
# 폰/브라우저에서 http://localhost:8080 접속 (서비스워커는 localhost·https 에서 동작)
```

## 배포 · 서버 연결 (사용자 2단계)

### 1단계 · GitHub Pages (앱 올리기)
1. GitHub에 **빈 저장소**를 만든 뒤 이 폴더(`couple-unifl-app/`)의 파일을 그대로 올립니다(루트에 `index.html`).
2. 저장소 → **Settings → Pages → Build from branch → `main` / `/ (root)` → Save** → 잠시 뒤 `https://<아이디>.github.io/<저장소>/` 주소로 열립니다.

### 2단계 · Google Apps Script (내 무료 서버 + Drive 사진)
1. <https://script.google.com> → **새 프로젝트** → `apps_script.gs` 내용 전체를 붙여넣고 저장.
2. 편집기에서 함수 **`issueAdminCode`** 를 한 번 ▶ 실행 → **실행 로그에 나온 12자리 관리자 코드**를 적어 둡니다.
   (사진 폴더를 직접 지정하려면 프로젝트 설정 → 스크립트 속성에 `DRIVE_FOLDER_ID` = 폴더 id 추가. 지정하지 않으면 `UNIFL Photos` 폴더를 자동으로 만들어요.)
3. **배포 → 새 배포 → 유형 '웹 앱'** · 실행 계정 `나` · 액세스 권한 `모든 사용자` → 배포 → 나온 **`.../exec` 주소**를 복사.
4. 앱 → **설정 → 클라우드 동기화**: `/exec` 주소를 붙여넣고 **[연결 & 테스트]** → 잠금 화면에서 **관리자 코드 + 새 PIN 4자리**를 정하면 끝!
   이어서 다른 폰에서도 같은 주소를 넣고 방금 정한 PIN 으로 잠금을 풀면 같은 기록을 봅니다.
- 코드를 고친 뒤에는 **배포 → 배포 관리 → 연필(편집) → 버전 '새 버전' → 배포**.
- PIN 을 잊었거나 잠겼을 때: 편집기에서 `resetPinLock`(잠금 해제), PIN 재설정은 PIN 이 없을 때 `ADMIN_CODE` 로 다시 `set_pin` 하면 됩니다(앱 관리자 도구 `resetPinLock` · `issueAdminCode` · `setupCheck`).

### 보안 규칙 (`apps_script.gs`)
- `doGet` 은 **안내문만** 반환(상태·PIN·토큰 없음). `doPost` 는 **POST 본문 JSON 만** 파싱(`e.parameter.data` 폴백 없음).
- 첫 PIN 설정은 스크립트 속성 **`ADMIN_CODE`** 필수 · **fail-closed**(관리자 코드가 없으면 아무도 접근 불가).
- PIN 5회 연속 실패 → 5분 잠금(`pin_locked` 429) · 성공 시 초기화 · `LockService` fail-closed(503 busy).
- 기기 토큰 발급/검증/PIN 변경 시 전부 무효화 · `baseRev` 충돌 감지 · 220KB 저장 안전선 · 세대+포인터+청크(2,500자) 저장.
- 사진: 클라이언트가 **1,280px JPEG(약 200~400KB)** 로 압축해 base64 전송(2MB 상한) → 매직바이트(JPEG/PNG) 확인 → 전용 폴더에 `unifl_…` 파일로 저장 → **조회용 url·viewUrl 메타데이터만** 반환. 삭제는 우리 폴더의 `unifl_` 파일만.
- 클라이언트는 웹앱 URL 을 `script.google.com`/`script.googleusercontent.com` 의 `/macros/s/…/exec` 만 허용(`checkWebAppUrl`), 통신은 `credentials: 'omit'`, 진단 문자열은 `redactDiag` 로 비밀값을 가립니다.

## 테스트

```bash
python3 tests/run_tests.py            # 문법 · Core · 서버 · 정적 검사
python3 tests/run_tests.py --e2e      # + Playwright 390×844 실제 브라우저 검사
python3 tests/screenshots.py          # screenshots/unifl/v1.0.0/ 미리보기 생성
```

- **v1.0.0 결과**: Core **33/33** · 서버 **14/14** · 정적 검사 **155/155** · Playwright E2E **114/114** (콘솔 에러 0 · 가로 넘침 0px) — 모두 통과.
- Core 테스트: KST 날짜 경계 · D-day/마일스톤 · 캘린더 행렬 · 정규화/한도 · 블록 순서·토글·이름 · 12개 블록 CRUD · 지도 정복률·사진 조정 좌표·기록/지역 이동 · 백업 왕복 · `checkWebAppUrl` 호스트 검증 · `redactDiag` · 이스케이프.
- 서버 테스트: doGet 안내문 전용 · POST 본문 전용(폴백 없음) · ADMIN_CODE fail-closed · 첫 PIN/토큰 · 5회 잠금 · PIN 변경 토큰 무효화 · save_state 충돌·too_large · Drive 업로드/삭제(남의 파일 거부) · 매직바이트/크기 검사.
- 정적 검사: 개인정보 금칙어 0건 · 배포 ID/이메일 없음 · manifest/sw 프리캐시 · 12개 블록·6개 테마 · 외부 CDN 없음 · 오프라인 지도 데이터(251개 시·군·구 / 170+ 개국) · `apps_script.gs` 보안 규칙.
- E2E: 홈 12블록 · ＋시트 추가/숨김/순서/이름 · 편집 모드 · 디데이 · 캘린더(♥·필터·최근 데이트 사진) · 습관(♥) · 문화/맛집(위치 보기·태그·정렬) · 앨범(전체 뷰·주제 앨범·홈에 띄우기) · 가계부(그룹·지출·정산·기간 통계) · 일기(댓글·달력) · 버킷/자유 블록 · 시·군·구 지도(탭·확대/패닝·사진 채우기·슬라이더·기록 이동·정복률) · 세계 지도 · 설정(6테마·배경 사진·앱 이름·닉네임) · JSON 내보내기/가져오기/초기화 · 모의 Apps Script 클라우드(잠금 화면·PIN·토큰·save_state·Drive 업로드·지금 잠그기).

## 미리보기 스크린샷 (`screenshots/unifl/v1.0.0/`)

모두 390×844 · 중립 데모 데이터(그라데이션 테스트 이미지)로만 캡처했어요.

| 파일 | 화면 |
|---|---|
| `01_home_glass_light_390.png` · `01b_home_full_390.png` | 글래스모피즘 홈(배경 사진 · 전체 길이) |
| `02_home_scrolled_390.png` | 홈 아래쪽 카드(앨범·가계부·일기·세계 지도·캘린더·자유 블록·버킷·디데이) |
| `03_home_dark_navy_390.png` · `16b_settings_navy_390.png` · `18_kr_map_dark_navy_390.png` | 딥 네이비(다크) 테마 홈·설정·지도 |
| `04_block_sheet_plus_390.png` | ＋ 블록 시트(추가·숨김·순서·이름) |
| `05_kr_map_full_390.png` | 대한민국 시·군·구 지도 전체 · 전국 3.2% |
| `06_kr_map_region_photo_390.png` | 청송군 선택 → 사진 채운 폴리곤 · 하단 유리 카드 · 슬라이더 · 기록 |
| `07_world_map_390.png` | 세계 지도 · 일본 선택 카드 |
| `08_calendar_detail_390.png` | 커플 캘린더 상세(필터 · ♥ · 일정) |
| `09_habit_detail_390.png` | 습관 체크 상세(♥ · 주간 기록) |
| `10_culture_detail_390.png` · `11_food_detail_390.png` | 문화 기록장 · 맛집 기록장(위치 보기 · 태그 · 정렬) |
| `12_album_all_390.png` | 공유 앨범 [전체] 뷰 |
| `13_ledger_detail_390.png` · `14_diary_detail_390.png` | 데이트 가계부 · 커플 일기장(댓글) |
| `15_dday_detail_390.png` | 디데이 상세 |
| `16_settings_themes_390.png` · `16c_settings_themes_close_390.png` · `17_home_theme_rose_390.png` | 설정 · 테마 6종 · 파스텔 로즈 홈 |

## 지도 데이터 출처

- 대한민국 시·군·구 경계: [southkorea/southkorea-maps](https://github.com/southkorea/southkorea-maps) `kostat/2013/skorea_municipalities_geo_simple` (MIT) — 등장방형 투영·단순화해 `data/kr-sigungu.js` 로 번들.
- 세계 국가 경계: [world-atlas](https://github.com/topojson/world-atlas) `countries-110m` (Natural Earth, public domain) · 국가명: [mledoze/countries](https://github.com/mledoze/countries) (ODbL) — `data/world-countries.js`.

## 버전 기록

- **v1.0.0 (2026-12-29)** — 최초 제작. 글래스모피즘 홈 보드 + 12개 블록 전부, 오프라인 시·군·구/세계 SVG 지도(사진 채우기·확대/패닝·라벨·이동·정복률), 6종 테마, 배경 사진, IndexedDB 체험 모드 + Apps Script/Drive 클라우드(PIN·관리자 코드·토큰·5회 잠금), JSON 백업, PWA(`unifl-v1.0.0`).
