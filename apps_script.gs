/**
 * ============================================================================
 *  가냥이 키우기 · Google Apps Script 백엔드 (붙여넣기용 단일 파일) · v1.1.0
 *  ---------------------------------------------------------------------------
 *  두 사람의 폰에서 홈 보드·지도·기록을 무료로 동기화하고 사진은 Google Drive
 *  전용 폴더에 보관합니다.
 *
 *  보안 원칙 (레츠고! v1.9.1 기준)
 *   - doGet 은 서비스 안내문만 반환한다. 상태·PIN·토큰은 GET 쿼리로 받지 않는다.
 *   - doPost 는 POST 본문(e.postData.contents) JSON 만 파싱한다.
 *     URL 파라미터(data) 폴백 같은 인증 경로는 없다.
 *   - PIN·토큰·관리자 코드는 POST 본문으로만 받는다(주소창·리퍼러·로그에 남지 않음).
 *   - 첫 PIN 설정은 스크립트 속성 ADMIN_CODE(관리자 코드)가 있어야만 가능하다.
 *     관리자 코드가 없으면 fail-closed: 아무도 첫 PIN 을 만들거나 상태에 접근할 수 없다.
 *     (편집기에서 issueAdminCode() 를 한 번 실행하면 ADMIN_CODE 가 만들어집니다.)
 *   - PIN 5회 연속 실패 → 5분 잠금(429 pin_locked). ScriptLock 안에서 직렬화.
 *   - LockService fail-closed: 락을 못 잡으면 저장하지 않고 busy(503).
 *   - state.rev 단조 증가 + baseRev 충돌 감지.
 *   - 저장은 '세대(generation) + 포인터' + 청크(2,500자) + 길이/합 체크섬.
 *   - 사용자 입력은 서버에서 한 번 더 정규화·길이 제한한다.
 *   - 사진: 클라이언트가 1,280px JPEG 로 압축해 base64 로 보내면,
 *     전용 Drive 폴더(스크립트 속성 DRIVE_FOLDER_ID 또는 자동 생성 'UNIFL Photos')에
 *     파일을 만들고 이미지 조회용 메타데이터(url·viewUrl)만 돌려준다.
 *   - v1.0.2: state.cats(문화·맛집·가계부 커스텀 카테고리) 서버 정규화(클라이언트 Core 와 같은 규칙).
 *     기록의 cat 은 cats 에 있으면 통과, 없으면 기록을 버리지 않고 '미분류'(빈 문자열)로 보존.
 *     관리자 코드는 Utilities.getUuid 기반 난수로 생성하고, 클라이언트에는 내부 err.message 대신
 *     안전한 한국어 일반 오류 메시지만 돌려준다(원문은 console.error 로 기록).
 *
 *   - v1.1.0: 모듈형 6종 상태(features·pet·questions·mood·anniv)를 안전하게 정규화·보존한다.
 *     기존 v1.0.x 데이터는 그대로 호환되고, 새 블록 6종은 BLOCK_IDS_ 에 추가됐다.
 *
 *  배포: 배포 → 새 배포 → 유형 '웹 앱'
 *        실행 계정 '나' · 액세스 권한 '모든 사용자' → 나온 /exec 주소를 앱 설정에 붙여넣기.
 *        코드를 고친 뒤에는 배포 → 배포 관리 → 연필(편집) → 버전 '새 버전' → 배포.
 * ============================================================================
 */

var STATE_KEY = 'unifl_state_v1';
var STATE_PTR_KEY = 'unifl_state_v1_ptr';
var PIN_KEY = 'unifl_pin_v1';
var ADMIN_KEY = 'ADMIN_CODE';          /* 스크립트 속성 · 관리자 코드(첫 PIN 설정용) */
var TOKENS_KEY = 'unifl_tokens_v1';
var PIN_FAIL_KEY = 'unifl_pin_fail_v1';
var PIN_LOCK_KEY = 'unifl_pin_lock_v1';
var REV_KEY = 'unifl_rev_v1';
var FOLDER_PROP = 'DRIVE_FOLDER_ID';   /* (선택) 전용 Drive 폴더 id */
var FOLDER_KEY = 'unifl_folder_id_v1';
var FOLDER_NAME = 'UNIFL Photos';

var CHUNK_SIZE = 2500;
var MAX_BYTES = 220 * 1024;
var MAX_POST_CHARS = 3 * 1024 * 1024;
var MAX_PHOTO_CHARS = 2 * 1024 * 1024;
var PIN_MAX_FAILS = 5;
var PIN_LOCK_MS = 5 * 60 * 1000;
var MAX_TOKENS = 10;
var ADMIN_LEN = 12;
var APP_NAME = '가냥이 키우기';

var BLOCK_IDS_ = ['krmap', 'habit', 'culture', 'food', 'album', 'ledger', 'diary', 'worldmap', 'calendar', 'custom', 'bucket', 'dday', 'pet', 'question', 'anniv', 'mood', 'search', 'report'];
var MODULE_IDS_ = ['pet', 'question', 'anniv', 'mood', 'search', 'report'];
var MOOD_EMOJIS_ = ['😊', '🥰', '😎', '🤩', '🥹', '😌', '😆', '😴', '🤔', '🥲', '🥳', '😢', '😇', '🤗', '😤', '🫠'];
var PET_LV_MAX_ = 5;
var Q_MAX_ = 200;
var THEME_IDS_ = ['minimal', 'glass', 'rose', 'butter', 'mono', 'navy'];
/* 커스텀 카테고리 (클라이언트 Core.DEFAULT_CATS 와 같은 기본값 — 첫 시작용) */
var DEFAULT_CATS_ = {
  culture: [
    { id: 'movie', name: '영화', icon: '🎬' },
    { id: 'exhibit', name: '전시', icon: '🖼️' },
    { id: 'escape', name: '방탈출', icon: '🔑' }
  ],
  food: [
    { id: 'western', name: '양식/기타', icon: '🍴' },
    { id: 'cafe', name: '카페', icon: '☕' },
    { id: 'korean', name: '한식', icon: '🍚' }
  ],
  ledger: [
    { id: 'food', icon: '🍽️', name: '식사' }, { id: 'cafe', icon: '☕', name: '카페' },
    { id: 'culture', icon: '🎬', name: '문화' }, { id: 'transport', icon: '🚗', name: '교통' },
    { id: 'gift', icon: '🎁', name: '선물' }, { id: 'stay', icon: '🏨', name: '숙박' },
    { id: 'shop', icon: '🛍️', name: '쇼핑' }, { id: 'etc', icon: '✨', name: '기타' }
  ]
};
var CAT_KINDS_ = ['culture', 'food', 'ledger'];
var CAT_MAX = 40;
var LIM_ = {
  ddays: 100, events: 500, culture: 500, food: 500, albumPhotos: 800, albums: 40, albumPhotosMax: 300,
  ledgerGroups: 200, ledgerItems: 200, diary: 500, comments: 100, bucket: 300, custom: 100,
  regions: 300, entries: 60, entryPhotos: 12, title: 40, memo: 500, body: 4000, text: 200, name: 80
};

/* ==========================================================================
 *  1. HTTP 진입점
 * ========================================================================== */

function doGet(e) {
  /* GET 은 서비스 안내만. 상태·PIN·토큰은 GET 쿼리로 받지 않는다. */
  return out_({
    ok: true, service: 'ganyang-unifl', api: 'post', app: APP_NAME,
    message: '가냥이 키우기 동기화 서버입니다. 앱에서 POST 본문으로만 이용할 수 있어요.'
  });
}

function doPost(e) {
  var result;
  try {
    /* v1.0.0: 인증 payload 는 POST 본문(e.postData.contents)으로만 받는다.
     * URL 파라미터(data) 폴백은 없다. */
    var raw = '';
    if (e && e.postData && e.postData.contents) raw = String(e.postData.contents);
    if (!raw) return out_({ ok: false, error: 'bad_request', message: 'POST 본문(JSON)이 필요합니다.' });
    if (raw.length > MAX_POST_CHARS) return out_({ ok: false, error: 'payload_too_large', limit: MAX_POST_CHARS });

    var payload;
    try { payload = JSON.parse(raw); } catch (parseErr) { return out_({ ok: false, error: 'bad_json', message: 'POST 본문이 올바른 JSON 이 아닙니다.' }); }
    if (!payload || typeof payload !== 'object' || Array.isArray(payload)) return out_({ ok: false, error: 'bad_request', message: 'POST 본문은 JSON 객체여야 합니다.' });

    var lock = null;
    try { lock = LockService.getScriptLock(); lock.waitLock(10000); } catch (lockErr) { lock = null; }
    if (!lock) return out_(busyBody_());

    try { result = handlePost_(payload); } finally { try { lock.releaseLock(); } catch (ignore) {} }
  } catch (err) {
    result = errorBody_(err);
  }
  return out_(result);
}

function handlePost_(payload) {
  var action = str_(payload.action);
  var stored = getPin_();
  var locked = pinLockState_();
  if (locked.locked) return lockedBody_(locked);

  var adminCode = getAdminCode_();
  var adminOk = adminCode !== '' && safeEqual_(str_(payload.setup_key).trim().toUpperCase(), adminCode);

  if (stored) {
    var gate = authGate_(payload, stored);
    if (gate) return gate;
  } else {
    /* PIN 이 아직 없을 때: 첫 PIN 설정을 포함한 모든 상태 접근을 관리자 코드로 제한(fail-closed). */
    if (!adminOk) {
      if (action === 'set_pin') {
        return { ok: false, error: adminCode ? 'bad_setup_key' : 'setup_key_not_configured', pin_set: false, message: adminCode ? '관리자 코드가 맞지 않아요.' : '스크립트 속성 ADMIN_CODE 를 먼저 설정해 주세요(issueAdminCode 실행).' };
      }
      if (action === 'auth' || action === 'get_state') return { ok: true, pin_set: false, setup_required: true, setup_key_set: !!adminCode, rev: 0 };
      return { ok: false, error: adminCode ? 'setup_required' : 'setup_key_not_configured', pin_set: false };
    }
  }

  /* ---- 읽기 전용 ---- */
  if (action === 'auth' || action === 'get_state') {
    var ro = loadState_();
    var res = { ok: true, pin_set: !!stored, rev: Number(ro.rev) || 0, state: publicState_(ro) };
    if (action === 'auth' && stored && isFlag_(payload.issue_token)) res.sessionToken = issueToken_();
    return res;
  }

  /* ---- PIN 설정/변경/해제 ---- */
  if (action === 'set_pin') {
    if (!Object.prototype.hasOwnProperty.call(payload, 'new_pin')) return { ok: false, error: 'bad_request' };
    var np = str_(payload.new_pin);
    if (np && !/^\d{4}$/.test(np)) return { ok: false, error: 'bad_pin' };
    setPin_(np);
    revokeTokens_();
    wipePinGuards_();
    var cur = currentRev_();
    var out = { ok: true, pin_set: !!getPin_(), rev: cur, state: publicState_(loadState_()) };
    if (np && isFlag_(payload.issue_token)) out.sessionToken = issueToken_();
    return out;
  }

  /* ---- 사진(Google Drive) ---- */
  if (action === 'upload_photo') return uploadPhoto_(payload);
  if (action === 'delete_photo') return deletePhoto_(payload);

  if (action !== 'save_state' && action !== 'import_state') return { ok: false, error: 'unknown_action' };

  var st = loadState_();

  /* ---- 충돌 감지 ---- */
  if (hasBaseRev_(payload)) {
    var curRev = Number(st.rev) || 0;
    if (curRev > 0 && Number(payload.baseRev) !== curRev) return { ok: false, error: 'conflict', rev: curRev, state: publicState_(st) };
  }

  var next;
  try { next = normalizeState_(payload.state); } catch (e) { return { ok: false, error: 'bad_state' }; }

  /* ---- 크기 안전선 ---- */
  var json = JSON.stringify(next);
  if (json.length > MAX_BYTES) return { ok: false, error: 'too_large', bytes: json.length, limit: MAX_BYTES };

  next.rev = (Number(st.rev) || 0) + 1;
  next.updated_at = new Date().toISOString();
  saveState_(next);

  return { ok: true, pin_set: !!getPin_(), rev: Number(next.rev) || 0, state: publicState_(next), bytes: json.length };
}

/* ---- 인증 ---- */
function authGate_(payload, stored) {
  var pin = str_(payload.pin);
  var token = str_(payload.token);
  if (pin !== '' && safeEqual_(pin, stored)) { notePinSuccess_(); return null; }
  if (token !== '' && tokenValid_(token)) return null;
  if (pin === '' && token !== '') return { ok: false, error: 'pin_required', pin_set: true, stale_token: true, remaining: remainingTries_() };
  if (pin === '' && token === '') return { ok: false, error: 'pin_required', pin_set: true, remaining: remainingTries_() };
  return failBody_(notePinFail_());
}
function busyBody_() { return { ok: false, status: 503, error: 'busy', message: '다른 기기가 저장 중입니다. 잠시 후 다시 시도해 주세요.' }; }
function errorBody_(err) {
  var msg = String((err && err.message) || err);
  /* 내부 예외 문구는 서버 로그에만 남기고, 클라이언트에는 안전한 일반 메시지만 돌려준다 */
  try { if (typeof console !== 'undefined' && console.error) console.error('unifl_server_error: ' + msg + ((err && err.stack) ? '\n' + err.stack : '')); } catch (ignore) {}
  if (msg.indexOf('state_corrupted') === 0) return { ok: false, error: 'state_corrupted', message: '저장된 기록을 읽지 못했습니다. JSON 백업이 있으면 복원해 주세요.' };
  return { ok: false, error: 'server_error', message: '서버 오류가 발생했어요. 잠시 후 다시 시도해 주세요.' };
}
function lockedBody_(locked) { return { ok: false, status: 429, error: 'pin_locked', pin_set: true, retry_after: locked.retry_after }; }
function failBody_(miss) {
  if (miss && miss.locked) return lockedBody_(miss);
  return { ok: false, error: 'pin_required', pin_set: true, remaining: miss && miss.remaining !== undefined ? miss.remaining : PIN_MAX_FAILS };
}
function hasBaseRev_(payload) { var v = payload ? payload.baseRev : undefined; return v !== undefined && v !== null && v !== ''; }
function out_(obj) { return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON); }

/* ==========================================================================
 *  2. 사진 · Drive 전용 폴더
 * ========================================================================== */

function uploadPhoto_(payload) {
  var data = str_(payload.data || '');
  var comma = data.indexOf(',');
  if (data.indexOf('data:') === 0 && comma > 0) data = data.slice(comma + 1);
  data = data.replace(/\s+/g, '');
  if (!data) return { ok: false, error: 'bad_photo', message: '사진 데이터가 없어요.' };
  if (data.length > MAX_PHOTO_CHARS) return { ok: false, error: 'photo_too_large', limit: MAX_PHOTO_CHARS };
  if (!/^[A-Za-z0-9+\/=]+$/.test(data)) return { ok: false, error: 'bad_photo' };

  var bytes;
  try { bytes = Utilities.base64Decode(data); } catch (e) { return { ok: false, error: 'bad_photo' }; }
  if (!bytes || bytes.length < 100) return { ok: false, error: 'bad_photo' };

  var isJpg = bytes[0] === 0xFF && bytes[1] === 0xD8 && bytes[2] === 0xFF;
  var isPng = bytes[0] === 0x89 && bytes[1] === 0x50 && bytes[2] === 0x4E && bytes[3] === 0x47;
  if (!isJpg && !isPng) return { ok: false, error: 'bad_photo_type', message: 'JPEG·PNG 사진만 올릴 수 있어요.' };

  var folder;
  try { folder = getPhotoFolder_(); } catch (e2) { return { ok: false, error: 'drive_error', message: 'Drive 폴더를 열지 못했어요.' }; }

  var stamp = Utilities.formatDate(new Date(), 'Asia/Seoul', 'yyyyMMdd_HHmmss');
  var ext = isPng ? 'png' : 'jpg';
  var fname = 'unifl_' + stamp + '_' + uid_() + '.' + ext;
  var mime = isPng ? 'image/png' : 'image/jpeg';
  var file = folder.createFile(Utilities.newBlob(bytes, mime, fname));
  try { file.setSharing(DriveApp.Access.ANYONE_WITH_LINK, DriveApp.Permission.VIEW); } catch (e3) {}

  var id = file.getId();
  /* 이미지 조회용 안전 메타데이터만 반환한다(원본 base64 를 되돌려 주지 않는다). */
  return {
    ok: true,
    photo: {
      id: id,
      name: str_(payload.name).replace(/[\r\n]/g, ' ').slice(0, LIM_.name) || fname,
      w: clampInt_(payload.w, 0, 20000, 0), h: clampInt_(payload.h, 0, 20000, 0), bytes: bytes.length,
      url: 'https://drive.google.com/thumbnail?id=' + id + '&sz=w1280',
      viewUrl: 'https://drive.google.com/uc?export=view&id=' + id,
      at: new Date().toISOString()
    }
  };
}

function deletePhoto_(payload) {
  var fileId = str_(payload.fileId || payload.id).trim();
  if (!/^[A-Za-z0-9_-]{10,}$/.test(fileId)) return { ok: false, error: 'bad_request' };
  var file;
  try { file = DriveApp.getFileById(fileId); } catch (e) { return { ok: false, error: 'not_found' }; }
  /* 우리 전용 폴더 안의, 우리가 만든 파일만 지운다 */
  if (String(file.getName()).indexOf('unifl_') !== 0) return { ok: false, error: 'forbidden' };
  var folderId = '';
  try { folderId = getPhotoFolder_().getId(); } catch (e2) { return { ok: false, error: 'drive_error' }; }
  var inFolder = false;
  try {
    var parents = file.getParents();
    while (parents.hasNext()) { if (parents.next().getId() === folderId) { inFolder = true; break; } }
  } catch (e3) { inFolder = false; }
  if (!inFolder) return { ok: false, error: 'forbidden' };
  try { file.setTrashed(true); } catch (e4) { return { ok: false, error: 'drive_error' }; }
  return { ok: true, deleted: fileId };
}

function getPhotoFolder_() {
  var props = props_();
  var explicit = str_(props.getProperty(FOLDER_PROP)).trim();
  if (explicit) { try { return DriveApp.getFolderById(explicit); } catch (e) {} }
  var saved = str_(props.getProperty(FOLDER_KEY)).trim();
  if (saved) { try { return DriveApp.getFolderById(saved); } catch (e2) {} }
  var it = DriveApp.getFoldersByName(FOLDER_NAME);
  var folder = it.hasNext() ? it.next() : DriveApp.createFolder(FOLDER_NAME);
  props.setProperty(FOLDER_KEY, folder.getId());
  return folder;
}

/* ==========================================================================
 *  3. 진단 · 관리자 도구 (편집기에서 직접 실행)
 * ========================================================================== */

function setupCheck() {
  var locked = pinLockState_();
  var st = null, readErr = '';
  try { st = loadState_(); } catch (err) { readErr = String((err && err.message) || err); }
  var lines = ['가냥이 키우기 백엔드 점검 (v1.0.2)'];
  if (st) {
    lines.push('홈 블록: ' + st.blocks.length + '개');
    lines.push('한국 지도 지역: ' + Object.keys(st.krmap).length + '곳 · 세계 지도 나라: ' + Object.keys(st.worldmap).length + '곳');
    lines.push('디데이: ' + st.ddays.length + '개 · 일기: ' + st.diary.length + '편 · 앨범 사진: ' + st.album.photos.length + '장');
    lines.push('상태 버전(rev): ' + (Number(st.rev) || 0));
    lines.push('저장 크기: ' + JSON.stringify(st).length + '자 / 안전선 ' + MAX_BYTES + '자');
    lines.push('마지막 수정: ' + st.updated_at);
  } else {
    lines.push('상태 읽기: 실패 — ' + readErr);
  }
  lines.push('PIN 설정됨: ' + (getPin_() ? '예' : '아니오'));
  lines.push('관리자 코드(ADMIN_CODE): ' + (getAdminCode_() ? '설정됨' : '없음 — 편집기에서 issueAdminCode() 실행'));
  lines.push('PIN 잠금: ' + (locked.locked ? '잠김 · ' + locked.retry_after + '초 남음' : '아니오'));
  lines.push('기억된 기기(토큰): ' + readTokens_().length + '개');
  try { lines.push('사진 폴더: ' + getPhotoFolder_().getName() + ' (' + getPhotoFolder_().getId() + ')'); } catch (e) { lines.push('사진 폴더: 확인 실패'); }
  var msg = lines.join('\n');
  Logger.log(msg);
  return msg;
}

/* 암호학적 난수(Apps Script Utilities.getUuid = UUID v4)에서 5비트씩 뽑아 문자표로 매핑.
   Math.random() 은 사용하지 않는다. 난수원을 얻지 못하면 fail-closed 로 예외를 던진다. */
function secureKey_(len) {
  var chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  var bits = '';
  for (var t = 0; t < 12 && bits.length < len * 5; t++) {
    var u = '';
    try { u = String(Utilities.getUuid()); } catch (e) { u = ''; }
    var hex = u.replace(/[^0-9a-fA-F]/g, '');
    for (var i = 0; i < hex.length; i++) {
      var v = parseInt(hex.charAt(i), 16);
      if (isNaN(v)) continue;
      bits += ('000' + v.toString(2)).slice(-4);
    }
  }
  if (bits.length < len * 5) throw new Error('보안 난수원(Utilities.getUuid)을 사용할 수 없습니다. 잠시 후 다시 실행해 주세요.');
  var key = '';
  for (var j = 0; j < len; j++) key += chars.charAt(parseInt(bits.substr(j * 5, 5), 2) % chars.length);
  return key;
}

/* 처음 한 번, 편집기에서 실행 → 스크립트 속성 ADMIN_CODE 를 만들어 로그에 보여 줍니다.
   앱 설정에서 첫 PIN 을 만들 때 이 코드를 한 번 입력합니다. (다시 표시되지 않으니 보관) */
function issueAdminCode() {
  var key = secureKey_(ADMIN_LEN);
  props_().setProperty(ADMIN_KEY, key);
  var msg = ['가냥이 키우기 관리자 코드(ADMIN_CODE)를 만들었습니다.', '코드: ' + key,
    '앱 → 설정 → 클라우드 동기화에서 첫 PIN 4자리를 정할 때 이 코드를 함께 입력하세요.',
    '이 코드는 다시 표시되지 않으니 안전한 곳에 보관하세요.'].join('\n');
  Logger.log(msg);
  return msg;
}

function resetPinLock() {
  wipePinGuards_();
  var msg = ['가냥이 키우기 PIN 잠금을 해제했습니다.', '연속 실패 횟수·남은 잠금 시간을 지웠습니다 (PIN 값은 그대로).', 'PIN 설정됨: ' + (getPin_() ? '예' : '아니오')].join('\n');
  Logger.log(msg);
  return msg;
}

var BACKUP_JSON = ''; /* ← 앱 설정의 [JSON 내보내기] 파일 내용을 붙여넣고 restoreStateFromBackup 실행 */

function restoreStateFromBackup() {
  if (!String(BACKUP_JSON || '').trim()) throw new Error('BACKUP_JSON 이 비어 있습니다. 내보낸 JSON 전문을 붙여넣고 다시 실행해 주세요.');
  var lock = LockService.getScriptLock();
  try { lock.waitLock(10000); } catch (e) { throw new Error('다른 기기가 저장 중이라 복원을 시작하지 못했습니다. 잠시 뒤 다시 실행해 주세요.'); }
  try {
    var parsed = JSON.parse(BACKUP_JSON);
    var st = normalizeState_(parsed && parsed.state ? parsed.state : parsed);
    var curRev = currentRev_();
    var backupRev = Math.max(0, Math.floor(Number(parsed && parsed.rev) || 0));
    st.rev = Math.max(curRev, backupRev) + 1;
    st.updated_at = new Date().toISOString();
    var len = saveState_(st);
    var msg = ['백업 JSON 으로 기록을 복원했습니다.', '상태 버전(rev): ' + st.rev + ' (복원 전 ' + curRev + ')', '저장 크기: ' + len + '자'].join('\n');
    Logger.log(msg);
    return msg;
  } finally { try { lock.releaseLock(); } catch (ignore) {} }
}

function currentRev_() {
  var fromKey = 0;
  try { fromKey = Math.max(0, Math.floor(Number(props_().getProperty(REV_KEY)) || 0)); } catch (e) { fromKey = 0; }
  var fromState = 0;
  try { fromState = Math.max(0, Number(loadState_().rev) || 0); } catch (e2) { fromState = 0; }
  return Math.max(fromKey, fromState);
}

/* ==========================================================================
 *  4. 저장소 (세대 포인터 + 청크)
 * ========================================================================== */

function props_() { return PropertiesService.getScriptProperties(); }
function genKey_(gen, i) { return STATE_KEY + '_v' + gen + '_' + i; }

function readPtr_() {
  var raw = props_().getProperty(STATE_PTR_KEY);
  if (!raw) return null;
  try { var o = JSON.parse(raw); if (o && typeof o === 'object' && Number(o.gen)) return o; } catch (e) {}
  return null;
}

function loadState_() {
  var props = props_();
  var ptr = readPtr_();
  if (ptr) {
    var st = readGeneration_(props, ptr);
    if (st) return normalizeState_(st);
    var gens = listGenerations_(props).filter(function (g) { return g < Number(ptr.gen); }).sort(function (a, b) { return b - a; });
    for (var i = 0; i < gens.length; i++) {
      var alt = readGeneration_(props, { gen: gens[i] });
      if (alt) return normalizeState_(alt);
    }
    throw new Error('state_corrupted: 저장된 기록을 읽지 못했습니다. JSON 백업이 있으면 restoreStateFromBackup() 으로 복원해 주세요.');
  }
  var json = props.getProperty(STATE_KEY) || '';
  var parsed = null;
  try { parsed = json ? JSON.parse(json) : null; } catch (e) { parsed = null; }
  return normalizeState_(parsed);
}

function listGenerations_(props) {
  var gens = [];
  var all = null;
  try { all = props.getProperties ? props.getProperties() : null; } catch (e) { all = null; }
  if (!all) return gens;
  var re = new RegExp('^' + STATE_KEY + '_v(\\d+)_\\d+$');
  Object.keys(all).forEach(function (k) {
    var m = re.exec(k); if (!m) return;
    var g = Number(m[1]); if (gens.indexOf(g) === -1) gens.push(g);
  });
  return gens;
}

function readGeneration_(props, ref) {
  var gen = Number(ref && ref.gen);
  if (!gen) return null;
  var n = Number(ref && ref.n) || 0;
  if (n <= 0) { n = 0; while (n < 5000 && props.getProperty(genKey_(gen, n)) !== null) n++; }
  if (n <= 0) return null;
  var json = '';
  for (var i = 0; i < n; i++) {
    var part = props.getProperty(genKey_(gen, i));
    if (part === null) return null;
    json += part;
  }
  if (ref.len !== undefined && ref.len !== null && ref.len !== '' && Number(ref.len) !== json.length) return null;
  if (ref.sum !== undefined && ref.sum !== null && ref.sum !== '' && Number(ref.sum) !== sum_(json)) return null;
  try { return JSON.parse(json); } catch (e) { return null; }
}

function saveState_(st) {
  var props = props_();
  var norm = normalizeState_(st);
  var json = JSON.stringify(norm);
  var chunks = [];
  for (var i = 0; i < json.length; i += CHUNK_SIZE) chunks.push(json.slice(i, i + CHUNK_SIZE));
  if (!chunks.length) chunks.push('');
  var prev = readPtr_();
  var gen = (prev && Number(prev.gen) ? Number(prev.gen) : 0) + 1;
  var obj = {};
  for (var j = 0; j < chunks.length; j++) obj[genKey_(gen, j)] = chunks[j];
  props.setProperties(obj, false);
  props.setProperty(STATE_PTR_KEY, JSON.stringify({ gen: gen, n: chunks.length, len: json.length, sum: sum_(json), at: new Date().toISOString() }));
  try { props.setProperty(REV_KEY, String(Math.max(0, Number(norm.rev) || 0))); } catch (revErr) {}
  cleanupOldChunks_(props, gen, prev);
  return json.length;
}

function cleanupOldChunks_(props, keepGen, prevPtr) {
  var keys = null;
  try { var all = props.getProperties ? props.getProperties() : null; if (all) keys = Object.keys(all); } catch (e) { keys = null; }
  if (keys) {
    var genRe = new RegExp('^' + STATE_KEY + '_v(\\d+)_\\d+$');
    for (var i = 0; i < keys.length; i++) {
      var k = keys[i], m = genRe.exec(k);
      if (!m) continue;
      var g = Number(m[1]);
      if (g !== keepGen && g !== keepGen - 1) props.deleteProperty(k);
    }
    props.deleteProperty(STATE_KEY);
    return;
  }
  if (prevPtr && Number(prevPtr.gen)) {
    var pn = Number(prevPtr.n) || 0;
    for (var p = 0; p < pn; p++) props.deleteProperty(genKey_(Number(prevPtr.gen), p));
  }
  props.deleteProperty(STATE_KEY);
}

function sum_(s) {
  var h = 0x811c9dc5;
  for (var i = 0; i < s.length; i++) {
    h = (h ^ s.charCodeAt(i)) >>> 0;
    h = Math.imul(h, 16777619) >>> 0;
  }
  return h >>> 0;
}

/* ==========================================================================
 *  5. PIN · 토큰 · 시도 제한
 * ========================================================================== */

function getPin_() { return String(props_().getProperty(PIN_KEY) || ''); }
function getAdminCode_() { return String(props_().getProperty(ADMIN_KEY) || '').trim().toUpperCase(); }
function safeEqual_(a, b) {
  a = String(a === null || a === undefined ? '' : a);
  b = String(b === null || b === undefined ? '' : b);
  if (!b || a.length !== b.length) return false;
  var diff = 0;
  for (var i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}
function setPin_(pin) { var props = props_(); if (pin) props.setProperty(PIN_KEY, pin); else props.deleteProperty(PIN_KEY); }
function remainingTries_() { return Math.max(0, PIN_MAX_FAILS - Number(props_().getProperty(PIN_FAIL_KEY) || 0)); }
function readTokens_() {
  var raw = '';
  try { raw = props_().getProperty(TOKENS_KEY) || ''; } catch (e) { raw = ''; }
  var arr = [];
  try { arr = raw ? JSON.parse(raw) : []; } catch (e2) { arr = []; }
  return Array.isArray(arr) ? arr : [];
}
function issueToken_() {
  var t = uid_() + uid_() + secureKey_(6).toLowerCase();
  var arr = readTokens_();
  arr.push({ t: t, at: new Date().toISOString() });
  if (arr.length > MAX_TOKENS) arr = arr.slice(arr.length - MAX_TOKENS);
  props_().setProperty(TOKENS_KEY, JSON.stringify(arr));
  return t;
}
function tokenValid_(token) {
  var s = String(token || '');
  if (!s) return false;
  var arr = readTokens_();
  for (var i = 0; i < arr.length; i++) if (arr[i] && safeEqual_(String(arr[i].t), s)) return true;
  return false;
}
function revokeTokens_() { props_().deleteProperty(TOKENS_KEY); }
function wipePinGuards_() { var props = props_(); props.deleteProperty(PIN_FAIL_KEY); props.deleteProperty(PIN_LOCK_KEY); }
function pinLockState_() {
  var props = props_();
  var until = Number(props.getProperty(PIN_LOCK_KEY) || 0);
  if (!until) return { locked: false, retry_after: 0 };
  var now = Date.now();
  if (until > now) return { locked: true, retry_after: Math.ceil((until - now) / 1000) };
  props.deleteProperty(PIN_LOCK_KEY);
  props.deleteProperty(PIN_FAIL_KEY);
  return { locked: false, retry_after: 0 };
}
function notePinFail_() {
  var props = props_();
  var n = Number(props.getProperty(PIN_FAIL_KEY) || 0) + 1;
  props.setProperty(PIN_FAIL_KEY, String(n));
  if (n >= PIN_MAX_FAILS) {
    props.setProperty(PIN_LOCK_KEY, String(Date.now() + PIN_LOCK_MS));
    return { locked: true, retry_after: Math.ceil(PIN_LOCK_MS / 1000) };
  }
  return { locked: false, retry_after: 0, remaining: PIN_MAX_FAILS - n };
}
function notePinSuccess_() { wipePinGuards_(); }
function isFlag_(v) { return v === true || v === 1 || String(v) === '1' || String(v) === 'true'; }
function publicState_(st) { return normalizeState_(st); }

/* ==========================================================================
 *  6. 상태 정규화 (앱의 Core.normalizeState 와 같은 규칙·같은 한도)
 * ========================================================================== */

function str_(v) { return v === null || v === undefined ? '' : String(v); }
function clampInt_(v, lo, hi, dflt) {
  var n = Number(v); if (!isFinite(n)) return dflt; n = Math.round(n);
  return n < lo ? lo : n > hi ? hi : n;
}
function pad2_(n) { return n < 10 ? '0' + n : '' + n; }
function isYmd_(s) {
  if (typeof s !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(s)) return false;
  var p = s.split('-'), y = Number(p[0]), mo = Number(p[1]), d = Number(p[2]);
  if (mo < 1 || mo > 12 || d < 1 || d > 31) return false;
  var dt = new Date(Date.UTC(y, mo - 1, d));
  return dt.getUTCFullYear() === y && dt.getUTCMonth() === mo - 1 && dt.getUTCDate() === d;
}
function todayKst_() {
  try { var s = Utilities.formatDate(new Date(), 'Asia/Seoul', 'yyyy-MM-dd'); if (isYmd_(s)) return s; } catch (e) {}
  var n = new Date(Date.now() + 9 * 60 * 60 * 1000);
  return n.getUTCFullYear() + '-' + pad2_(n.getUTCMonth() + 1) + '-' + pad2_(n.getUTCDate());
}
function isoOr_(v) {
  var s = str_(v); if (!s) return new Date().toISOString();
  var t = Date.parse(s); if (!isFinite(t)) return new Date().toISOString();
  return new Date(t).toISOString();
}
function safeHttps_(u) { var s = str_(u).trim(); return (/^https:\/\/[^\s"'<>]+$/i.test(s) && s.length <= 600) ? s : ''; }
function cleanIcon_(v, dflt) {
  var t = str_(v).trim(); if (!t) return dflt || '';
  var arr = [];
  for (var i = 0; i < t.length; i++) {
    var c = t.charCodeAt(i);
    if (c >= 0xD800 && c <= 0xDBFF && i + 1 < t.length) { arr.push(t.substr(i, 2)); i++; } else arr.push(t.charAt(i));
    if (arr.length >= 2) break;
  }
  return arr.join('') || dflt || '';
}
function cleanTitle_(t) { return str_(t).replace(/\s+/g, ' ').trim().slice(0, LIM_.title); }
function cleanPhoto_(p) {
  if (!p || typeof p !== 'object') return null;
  var id = str_(p.id).trim();
  if (!/^[A-Za-z0-9_-]{3,48}$/.test(id)) return null;
  return { id: id, name: str_(p.name).replace(/[\r\n]/g, ' ').slice(0, LIM_.name), w: clampInt_(p.w, 0, 20000, 0), h: clampInt_(p.h, 0, 20000, 0), bytes: clampInt_(p.bytes, 0, 20000000, 0), url: safeHttps_(p.url), viewUrl: safeHttps_(p.viewUrl), at: isoOr_(p.at) };
}
function cleanPhotos_(arr, max) {
  var out = [], seen = {};
  if (!Array.isArray(arr)) return out;
  for (var i = 0; i < arr.length && out.length < (max || 12); i++) {
    var c = cleanPhoto_(arr[i]);
    if (c && !seen[c.id]) { seen[c.id] = 1; out.push(c); }
  }
  return out;
}
function cleanAdj_(a) {
  var s = a && typeof a === 'object' ? a : {};
  return { x: clampInt_(s.x, 0, 100, 50), y: clampInt_(s.y, 0, 100, 50), z: Math.round(Math.min(3, Math.max(1, Number(s.z) || 1)) * 10) / 10 };
}
function cleanId_(v, prefix) {
  var id = str_(v).replace(/[^A-Za-z0-9_-]/g, '').slice(0, 40);
  return id || uid_(prefix);
}
function cloneCats_(list) {
  var out = [];
  for (var i = 0; i < list.length; i++) out.push({ id: list[i].id, name: list[i].name, icon: list[i].icon });
  return out;
}
function cleanCatName_(v) { return str_(v).replace(/\s+/g, ' ').trim().slice(0, 12); }
function normalizeCatList_(arr, dflt) {
  if (!Array.isArray(arr)) return cloneCats_(dflt);
  var out = [], seen = {};
  for (var i = 0; i < arr.length && out.length < CAT_MAX; i++) {
    var c = arr[i]; if (!c || typeof c !== 'object') continue;
    var id = str_(c.id), name = cleanCatName_(c.name);
    if (!/^[A-Za-z0-9_-]{2,24}$/.test(id) || !name || seen[id]) continue;
    seen[id] = 1;
    out.push({ id: id, name: name, icon: cleanIcon_(c.icon, '🏷️') });
  }
  return out;
}
function hasCat_(cats, kind, id) {
  var list = cats && cats[kind] ? cats[kind] : [];
  for (var i = 0; i < list.length; i++) if (list[i].id === id) return true;
  return false;
}
var UID_SEQ_ = 0;
function uid_() {
  try { return Utilities.getUuid().replace(/-/g, '').slice(0, 12); } catch (e) { UID_SEQ_++; return 'x' + Date.now().toString(36) + UID_SEQ_.toString(36); }
}

function normalizeBlocks_(raw) {
  var src = Array.isArray(raw) ? raw : null, out = [], seen = {};
  if (src) {
    for (var i = 0; i < src.length && out.length < BLOCK_IDS_.length; i++) {
      var b = src[i] && typeof src[i] === 'object' ? src[i] : {};
      var id = str_(b.id);
      if (BLOCK_IDS_.indexOf(id) < 0 || seen[id]) continue;
      seen[id] = 1;
      out.push({ id: id, on: b.on !== false, title: cleanTitle_(b.title) });
    }
  }
  for (var j = 0; j < BLOCK_IDS_.length; j++) if (!seen[BLOCK_IDS_[j]]) out.push({ id: BLOCK_IDS_[j], on: true, title: '' });
  return out;
}
/* ---- v1.1.0 모듈 상태 정규화 (클라이언트 Core 와 같은 규칙) ---- */
function normalizeFeatures_(src, blocks) {
  var out = {}, s = src && typeof src === 'object' ? src : {};
  for (var i = 0; i < MODULE_IDS_.length; i++) {
    var id = MODULE_IDS_[i], b = null;
    for (var j = 0; j < blocks.length; j++) if (blocks[j].id === id) b = blocks[j];
    var on = (s[id] !== undefined) ? (s[id] !== false) : (b ? b.on !== false : true);
    out[id] = !!on;
    if (b) b.on = !!on;
  }
  return out;
}
function normalizePet_(raw) {
  var src = raw && typeof raw === 'object' ? raw : {};
  var out = { days: {}, log: [], lv: clampInt_(src.lv, 0, PET_LV_MAX_, 0) };
  var d = src.days && typeof src.days === 'object' ? src.days : {};
  Object.keys(d).filter(isYmd_).sort().slice(-400).forEach(function (k) {
    var v = d[k]; if (!v || typeof v !== 'object') return;
    var cell = { p: v.p ? 1 : 0, s: v.s ? 1 : 0 };
    if (cell.p || cell.s) out.days[k] = cell;
  });
  var lg = Array.isArray(src.log) ? src.log : [];
  for (var i = 0; i < lg.length && out.log.length < 40; i++) {
    var e = lg[i]; if (!e || typeof e !== 'object') continue;
    var text = str_(e.text).slice(0, 80); if (!text) continue;
    var kind = (e.kind === 'pet' || e.kind === 'snack' || e.kind === 'level') ? e.kind : 'pet';
    out.log.push({ id: cleanId_(e.id, 'pt'), date: isYmd_(str_(e.date)) ? str_(e.date) : '', at: isoOr_(e.at), kind: kind, text: text, xp: clampInt_(e.xp, 0, 9999, 0) });
  }
  return out;
}
function qIdxOk_(qid) {
  var m = /^q(\d+)$/.exec(str_(qid));
  if (!m) return false;
  var i = Number(m[1]);
  return i >= 0 && i < Q_MAX_;
}
function normalizeQuestions_(raw) {
  var src = raw && typeof raw === 'object' ? raw : {};
  var out = { answers: {}, skips: {} };
  var ans = src.answers && typeof src.answers === 'object' ? src.answers : {};
  Object.keys(ans).slice(0, 400).forEach(function (qid) {
    if (!qIdxOk_(qid)) return;
    var r = ans[qid]; if (!r || typeof r !== 'object') return;
    var rec = { a: null, b: null, hearts: { a: 0, b: 0 }, comments: [] };
    ['a', 'b'].forEach(function (w) {
      var x = r[w]; if (!x || typeof x !== 'object') return;
      var t = str_(x.text).trim().slice(0, 300); if (!t) return;
      rec[w] = { text: t, at: isoOr_(x.at), open: x.open ? 1 : 0 };
    });
    if (r.hearts && typeof r.hearts === 'object') rec.hearts = { a: r.hearts.a ? 1 : 0, b: r.hearts.b ? 1 : 0 };
    var cms = Array.isArray(r.comments) ? r.comments : [];
    for (var i = 0; i < cms.length && rec.comments.length < 30; i++) {
      var c = cms[i]; if (!c || typeof c !== 'object') continue;
      var ct = str_(c.text).trim().slice(0, 300); if (!ct) continue;
      rec.comments.push({ id: cleanId_(c.id, 'qc'), by: c.by === 'b' ? 'b' : 'a', text: ct, at: isoOr_(c.at) });
    }
    if (rec.a || rec.b) out.answers[qid] = rec;
  });
  var sk = src.skips && typeof src.skips === 'object' ? src.skips : {};
  Object.keys(sk).filter(isYmd_).sort().slice(-60).forEach(function (d) {
    var arr = Array.isArray(sk[d]) ? sk[d] : [], list = [];
    arr.forEach(function (q) { if (typeof q === 'string' && qIdxOk_(q) && list.indexOf(q) < 0 && list.length < 30) list.push(q); });
    if (list.length) out.skips[d] = list;
  });
  return out;
}
function normalizeMoodState_(raw) {
  var src = raw && typeof raw === 'object' ? raw : {};
  var out = { days: {} };
  var d = src.days && typeof src.days === 'object' ? src.days : {};
  Object.keys(d).filter(isYmd_).sort().slice(-120).forEach(function (k) {
    var v = d[k]; if (!v || typeof v !== 'object') return;
    var day = { a: null, b: null, h: { a: 0, b: 0 } };
    ['a', 'b'].forEach(function (w) {
      var x = v[w]; if (!x || typeof x !== 'object') return;
      var e = cleanIcon_(x.e, '😊');
      if (MOOD_EMOJIS_.indexOf(e) < 0) e = '😊';
      day[w] = { e: e, t: str_(x.t).replace(/\s+/g, ' ').trim().slice(0, 40), at: isoOr_(x.at) };
    });
    if (v.h && typeof v.h === 'object') day.h = { a: v.h.a ? 1 : 0, b: v.h.b ? 1 : 0 };
    if (day.a || day.b || day.h.a || day.h.b) out.days[k] = day;
  });
  return out;
}
function normalizeRegionRec_(raw) {
  if (!raw || typeof raw !== 'object') return null;
  var entries = [], es = Array.isArray(raw.entries) ? raw.entries : [];
  for (var i = 0; i < es.length && entries.length < LIM_.entries; i++) {
    var e = es[i]; if (!e || typeof e !== 'object') continue;
    var memo = str_(e.memo).slice(0, LIM_.memo), title = cleanTitle_(e.title), photos = cleanPhotos_(e.photos, LIM_.entryPhotos);
    if (!title && !memo && !photos.length) continue;
    entries.push({ id: cleanId_(e.id, 'en'), date: isYmd_(str_(e.date)) ? str_(e.date) : '', title: title, memo: memo, photos: photos, at: isoOr_(e.at) });
  }
  var rec = { vis: raw.vis ? 1 : 0, photo: cleanPhoto_(raw.photo), adj: cleanAdj_(raw.adj), entries: entries };
  if (!rec.vis && !rec.photo && !rec.entries.length) return null;
  return rec;
}
function normalizeRegionMap_(raw, keyRe) {
  var out = {};
  if (!raw || typeof raw !== 'object') return out;
  var keys = Object.keys(raw);
  for (var i = 0; i < keys.length && Object.keys(out).length < LIM_.regions; i++) {
    if (!keyRe.test(keys[i])) continue;
    var r = normalizeRegionRec_(raw[keys[i]]);
    if (r) out[keys[i]] = r;
  }
  return out;
}

function normalizeState_(raw) {
  var src = raw && typeof raw === 'object' ? raw : {};
  var out = {
    rev: Math.max(0, Math.floor(Number(src.rev) || 0)),
    settings: { appName: APP_NAME, theme: 'glass', names: { a: '파트너 A', b: '파트너 B' }, icons: { a: '💗', b: '💙' }, annivDate: '' },
    bg: { photo: null, adj: { x: 50, y: 50, z: 1 } }, blocks: normalizeBlocks_(null),
    cats: { culture: cloneCats_(DEFAULT_CATS_.culture), food: cloneCats_(DEFAULT_CATS_.food), ledger: cloneCats_(DEFAULT_CATS_.ledger) },
    ddays: [], events: [], habit: {}, culture: [], food: [], album: { photos: [], albums: [], feature: null },
    ledger: { groups: [] }, diary: [], bucket: [], custom: [], krmap: {}, worldmap: {}, updated_at: '',
    features: {}, pet: { days: {}, log: [], lv: 0 }, questions: { answers: {}, skips: {} }, mood: { days: {} }, anniv: { bdayA: '', bdayB: '', base: 'one' }
  };
  var s = src.settings && typeof src.settings === 'object' ? src.settings : {};
  var names = s.names && typeof s.names === 'object' ? s.names : {};
  var icons = s.icons && typeof s.icons === 'object' ? s.icons : {};
  out.settings.appName = str_(s.appName).trim().slice(0, 20) || APP_NAME;
  out.settings.theme = THEME_IDS_.indexOf(str_(s.theme)) >= 0 ? str_(s.theme) : 'glass';
  out.settings.names = { a: str_(names.a).trim().slice(0, 12) || '파트너 A', b: str_(names.b).trim().slice(0, 12) || '파트너 B' };
  out.settings.icons = { a: cleanIcon_(icons.a, '💗'), b: cleanIcon_(icons.b, '💙') };
  out.settings.annivDate = isYmd_(str_(s.annivDate)) ? str_(s.annivDate) : '';
  var bg = src.bg && typeof src.bg === 'object' ? src.bg : {};
  out.bg = { photo: cleanPhoto_(bg.photo), adj: cleanAdj_(bg.adj) };
  out.blocks = normalizeBlocks_(src.blocks);
  out.features = normalizeFeatures_(src.features, out.blocks);

  /* 카테고리 (없으면 기본값, 빈 배열이면 빈 그대로 — 0개도 허용) */
  var cs0 = src.cats && typeof src.cats === 'object' ? src.cats : {};
  out.cats = {};
  for (var ck = 0; ck < CAT_KINDS_.length; ck++) out.cats[CAT_KINDS_[ck]] = normalizeCatList_(cs0[CAT_KINDS_[ck]], DEFAULT_CATS_[CAT_KINDS_[ck]]);

  var dd = Array.isArray(src.ddays) ? src.ddays : [];
  for (var i = 0; i < dd.length && out.ddays.length < LIM_.ddays; i++) {
    var d = dd[i]; if (!d || typeof d !== 'object' || !isYmd_(str_(d.date))) continue;
    out.ddays.push({ id: cleanId_(d.id, 'dd'), title: cleanTitle_(d.title) || '기념일', date: str_(d.date), icon: cleanIcon_(d.icon, '📌'), repeat: d.repeat === 'yearly' ? 'yearly' : 'none' });
  }
  var ev = Array.isArray(src.events) ? src.events : [];
  for (var j = 0; j < ev.length && out.events.length < LIM_.events; j++) {
    var e = ev[j]; if (!e || typeof e !== 'object' || !isYmd_(str_(e.date))) continue;
    var et = cleanTitle_(e.title); if (!et) continue;
    out.events.push({ id: cleanId_(e.id, 'ev'), date: str_(e.date), title: et, who: (e.who === 'a' || e.who === 'b' || e.who === 'both') ? e.who : 'both', memo: str_(e.memo).slice(0, LIM_.memo), photo: cleanPhoto_(e.photo), at: isoOr_(e.at) });
  }
  var hb = src.habit && typeof src.habit === 'object' ? src.habit : {};
  Object.keys(hb).filter(isYmd_).sort().slice(-400).forEach(function (k) {
    var v = hb[k]; if (!v || typeof v !== 'object') return;
    var cell = { a: v.a ? 1 : 0, b: v.b ? 1 : 0 };
    if (cell.a || cell.b) out.habit[k] = cell;
  });
  var cu = Array.isArray(src.culture) ? src.culture : [];
  for (var c = 0; c < cu.length && out.culture.length < LIM_.culture; c++) {
    var x = cu[c]; if (!x || typeof x !== 'object') continue;
    var ct = cleanTitle_(x.title); if (!ct) continue;
    /* cats 에 있으면 통과, 목록에 없는 id(삭제된 카테고리 등)는 버리지 않고 '미분류'(빈 문자열)로 보존 */
    var ccat = str_(x.cat); if (ccat && !hasCat_(out.cats, 'culture', ccat)) ccat = '';
    out.culture.push({ id: cleanId_(x.id, 'cu'), cat: ccat, title: ct, date: isYmd_(str_(x.date)) ? str_(x.date) : '', rating: Math.round(clampInt_(x.rating, 0, 5, 0) * 2) / 2, review: str_(x.review).slice(0, LIM_.memo), photo: cleanPhoto_(x.photo), at: isoOr_(x.at) });
  }
  var fo = Array.isArray(src.food) ? src.food : [];
  for (var f = 0; f < fo.length && out.food.length < LIM_.food; f++) {
    var y = fo[f]; if (!y || typeof y !== 'object') continue;
    var fn = cleanTitle_(y.name); if (!fn) continue;
    var fcat = str_(y.cat); if (fcat && !hasCat_(out.cats, 'food', fcat)) fcat = '';
    var tags = [];
    (Array.isArray(y.tags) ? y.tags : []).forEach(function (t) {
      var tt = str_(t).replace(/\s+/g, ' ').trim().slice(0, 14);
      if (tt && tags.indexOf(tt) < 0 && tags.length < 8) tags.push(tt);
    });
    out.food.push({ id: cleanId_(y.id, 'fo'), cat: fcat, name: fn, area: str_(y.area).replace(/\s+/g, ' ').trim().slice(0, 30), date: isYmd_(str_(y.date)) ? str_(y.date) : '', rating: Math.round(clampInt_(y.rating, 0, 5, 0) * 2) / 2, memo: str_(y.memo).slice(0, LIM_.memo), link: safeHttps_(y.link), tags: tags, photo: cleanPhoto_(y.photo), at: isoOr_(y.at) });
  }
  var al = src.album && typeof src.album === 'object' ? src.album : {};
  var aps = Array.isArray(al.photos) ? al.photos : [];
  for (var ap = 0; ap < aps.length && out.album.photos.length < LIM_.albumPhotos; ap++) {
    var p0 = aps[ap]; if (!p0 || typeof p0 !== 'object') continue;
    var ph = cleanPhoto_(p0.photo); if (!ph) continue;
    out.album.photos.push({ id: cleanId_(p0.id, 'ap'), who: p0.who === 'b' ? 'b' : 'a', date: isYmd_(str_(p0.date)) ? str_(p0.date) : todayKst_(), memo: str_(p0.memo).slice(0, 120), photo: ph, at: isoOr_(p0.at) });
  }
  var abs = Array.isArray(al.albums) ? al.albums : [];
  for (var ab = 0; ab < abs.length && out.album.albums.length < LIM_.albums; ab++) {
    var a0 = abs[ab]; if (!a0 || typeof a0 !== 'object') continue;
    var an = str_(a0.name).replace(/\s+/g, ' ').trim().slice(0, 20); if (!an) continue;
    out.album.albums.push({ id: cleanId_(a0.id, 'al'), name: an, photos: cleanPhotos_(a0.photos, LIM_.albumPhotosMax), at: isoOr_(a0.at) });
  }
  out.album.feature = cleanPhoto_(al.feature);
  var lg = src.ledger && typeof src.ledger === 'object' ? src.ledger : {};
  var gs = Array.isArray(lg.groups) ? lg.groups : [];
  for (var g = 0; g < gs.length && out.ledger.groups.length < LIM_.ledgerGroups; g++) {
    var gr = gs[g]; if (!gr || typeof gr !== 'object') continue;
    var gt = cleanTitle_(gr.title); if (!gt) continue;
    var items = [], its = Array.isArray(gr.items) ? gr.items : [];
    for (var it = 0; it < its.length && items.length < LIM_.ledgerItems; it++) {
      var i0 = its[it]; if (!i0 || typeof i0 !== 'object') continue;
      var amt = clampInt_(i0.amount, 0, 100000000, 0); if (amt <= 0) continue;
      var catId = str_(i0.cat); if (catId && !hasCat_(out.cats, 'ledger', catId)) catId = ''; /* 미분류 보존(기타로 뭉개지 않음) */
      items.push({ id: cleanId_(i0.id, 'it'), title: cleanTitle_(i0.title) || '지출', amount: amt, payer: (i0.payer === 'b' || i0.payer === 'both') ? i0.payer : 'a', cat: catId, date: isYmd_(str_(i0.date)) ? str_(i0.date) : todayKst_(), memo: str_(i0.memo).slice(0, 200), at: isoOr_(i0.at) });
    }
    out.ledger.groups.push({ id: cleanId_(gr.id, 'lg'), title: gt, date: isYmd_(str_(gr.date)) ? str_(gr.date) : todayKst_(), items: items, at: isoOr_(gr.at) });
  }
  var dy = Array.isArray(src.diary) ? src.diary : [];
  for (var k = 0; k < dy.length && out.diary.length < LIM_.diary; k++) {
    var d0 = dy[k]; if (!d0 || typeof d0 !== 'object') continue;
    var body = str_(d0.body).slice(0, LIM_.body), dtitle = cleanTitle_(d0.title);
    if (!body && !dtitle) continue;
    var comments = [], cms = Array.isArray(d0.comments) ? d0.comments : [];
    for (var cm = 0; cm < cms.length && comments.length < LIM_.comments; cm++) {
      var c0 = cms[cm]; if (!c0 || typeof c0 !== 'object') continue;
      var ctext = str_(c0.text).trim().slice(0, 300); if (!ctext) continue;
      comments.push({ id: cleanId_(c0.id, 'cm'), by: c0.by === 'b' ? 'b' : 'a', text: ctext, at: isoOr_(c0.at) });
    }
    out.diary.push({ id: cleanId_(d0.id, 'di'), date: isYmd_(str_(d0.date)) ? str_(d0.date) : todayKst_(), author: d0.author === 'b' ? 'b' : 'a', title: dtitle, body: body, mood: cleanIcon_(d0.mood, '😊'), comments: comments, at: isoOr_(d0.at) });
  }
  var bk = Array.isArray(src.bucket) ? src.bucket : [];
  for (var b2 = 0; b2 < bk.length && out.bucket.length < LIM_.bucket; b2++) {
    var q = bk[b2]; if (!q || typeof q !== 'object') continue;
    var qt = str_(q.text).replace(/\s+/g, ' ').trim().slice(0, 80); if (!qt) continue;
    out.bucket.push({ id: cleanId_(q.id, 'bk'), text: qt, done: q.done ? 1 : 0, at: isoOr_(q.at) });
  }
  var ctm = Array.isArray(src.custom) ? src.custom : [];
  for (var cc = 0; cc < ctm.length && out.custom.length < LIM_.custom; cc++) {
    var w = ctm[cc]; if (!w || typeof w !== 'object') continue;
    var wt = cleanTitle_(w.title), wb = str_(w.body).slice(0, 2000);
    if (!wt && !wb) continue;
    out.custom.push({ id: cleanId_(w.id, 'ct'), title: wt || '메모', body: wb, at: isoOr_(w.at) });
  }
  out.krmap = normalizeRegionMap_(src.krmap, /^\d{5}$/);
  out.worldmap = normalizeRegionMap_(src.worldmap, /^(?:\d{1,3}|n\d{1,2})$/);
  /* v1.1.0 모듈 상태 (없는 v1.0.x 데이터도 그대로 호환) */
  out.pet = normalizePet_(src.pet);
  out.questions = normalizeQuestions_(src.questions);
  out.mood = normalizeMoodState_(src.mood);
  var an0 = src.anniv && typeof src.anniv === 'object' ? src.anniv : {};
  out.anniv = {
    bdayA: isYmd_(str_(an0.bdayA)) ? str_(an0.bdayA) : '',
    bdayB: isYmd_(str_(an0.bdayB)) ? str_(an0.bdayB) : '',
    base: an0.base === 'zero' ? 'zero' : 'one'
  };
  out.updated_at = str_(src.updated_at);
  return out;
}
