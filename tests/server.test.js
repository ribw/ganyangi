/* 가냥이 키우기 · apps_script.gs 서버 로직 테스트 (QuickJS · Google 서비스 목킹) */
var results = [];
function t(name, fn) {
  try { fn(); results.push({ name: name, ok: true }); }
  catch (e) { results.push({ name: name, ok: false, err: String(e && e.message ? (e.message + ' · ' + String(e.stack || '').split('\n').slice(0, 2).join(' ')) : e) }); }
}
function eq(a, b, msg) { if (a !== b) throw new Error((msg || '') + ' · expected ' + JSON.stringify(b) + ' got ' + JSON.stringify(a)); }
function yes(v, msg) { if (!v) throw new Error(msg || 'expected truthy'); }

/* ---------- Google Apps Script 서비스 목 ---------- */
var STORE = {}, LOGS = [];
var DRIVE = { folders: {}, files: {}, seq: 1 };
var PropertiesService = {
  getScriptProperties: function () {
    return {
      getProperty: function (k) { return Object.prototype.hasOwnProperty.call(STORE, k) ? STORE[k] : null; },
      setProperty: function (k, v) { STORE[k] = String(v); },
      deleteProperty: function (k) { delete STORE[k]; },
      getProperties: function () { var o = {}; Object.keys(STORE).forEach(function (k) { o[k] = STORE[k]; }); return o; },
      setProperties: function (obj) { Object.keys(obj).forEach(function (k) { STORE[k] = String(obj[k]); }); }
    };
  }
};
var LockService = { getScriptLock: function () { return { waitLock: function () { return true; }, releaseLock: function () {} }; } };
var ContentService = { MimeType: { JSON: 'json' }, createTextOutput: function (s) { return { text: s, mime: '', setMimeType: function (m) { this.mime = m; return this; } }; } };
var Logger = { log: function (m) { LOGS.push(m); } };
var Utilities = {
  formatDate: function (d, tz, fmt) {
    var x = new Date(d.getTime() + 9 * 3600 * 1000);
    function p(n) { return n < 10 ? '0' + n : '' + n; }
    var y = x.getUTCFullYear(), mo = p(x.getUTCMonth() + 1), da = p(x.getUTCDate()), h = p(x.getUTCHours()), mi = p(x.getUTCMinutes()), se = p(x.getUTCSeconds());
    if (fmt === 'yyyy-MM-dd') return y + '-' + mo + '-' + da;
    if (fmt === 'yyyyMMdd_HHmmss') return '' + y + mo + da + '_' + h + mi + se;
    return y + '-' + mo + '-' + da;
  },
  base64Decode: function (s) {
    var B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
    var clean = String(s).replace(/[^A-Za-z0-9+\/=]/g, '');
    var out = [];
    for (var i = 0; i < clean.length; i += 4) {
      var a = B64.indexOf(clean.charAt(i)), b = B64.indexOf(clean.charAt(i + 1));
      var c = clean.charAt(i + 2) === '=' ? -1 : B64.indexOf(clean.charAt(i + 2));
      var d = clean.charAt(i + 3) === '=' ? -1 : B64.indexOf(clean.charAt(i + 3));
      if (a < 0 || b < 0) throw new Error('bad base64');
      var n = (a << 18) | (b << 12) | ((c < 0 ? 0 : c) << 6) | (d < 0 ? 0 : d);
      out.push((n >> 16) & 255);
      if (c >= 0) out.push((n >> 8) & 255);
      if (d >= 0) out.push(n & 255);
    }
    return out;
  },
  newBlob: function (bytes, mime, name) { return { bytes: bytes, mime: mime, name: name }; },
  getUuid: function () { return 'uuid-xxxx-xxxx-xxxx'; }
};
function b64encode(bytes) {
  var B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
  var s = '';
  for (var i = 0; i < bytes.length; i += 3) {
    var a = bytes[i], b = i + 1 < bytes.length ? bytes[i + 1] : 0, c = i + 2 < bytes.length ? bytes[i + 2] : 0;
    var n = (a << 16) | (b << 8) | c;
    s += B64.charAt((n >> 18) & 63) + B64.charAt((n >> 12) & 63);
    s += i + 1 < bytes.length ? B64.charAt((n >> 6) & 63) : '=';
    s += i + 2 < bytes.length ? B64.charAt(n & 63) : '=';
  }
  return s;
}
function iter(arr) { var i = 0; return { hasNext: function () { return i < arr.length; }, next: function () { return arr[i++]; } }; }
function mkFolder(id) {
  return {
    getId: function () { return id; }, getName: function () { return DRIVE.folders[id].name; },
    createFile: function (blob) {
      var fid = 'file' + '0000000000' + (DRIVE.seq++);
      DRIVE.files[fid] = { id: fid, name: blob.name, bytes: blob.bytes, mime: blob.mime, sharing: null, trashed: false, parents: [id] };
      DRIVE.folders[id].files.push(fid);
      return mkFile(fid);
    }
  };
}
function mkFile(id) {
  return {
    getId: function () { return id; }, getName: function () { return DRIVE.files[id].name; },
    setSharing: function (a, p) { DRIVE.files[id].sharing = [a, p]; return this; },
    getParents: function () { return iter(DRIVE.files[id].parents.map(function (fid) { return DRIVE.folders[fid] ? mkFolder(fid) : { getId: function () { return fid; } }; })); },
    setTrashed: function (t) { DRIVE.files[id].trashed = !!t; return this; }
  };
}
var DriveApp = {
  Access: { ANYONE_WITH_LINK: 'anyone_with_link' }, Permission: { VIEW: 'view' },
  getFolderById: function (id) { if (!DRIVE.folders[id]) throw new Error('not found'); return mkFolder(id); },
  getFoldersByName: function (name) {
    var arr = [];
    Object.keys(DRIVE.folders).forEach(function (k) { if (DRIVE.folders[k].name === name) arr.push(mkFolder(k)); });
    return iter(arr);
  },
  createFolder: function (name) { var id = 'folder' + (DRIVE.seq++); DRIVE.folders[id] = { id: id, name: name, files: [] }; return mkFolder(id); },
  getFileById: function (id) { if (!DRIVE.files[id]) throw new Error('not found'); return mkFile(id); }
};

//__GS_HERE__

/* ---------- 호출 도우미 ---------- */
function post(payload, query) {
  var e = { postData: { contents: typeof payload === 'string' ? payload : JSON.stringify(payload) } };
  if (query) e.parameter = query;
  var res = doPost(e);
  return JSON.parse(res.text);
}
var ADMIN = '', TOKEN = '', PIN = '2468';

/* ========================================================================== */
t('doGet: 서비스 안내문만 반환한다 (상태·PIN·토큰 없음)', function () {
  var r = JSON.parse(doGet({ parameter: { action: 'get_state', pin: '1234' } }).text);
  eq(r.ok, true);
  eq(r.api, 'post');
  eq(r.pin_set, undefined);
  eq(r.state, undefined);
  eq(r.sessionToken, undefined);
  yes(r.message.indexOf('POST') >= 0);
});
t('doPost: 본문 없음·깨진 JSON·배열은 거부한다 (URL 파라미터 폴백 없음)', function () {
  eq(JSON.parse(doPost({}).text).error, 'bad_request');
  eq(post('{oops').error, 'bad_json');
  eq(post([1, 2, 3]).error, 'bad_request');
  eq(post('null').error, 'bad_request');
  /* e.parameter.data 로는 인증할 수 없다 */
  var res = JSON.parse(doPost({ parameter: { data: JSON.stringify({ action: 'auth', pin: PIN }) } }).text);
  eq(res.error, 'bad_request');
});
t('관리자 코드(ADMIN_CODE)가 없으면 fail-closed: 첫 PIN·상태 접근 불가', function () {
  var a = post({ action: 'auth' });
  eq(a.ok, true); eq(a.pin_set, false); eq(a.setup_required, true); eq(a.setup_key_set, false);
  eq(post({ action: 'set_pin', new_pin: '1234' }).error, 'setup_key_not_configured');
  eq(post({ action: 'set_pin', new_pin: '1234', setup_key: '' }).error, 'setup_key_not_configured');
  eq(post({ action: 'save_state', state: {} }).error, 'setup_key_not_configured');
  eq(post({ action: 'upload_photo', data: 'AAAA' }).error, 'setup_key_not_configured');
  var gs0 = post({ action: 'get_state' });
  eq(gs0.ok, true); eq(gs0.setup_required, true);
});
t('첫 PIN 설정: 관리자 코드가 맞을 때만 · 잘못된 PIN 거부 · 기기 토큰 발급', function () {
  ADMIN = 'ABCD2345WXYZ';
  STORE['ADMIN_CODE'] = ADMIN;
  var a = post({ action: 'auth' });
  eq(a.pin_set, false); eq(a.setup_key_set, true);
  eq(post({ action: 'set_pin', new_pin: PIN, setup_key: 'WRONGCODE123' }).error, 'bad_setup_key');
  eq(post({ action: 'set_pin', new_pin: '12', setup_key: ADMIN }).error, 'bad_pin');
  eq(post({ action: 'set_pin', new_pin: 'abcd', setup_key: ADMIN }).error, 'bad_pin');
  /* 관리자 코드는 소문자·공백이 섞여도 대문자로 정규화 */
  var r = post({ action: 'set_pin', new_pin: PIN, setup_key: ' abcd2345wxyz ', issue_token: 1 });
  eq(r.ok, true); eq(r.pin_set, true); yes(!!r.sessionToken);
  TOKEN = r.sessionToken;
  eq(STORE['unifl_pin_v1'], PIN);
});
t('인증: PIN·토큰 없으면 pin_required · 잘못된 토큰은 stale_token', function () {
  var r = post({ action: 'get_state' });
  eq(r.error, 'pin_required'); eq(r.pin_set, true);
  var r2 = post({ action: 'get_state', token: 'not-a-real-token' });
  eq(r2.error, 'pin_required'); eq(r2.stale_token, true);
  var r3 = post({ action: 'get_state', token: TOKEN });
  eq(r3.ok, true); eq(r3.rev, 0);
  eq(r3.state.blocks.length, 12);
  eq(r3.state.settings.appName, '가냥이 키우기');
  eq(r3.state.settings.names.a, '파트너 A');
});
t('save_state: 정규화 저장 · rev 증가 · baseRev 충돌 감지', function () {
  var bad = post({ action: 'save_state', token: TOKEN, state: { settings: { theme: 'evil', names: { a: '  ' } }, blocks: [{ id: 'krmap' }, { id: 'nope' }], krmap: { '37330': { vis: 1, photo: { id: 'photo_1234', url: 'javascript:1' } } } } });
  eq(bad.ok, true); eq(bad.rev, 1);
  eq(bad.state.settings.theme, 'glass');
  eq(bad.state.settings.names.a, '파트너 A');
  eq(bad.state.blocks.length, 12);
  eq(bad.state.krmap['37330'].photo.url, '');
  /* 오래된 baseRev → conflict (다른 기기가 최신을 덮지 못한다) */
  var c = post({ action: 'save_state', token: TOKEN, baseRev: 0, state: { settings: { annivDate: '2026-01-01' } } });
  eq(c.error, 'conflict'); eq(c.rev, 1); yes(!!c.state);
  var nextState = c.state; nextState.settings.annivDate = '2026-01-01';
  var ok = post({ action: 'save_state', token: TOKEN, baseRev: 1, state: nextState });
  eq(ok.ok, true); eq(ok.rev, 2);
  eq(ok.state.settings.annivDate, '2026-01-01');
  /* PIN 이 응답에 절대 포함되지 않는다 */
  yes(JSON.stringify(ok).indexOf(PIN) < 0);
  eq(post({ action: 'delete_everything', token: TOKEN }).error, 'unknown_action');
});
t('save_state: 크기 안전선(too_large) 초과 거부', function () {
  var diary = [];
  for (var i = 0; i < 500; i++) diary.push({ date: '2026-12-01', title: 'd' + i, body: new Array(4001).join('가') });
  var r = post({ action: 'save_state', token: TOKEN, state: { diary: diary } });
  eq(r.error, 'too_large');
  yes(r.bytes > r.limit);
});
t('사진 업로드: 전용 Drive 폴더(DRIVE_FOLDER_ID)에 저장 · 안전 메타데이터만 반환', function () {
  var f = DriveApp.createFolder('My UNIFL Folder');
  STORE['DRIVE_FOLDER_ID'] = f.getId();
  var bytes = [0xFF, 0xD8, 0xFF, 0xE0];
  for (var i = 0; i < 200; i++) bytes.push(i % 251);
  var r = post({ action: 'upload_photo', token: TOKEN, data: b64encode(bytes), name: 'pic.jpg', w: 1280, h: 960 });
  eq(r.ok, true);
  yes(r.photo.url.indexOf('https://drive.google.com/thumbnail?id=') === 0);
  yes(r.photo.viewUrl.indexOf('https://drive.google.com/uc?export=view&id=') === 0);
  eq(r.photo.w, 1280); eq(r.photo.h, 960); eq(r.photo.bytes, bytes.length);
  eq(r.photo.name, 'pic.jpg');
  yes(JSON.stringify(r).indexOf(b64encode(bytes).slice(0, 40)) < 0, '원본 base64 를 되돌려 주지 않는다');
  var fid = r.photo.id;
  var stored = DRIVE.files[fid];
  yes(!!stored);
  eq(stored.parents[0], STORE['DRIVE_FOLDER_ID'], '지정한 전용 폴더에 저장');
  yes(stored.name.indexOf('unifl_') === 0, '파일 이름 접두사');
  eq(stored.sharing[0], 'anyone_with_link'); eq(stored.sharing[1], 'view');
  /* data URL 접두사가 붙어도 처리 */
  var r2 = post({ action: 'upload_photo', token: TOKEN, data: 'data:image/jpeg;base64,' + b64encode(bytes), name: 'x.jpg' });
  eq(r2.ok, true);
});
t('사진 업로드: 잘못된 데이터·이미지 아님·너무 큼·인증 없음 거부', function () {
  eq(post({ action: 'upload_photo', data: 'AAAA' }).error, 'pin_required');
  eq(post({ action: 'upload_photo', token: TOKEN, data: '' }).error, 'bad_photo');
  eq(post({ action: 'upload_photo', token: TOKEN, data: '!!!!' }).error, 'bad_photo');
  var txt = [];
  for (var i = 0; i < 200; i++) txt.push(65 + (i % 26));
  eq(post({ action: 'upload_photo', token: TOKEN, data: b64encode(txt) }).error, 'bad_photo_type');
  eq(post({ action: 'upload_photo', token: TOKEN, data: b64encode([0xFF, 0xD8, 0xFF]) }).error, 'bad_photo');
  var huge = new Array(2100001).join('A');
  eq(post({ action: 'upload_photo', token: TOKEN, data: huge }).error, 'photo_too_large');
});
t('사진 삭제: 우리 폴더의 unifl_ 파일만 · 남의 파일 거부', function () {
  var bytes = [0xFF, 0xD8, 0xFF, 0xE0];
  for (var i = 0; i < 150; i++) bytes.push(i % 250);
  var up = post({ action: 'upload_photo', token: TOKEN, data: b64encode(bytes) });
  var fid = up.photo.id;
  eq(post({ action: 'delete_photo', data: 'x' }).error, 'pin_required');
  eq(post({ action: 'delete_photo', token: TOKEN, fileId: 'bad' }).error, 'bad_request');
  eq(post({ action: 'delete_photo', token: TOKEN, fileId: 'file99999999' }).error, 'not_found');
  DRIVE.folders['otherfolder1'] = { id: 'otherfolder1', name: 'Other', files: [] };
  DRIVE.files['foreignfile123'] = { id: 'foreignfile123', name: 'photo.jpg', parents: ['otherfolder1'], trashed: false };
  eq(post({ action: 'delete_photo', token: TOKEN, fileId: 'foreignfile123' }).error, 'forbidden');
  DRIVE.files['foreignunifl12'] = { id: 'foreignunifl12', name: 'unifl_copy.jpg', parents: ['otherfolder1'], trashed: false };
  eq(post({ action: 'delete_photo', token: TOKEN, fileId: 'foreignunifl12' }).error, 'forbidden');
  var ok = post({ action: 'delete_photo', token: TOKEN, fileId: fid });
  eq(ok.ok, true);
  eq(DRIVE.files[fid].trashed, true);
});
t('PIN 5회 실패 → 5분 잠금(429 pin_locked) · 잠금 중엔 올바른 PIN·토큰도 막힘', function () {
  for (var i = 0; i < 4; i++) {
    var r = post({ action: 'get_state', pin: '0000' });
    eq(r.error, 'pin_required');
    eq(r.remaining, 4 - i);
  }
  var r5 = post({ action: 'get_state', pin: '0000' });
  eq(r5.error, 'pin_locked'); eq(r5.status, 429);
  yes(r5.retry_after > 0 && r5.retry_after <= 300);
  eq(post({ action: 'get_state', pin: PIN }).error, 'pin_locked', '잠금 중 올바른 PIN 도 막힘');
  eq(post({ action: 'get_state', token: TOKEN }).error, 'pin_locked', '잠금 중 토큰도 막힘');
  resetPinLock();
  var ok = post({ action: 'get_state', token: TOKEN });
  eq(ok.ok, true);
});
t('PIN 변경: 토큰 모두 무효화 · 새 PIN 으로 토큰 재발급', function () {
  var r = post({ action: 'set_pin', token: TOKEN, new_pin: '1357', issue_token: 1 });
  eq(r.ok, true); yes(!!r.sessionToken);
  var old = post({ action: 'get_state', token: TOKEN });
  eq(old.error, 'pin_required'); eq(old.stale_token, true);
  var nw = r.sessionToken;
  eq(post({ action: 'get_state', token: nw }).ok, true);
  eq(post({ action: 'get_state', pin: '1357', issue_token: 1 }).ok, true);
  eq(post({ action: 'get_state', pin: '2468' }).error, 'pin_required');
  TOKEN = nw;
});
t('PIN 해제(new_pin "") 후에는 다시 관리자 코드가 있어야 설정 가능', function () {
  var r = post({ action: 'set_pin', token: TOKEN, new_pin: '' });
  eq(r.ok, true); eq(r.pin_set, false);
  var a = post({ action: 'auth' });
  eq(a.pin_set, false); eq(a.setup_required, true);
  var gs1 = post({ action: 'get_state', token: TOKEN });
  eq(gs1.ok, true); eq(gs1.setup_required, true);
  var again = post({ action: 'set_pin', new_pin: '9999', setup_key: ADMIN, issue_token: 1 });
  eq(again.ok, true); eq(again.pin_set, true);
  TOKEN = again.sessionToken;
});
t('setupCheck·issueAdminCode 진단 도구', function () {
  var msg = setupCheck();
  yes(msg.indexOf('PIN 설정됨: 예') >= 0);
  yes(msg.indexOf('ADMIN_CODE): 설정됨') >= 0);
  var old = STORE['ADMIN_CODE'];
  var m2 = issueAdminCode();
  yes(m2.indexOf('코드: ') >= 0);
  yes(STORE['ADMIN_CODE'].length === 12 && STORE['ADMIN_CODE'] !== old);
  STORE['ADMIN_CODE'] = old;
});
