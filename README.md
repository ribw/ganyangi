# 가냥이 키우기 🐱💗 · 커플 무료 홈 · 여행 지도 PWA (v1.1.3)

둘만의 홈 보드(**글래스모피즘 12개 블록**), **대한민국 251개 지도 구역(폴리곤, 일반구 포함 · 2013 kostat 기준, 인천 23030 미추홀구 교정) 데이트 지도**, **세계 지도**, 사진 앨범, 가계부, 일기장을
전부 무료로 쓰는 커플 특화 PWA입니다. 유료 블록 과금이 없고, 앱은 이 폴더(`couple-unifl-app/`)만의 독립 프로젝트예요.

- 체험 모드(기본): 서버 설정 없이 **이 기기(IndexedDB · localStorage)** 에서 바로 쓸 수 있어요.
- 클라우드 모드(선택): 내 Google Apps Script 무료 서버 + **Google Drive 전용 폴더**로 두 폰이 같은 기록·사진을 동기화해요.
- 지도는 **오프라인 내장 SVG**(`data/`)라 인터넷·CDN 없이도 즉시 그려지고, 앱·지도·아이콘·매니페스트는 `sw.js` 프리캐시로 오프라인에서도 열려요.

## 핵심 기능

| # | 블록 | 내용 |
|---|------|------|
| 🗺️ | **데이트 지도** | 대한민국 **251개 지도 구역(폴리곤, 일반구 포함 · 2013 kostat 기준, 인천 23030 미추홀구 교정)** · **17개 시·도 굵은 외곽선 + 시·도 라벨**(확대하면 시·군·구 라벨) · **v1.0.3: 모든 경계선 `non-scaling-stroke` 로 화면 픽셀 굵기 일정(시·군·구 0.7px · 시·도 1.3px) · 선택 지역은 테마 포인트 컬러 2.2px 최상위 강조 테두리 · 라벨 halo 는 글자 크기에 비례해 확대해도 또렷** · **핀치 줌(1×~8×) · 드래그 패닝 · 더블탭 줌 · 휠 줌(커서 기준)** · 가장자리 지역도 화면 중앙까지 끌어올 수 있는 패닝 여유 · 탭 시 하단 유리 카드 · **상단 `[지역 검색 · 시·도 선택]` 시트**(시·도 칩 + 이름 검색 → 바로 포커스·방문 표시·사진 업로드) · **대표 사진을 폴리곤 모양 안에 `<pattern>`으로 채우기** (좌우/상하/확대 슬라이더) · 데이트 기록(날짜·제목·메모·여러 장 사진) · **기록/지역을 다른 지역·나라로 이동** · **v1.1.1: 17개 시·도 외곽선을 251개 구역 경계에서 직접 파생(토폴로지 용접) — 시·도↔시·군·구 이중선 0.00px** · **v1.1.2: 지도 라벨 시인성 — 라이트 테마 딥 잉크 글자(#111827 등) · 딥 네이비 흰 글자(#FFFFFF) + 어두운 테두리(#101A30), 얇은 halo(0.10~0.11em · `paint-order: stroke fill`) · font-weight 800~900 · 6테마 라벨 대비 ≥ 7:1 · Android Chrome 자동 다크 방어(`forced-color-adjust: none` · `html.autodark`)** · **v1.1.3: 지도 라벨 halo 를 SVG `stroke`→`text-shadow` 로 교체(강제 다크의 흰 stroke 반전 차단 · `--map-shadow`) · 인앱 강제 다크 차단(`color-scheme: light dark` + `@media (prefers-color-scheme: dark)` + `meta#metaColorScheme` 테마별 동적 `dark`/`light dark` · `only` 접두 제거)** · `전국 N.N.%` 자동 계산 |
| 🌍 | **세계 지도** | 176개국 오프라인 SVG(날짜변경선 ±180° 분할로 가로줄 아티팩트 0) · **대륙 라벨 6개 + 주요 나라 라벨(줌 단계별, 겹치면 자동 숨김)** · **상단 `[나라 검색]` 시트** · 나라 탭 → 방문/사진 채우기/기록 · `방문 나라 N곳` |
| 📆 | **디데이** | 만난 날 `D+N` · 기념일·생일·여행 추가/편집/삭제 · 100일 단위·주년 자동 마일스톤 |
| 📅 | **커플 캘린더** | 오늘 요일·큰 날짜·**가장 최근 '우리' 데이트 사진 카드** · **홈 카드에서 사진 없으면 `📷 사진 추가`(탭 즉시 업로드 → 오늘/최근 '우리' 일정에 첨부), 있으면 탭해서 크게 보기(라이트박스)** · 일정 추가/수정 폼의 **사진 고르기·바꾸기·삭제** · 일정 행의 `📷 사진 바꾸기`/`사진 삭제`/`✎ 일정 수정` · 이달 달력 · 필터 `전체/파트너 A/파트너 B/우리` · 데이트 날 ♥ · 디데이 자동 연동 · **오늘 날짜 고대비 색(테마별 `--today-bg/--today-fg`)** |
| 🔥 | **습관 체크** | 제목 커스터마이징 · `파트너 A N · 파트너 B N · 같이 N` · 주간 7일(오늘 테두리) · **같은 날 둘 다 체크하면 ♥** · `오늘 체크하기` 원탭 |
| 📜 | **문화 기록장** | **커스텀 카테고리(이모지+이름) 자유 추가·이름/이모지 변경·삭제**(기본 예시 🎬 영화 · 🖼️ 전시 · 🔑 방탈출, 0개도 가능) · `전체` 보기 + 카테고리별 필터 · 제목·날짜·별점·한줄평·사진 |
| 🍜 | **맛집 기록장** | **커스텀 카테고리(이모지+이름) 자유 추가·수정·삭제** · 가게명·지역·날짜·별점·메모·사진 · **네이버/카카오맵 링크 → [위치 보기]** · 태그(기본 칩 `분위기`, `또갈집` + 사용 태그 칩 + **직접 입력 추가**) · 정렬(최신순·별점순·가나다순) |
| 📸 | **공유 앨범** | 상대방 사진 vs 내 사진 2칸 · `사진 찍기 / 올리기` · **[전체] 뷰**(지도·맛집·문화·일기장 등 모든 블록 사진 모아보기) · **주제별 앨범** · **홈에 띄우기** · 라이트박스 |
| 💰 | **데이트 가계부** | **데이트(그룹) → 지출 여러 건**(항목·금액·결제자 나/상대/함께·카테고리 이모지) · **가계부 카테고리도 이모지+이름 자유 추가·삭제** · 이번 달 총/1인당 · 정산 안내 · **주간·월간·연간 통계** |
| ✍🏻 | **커플 일기장** | 날짜·작성자·제목·본문·기분 이모지 · **월간 달력에 작성일 표시** · **상대방 일기에 댓글** |
| 🪣 | **버킷리스트** | `N개 달성` + `%` 진행 바 · 원형 체크 · 추가/삭제 |
| 📝 | **자유 블록** | 제목·내용 자유 카드 여러 개 |

| 🐾 | **가냥이 미니 펫** *(v1.1.0 모듈)* | 일기·질문 답변·지도·습관·맛집·문화 기록이 쌓이면 경험치(XP)가 올라 **5단계 성장**(Lv.1 아기 알냥 → Lv.2 꼬마냥 → Lv.3 집냥 → Lv.4 멋쟁이냥 → Lv.5 왕관냥 · 벡터 인라인 SVG) · **하루 한 번 쓰다듬기(+3)·간식(+5)** · 최근 성장 로그 · 강제·스트레스·광고 없음 |
| 💌 | **오늘의 질문** *(v1.1.0 모듈)* | 내장 **커플 질문 112개** · A/B 각자 답변 · **둘 다 답하면 서로 공개** · **먼저 보여주기** 옵션 · 오늘은 건너뛰기 · 다른 질문 · **키워드 검색**·전체/올해/이번 달 과거 답변 다시 보기 · 하트·한마디(댓글) |
| 🎂 | **기념일 타임라인** *(v1.1.0 모듈)* | 만난 날 + 두 사람 생일만 입력하면 **100일·200일·300일·500일·1000일·1주년~5주년·월기념일·다음 생일** 자동 계산 · **다가오는 순 정렬** · **1일 기준(당일=1일)/0일 기준 토글** |
| 💖 | **오늘의 기분** *(v1.1.0 모듈)* | 홈 **맨 위** 스트립에 A/B 두 사람의 오늘 기분 이모지 + 한 줄 한마디 · 탭 한 번으로 수정·상대 기분에 하트 보내기 · 최근 기분 기록 |
| 🔍 | **통합 검색 · 추억** *(v1.1.0 모듈)* | 일기·맛집·문화·지도(대한민국/세계 기록)·버킷리스트·질문 답변을 **키워드 하나로 즉시 검색**(카테고리 필터 칩 · 결과 탭 → 해당 기록으로 이동+강조) · 홈에 **'추억 다시 보기'** 미니 카드(날짜+한 줄 메모, **다른 추억 보기**) |
| 📊 | **월간 리포트** *(v1.1.0 모듈)* | **이번 달 / 전체** 탭 · 데이트 기록 횟수 · 다녀온 대한민국 구역·세계 나라 수 · 가장 많이 간 맛집/문화 카테고리 · 데이트 가계부 합계 · 습관·버킷리스트 달성 수 · 질문 답변 수 — 카드 + **SVG 막대그래프(최근 6개월)·진행률 바** |

- **v1.1.0 모듈형 6종 ON/OFF**: 6가지 기능은 새 블록으로 추가돼 **`＋` 블록 추가 시트**와 **`설정 → 기능 ON/OFF` 스위치**(role=switch)에서 각각 자유롭게 켜고 끌 수 있어요(끄면 홈에서 숨김 · 다시 켜면 맨 아래 추가 · 기록은 유지). `state.features` 와 블록 `on` 은 항상 같은 값이며, v1.0.x 데이터는 새 6종이 자동으로 켜진 채 추가됩니다.
- **v1.1.0 대비 개선**: 라이트 5종 + 다크(딥 네이비) **6개 테마 전부**에서 텍스트·버튼·입력창·아이콘·뱃지 대비 **≥ 4.5:1** 이 되도록 테마 토큰(`--accent/--accent-2/--accent-ink/--muted/--sky/--pink/--danger/--ok/--sun`)을 조정했고(예: 글래스 accent `#C2184A`, 딥 네이비는 밝은 accent + 짙은 `--accent-ink`), 새 UI 는 테마 CSS 변수만 사용하며 주요 터치 영역은 **44px 이상**입니다.
- **홈 편집**: 상단 `✎` 편집 모드에서 ↑↓ 순서·✎ 이름·숨김 / 상단 `＋` 블록 시트에서 18개 블록(기존 12 + v1.1.0 모듈 6) 추가·숨김·순서·이름 변경 / 상세 화면 제목 옆 ✎ 로도 이름 변경.
- **테마 6종**: 미니멀 라이트 · 글래스 포토 · 파스텔 로즈 · 크림 버터 · 시크 모노 · 딥 네이비.
- **다크 모드 대응 (v1.1.3 근본 수정)**: `<meta name="color-scheme" content="light dark" id="metaColorScheme">` + `supported-color-schemes` 로 선언하고, 라이트 5테마는 `html { color-scheme: light dark; }` · 딥 네이비는 `html[data-theme="navy"] { color-scheme: dark; }` · OS 다크에서는 `@media (prefers-color-scheme: dark)` 로 루트가 `dark` 로 해석됩니다. 예전의 `only light`/`only dark` 선언이 Android In-App Browser(Chrome Custom Tab/WebView)의 강제 다크(Algorithmic Darkening)를 켜 페이지 전체 색(테마 스와치·포인트 컬러·지도 stroke halo)을 뒤집던 문제를 없앴습니다. `applyTheme()` 이 테마가 바뀔 때마다 `meta#metaColorScheme` 을 갱신(`navy → dark`, 라이트 → `light dark`)하고, `<head>` 인라인 스크립트가 첫 페인트 전에 테마를 확정합니다. OS 다크 + 수동 라이트 테마에서도 입력 컨트롤(날짜 달력 아이콘 등)은 `color-scheme: light` 로 유지합니다. 여전히 `canvas` 감지(`detectAutoDark`)로 강제 다크가 확인되면 `html.autodark` 로 지도만 딥 네이비 톤(흰 글자 `#FFFFFF` + 다크 text-shadow · 배경 `#22355D`)으로 고정합니다. 기기(OS)가 다크 모드이고 설정 → 테마에서 직접 고른 적이 없으면 **딥 네이비**로 시작하며, 직접 고른 테마(`themeManual`, 기기 `unifl.pref.v1`)는 OS 다크 모드보다 우선해 유지합니다. 오늘 날짜 원 등 핵심 대비는 테마별 명시 색(`--today-bg/--today-fg`)으로 고정(대비 ≥ 4.5:1).
- **배경 사진**: 설정에서 커플 배경 사진을 올리면 홈 전체에 깔리고 카드가 글래스(`backdrop-filter: blur(16px)`)로 떠요. 위치·확대 조정 가능.
- **설정**: 파트너 A/B 닉네임·아이콘, 이 기기 사용자 전환, 앱 이름, 만난 날, 홈 블록 관리, 클라우드 연결(URL·관리자 코드·PIN·`이 기기에서 기억` 기본 ON·`지금 잠그기`·PIN 변경), JSON 내보내기/가져오기, 전체 초기화, 홈 화면 추가 안내.
- **개인정보 0건**: 코드에 실명·전화번호·주소·실제 기념일·PIN·배포 URL·API 키를 넣지 않았어요. 기본 닉네임은 `파트너 A` / `파트너 B`, 데이터는 기기와 본인 서버에만 저장돼요.

## 파일 구조

```
couple-unifl-app/
├── index.html              앱 셸 + CSS + Core(순수 로직) + App(화면)
├── manifest.json           PWA 매니페스트 (standalone · any/maskable 512)
├── sw.js                   서비스워커 unifl-v1.1.3 (화면 network-first · 자산 캐시 우선 + 백그라운드 갱신)
├── apps_script.gs          Google Apps Script 백엔드 (PIN·토큰·Drive 사진)
├── data/
│   ├── kr-sigungu.js       대한민국 251개 지도 구역(폴리곤, 일반구 포함 · 2013 kostat 기준, 인천 23030 미추홀구 교정) + 17개 시·도 외곽선 오프라인 SVG 경로
│   └── world-countries.js  세계 176개국 오프라인 SVG 경로 (한국어 국가명)
├── icon-180/192/512.png · icon-512-maskable.png · icon.svg
├── tests/
│   ├── run_tests.py        자동 검증 러너 (QuickJS · 정적 검사 · --e2e)
│   ├── core.test.js        Core 단위 테스트 (날짜·D-day·정복률·12블록 CRUD·보안…)
│   ├── server.test.js      apps_script.gs 테스트 (Google 서비스 목킹)
│   ├── e2e.py              Playwright 실제 브라우저 검사 (390×844)
│   └── screenshots.py      미리보기 스크린샷 생성 (screenshots/unifl/v1.0.1/)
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
- **관리자 코드·오류 응답(v1.0.2)**: `issueAdminCode()` 는 `Utilities.getUuid()` 기반 난수로 12자리 코드를 만들고(`Math.random` 미사용), 서버는 내부 `err.message` 원문을 클라이언트에 돌려주지 않고 안전한 한국어 일반 메시지만 반환하며 원문은 `console.error` 에만 남깁니다.
- **커스텀 카테고리(v1.0.2)**: `state.cats`(문화·맛집·가계부)를 서버 `normalizeState_` 에서도 클라이언트와 같은 규칙(종류별 40개·id `[A-Za-z0-9_-]{2,24}`·이름 12자·이모지 2코드포인트)으로 정규화합니다. 기록의 `cat` 이 `cats` 에 있으면 유지, 없거나 삭제된 카테고리면 **기록을 버리지 않고 미분류(`""`)로 보존**합니다(가계부도 `'기타'`로 뭉개지 않음).

### 사진·백업·토큰의 보안 경계 (v1.0.2 문서화)
- **사진은 Drive `'링크 있는 누구나(보기)'`로 공유됩니다** — 업로드한 파일은 링크(파일 id)를 아는 사람이면 누구나 볼 수 있어요. 일기·가계부 같은 글은 PIN 뒤에 있지만 사진 자체는 링크 비밀성에 의존하는 구조입니다. 민감한 사진은 올리지 마세요.
- **사진 삭제·교체**: 앱 어디서든(캘린더 일정·한국/세계 지도·문화·맛집·앨범·배경) 사진을 지우거나 바꿔 더 이상 참조되지 않는 사진은 **기기 IndexedDB blob(`PhotoStore.del`)과 클라우드 연결 시 서버 `delete_photo`(Drive 휴지통)** 로 함께 정리합니다. 오프라인 등으로 서버 삭제가 실패하면 대기열에 남겨 클라우드 동기화 때 다시 시도합니다.
- **체험 모드 사진 백필**: 체험 모드에서 IndexedDB 에만 저장된 미업로드 사진은 클라우드에 연결(첫 PIN 설정 포함)한 뒤 자동으로 `upload_photo` 를 시도해 상태에 Drive url 을 채웁니다. (새 서버가 비어 있으면 체험 모드 기록을 서버 기본값으로 덮지 않고 이 기기 기록을 올립니다.)
- **JSON 내보내기는 메타데이터만** — 설정·기록·사진의 id·url·크기 같은 메타데이터만 담고, **사진 원본은 담지 않습니다**. 사진 원본은 기기(IndexedDB)와 Drive 에 남아 있어요.
- **기기 토큰은 `localStorage` 에 평문·무기한 저장됩니다(구조적 한계)** — `이 기기에서 기억` 을 켜면 발급되는 기기 토큰이 평문으로 저장되고, 그 토큰으로도 PIN 변경이 가능합니다. 공용 기기나 신뢰할 수 없는 기기에서는 `이 기기에서 기억` 을 끄고 쓰세요.
- **잠금(v1.0.2)**: PIN 을 설정한 기기(pinSet)는 부팅 즉시 잠금 화면부터 보여 주고 서버 확인 전에는 홈 12블록을 그리지 않습니다. 오프라인·서버 불통이면 `"오프라인이라 잠금을 풀 수 없어요"` 안내와 **다시 시도** 버튼을 보여 줍니다. 화면을 3분 이상 벗어났다 돌아오면(`RELOCK_MS`·`shouldRelock`) 자동으로 다시 잠급니다.
- **접근성(v1.0.2)**: 테마·필터·정렬 등 토글 버튼에 `aria-pressed`, 큰 달력(커플·일기)의 `td` 내부를 실제 `<button>` 으로 만들어 날짜+일정 요약 `aria-label`·선택 상태 `aria-pressed`·`aria-current="date"`, 습관 날짜 칸에 `Enter`/`Space` 키보드 활성화, 지도 지역/나라 검색 목록 항목에 방문/미방문 표시와 `aria-label` 을 넣었습니다.

## 테스트

```bash
python3 tests/run_tests.py            # 문법 · Core · 서버 · 정적 검사
python3 tests/run_tests.py --e2e      # + Playwright 390×844 실제 브라우저 검사
python3 tests/screenshots.py          # screenshots/unifl/v1.0.1/ 미리보기 생성
```

- **v1.1.3 결과**: Core **42/42** · 서버 **22/22** · 정적 검사 **323/323** · Playwright E2E **481/481** (콘솔 에러 0 · 가로 넘침 0px · **6개 테마 지도 라벨 `stroke: none` + `text-shadow` halo · 대비 ≥ 7:1 · `color-scheme: light dark`/`dark` · `meta#metaColorScheme` 동적(`dark`/`light dark`) · `only` 키워드 0건 · OS 다크에서 루트 used `color-scheme` `dark` · OS 다크+수동 라이트 테마 스와치 색 정상 · 입력 컨트롤 `color-scheme: light` · `html.autodark` 딥 네이비 고정**) — 모두 통과.
- **v1.1.2 결과**: Core **42/42** · 서버 **22/22** · 정적 검사 **315/315** · Playwright E2E **479/479** (콘솔 에러 0 · 가로 넘침 0px · **6개 테마 지도 라벨 대비 ≥ 7:1 · halo 0.10~0.11em · `paint-order: stroke fill` · `forced-color-adjust: none` · `color-scheme: light/dark only` · `html.autodark` 딥 네이비 고정 · OS 다크 자동 딥 네이비/수동 선택 우선**) — 모두 통과.
- **v1.1.1 결과**: Core **42/42** · 서버 **22/22** · 정적 검사 **299/299** · Playwright E2E **452/452** (콘솔 에러 0 · 가로 넘침 0px · **시·도 외곽선 3,068변 전부 시·군·구 경계와 좌표 일치(불일치 0 · 오차 0.00px)** · 시·도 간 공유 경계 755/755 · 경주–울주–청도–밀양 미세 이중 0변 · 확대 z≈3.6 라벨) — 모두 통과.
- **v1.1.0 결과**: Core **42/42** · 서버 **22/22** · 정적 검사 **293/293** · Playwright E2E **450/450** (콘솔 에러 0 · 가로 넘침 0px · **6테마×전화면 대비 감사 4.5:1 미만 0건** · 모듈 터치 영역 ≥44px · 지도 라벨 우선순위 · SW 자동 새로고침) — 모두 통과.
- **v1.0.3 결과**: Core **35/35** · 서버 **20/20** · 정적 검사 **220/220** · Playwright E2E **278/278** (콘솔 에러 0 · 가로 넘침 0px) — 모두 통과.
- **v1.0.2 결과**: Core **35/35** · 서버 **20/20** · 정적 검사 **203/203** · Playwright E2E **238/238** (콘솔 에러 0 · 가로 넘침 0px) — 모두 통과.
- Core 테스트: KST 날짜 경계 · D-day/마일스톤 · 캘린더 행렬 · 정규화/한도 · 블록 순서·토글·이름 · 12개 블록 CRUD · 지도 정복률·사진 조정 좌표·기록/지역 이동 · 백업 왕복 · `checkWebAppUrl` 호스트 검증 · `redactDiag` · 이스케이프.
- 서버 테스트: doGet 안내문 전용 · POST 본문 전용(폴백 없음) · ADMIN_CODE fail-closed · 첫 PIN/토큰 · 5회 잠금 · PIN 변경 토큰 무효화 · save_state 충돌·too_large · Drive 업로드/삭제(남의 파일 거부) · 매직바이트/크기 검사 · **커스텀 카테고리 저장 왕복·삭제 후 미분류 보존·가계부 커스텀 보존·한도 정리 · 오류 응답 비노출(console.error) · issueAdminCode getUuid 난수**.
- 정적 검사: 개인정보 금칙어 0건 · 배포 ID/이메일 없음 · manifest/sw 프리캐시(`unifl-v1.1.3`) · **v1.1.3 지도 라벨 text-shadow halo(`stroke: none`·`--map-shadow`·`paint-order` 제거)·인앱 강제 다크 차단(`color-scheme: light dark`/`dark`·`@media (prefers-color-scheme: dark)`·`meta#metaColorScheme` 동적 갱신·`applyTheme()`·`only` 키워드 0건·head 첫 페인트 스크립트·입력 컨트롤 `color-scheme: light`)·`forced-color-adjust: none`·`html.autodark`·`detectAutoDark`·`effTheme`/`themeManual`** · **v1.1.0 모듈 6종(pet·question·anniv·mood·search·report)·질문 112개(부적절 0)·기능 ON/OFF 스위치·서버 상태 정규화·6개 테마 대비 토큰 정적 감사·지도 시·도 라벨 상한(1.8)·SW network-first/자동 새로고침** · **v1.0.3 지도 선 굵기·선택 강조·핀치/드래그/더블탭/휠/키보드 정적 검사** · 18개 블록·6개 테마 · 외부 CDN 없음 · 오프라인 지도 데이터(251개 지도 구역 / 17개 시·도 외곽선 / 176개국) · **세계 지도 가로줄 아티팩트 0건(모든 변 |dx| ≤ 40% 폭)** · 커스텀 카테고리·오늘 날짜 고대비 색·검색 시트·캘린더 사진 UX · **aria-pressed·달력 버튼·키보드·방문 표시·오프라인 잠금·재잠금·사진 삭제/백필·apps_script.gs cats/보안 마감·문구 정확화**.
- E2E: 홈 18블록(모듈 6종·기분 스트립 최상단) · **v1.1.0 모듈 ON/OFF(블록 시트·설정 스위치) · 미니 펫 XP/성장·기분 저장/하트 · 질문 답변/먼저 보기/공개/하트/한마디/검색/건너뛰기 · 기념일 1일/0일 기준·생일 · 통합 검색 필터/이동/추억 · 리포트 수치·SVG 막대 · 6테마×전화면 대비 ≥4.5:1 · 모듈 터치 ≥44px** · ＋시트 추가/숨김/순서/이름 · 편집 모드 · 디데이 · 캘린더(♥·필터·최근 데이트 사진·캡션) · 습관(♥·Enter/Space) · 문화/맛집(**커스텀 카테고리 추가·이름/이모지 변경·삭제**, 위치 보기·태그 직접 입력·정렬) · 앨범(전체 뷰·주제 앨범·홈에 띄우기) · 가계부(그룹·지출·정산·기간 통계·**커스텀 카테고리**) · 일기(댓글·달력) · 버킷/자유 블록 · 지도(**17개 시·도 외곽선/라벨·경계선 대비·지역 검색/시·도 선택 시트·경주 검색→포커스/방문/사진·검색 목록 방문 표시**, 탭·확대/패닝·사진 채우기·슬라이더·기록 이동·정복률) · 세계 지도(**가로줄 0건·대륙/나라 라벨·나라 검색→포커스**) · 설정(6테마·**aria-pressed**·배경 사진·앱 이름·닉네임) · JSON 내보내기/가져오기/초기화 · 모의 Apps Script 클라우드(잠금 화면·PIN·토큰·save_state·Drive 업로드·지금 잠그기·**오프라인 잠금/다시 시도·3분 자동 재잠금·사진 delete_photo·체험 모드 사진 백필**) · **캘린더 사진 추가/변경/삭제 UX(IndexedDB blob 삭제 포함) · 딥 네이비/글래스 오늘 날짜 대비 ≥ 4.5:1 · 달력 날짜 버튼 aria-label/aria-pressed** · **v1.1.2 지도 라벨 6테마 대비 ≥7:1·halo 0.10~0.11em·weight 800/900·`html.autodark` 고정·전주/대전 확대 라벨·OS 다크 자동 딥 네이비·수동 선택(themeManual) 우선**.

## 미리보기 스크린샷 (`screenshots/unifl/v1.0.1/`)

모두 390×844 · 중립 데모 데이터(그라데이션 테스트 이미지)로만 캐처했어요.

| 파일 | 화면 |
|---|---|
| `dark_world_map_390.png` | **딥 네이비 세계 지도 전체** — 날짜변경선 가로줄 0 · 경계선 선명 · 대륙/주요 나라 라벨 · [나라 검색] |
| `dark_kr_map_390.png` | **딥 네이비 대한민국 지도 전체** — 17개 시·도 굵은 외곽선 · 시·도 라벨 · 시·군·구 경계 · [지역 검색 · 시·도 선택] |
| `dark_calendar_390.png` | **딥 네이비 커플 캘린더** — 오늘 `29`(흰 원 + 짙은 글자) · 최근 우리 데이트 사진·캡션 |
| `dark_culture_food_390.png` | **딥 네이비 문화 기록장 · 맛집 기록장** — 커스텀 카테고리 타일 + `＋ 카테고리 편집` |
| `light_world_map_390.png` | 글래스(라이트) 세계 지도 전체 — 경계선 · 라벨 |
| `20_culture_cat_edit_390.png` | 카테고리 편집 시트(추가·이름/이모지 변경·삭제) |
| `01_home_glass_light_390.png` · `01b_home_full_390.png` · `02_home_scrolled_390.png` | 글래스모피즘 홈(배경 사진 · 전체 길이 · 아래 카드) |
| `03_home_dark_navy_390.png` · `16b_settings_navy_390.png` · `18_kr_map_dark_navy_390.png` | 딥 네이비(다크) 테마 홈·설정·지도 |
| `04_block_sheet_plus_390.png` | ＋ 블록 시트(추가·숨김·순서·이름) |
| `05_kr_map_full_390.png` · `06_kr_map_region_photo_390.png` | 한국 지도 전체(시·도 외곽선) · 청송군 선택 → 사진 채운 폴리곤 |
| `07_world_map_390.png` | 세계 지도 · 일본 선택 카드 |
| `08_calendar_detail_390.png` · `09_habit_detail_390.png` · `15_dday_detail_390.png` | 캘린더 상세 · 습관 체크 · 디데이 |
| `10_culture_detail_390.png` · `11_food_detail_390.png` | 문화 기록장 · 맛집 기록장(위치 보기 · 태그 · 정렬) |
| `12_album_all_390.png` · `13_ledger_detail_390.png` · `14_diary_detail_390.png` | 공유 앨범 [전체] · 데이트 가계부 · 커플 일기장 |
| `16_settings_themes_390.png` · `16c_settings_themes_close_390.png` · `17_home_theme_rose_390.png` | 설정 · 테마 6종 · 파스텔 로즈 홈 |

## 지도 데이터 출처

- 대한민국 시·군·구 경계: [southkorea/southkorea-maps](https://github.com/southkorea/southkorea-maps) `kostat/2013/skorea_municipalities_geo_simple` (MIT) · 시·도 경계: 같은 출처 `kostat/2013/skorea_provinces_geo_simple` — 등장방형 투영·단순화해 `data/kr-sigungu.js` 로 번들(251개 지도 구역(폴리곤, 일반구 포함 · 2013 kostat 기준, 인천 23030 미추홀구 교정) + 17개 시·도 외곽선). 251개는 통계청 2013 지도 폴리곤 기준 지도 구역 수로, 기초자치단체 수(2024-12-31 기준 226개)와는 다릅니다.
- 세계 국가 경계: [world-atlas](https://github.com/topojson/world-atlas) `countries-110m` (Natural Earth, public domain) · 국가명·면적·대륙: [mledoze/countries](https://github.com/mledoze/countries) (ODbL) — `data/world-countries.js` (±180° 날짜변경선 클리핑 · 라벨 좌표).

## 버전 기록

- **v1.1.3 (2026-12-30)** — 실기기(In-App Browser) 강제 다크 버그 근본 수정: ① **`<meta name="color-scheme">` `only light` → `light dark` + 테마별 동적 전환** — `<meta name="color-scheme" content="light dark" id="metaColorScheme">` · `supported-color-schemes` `light dark` · `html { color-scheme: light dark; }` · `html[data-theme="navy"] { color-scheme: dark; }` · `@media (prefers-color-scheme: dark) { html { color-scheme: dark; } }` · `applyTheme()` 이 테마 전환 시 `meta#metaColorScheme` 을 `navy → dark`, 라이트 → `light dark` 로 갱신 · `only light`/`only dark` 를 전부 제거(WebView 강제 다크에서 `only` 키워드가 무시/반전 유발) · `<head>` 인라인 스크립트가 첫 페인트 전에 테마·meta 확정 ② **지도 글자 halo 를 SVG `stroke` → `text-shadow` 로 교체** — `.map-label`/`.map-prov-label`/`.map-cont-label` 에 `stroke: none; text-shadow: var(--map-shadow)` · `paint-order: stroke fill` 제거 · 라이트 5테마 `--map-shadow: 0 0 2px rgba(255,255,255,.95), 0 1px 2px rgba(255,255,255,.9)` · 딥 네이비·`html.autodark` `--map-shadow: 0 1px 3px rgba(0,0,0,.85), 0 0 2px rgba(10,16,32,.9)` · `--map-halo` 제거 ③ **스와치·입력 컨트롤 보호** — OS 다크+수동 라이트 테마에서도 루트 used `color-scheme` `dark` 로 강제 반전 제외(테마 스와치 원색 유지), 입력 컨트롤(`.input`/`.select`/`.area`)은 `color-scheme: light` 로 달력 아이콘 유지 ④ `Core.VERSION = '1.1.3'` · `sw.js` 캐시 `unifl-v1.1.3` (network-first · controllerchange 1회 새로고침 유지) · `apps_script.gs` 변경 0줄 · 테스트(정적 323 · E2E 481).
- **v1.1.2 (2026-12-30)** — 실기기 지도 글자 시인성 피드백 반영(데이트 가계부·월간 리포트 분리 유지 · 통합 취소): ① **라벨 채우기/테두리 대비 강화** — 6개 테마 `--map-label` 을 딥 잉크(글래스·미니멀 `#111827` · 로즈 `#34101F` · 버터 `#33240C` · 모노 `#101014`) / 딥 네이비 `#FFFFFF` + 어두운 테두리 `#101A30` 로, 라이트 5테마 `--map-halo` 는 순백 `#FFFFFF` 로 통일 ② **얇은 halo** — `.map-label` 0.16→0.10em · `.map-prov-label` 0.18→0.11em · `.map-cont-label` 0.14→0.10em + `paint-order: stroke fill` · `stroke-linejoin/linecap: round` · `font-weight` 700→800(시·도 900) · 대륙 라벨 `opacity` .5→.78 ③ **Android Chrome 자동 다크(강제 다크) 방어** — `<meta name="color-scheme" content="only light">` + `supported-color-schemes` · `html`/`html[data-theme="navy"]` 에 `forced-color-adjust: none` · `svg, svg text, .map-label, .map-prov-label, .map-cont-label` 에 `color-scheme: only light`(네이비는 `only dark`) + `forced-color-adjust: none` ④ **자동 다크 감지 시 딥 네이비 고정** — Chrome 문서의 canvas 감지(`detectAutoDark`)로 `html.autodark` 를 토글해 라이트 테마 지도를 `--map-fill #22355D` · `--map-label #FFFFFF` · `--map-halo #101A30` 로 고정(자동 반전에 맡기지 않음) ⑤ **OS 다크 모드 기본값** — `effTheme()`: 설정 → 테마에서 직접 고른 적이 없고 기기가 다크 모드면 딥 네이비로 시작, 직접 고른 테마(`themeManual` · 기기 `unifl.pref.v1`)는 OS 다크 모드보다 우선해 유지(수동 라이트/다크 선택 존중) ⑥ `Core.VERSION = '1.1.2'` · `sw.js` 캐시 `unifl-v1.1.2` (network-first · controllerchange 1회 새로고침 유지) · `apps_script.gs` 변경 0줄 · 테스트(정적 315 · E2E 479).
- **v1.1.1 (2026-12-30)** — 지도 이중선 완전 제거: ① **시·도 외곽선 토폴로지 파생** — 17개 시·도 `provinces[].d` 를 별도 원본 대신 **251개 시·군·구 경계 선분에서 직접 추출**(다른 시·도와 공유하는 변 + 해안선)해 시·도 선과 시·군·구 선이 **같은 좌표(오차 0.00px)** — 시·도 외곽선 변 3,068개 전부가 구역 경계 변과 정확히 일치(이전 3,231개 중 956개가 다른 좌표·최대 1.81단위 어긋남) ② **인접 구역 경계 토폴로지 용접** — 단순화로 어긋난 구역 간 경계 616변(0.01~0.32단위)을 T-정션 정점 삽입 271곳으로 맞물리게 해 30변으로 감소, **경주시–울주군–청도군–밀양시 경계 미세 이중 0변** + 울주군–남구 해안 접점 슬리버(1.42단위) 보정 ③ 라벨 규칙 유지 확인(zoom ≥ 1.8 → 시·도 라벨 숨김 · 울주군 라벨 표시) ④ `Core.VERSION = '1.1.1'` · `sw.js` 캐시 `unifl-v1.1.1` (network-first · controllerchange 1회 새로고침 유지) · `apps_script.gs` 변경 0줄.
- **v1.1.0 (2026-12-30)** — 모듈형 6종 고도화 + 실기기 제보 2건: ⑦ **지도 라벨 우선순위** — 확대(zoom ≥ 1.8)에서는 시·도 라벨을 숨기고 시·군·구 라벨만 표시(‘울산’ 시·도 라벨이 ‘울주군’을 가리던 문제 해결 · 저배율 전체 보기에서만 시·도 대표 라벨 · `data-maxz=1.8`/`data-minz=1.8`) ⑧ **SW 자동 갱신** — `sw.js` 화면(HTML) 열기는 네트워크 우선(network-first) + `skipWaiting()`·`clients.claim()`, 앱은 `controllerchange` 에서 한 번만 자동 새로고침(`updateViaCache:'none'`·`reg.update()`, 첫 설치 claim 은 새로고침 없음) ⑨ 모듈형 6종 고도화: ① 가냥이 미니 펫(기록 XP·5단계 벡터 성장·1일 1회 쓰다듬기/간식·로그) ② 오늘의 질문 112개(둘 다 답하면 공개·먼저 보여주기·건너뛰기·키워드 검색·과거 답변·하트·한마디) ③ 기념일 자동 타임라인(1일/0일 기준·100/200/300/500/1000일·주년·월기념일·다음 생일) ④ 홈 상단 기분 스트립(이모지+한마디·하트) ⑤ 통합 검색 + 추억 다시 보기 ⑥ 월간/전체 리포트 — 전부 블록 시트·설정 `기능 ON/OFF` 로 켜고 끄기. 6테마 전반 대비 ≥4.5:1 토큰 정비 · 44px 터치 · `apps_script.gs` 새 상태(features·pet·questions·mood·anniv) 정규화(**서버 버전 3 재배포 필요**) · Core 42 · 서버 22 · 정적 293 · E2E 450 · 캐시 `unifl-v1.1.0`.
- **v1.0.3 (2026-12-30)** — 실기기 지도 피드백(선 굵기 들쭉날쭉·고정된 화면·선택 테두리 없음) 반영: ① **선 굵기 일정** — 대한민국·세계 지도 경계선을 모두 `vector-effect: non-scaling-stroke` 로 통일(시·군·구 0.7px · 시·도 1.3px), 겹침/이중선 완화(round join/cap) ② **선택 지역 강조** — 모든 면·시·도 선 위에 그려지는 전용 `.map-hi` 오버레이(테마 포인트 컬러 `--accent` · 2.2px non-scaling-stroke · fill none · pointer-events none) ③ **라벨 선명도** — halo 의 `non-scaling-stroke` 를 제거하고 `calc(var(--lbl) * .16)` 로 글자 크기에 비례시켜 확대해도 뭉개지지 않게(화면 글자 크기 ~10px 일정, 최대 배율 근처에서만 12% 확대, 겹침 0건) ④ **자유 제스처** — Pointer Events 기반 두 손가락 핀치 줌(중심점 고정, 1×~8×) · 한 손가락/마우스 드래그 패닝(7px 이상이면 드래그로 판정해 선택 오발 방지 · 확대 배율 보정으로 손가락 1:1 이동) · 더블탭 줌(탭 지점 중심 2×, 8× 근처면 1× 복귀, 단일 탭 선택은 230ms 지연으로 구분) · 마우스 휠 줌(커서 지점 고정) · 여유 있는 패닝 클램프(확대 시 각 가장자리를 화면 중앙까지) · 키보드 접근성(tabindex·화살표 이동·＋/－·0 · 포커스 링은 키보드 조작 때만) ⑤ 테스트 추가(정적 220 · E2E 278) · 캐시 `unifl-v1.0.3`.
- **v1.0.2 (2026-12-29)** — 비서단 QA(인스·ChatGPT·부이) 전건 반영: ① `apps_script.gs` **state.cats 서버 정규화**(문화·맛집·가계부 한도 동일) + 기록 `cat` 이 목록에 없으면 버리지 않고 미분류(`""`)로 보존(가계부 `'기타'` 뭉개기 제거) ② **오프라인/서버 불통 PIN 잠금** — pinSet 기기 부팅 즉시 잠금·서버 확인 전 홈 미표시, `"오프라인이라 잠금을 풀 수 없어요"` 안내 + 다시 시도, `visibilitychange` 복귀 시 `RELOCK_MS`/`shouldRelock` 자동 재잠금 ③ **사진 삭제 연결**(더 이상 참조되지 않는 사진 id → IndexedDB `deletePhotoBlob` + 서버 `delete_photo`) · **체험 모드 사진 백필**(클라우드 연결 후 자동 업로드, 새 서버면 로컬 기록 보존·업로드) · README 사진 '링크 있는 누구나(보기)'·JSON 메타데이터만·토큰 평문 한계 문서화 ④ **보안 마감** — `issueAdminCode`/토큰 `Utilities.getUuid` 기반 난수, 내부 `err.message` 비노출(안전 메시지 + `console.error`) ⑤ **접근성** — 토글 버튼 `aria-pressed`, 큰 달력·일기 달력 `td` 내부 실제 `<button>`(날짜+일정 요약 `aria-label`, `aria-pressed`, `aria-current`), 습관 날짜 Enter/Space, 지도 검색 목록 방문/미방문 표시 + `aria-label` ⑥ 문구 정확화 — `251개 지도 구역(폴리곤, 일반구 포함 · 2013 kostat 기준, 인천 23030 미추홀구 교정)` · 테스트 추가(서버 20 · E2E 238) · 캐시 `unifl-v1.0.2`.
- **v1.0.1 (2026-12-29)** — 실기기 QA 반영: ① 세계 지도 날짜변경선(±180°) 가로줄 아티팩트 완전 수정(러시아·피지 분할, 모든 변 |dx| ≤ 7.7% 폭) ② 지도 가독성 대폭 개선 — 테마별 선명한 경계선, 17개 시·도 굵은 외곽선+라벨, 세계 대륙/주요 나라 라벨(겹침 자동 회피), 상단 `[지역 검색 · 시·도 선택]`·`[나라 검색]` 시트 ③ 캘린더 — 오늘 날짜 고대비(`--today-bg/--today-fg`, 대비 ≥ 4.5:1), Android Chrome 자동 다크 차단(`color-scheme: only light`) + 첫 실행 다크 모드면 딥 네이비, 홈 카드 `사진 추가`/라이트박스·일정 사진 바꾸기·삭제·일정 수정 ④ 문화·맛집·가계부 **커스텀 카테고리(이모지+이름) 추가·수정·삭제**(기록은 미분류로 보존) · 맛집 태그 직접 입력 ⑤ 테스트 추가(Core 35 · 정적 180 · E2E 172) · 캐시 `unifl-v1.0.1`.
- **v1.0.0 (2026-12-29)** — 최초 제작. 글래스모피즘 홈 보드 + 12개 블록 전부, 오프라인 시·군·구/세계 SVG 지도(사진 채우기·확대/패닝·라벨·이동·정복률), 6종 테마, 배경 사진, IndexedDB 체험 모드 + Apps Script/Drive 클라우드(PIN·관리자 코드·토큰·5회 잠금), JSON 백업, PWA(`unifl-v1.0.0`).
