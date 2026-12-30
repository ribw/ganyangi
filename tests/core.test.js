/* 가냥이 키우기 · Core 단위 테스트 (QuickJS) */
var results = [];
function t(name, fn) {
  try { fn(); results.push({ name: name, ok: true }); }
  catch (e) { results.push({ name: name, ok: false, err: String(e && e.message ? (e.message + ' · ' + String(e.stack || '').split('\n').slice(0, 2).join(' ')) : e) }); }
}
function eq(a, b, msg) { if (a !== b) throw new Error((msg || '') + ' · expected ' + JSON.stringify(b) + ' got ' + JSON.stringify(a)); }
function yes(v, msg) { if (!v) throw new Error(msg || 'expected truthy'); }
function near(a, b, eps, msg) { if (Math.abs(a - b) > (eps === undefined ? 1e-9 : eps)) throw new Error((msg || '') + ' · expected ~' + b + ' got ' + a); }
function ph(id) { return { id: id, name: 'p.jpg', w: 800, h: 600, bytes: 1200, url: 'https://drive.google.com/thumbnail?id=' + id + '&sz=w1280', at: '2026-12-01T00:00:00.000Z' }; }
var TODAY = '2026-12-29';

/* 1. KST 날짜 경계 */
t('todayKst: UTC → KST 날짜 경계 (14:59:59Z = 23:59 KST / 15:00:00Z = 다음날 00:00)', function () {
  eq(Core.todayKst(Date.parse('2026-12-31T14:59:59.000Z')), '2026-12-31');
  eq(Core.todayKst(Date.parse('2026-12-31T15:00:00.000Z')), '2027-01-01');
  eq(Core.todayKst(Date.parse('2026-12-31T15:30:00.000Z')), '2027-01-01');
  eq(Core.todayKst(Date.parse('2026-12-29T08:00:00.000Z')), '2026-12-29');
  eq(Core.todayKst(Date.parse('2026-12-29T14:59:00.000Z')), '2026-12-29');
});
t('kstYmd: ISO 시각을 KST 날짜로, YYYY-MM-DD 는 그대로', function () {
  eq(Core.kstYmd('2027-01-01T00:30:00.000Z'), '2027-01-01');
  eq(Core.kstYmd('2026-12-31T15:30:00.000Z'), '2027-01-01');
  eq(Core.kstYmd('2026-12-31T14:59:00.000Z'), '2026-12-31');
  eq(Core.kstYmd('2026-12-29'), '2026-12-29');
  eq(Core.kstYmd('nonsense'), '');
});
t('isYmd: 윤년·존재하지 않는 날짜', function () {
  eq(Core.isYmd('2024-02-29'), true);
  eq(Core.isYmd('2025-02-29'), false);
  eq(Core.isYmd('2026-13-01'), false);
  eq(Core.isYmd('2026-1-1'), false);
  eq(Core.isYmd(20261229), false);
});
t('daysBetween · addDays · weekday', function () {
  eq(Core.daysBetween('2026-12-29', '2027-01-01'), 3);
  eq(Core.daysBetween('2027-01-01', '2026-12-29'), -3);
  eq(Core.addDays('2026-12-31', 1), '2027-01-01');
  eq(Core.addDays('2024-02-28', 1), '2024-02-29');
  eq(Core.weekday('2026-12-29'), 2 /* 화요일 */);
  eq(Core.weekday('2026-12-27'), 0 /* 일요일 */);
});

/* 2. D-day */
t('dLabel · sinceAnniv', function () {
  eq(Core.dLabel('2026-12-29', TODAY), 'D-DAY');
  eq(Core.dLabel('2027-01-01', TODAY), 'D-3');
  eq(Core.dLabel('2026-12-24', TODAY), 'D+5');
  eq(Core.sinceAnniv('2026-01-01', TODAY), 362);
  eq(Core.sinceAnniv('2027-01-01', TODAY), null);
  eq(Core.sinceAnniv('bad', TODAY), null);
});
t('nextOccurrence: 매년 반복 (생일·기념일)', function () {
  eq(Core.nextOccurrence('2025-03-01', TODAY, 'yearly'), '2027-03-01');
  eq(Core.nextOccurrence('2025-12-29', TODAY, 'yearly'), '2026-12-29');
  eq(Core.nextOccurrence('2025-01-06', TODAY, 'none'), '2025-01-06');
  eq(Core.nextOccurrence('2024-02-29', TODAY, 'yearly'), '2027-02-28');
});
t('milestoneLabel · nextMilestones: 100일 단위·주년 자동 계산', function () {
  var anniv = '2026-01-01';
  eq(Core.milestoneLabel(anniv, '2026-01-01'), '만난 날');
  eq(Core.milestoneLabel(anniv, '2026-04-11'), '100일');
  eq(Core.milestoneLabel(anniv, '2027-01-01'), '1주년');
  eq(Core.milestoneLabel(anniv, '2026-12-29'), '');
  var ms = Core.nextMilestones(anniv, TODAY, 4);
  eq(ms.length, 4);
  eq(ms[0].date, '2027-01-01');
  eq(ms[0].label, '1주년');
  ms.forEach(function (m) { yes(m.date >= TODAY, '미래만'); });
  for (var i = 1; i < ms.length; i++) yes(ms[i - 1].date <= ms[i].date, '정렬');
});

/* 3. 캘린더 행렬·주간 */
t('calMatrix: 일요일 시작 42칸, 2026-12 첫날은 화요일', function () {
  var cells = Core.calMatrix(2026, 12);
  eq(cells.length, 42);
  eq(cells[0], '');
  eq(cells[2], '2026-12-01');
  eq(cells[32], '2026-12-31');
  eq(cells[33], '');
});
t('weekDays: 2026-12-29(화) → 일~토 주간', function () {
  var w = Core.weekDays(TODAY);
  eq(w[0], '2026-12-27');
  eq(w[2], '2026-12-29');
  eq(w[6], '2027-01-02');
});

/* 4. 상태 정규화 */
t('emptyState: 중립 기본값 · 18개 블록 모두 켜짐 · 앱 이름 가냥이 키우기', function () {
  var s = Core.emptyState();
  eq(s.settings.appName, '가냥이 키우기');
  eq(s.settings.names.a, '파트너 A');
  eq(s.settings.names.b, '파트너 B');
  eq(s.settings.theme, 'glass');
  eq(s.blocks.length, 18);
  eq(s.blocks.filter(function (b) { return b.on; }).length, 18);
  eq(Core.visibleBlocks(s).length, 18);
  eq(Core.MODULE_IDS.length, 6);
  Core.MODULE_IDS.forEach(function (id) { eq(s.features[id], true, '기능 기본 켜짐 ' + id); eq(Core.featureOn(s, id), true); });
  Core.BLOCKS.forEach(function (def) { yes(s.blocks.some(function (b) { return b.id === def.id; }), '블록 ' + def.id); });
});
t('normalizeState: 깨진 입력·모르는 키·위험 URL 을 정리한다', function () {
  var s = Core.normalizeState({
    settings: { appName: '   ', theme: 'hacker', names: { a: ' 12345678901234567890 ', b: '' }, icons: { a: '💗💙💚', b: '' }, annivDate: '2026-02-30' },
    blocks: [{ id: 'unknown', on: true }, { id: 'habit', on: false }, { id: 'habit', on: true }, { id: 'krmap', on: true, title: ' 우리 지도 ' }],
    bg: { photo: { id: '../bad', url: 'javascript:alert(1)' }, adj: { x: 999, y: -5, z: 9 } },
    ddays: [{ id: 'x', title: '테스트', date: '2027-01-01', icon: '🎂🎉🔥', repeat: 'yearly' }, { title: 'no date' }],
    krmap: { '37330': { vis: 1, photo: { id: 'bad id!', name: 'x' } }, abc: { vis: 1 } }, worldmap: { '392': { vis: 1 }, 'bad!': { vis: 1 } },
    album: { photos: [{ id: 'a1', who: 'z', photo: { id: 'valid_id_1', url: 'javascript:x' } }] },
    updated_at: '2026-12-01T00:00:00Z'
  });
  eq(s.settings.theme, 'glass');
  eq(s.settings.appName, '가냥이 키우기');
  eq(s.settings.names.a.length, 12);
  eq(s.settings.names.b, '파트너 B');
  eq(s.settings.icons.a, '💗💙');
  eq(s.settings.annivDate, '');
  eq(s.blocks.length, 18, '빠진 블록은 뒤에 채움');
  eq(s.blocks[0].id, 'habit', '입력 순서 유지');
  eq(s.blocks[0].on, false);
  eq(s.blocks[0].title, '');
  var kr = Core.blockOf(s, 'krmap');
  eq(kr.title, '우리 지도');
  eq(s.bg.photo, null, 'javascript: URL · 잘못된 id 사진 제거');
  eq(s.bg.adj.x, 100); eq(s.bg.adj.y, 0); eq(s.bg.adj.z, 3);
  eq(s.ddays.length, 1);
  eq(s.ddays[0].icon, '🎂🎉');
  eq(s.krmap['37330'].photo, null);
  yes(!!s.krmap['37330'], 'vis 만 있어도 기록 유지');
  eq(s.krmap.abc, undefined);
  eq(s.worldmap['392'].vis, 1);
  eq(s.worldmap['bad!'], undefined);
  eq(s.album.photos.length, 1);
  eq(s.album.photos[0].who, 'a');
  eq(s.album.photos[0].photo.url, '', 'https 가 아닌 사진 URL 제거');
});
t('normalizeState: 사진 URL 은 https 만 남긴다', function () {
  eq(Core.cleanPhoto({ id: 'ph_1', url: 'http://example.com/a.jpg' }).url, '');
  eq(Core.cleanPhoto({ id: 'ph_1', url: 'https://drive.google.com/x' }).url, 'https://drive.google.com/x');
  eq(Core.cleanPhoto({ id: 'ab' }), null);
});
t('normalizeState: 한도 초과 배열은 잘라낸다', function () {
  var big = { bucket: [], diary: [] };
  for (var i = 0; i < 350; i++) big.bucket.push({ text: '버킷 ' + i });
  for (var j = 0; j < 620; j++) big.diary.push({ date: '2026-12-01', title: 'd' + j, body: 'x' });
  var s = Core.normalizeState(big);
  eq(s.bucket.length, Core.LIM.bucket);
  eq(s.diary.length, Core.LIM.diary);
  var hb = {};
  for (var d = 1; d <= 450; d++) { var y = '2026-' + Core.pad2(Math.min(12, Math.floor((d - 1) / 30) + 1)) + '-' + Core.pad2((d % 28) + 1); hb[y] = { a: 1 }; }
  var s2 = Core.normalizeState({ habit: hb });
  yes(Object.keys(s2.habit).length <= 400, 'habit 최근 400일만');
});

/* 5. 블록 관리 */
t('블록: 추가·숨김·이동·이름 변경', function () {
  var s = Core.emptyState();
  Core.toggleBlock(s, 'habit', false);
  eq(Core.blockOf(s, 'habit').on, false);
  eq(Core.visibleBlocks(s).length, 17);
  Core.addBlock(s, 'habit');
  eq(Core.blockOf(s, 'habit').on, true);
  eq(s.blocks[s.blocks.length - 1].id, 'habit', '추가하면 맨 아래로');
  eq(Core.moveBlock(s, 'habit', 'down'), false, '더 못 내려감');
  eq(Core.moveBlock(s, 'habit', 'up'), true);
  eq(s.blocks[s.blocks.length - 2].id, 'habit');
  eq(Core.moveBlock(s, 'krmap', 'up'), false, '첫 블록은 위로 못 감');
  eq(Core.moveBlock(s, 'krmap', 'down'), true);
  eq(s.blocks[0].id, 'culture', 'krmap 다음 블록이 맨 위로');
  eq(Core.setBlockTitle(s, 'habit', '  강화 일지  '), true);
  eq(Core.blockTitle(s, 'habit'), '강화 일지');
  Core.setBlockTitle(s, 'habit', '');
  eq(Core.blockTitle(s, 'habit'), '습관 체크', '비우면 기본 이름');
  Core.setBlockTitle(s, 'habit', '가나다라마바사아자차카타파하가나다라마바사'); /* 20자 제한 */
  eq(Core.blockOf(s, 'habit').title.length, 20);
});

/* 6. 디데이·캘린더 CRUD */
t('디데이 CRUD · upcomingDdays', function () {
  var s = Core.emptyState();
  s.settings.annivDate = '2026-01-01';
  eq(Core.addDday(s, { title: '', date: '2027-01-01' }), null);
  eq(Core.addDday(s, { title: 'x', date: '2027-02-30' }), null);
  var d1 = Core.addDday(s, { title: '생일', date: '2027-01-06', icon: '🎂', repeat: 'yearly' });
  var d2 = Core.addDday(s, { title: '여행', date: '2027-01-01', icon: '✈️' });
  yes(d1 && d2);
  eq(d1.repeat, 'yearly');
  var up = Core.upcomingDdays(s, TODAY);
  eq(up[0].date, '2027-01-01', '가까운 순');
  yes(up.some(function (x) { return x.source === 'auto' && x.title === '1주년'; }), '자동 주년 포함');
  eq(Core.upcomingDdays(s, TODAY, 2).length, 2);
  Core.updateDday(s, d2.id, { title: '제주 여행', date: '2027-02-01', repeat: 'none' });
  eq(Core.upcomingDdays(s, TODAY).filter(function (x) { return x.id === d2.id; })[0].title, '제주 여행');
  eq(Core.deleteDday(s, d2.id), true);
  eq(s.ddays.length, 1);
  eq(Core.dLabel('2027-01-06', TODAY), 'D-8');
});
t('커플 캘린더: 일정 CRUD · 필터 · 디데이/마일스톤 연동 · 최근 데이트 사진', function () {
  var s = Core.emptyState();
  s.settings.annivDate = '2026-01-01';
  Core.addDday(s, { title: '생일', date: '2027-01-06', repeat: 'yearly' });
  var e1 = Core.addEvent(s, { date: '2027-01-01', title: '새해 데이트', who: 'both', photo: ph('photo_0001') });
  var e2 = Core.addEvent(s, { date: '2026-12-20', title: 'A 혼자 약속', who: 'a' });
  var e3 = Core.addEvent(s, { date: '2026-12-25', title: 'B 모임', who: 'b' });
  eq(Core.addEvent(s, { date: 'bad', title: 'x' }), null);
  eq(Core.calendarItems(s, '2027-01-01', TODAY).length, 2, '일정 + 자동 1주년');
  eq(Core.calendarItems(s, '2027-01-06', TODAY).length, 1, '매년 반복 생일');
  var items = Core.calendarItems(s, '2027-01-01', TODAY);
  eq(Core.filterCalendar(items, 'both').length, 2);
  eq(Core.filterCalendar(items, 'a').length, 0);
  eq(Core.filterCalendar(Core.calendarItems(s, '2026-12-20', TODAY), 'a').length, 1);
  eq(Core.filterCalendar(Core.calendarItems(s, '2026-12-25', TODAY), 'b').length, 1);
  eq(Core.filterCalendar(Core.calendarItems(s, '2026-12-25', TODAY), 'both').length, 0);
  eq(Core.recentDatePhoto(s, TODAY), null, '오늘 이전 우리 사진만');
  eq(Core.recentDatePhoto(s, '2027-01-02').photo.id, 'photo_0001');
  Core.updateEvent(s, e1.id, { title: '새해 첫 데이트' });
  eq(s.events[0].title, '새해 첫 데이트');
  Core.deleteEvent(s, e2.id);
  Core.deleteEvent(s, e3.id);
  eq(s.events.length, 1);
});

/* 7. 습관 체크 */
t('습관 체크: 같은 날 둘 다 체크하면 ♥ · 주간 카운트 · 토글', function () {
  var s = Core.emptyState();
  Core.toggleHabit(s, TODAY, 'a');
  Core.toggleHabit(s, TODAY, 'b');
  var c = Core.habitCell(s, TODAY);
  eq(c.a, true); eq(c.b, true); eq(c.both, true, '같이 체크 → ♥');
  var cnt = Core.habitCounts(s, TODAY);
  eq(cnt.a, 1); eq(cnt.b, 1); eq(cnt.both, 1);
  Core.toggleHabit(s, '2026-12-27', 'a');
  cnt = Core.habitCounts(s, TODAY);
  eq(cnt.a, 2); eq(cnt.b, 1); eq(cnt.both, 1);
  Core.toggleHabit(s, '2026-12-28', 'both');
  eq(Core.habitCell(s, '2026-12-28').both, true);
  Core.toggleHabit(s, '2026-12-28', 'both');
  eq(s.habit['2026-12-28'], undefined, '같이 체크 해제 시 빈 칸 정리');
  Core.toggleHabit(s, TODAY, 'a');
  eq(Core.habitCell(s, TODAY).both, false);
  eq(Core.habitCell(s, TODAY).b, true);
  eq(Core.toggleHabit(s, 'bad', 'a'), null);
});

/* 8. 문화 기록장 */
t('문화 기록장: 카테고리·별점·삭제', function () {
  var s = Core.emptyState();
  eq(Core.addCulture(s, { cat: 'movie', title: '' }), null, '제목 없음');
  var a = Core.addCulture(s, { cat: 'movie', title: '어떤 영화', date: '2026-12-01', rating: 4.5, review: '좋았음', photo: ph('photo_c001') });
  Core.addCulture(s, { cat: 'exhibit', title: '어떤 전시', rating: 9 });
  var c = Core.addCulture(s, { cat: 'escape', title: '어떤 방탈출' });
  var unknown = Core.addCulture(s, { cat: 'nope', title: '분류 없는 기록' });
  yes(a && c && unknown);
  eq(unknown.cat, '', '없는 카테고리는 미분류로 저장');
  eq(s.culture.length, 4);
  eq(s.culture[1].rating, 5, '별점 0~5 제한');
  eq(s.culture.filter(function (x) { return x.cat === 'movie'; }).length, 1);
  Core.updateCulture(s, a.id, { review: '아주 좋았음', rating: 3, cat: 'exhibit' });
  eq(s.culture[0].rating, 3);
  eq(s.culture[0].cat, 'exhibit', '카테고리 변경');
  eq(Core.deleteCulture(s, a.id), true);
  eq(s.culture.length, 3);
});
t('커스텀 카테고리: 문화·맛집·가계부 추가·이름/이모지 변경·삭제 (기록은 미분류로)', function () {
  var s = Core.emptyState();
  eq(Core.catsOf(s, 'culture').length, 3);
  eq(Core.catsOf(s, 'food').length, 3);
  eq(Core.catsOf(s, 'ledger').length, 8);
  var c1 = Core.addCategory(s, 'culture', { name: '  팝콘 맛집 ', icon: '🍿' });
  yes(c1);
  eq(c1.name, '팝콘 맛집');
  eq(c1.icon, '🍿');
  eq(Core.catsOf(s, 'culture').length, 4);
  eq(Core.addCategory(s, 'culture', { name: '영화' }), null, '같은 이름 중복 불가');
  eq(Core.addCategory(s, 'culture', { name: '   ' }), null, '이름 필수');
  eq(Core.addCategory(s, 'nope', { name: 'x' }), null, '알 수 없는 kind');
  var rec = Core.addCulture(s, { cat: c1.id, title: '팝콘의 제왕' });
  eq(rec.cat, c1.id);
  var up = Core.updateCategory(s, 'culture', c1.id, { name: '영화관 스낵', icon: '🥤' });
  eq(up.name, '영화관 스낵');
  eq(up.icon, '🥤');
  eq(s.culture[0].cat, c1.id, '기존 기록은 그대로 연결');
  eq(Core.deleteCategory(s, 'culture', c1.id), true);
  eq(Core.catsOf(s, 'culture').length, 3);
  eq(s.culture[0].cat, '', '삭제한 카테고리의 기록은 미분류로');
  eq(Core.catOf(s, 'culture', '').name, '미분류');
  eq(Core.deleteCategory(s, 'culture', c1.id), false, '이미 지운 카테고리');
  var f1 = Core.addCategory(s, 'food', { name: '분식', icon: '🍢' });
  var fo = Core.addFood(s, { cat: f1.id, name: '김밥집' });
  eq(fo.cat, f1.id);
  eq(Core.updateFood(s, fo.id, { cat: 'western' }).cat, 'western');
  Core.deleteCategory(s, 'food', f1.id);
  eq(Core.catsOf(s, 'food').length, 3);
  var l1 = Core.addCategory(s, 'ledger', { name: '주차', icon: '🅿️' });
  var g = Core.addLedgerGroup(s, { title: '드라이브', date: '2026-12-28' });
  var it = Core.addLedgerItem(s, g.id, { title: '주차비', amount: 3000, cat: l1.id });
  eq(it.cat, l1.id);
  Core.deleteCategory(s, 'ledger', l1.id);
  eq(s.ledger.groups[0].items[0].cat, '', '가계부도 삭제 시 미분류');
  /* 기본 3개를 모두 지우면 0개 — 기본값으로 되돌아가지 않는다 */
  Core.catsOf(s, 'culture').slice().forEach(function (c) { Core.deleteCategory(s, 'culture', c.id); });
  eq(Core.catsOf(s, 'culture').length, 0);
  var norm = Core.normalizeState(JSON.parse(JSON.stringify(s)));
  eq(norm.cats.culture.length, 0, '저장·복원해도 0개 유지');
  var r0 = Core.addCulture(norm, { title: '카테고리 없이 기록', cat: 'anything' });
  eq(r0.cat, '', '카테고리가 없어도 미분류로 기록 가능');
  /* v1.0.0 상태(cats 없음)를 불러오면 기본 카테고리로 시작 */
  var legacy = Core.normalizeState({ culture: [{ cat: 'movie', title: '옛 영화' }], food: [{ cat: 'korean', name: '옛 식당' }] });
  eq(legacy.cats.culture.length, 3);
  eq(legacy.culture[0].cat, 'movie');
  eq(legacy.food[0].cat, 'korean');
  var dirty = Core.normalizeState({ cats: { culture: [{ id: 'bad id!', name: 'x' }, { id: 'ok1', name: '  ', icon: '🎬' }, { id: 'ok2', name: '전시', icon: '🖼️🖼️🖼️' }, { id: 'ok2', name: '중복' }] } });
  eq(dirty.cats.culture.length, 1);
  eq(dirty.cats.culture[0].icon, '🖼️');
  eq(dirty.culture.length, 0);
});
t('캘린더: 최근 우리 일정 (사진 유무 무관) — 홈 카드 사진 바로 달기', function () {
  var s = Core.emptyState();
  Core.addEvent(s, { date: '2026-12-20', title: '지난 데이트', who: 'both', photo: ph('photo_0002') });
  Core.addEvent(s, { date: '2026-12-28', title: '최근 우리 약속', who: 'both' });
  Core.addEvent(s, { date: '2026-12-27', title: 'A 일정', who: 'a' });
  Core.addEvent(s, { date: '2027-01-03', title: '미래 데이트', who: 'both' });
  eq(Core.latestOurEvent(s, TODAY).title, '최근 우리 약속');
  eq(Core.recentDatePhoto(s, TODAY).photo.id, 'photo_0002', '사진은 사진 있는 최근 일정에서');
  eq(Core.latestOurEvent(s, '2026-12-19'), null, '오늘 이전만');
});

/* 9. 맛집 기록장 */
t('맛집 기록장: 카테고리·태그·지도 링크·정렬', function () {
  var s = Core.emptyState();
  var a = Core.addFood(s, { cat: 'korean', name: '가게 하나', area: '동네', date: '2026-11-01', rating: 4, memo: '국물', link: 'https://map.naver.com/p/entry/place/123', tags: ['분위기', '분위기', ' 또갈집 ', ''] });
  var b = Core.addFood(s, { cat: 'cafe', name: '다른 카페', date: '2026-12-01', rating: 5, link: 'https://map.kakao.com/link/map/x' });
  var c = Core.addFood(s, { cat: 'western', name: '가나 파스타', date: '2026-10-01', rating: 3, link: 'javascript:alert(1)' });
  yes(a && b && c);
  eq(a.tags.length, 2);
  eq(a.tags[1], '또갈집');
  eq(c.link, '', '위험한 링크는 저장하지 않음');
  eq(Core.mapLinkInfo(a.link).kind, 'naver');
  eq(Core.mapLinkInfo(b.link).kind, 'kakao');
  eq(Core.mapLinkInfo('https://blog.naver.com/x').label, '위치 보기');
  eq(Core.mapLinkInfo('javascript:alert(1)').ok, false);
  var byRecent = Core.sortFood(s.food, 'recent');
  eq(byRecent[0].name, '다른 카페');
  var byRating = Core.sortFood(s.food, 'rating');
  eq(byRating[0].name, '다른 카페');
  eq(byRating[2].name, '가나 파스타');
  var byName = Core.sortFood(s.food, 'name');
  eq(byName[0].name, '가게 하나');
  eq(byName[2].name, '다른 카페');
  eq(s.food.filter(function (x) { return x.cat === 'korean'; }).length, 1);
  eq(Core.addFood(s, { cat: 'nope', name: '분류 없는 맛집' }).cat, '', '없는 카테고리는 미분류로');
  eq(Core.deleteFood(s, b.id), true);
  eq(s.food.length, 3);
});

/* 10. 공유 앨범 */
t('공유 앨범: A/B 사진·주제 앨범·홈에 띄우기·전체 모아보기', function () {
  var s = Core.emptyState();
  var p1 = Core.addAlbumPhoto(s, { who: 'a', date: '2026-12-01', photo: ph('photo_a001') });
  var p2 = Core.addAlbumPhoto(s, { who: 'b', date: '2026-12-02', photo: ph('photo_b001') });
  eq(Core.latestAlbumPhoto(s, 'a').id, p1.id);
  eq(Core.latestAlbumPhoto(s, 'b').photo.id, 'photo_b001');
  var al = Core.addAlbum(s, '여름 여행');
  yes(al);
  Core.addPhotoToAlbum(s, al.id, ph('photo_a001'));
  Core.addPhotoToAlbum(s, al.id, ph('photo_a001'));
  eq(al.photos.length, 1, '같은 사진 중복 안 함');
  Core.setAlbumFeature(s, ph('photo_b001'));
  eq(s.album.feature.id, 'photo_b001');
  Core.deleteAlbumPhoto(s, p1.id);
  eq(Core.latestAlbumPhoto(s, 'a'), null);
  /* 다른 블록 사진까지 전체 모아보기 */
  var kr = { '37330': { vis: 1, photo: ph('photo_k001'), adj: { x: 50, y: 50, z: 1 }, entries: [{ id: 'e1', date: '2026-11-20', title: '여행', memo: '', photos: [ph('photo_k002')], at: '' }] } };
  var ev = Core.addEvent(s, { date: '2026-11-10', title: '데이트', who: 'both', photo: ph('photo_e001') });
  Core.addCulture(s, { cat: 'movie', title: '영화', date: '2026-11-05', rating: 5, photo: ph('photo_c001') });
  Core.addFood(s, { cat: 'cafe', name: '카페', date: '2026-11-30', rating: 5, photo: ph('photo_f001') });
  s.krmap = Core.normalizeState({ krmap: kr }).krmap;
  s.worldmap = Core.normalizeState({ worldmap: { '392': { vis: 1, photo: ph('photo_w001'), entries: [] } } }).worldmap;
  var all = Core.allPhotos(s, { kr: { '37330': '청송군' }, world: { '392': '일본' } });
  var ids = all.map(function (x) { return x.photo.id; }).sort();
  ['photo_b001', 'photo_a001' /* 주제 앨범에만 남음 */, 'photo_k001', 'photo_k002', 'photo_e001', 'photo_c001', 'photo_f001', 'photo_w001'].forEach(function (id) {
    yes(ids.indexOf(id) >= 0, '전체 앨범에 ' + id);
  });
  var krItem = all.filter(function (x) { return x.photo.id === 'photo_k001'; })[0];
  eq(krItem.where, 'krmap');
  eq(krItem.label, '청송군');
  var wItem = all.filter(function (x) { return x.photo.id === 'photo_w001'; })[0];
  eq(wItem.label, '일본');
  eq(Core.removePhotoFromAlbum(s, al.id, 'photo_a001'), true);
  eq(al.photos.length, 0);
});

/* 11. 데이트 가계부 */
t('가계부: 데이트(그룹) → 지출 여러 건 · 결제자 · 주간/월간/연간 통계 · 정산', function () {
  var s = Core.emptyState();
  var g = Core.addLedgerGroup(s, { title: '주말 데이트', date: '2026-12-28' });
  yes(g);
  eq(Core.addLedgerGroup(s, { title: '' }), null);
  eq(Core.addLedgerItem(s, g.id, { title: '점심', amount: 0 }), null);
  var i1 = Core.addLedgerItem(s, g.id, { title: '점심', amount: 20000, payer: 'a', cat: 'food', date: '2026-12-28' });
  var i2 = Core.addLedgerItem(s, g.id, { title: '커피', amount: 6000, payer: 'a', cat: 'cafe', date: '2026-12-28' });
  var i3 = Core.addLedgerItem(s, g.id, { title: '영화', amount: 24000, payer: 'b', cat: 'culture', date: '2026-12-28' });
  var i4 = Core.addLedgerItem(s, g.id, { title: '저녁', amount: 40000, payer: 'both', cat: 'food', date: '2026-12-28' });
  Core.addLedgerItem(s, g.id, { title: '작년', amount: 99999, payer: 'a', cat: 'etc', date: '2025-05-05' });
  yes(i1 && i2 && i3 && i4);
  var m = Core.ledgerSummary(s, 'month', TODAY);
  eq(m.total, 90000);
  eq(m.perPerson, 45000);
  eq(m.byPayer.a, 26000);
  eq(m.byPayer.b, 24000);
  eq(m.byPayer.both, 40000);
  eq(m.count, 4);
  eq(m.settle.amount, 1000);
  eq(m.settle.from, 'b');
  eq(m.settle.to, 'a');
  var w = Core.ledgerSummary(s, 'week', TODAY);
  eq(w.total, 90000, '12/27~1/2 주에 모두 포함');
  var y = Core.ledgerSummary(s, 'year', TODAY);
  eq(y.total, 90000, '2025 지출은 제외');
  eq(Core.ledgerItems(s, 'year', TODAY).length, 4);
  eq(Core.deleteLedgerItem(s, g.id, i4.id), true);
  eq(Core.ledgerSummary(s, 'month', TODAY).total, 50000);
  eq(Core.deleteLedgerGroup(s, g.id), true);
  eq(s.ledger.groups.length, 0);
});

/* 12. 커플 일기장 */
t('일기장: 작성·댓글·달력 표시·삭제', function () {
  var s = Core.emptyState();
  eq(Core.addDiary(s, { title: '', body: '' }), null);
  var d1 = Core.addDiary(s, { date: '2026-12-29', author: 'a', title: '첫 일기', body: '오늘 좋았다', mood: '🥰' });
  Core.addDiary(s, { date: '2026-12-30', author: 'b', title: '둘째 날', body: '또 좋았다' });
  eq(s.diary.length, 2);
  var cm = Core.addDiaryComment(s, d1.id, { by: 'b', text: '고마워 ♥' });
  yes(cm);
  eq(s.diary[1].comments.length, 1, '최신 일기가 앞');
  eq(Core.addDiaryComment(s, d1.id, { by: 'b', text: '   ' }), null);
  var marks = Core.diaryDatesInMonth(s, 2026, 12);
  eq(marks['2026-12-29'], 1);
  eq(marks['2026-12-30'], 1);
  eq(Core.deleteDiaryComment(s, d1.id, cm.id), true);
  eq(s.diary[1].comments.length, 0);
  eq(Core.deleteDiary(s, d1.id), true);
  eq(s.diary.length, 1);
});

/* 13. 버킷리스트·자유 블록 */
t('버킷리스트: 추가·체크·달성률·삭제', function () {
  var s = Core.emptyState();
  eq(Core.addBucket(s, { text: '   ' }), null);
  var b1 = Core.addBucket(s, { text: '세계 일주' });
  Core.addBucket(s, { text: '홈트 100일' });
  var st = Core.bucketStats(s);
  eq(st.done, 0); eq(st.total, 2); eq(st.pct, 0);
  Core.toggleBucket(s, b1.id);
  st = Core.bucketStats(s);
  eq(st.done, 1); eq(st.pct, 50);
  Core.toggleBucket(s, b1.id);
  eq(Core.bucketStats(s).done, 0);
  eq(Core.deleteBucket(s, b1.id), true);
  eq(s.bucket.length, 1);
});
t('자유 블록: 추가·수정·삭제', function () {
  var s = Core.emptyState();
  eq(Core.addCustom(s, {}), null);
  var c = Core.addCustom(s, { title: '다음 데이트', body: '가고 싶은 곳' });
  Core.addCustom(s, { title: '', body: '본문만 있어도 저장' });
  eq(s.custom.length, 2);
  eq(s.custom[0].title, '다음 데이트');
  Core.updateCustom(s, c.id, { title: '바뀐 제목', body: '바뀐 내용' });
  eq(s.custom[0].title, '바뀐 제목');
  eq(Core.deleteCustom(s, c.id), true);
  eq(s.custom.length, 1);
});

/* 14. 대한민국 시·군·구 지도 */
t('한국 지도: 방문 표시 · 대표 사진 · 정복률(소수 첫째 자리)', function () {
  var s = Core.emptyState();
  var total = 251;
  eq(Core.koreaCoverage(s, total).pct, 0);
  eq(Core.toggleRegionVisited(s, 'kr', '37330').vis, 1);
  eq(Core.koreaCoverage(s, total).visited, 1);
  eq(Core.koreaCoverage(s, total).pct, 0.4);
  Core.setRegionPhoto(s, 'kr', '37020', ph('photo_kr01'), { x: 30, y: 60, z: 2 });
  eq(Core.regionRec(s, 'kr', '37020').vis, 1, '사진을 넣으면 방문');
  eq(Core.koreaCoverage(s, total).visited, 2);
  eq(Core.koreaCoverage(s, total).pct, 0.8);
  for (var i = 0; i < 9; i++) Core.toggleRegionVisited(s, 'kr', '390' + Core.pad2(10 + i));
  eq(Core.koreaCoverage(s, total).visited, 11);
  eq(Core.koreaCoverage(s, total).pct, 4.4);
  eq(Core.toggleRegionVisited(s, 'kr', '39010'), null, '방문 취소 후 빈 기록은 정리');
  eq(Core.koreaCoverage(s, total).visited, 10);
  eq(Core.toggleRegionVisited(s, 'kr', 'abcde'), null, '잘못된 코드');
  Core.clearRegionPhoto(s, 'kr', '37020');
  eq(Core.regionRec(s, 'kr', '37020'), null, '빈 기록은 정리');
});
t('한국 지도: 데이트 기록 추가·삭제 · 다른 지역/나라로 이동', function () {
  var s = Core.emptyState();
  var e1 = Core.addRegionEntry(s, 'kr', '37330', { date: '2026-11-20', title: '단풍 여행', memo: '좋았다', photos: [ph('photo_ky001')] });
  var e2 = Core.addRegionEntry(s, 'kr', '37330', { date: '2026-11-21', memo: '메모만' });
  yes(e1 && e2);
  eq(Core.addRegionEntry(s, 'kr', '37330', {}), null);
  var r = Core.regionRec(s, 'kr', '37330');
  eq(r.entries.length, 2);
  eq(r.vis, 1);
  /* 같은 지도 안에서 이동 */
  eq(Core.moveRegionEntry(s, 'kr', '37330', e1.id, 'kr', '37020'), true);
  eq(Core.regionRec(s, 'kr', '37330').entries.length, 1);
  eq(Core.regionRec(s, 'kr', '37020').entries[0].id, e1.id);
  eq(Core.regionRec(s, 'kr', '37020').vis, 1);
  /* 한국 → 세계 지도(나라)로 이동 */
  eq(Core.moveRegionEntry(s, 'kr', '37330', e2.id, 'world', '392'), true);
  eq(Core.regionRec(s, 'kr', '37330'), null, '기록이 비면 지역 정리');
  eq(Core.regionRec(s, 'world', '392').entries[0].id, e2.id);
  eq(Core.worldCount(s), 1);
  /* 지역 전체 합치기 이동 */
  Core.setRegionPhoto(s, 'kr', '37020', ph('photo_kr02'));
  eq(Core.moveRegionRecord(s, 'kr', '37020', 'kr', '37350'), true);
  eq(Core.regionRec(s, 'kr', '37020'), null);
  eq(Core.regionRec(s, 'kr', '37350').entries.length, 1);
  yes(!!Core.regionRec(s, 'kr', '37350').photo);
  eq(Core.moveRegionEntry(s, 'kr', 'x', 'y', 'kr', '37350'), false);
  eq(Core.deleteRegionEntry(s, 'kr', '37350', e1.id), true);
  eq(Core.regionRec(s, 'kr', '37350').photo.id, 'photo_kr02', '사진이 남으면 기록 유지');
});
t('세계 지도: 방문 나라 카운트 · 사진 채우기 조정 값', function () {
  var s = Core.emptyState();
  Core.setRegionPhoto(s, 'world', '392', ph('photo_jp01'), { x: 80, y: 20, z: 1.5 });
  Core.toggleRegionVisited(s, 'world', '410');
  eq(Core.worldCount(s), 2);
  eq(Core.regionRec(s, 'world', '392').adj.z, 1.5);
  eq(Core.worldCount(Core.normalizeState({ worldmap: { '392': { vis: 1 }, 'n1': { vis: 1 }, 'n2': { vis: 1 } } })), 3);
  eq(Core.keyOk('kr', '37330'), true);
  eq(Core.keyOk('kr', '3733'), false);
  eq(Core.keyOk('world', '392'), true);
  eq(Core.keyOk('world', 'n1'), true);
});
t('사진 채우기(pattern) 좌표 · 배경 사진 변환식', function () {
  eq(Core.patternId('ph', 'kr', '37330'), 'ph-kr-37330');
  eq(Core.patternId('hph', 'world', '392'), 'hph-w-392');
  var r = Core.photoAdjRect({ x: 50, y: 50, z: 1 });
  eq(r.x, 0); eq(r.y, 0); eq(r.w, 1); eq(r.h, 1);
  r = Core.photoAdjRect({ x: 50, y: 50, z: 2 });
  eq(r.x, -0.5); eq(r.y, -0.5); eq(r.w, 2); eq(r.h, 2);
  r = Core.photoAdjRect({ x: 0, y: 100, z: 2 });
  eq(r.x, 0); eq(r.y, -1);
  r = Core.photoAdjRect({ x: 100, y: 0, z: 3 });
  eq(r.x, -2); eq(r.y, 0); eq(r.w, 3); eq(r.h, 3);
  eq(Core.bgTransform({ x: 50, y: 50, z: 1 }), 'translate(0.0%,0.0%) scale(1)');
  eq(Core.bgTransform({ x: 0, y: 100, z: 2 }), 'translate(50.0%,-50.0%) scale(2)');
});

/* 15. 백업 · 보안 */
t('JSON 백업 내보내기 → 가져오기 왕복', function () {
  var s = Core.emptyState();
  Core.addDday(s, { title: '테스트', date: '2027-02-01' });
  Core.addAlbumPhoto(s, { who: 'a', date: '2026-12-01', photo: ph('photo_a001') });
  s.settings.names = { a: '하나', b: '둘' };
  var text = Core.exportBackup(s);
  var parsed = JSON.parse(text);
  eq(parsed.app, 'couple-unifl');
  eq(parsed.version, '1.1.3');
  var r = Core.parseBackup(text);
  eq(r.ok, true);
  eq(r.state.ddays.length, 1);
  eq(r.state.album.photos.length, 1);
  eq(r.state.settings.names.a, '하나');
  eq(Core.parseBackup('').error, 'empty');
  eq(Core.parseBackup('{oops').error, 'bad_json');
  eq(Core.parseBackup('[1,2]').error, 'bad_format');
  eq(Core.parseBackup(JSON.stringify(s)).ok, true, 'state 객체만 있어도 허용');
});
t('checkWebAppUrl: 공식 Apps Script 호스트(/macros/s/.../exec)만 허용', function () {
  eq(Core.checkWebAppUrl('https://script.google.com/macros/s/AKfyTEST_123/exec').ok, true);
  eq(Core.checkWebAppUrl('https://script.googleusercontent.com/macros/echo/exec').ok, true);
  eq(Core.checkWebAppUrl('  https://script.google.com/macros/s/AKfyTEST_123-abc/exec \n').url, 'https://script.google.com/macros/s/AKfyTEST_123-abc/exec');
  eq(Core.checkWebAppUrl('https://script.google.com/macros/s/A\u200BB\u200CC/exec').url, 'https://script.google.com/macros/s/ABC/exec');
  eq(Core.checkWebAppUrl('https://evil.example.com/macros/s/ABC/exec').ok, false);
  eq(Core.checkWebAppUrl('https://evil.example.com/macros/s/ABC/exec').error, 'bad_host');
  eq(Core.checkWebAppUrl('https://script.google.com.evil.com/macros/s/ABC/exec').error, 'bad_host');
  eq(Core.checkWebAppUrl('http://script.google.com/macros/s/ABC/exec').error, 'not_https');
  eq(Core.checkWebAppUrl('https://script.google.com/macros/s/ABC/dev').error, 'dev');
  eq(Core.checkWebAppUrl('https://script.google.com/macros/s/ABC/exce').error, 'typo_exec');
  eq(Core.checkWebAppUrl('https://script.google.com/macros/s/ABC').error, 'not_exec');
  eq(Core.checkWebAppUrl('https://script.google.com/other/exec').error, 'not_exec');
  eq(Core.checkWebAppUrl('https://script.google.com/macros/d/ABC/exec').error, 'not_exec');
  eq(Core.checkWebAppUrl('   ').error, 'empty');
  eq(Core.checkWebAppUrl(null).ok, false);
});
t('redactDiag: PIN·토큰·관리자 코드·배포 id 를 가린다', function () {
  var s = Core.redactDiag('TypeError: Failed pin=1234 token=SECRETTOKEN123 {"new_pin":"5678"} setup_key=ABCD2345WXYZ AKfycbTESTDEPLOYID1234567890', ['SECRETTOKEN123', 'ABCD2345WXYZ', '5678']);
  ['1234', 'SECRETTOKEN123', 'ABCD2345WXYZ', '5678', 'AKfycbTESTDEPLOYID1234567890'].forEach(function (w) { eq(s.indexOf(w), -1, w); });
});
t('esc: HTML 특수문자 이스케이프 (XSS 방지)', function () {
  eq(Core.esc('<img src=x onerror="alert(1)">'), '&lt;img src=x onerror=&quot;alert(1)&quot;&gt;');
  eq(Core.esc("a&b'c"), 'a&amp;b&#39;c');
});
t('shouldRelock: 화면을 3분 이상 벗어났다 돌아오면 다시 잠금', function () {
  eq(Core.shouldRelock(0, 1000), false);
  eq(Core.shouldRelock(0, Core.RELOCK_MS + 1), true);
});

/* ===================== 16. v1.1.0 모듈형 6종 ===================== */
t('v1.1.0 기능 ON/OFF: 블록 토글 = 기능 플래그 동기화 · v1.0.x 데이터 호환', function () {
  var s = Core.emptyState();
  Core.setFeature(s, 'mood', false);
  eq(s.features.mood, false); eq(Core.blockOf(s, 'mood').on, false); eq(Core.featureOn(s, 'mood'), false);
  eq(Core.visibleBlocks(s).length, 17);
  Core.setFeature(s, 'mood', true);
  eq(s.blocks[s.blocks.length - 1].id, 'mood', '다시 켜면 맨 아래로');
  Core.toggleBlock(s, 'pet', false);
  eq(s.features.pet, false);
  Core.addBlock(s, 'pet');
  eq(s.features.pet, true);
  var old = { settings: { annivDate: '2026-01-01' }, blocks: [{ id: 'krmap', on: true }, { id: 'habit', on: false }], diary: [{ date: '2026-12-01', title: 'd', body: 'b' }] };
  var n = Core.normalizeState(old);
  eq(n.blocks.length, 18);
  Core.MODULE_IDS.forEach(function (id) { eq(n.features[id], true); eq(Core.blockOf(n, id).on, true); });
  eq(Core.blockOf(n, 'habit').on, false, '기존 숨김 유지');
  eq(n.diary.length, 1);
  var n2 = Core.normalizeState({ features: { pet: false, report: false }, blocks: [{ id: 'pet', on: true }] });
  eq(n2.features.pet, false); eq(Core.blockOf(n2, 'pet').on, false);
  eq(n2.features.report, false);
  eq(n2.features.mood, true);
});
t('v1.1.0 미니 펫: 기록 XP · 단계 성장 · 1일 1회 쓰다듬기/간식 · 성장 로그', function () {
  var s = Core.emptyState();
  var st0 = Core.petStatus(s, TODAY);
  eq(st0.xp, 0); eq(st0.lv, 1); eq(st0.name, '아기 알냥'); eq(st0.canPet, true); eq(st0.canSnack, true);
  eq(Core.PET_LEVELS.length, 5);
  for (var i = 0; i < 6; i++) Core.addDiary(s, { date: TODAY, title: 'd' + i, body: 'b' });
  var st1 = Core.petStatus(s, TODAY);
  eq(st1.base, 72); eq(st1.lv, 2); eq(st1.name, '꼬마냥');
  var r1 = Core.petInteract(s, 'pet', TODAY);
  eq(r1.ok, true); eq(r1.gained, 3); eq(r1.leveled, false);
  var r2 = Core.petInteract(s, 'pet', TODAY);
  eq(r2.ok, false); eq(r2.already, true);
  var r3 = Core.petInteract(s, 'snack', TODAY);
  eq(r3.ok, true); eq(r3.gained, 5);
  eq(Core.petStatus(s, TODAY).xp, 80);
  eq(Core.petInteract(s, 'snack', TODAY).ok, false);
  eq(Core.petStatus(s, '2026-12-30').canPet, true, '다음 날 다시 가능');
  eq(s.pet.log.length, 2);
  for (var f = 0; f < 14; f++) Core.addFood(s, { cat: 'cafe', name: '가게' + f, date: TODAY });
  var lv = Core.petCheckLevel(s, TODAY);
  eq(lv.lv, 3); eq(lv.name, '집냥');
  eq(s.pet.lv, 3);
  eq(s.pet.log[s.pet.log.length - 1].kind, 'level', '승급 로그');
  eq(Core.petCheckLevel(s, TODAY).lv, 3);
  eq(s.pet.log.length, 3, '같은 레벨은 중복 로그 없음');
  /* 레벨 4·5 */
  eq(Core.petLevelInfo(380).lv, 4); eq(Core.petLevelInfo(379).lv, 3);
  eq(Core.petLevelInfo(700).lv, 5); eq(Core.petLevelInfo(700).max, true);
  eq(Core.petLevelInfo(700).pct, 100);
  var s2 = Core.normalizeState(JSON.parse(JSON.stringify(s)));
  eq(s2.pet.lv, 3); eq(s2.pet.days[TODAY].p, 1); eq(s2.pet.log.length, 3);
});
t('v1.1.0 오늘의 질문: 100+ 질문 · A/B 답변 · 둘 다 답하면 공개 · 먼저 보기 · 건너뛰기 · 검색', function () {
  yes(Core.QUESTIONS.length >= 100, '질문 100개 이상 (' + Core.QUESTIONS.length + ')');
  var uniq = {};
  Core.QUESTIONS.forEach(function (q) {
    yes(q && q.length >= 6 && q.length <= 60, '질문 길이 ' + q);
    yes(!uniq[q], '중복 없음 ' + q); uniq[q] = 1;
  });
  var s = Core.emptyState();
  var qd = Core.questionOfDay(s, TODAY), qid = qd.id;
  eq(Core.answerQuestion(s, qid, 'a', { text: '오늘 고마웠어' }).text, '오늘 고마웠어');
  var vb = Core.questionView(s, qid, 'b');
  eq(vb.partner, null); eq(vb.partnerAnswered, true); eq(vb.partnerHidden, true, '먼저 답해도 상대에게는 비공개');
  var va = Core.questionView(s, qid, 'a');
  eq(va.mine.text, '오늘 고마웠어'); eq(va.partner, null);
  Core.setAnswerOpen(s, qid, 'a');
  eq(Core.questionView(s, qid, 'b').partner.text, '오늘 고마웠어', '먼저 보여주기 → 상대에게 공개');
  Core.setAnswerOpen(s, qid, 'a');
  eq(Core.questionView(s, qid, 'b').partner, null);
  Core.answerQuestion(s, qid, 'b', { text: '나도 고마워' });
  var v = Core.questionView(s, qid, 'a');
  eq(v.bothAnswered, true); eq(v.partner.text, '나도 고마워');
  eq(Core.heartAnswer(s, qid, 'a'), 1); eq(Core.heartAnswer(s, qid, 'a'), 0);
  eq(Core.heartAnswer(s, qid, 'b'), 1);
  yes(!!Core.addQuestionComment(s, qid, 'b', '고마워 ♥'));
  eq(Core.questionHistory(s, { q: '고마워', today: TODAY }).length, 1);
  eq(Core.questionHistory(s, { q: '없는단어xyz', today: TODAY }).length, 0);
  eq(Core.questionHistory(s, { period: 'month', today: TODAY }).length, 1);
  var q2 = Core.skipQuestion(s, TODAY, qid);
  yes(q2.id !== qid);
  eq(Core.questionOfDay(s, TODAY).id, q2.id, '오늘 건너뛴 질문은 다시 안 나옴');
  eq(Core.questionAnswerCount(s), 2);
  eq(Core.answerQuestion(s, 'q9999', 'a', 'x'), null);
  eq(Core.answerQuestion(s, qid, 'a', '   '), null);
  var s2 = Core.normalizeState(JSON.parse(JSON.stringify(s)));
  eq(s2.questions.answers[qid].b.text, '나도 고마워');
  eq(s2.questions.answers[qid].a.open, 0);
  eq(s2.questions.skips[TODAY][0], qid);
  eq(Core.answerQuestion(s, qid, 'a', { text: new Array(400).join('가') }).text.length, 300);
});
t('v1.1.0 기념일 타임라인: 1일/0일 기준 · 100일·1주년·500일·1000일·생일·월기념일 자동 계산', function () {
  var s = Core.emptyState();
  s.settings.annivDate = '2026-01-01';
  s.anniv.bdayA = '2002-09-07'; s.anniv.bdayB = '2003-03-15';
  s.anniv.base = 'one';
  function find(list, label) { for (var i = 0; i < list.length; i++) if (list[i].label === label) return list[i]; return null; }
  var tl1 = Core.annivTimeline(s, TODAY);
  for (var i = 1; i < tl1.length; i++) yes(tl1[i].date >= tl1[i - 1].date, '다가오는 순 정렬');
  yes(tl1[0].date >= TODAY, '지난 날은 제외');
  var m500 = find(tl1, '500일'); yes(!!m500, '500일'); eq(m500.date, Core.addDays('2026-01-01', 499));
  var m1000 = find(tl1, '1000일'); yes(!!m1000); eq(m1000.date, Core.addDays('2026-01-01', 999));
  var y1 = find(tl1, '1주년'); yes(!!y1, '1주년'); eq(y1.date, '2027-01-01');
  var b = find(tl1, '파트너 A 생일'); yes(!!b, '생일'); eq(b.date, '2027-09-07');
  var b2 = find(tl1, '파트너 B 생일'); eq(b2.date, '2027-03-15');
  var mm = find(tl1, '12개월'); yes(!!mm, '월기념일'); eq(mm.date, '2027-01-01');
  s.anniv.base = 'zero';
  var tl0 = Core.annivTimeline(s, TODAY);
  var m500z = find(tl0, '500일');
  eq(m500z.date, Core.addDays('2026-01-01', 500));
  eq(Core.daysBetween(m500.date, m500z.date), 1, '1일 기준과 0일 기준은 하루 차이');
  s.anniv.base = 'one';
  var tlStart = Core.annivTimeline(s, '2026-01-01');
  eq(tlStart[0].label, '1일째 (첫날)'); eq(tlStart[0].days, 0);
  eq(find(tlStart, '100일').date, '2026-04-10');
  s.anniv.base = 'zero';
  tlStart = Core.annivTimeline(s, '2026-01-01');
  eq(tlStart[0].label, '만난 날 (0일)');
  eq(find(tlStart, '100일').date, '2026-04-11');
  var s2 = Core.normalizeState(JSON.parse(JSON.stringify(s)));
  eq(s2.anniv.bdayA, '2002-09-07'); eq(s2.anniv.bdayB, '2003-03-15'); eq(s2.anniv.base, 'zero');
  eq(Core.normalizeState({ anniv: { bdayA: 'bad', base: 'xxx' } }).anniv.bdayA, '');
  eq(Core.normalizeState({ anniv: { base: 'xxx' } }).anniv.base, 'one');
});
t('v1.1.0 오늘의 기분: 이모지·한마디 저장 · 하트 · 정규화', function () {
  var s = Core.emptyState();
  var r = Core.setMood(s, 'a', TODAY, { emoji: '🥰', text: '  오늘 화이팅!  ' });
  eq(r.e, '🥰'); eq(r.t, '오늘 화이팅!');
  Core.setMood(s, 'b', TODAY, { emoji: '😎', text: '좋아' });
  var d = Core.moodDay(s, TODAY); eq(d.a.e, '🥰'); eq(d.b.t, '좋아');
  eq(Core.toggleMoodHeart(s, 'a', TODAY), 1);
  eq(Core.moodDay(s, TODAY).h.a, 1);
  eq(Core.toggleMoodHeart(s, 'a', TODAY), 0);
  eq(Core.setMood(s, 'a', TODAY, { emoji: 'xxx', text: '' }).e, '😊');
  Core.setMood(s, 'a', TODAY, { emoji: '😊', text: new Array(80).join('가') });
  eq(Core.moodDay(s, TODAY).a.t.length, 40);
  var hist = Core.moodHistory(s, 14, TODAY);
  eq(hist.length, 1); eq(hist[0].date, TODAY);
  var s2 = Core.normalizeState(JSON.parse(JSON.stringify(s)));
  eq(s2.mood.days[TODAY].a.e, '😊');
  eq(Core.moodDay(Core.emptyState(), TODAY).a, null);
});
t('v1.1.0 통합 검색: 일기·맛집·문화·지도·버킷·질문 답변 키워드 검색 + 필터 · 추억 목록', function () {
  var s = Core.emptyState();
  Core.addDiary(s, { date: TODAY, author: 'a', title: '부산 바다', body: '돈까스가 맛있었다' });
  Core.addFood(s, { cat: 'cafe', name: '포항 카페', area: '포항', memo: '바다 뷰 라떼', date: TODAY });
  Core.addCulture(s, { cat: 'movie', title: '바다 영화', review: '좋았어', date: TODAY });
  Core.addBucket(s, { text: '부산 여행 가기' });
  Core.toggleBucket(s, s.bucket[0].id);
  Core.addRegionEntry(s, 'kr', '47110', { date: TODAY, title: '포항 바다 데이트', memo: '영일대' });
  Core.addRegionEntry(s, 'world', '392', { date: TODAY, title: '오사카 여행', memo: '바다 없음' });
  Core.answerQuestion(s, 'q0', 'a', { text: '바다 보러 갔어요' });
  var names = { kr: { '47110': '포항시남구' }, world: { '392': '일본' } };
  var r = Core.globalSearch(s, '바다', 'all', names);
  yes(r.length >= 5, '바다 검색 ' + r.length);
  var types = {}; r.forEach(function (x) { types[x.type] = 1; });
  yes(types.diary && types.food && types.culture && types.map && types.question, '여러 종류');
  for (var i = 1; i < r.length; i++) yes(r[i].date <= r[i - 1].date, '날짜 내림차순');
  var rp = Core.globalSearch(s, '포항', 'map', names);
  yes(rp.length >= 1, '지역 이름 검색');
  var rb = Core.globalSearch(s, '부산', 'bucket', names);
  eq(rb.length, 1); eq(rb[0].type, 'bucket');
  yes(Core.globalSearch(s, '포항 바다', 'all', names).length >= 1, '여러 단어 AND');
  eq(Core.globalSearch(s, '', 'all', names).length, 0);
  eq(Core.globalSearch(s, 'zzzz없음', 'all', names).length, 0);
  var m = Core.memoryList(s, names);
  yes(m.length >= 5);
  yes(m.some(function (x) { return x.block === 'krmap'; }));
  yes(m.some(function (x) { return x.kind === 'text' && x.label === '부산 바다'; }));
});
t('v1.1.0 월간 리포트: 이번 달/전체 수치 (데이트·지도·카테고리·가계부·습관·버킷·질문)', function () {
  var s = Core.emptyState();
  s.settings.annivDate = '2026-01-01';
  Core.addEvent(s, { date: '2026-12-10', title: '데이트', who: 'both' });
  Core.addEvent(s, { date: '2026-12-20', title: '데이트2', who: 'both' });
  Core.addEvent(s, { date: '2026-11-11', title: '지난달', who: 'both' });
  Core.addRegionEntry(s, 'kr', '47110', { date: '2026-12-12', title: '포항', memo: '산책' });
  Core.toggleRegionVisited(s, 'world', '392');
  Core.addFood(s, { cat: 'cafe', name: '카페1', date: '2026-12-01' });
  Core.addFood(s, { cat: 'cafe', name: '카페2', date: '2026-12-02' });
  Core.addFood(s, { cat: 'korean', name: '한식1', date: '2026-12-03' });
  Core.addCulture(s, { cat: 'movie', title: '영화', date: '2026-12-05' });
  var g = Core.addLedgerGroup(s, { title: '연말 데이트', date: '2026-12-15' });
  Core.addLedgerItem(s, g.id, { title: '저녁', amount: 30000, payer: 'a', date: '2026-12-15' });
  Core.addLedgerItem(s, g.id, { title: '커피', amount: 8000, payer: 'b', date: '2026-12-16' });
  var g2 = Core.addLedgerGroup(s, { title: '11월', date: '2026-11-15' });
  Core.addLedgerItem(s, g2.id, { title: '영화', amount: 12000, payer: 'a', date: '2026-11-15' });
  Core.toggleHabit(s, '2026-12-01', 'a'); Core.toggleHabit(s, '2026-12-01', 'b');
  Core.toggleHabit(s, '2026-12-02', 'a');
  Core.addBucket(s, { text: '여행' }); Core.toggleBucket(s, s.bucket[0].id);
  Core.addBucket(s, { text: '자전거' });
  Core.answerQuestion(s, 'q0', 'a', { text: '답' }); Core.answerQuestion(s, 'q0', 'b', { text: '답2' });
  Core.answerQuestion(s, 'q1', 'a', { text: '답3' });
  var rd = Core.reportData(s, 'month', TODAY, { a: 'A', b: 'B' });
  eq(rd.events, 2, '이번 달 일정 2');
  eq(rd.mapEntries, 1);
  eq(rd.dates, 3);
  eq(rd.krVisited, 1); eq(rd.worldVisited, 1);
  eq(rd.topFood.id, 'cafe'); eq(rd.topFood.count, 2);
  eq(rd.topCulture.id, 'movie'); eq(rd.topCulture.count, 1);
  eq(rd.ledgerTotal, 38000); eq(rd.ledgerCount, 2);
  eq(rd.habitDays, 2); eq(rd.habitBoth, 1);
  eq(rd.bucket.done, 1); eq(rd.bucket.total, 2); eq(rd.bucket.pct, 50);
  eq(rd.questionAnswers, 3); eq(rd.questionBoth, 1);
  eq(rd.months.length, 6);
  eq(rd.months[5].ym, '2026-12');
  eq(rd.months[5].count, 7, '12월 기록 = 일정2+지도1+맛집3+문화1');
  var ra = Core.reportData(s, 'all', TODAY, { a: 'A', b: 'B' });
  eq(ra.events, 3); eq(ra.ledgerTotal, 50000); eq(ra.questionAnswers, 3);
});
