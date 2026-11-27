'use strict';

/* 병원노트 — 진료비 · 사용가능액(바우처/선결제) 관리
   모든 기록은 이 기기의 localStorage 에만 저장됩니다. 서버 전송 없음. */

const KEY = 'hospitalnote.v1';
const MAX_PHOTOS = 2;
const MAX_PHOTO_PX = 900;
const WEEKDAYS = ['일', '월', '화', '수', '목', '금', '토'];

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

/* ── 저장 ───────────────────────── */
function blankState() {
  return { version: 1, pools: [], visits: [] };
}

function load() {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return blankState();
    const data = JSON.parse(raw);
    if (!data || typeof data !== 'object') return blankState();
    const pools = Array.isArray(data.pools) ? data.pools : [];
    const visits = Array.isArray(data.visits) ? data.visits : [];
    return { version: 1, pools: normalisePools(pools), visits: normaliseVisits(visits) };
  } catch (err) {
    return blankState();
  }
}

function normalisePools(pools) {
  return pools
    .filter((p) => p && typeof p === 'object')
    .map((p) => ({
      id: String(p.id || uid('pool')),
      name: String(p.name || '사용가능액').slice(0, 30),
      base: Math.max(0, Math.round(Number(p.base) || 0)),
      startDate: String(p.startDate || todayISO()),
      topups: (Array.isArray(p.topups) ? p.topups : [])
        .filter((t) => t && typeof t === 'object')
        .map((t) => ({
          id: String(t.id || uid('topup')),
          amount: Math.max(0, Math.round(Number(t.amount) || 0)),
          date: String(t.date || todayISO()),
          memo: String(t.memo || '').slice(0, 60),
          createdAt: Number(t.createdAt) || Date.now(),
        })),
      createdAt: Number(p.createdAt) || Date.now(),
    }));
}

function normaliseVisits(visits) {
  return visits
    .filter((v) => v && typeof v === 'object')
    .map((v) => ({
      id: String(v.id || uid('visit')),
      target: v.target === 'wife' ? 'wife' : 'me',
      date: String(v.date || todayISO()),
      time: String(v.time || ''),
      hospital: String(v.hospital || '').slice(0, 60),
      item: String(v.item || '').slice(0, 80),
      cost: Math.max(0, Math.round(Number(v.cost) || 0)),
      annualCost: Math.max(0, Math.round(Number(v.annualCost) || 0)),
      annualStart: String(v.annualStart || ''),
      annualEnd: String(v.annualEnd || ''),
      payMode: v.payMode === 'oneoff' ? 'oneoff' : 'pool',
      poolId: v.poolId ? String(v.poolId) : null,
      reimb: ['none', 'pending', 'done'].includes(v.reimb) ? v.reimb : 'none',
      nextDate: String(v.nextDate || ''),
      nextTime: String(v.nextTime || ''),
      photos: (Array.isArray(v.photos) ? v.photos : []).filter((s) => typeof s === 'string').slice(0, MAX_PHOTOS),
      memo: String(v.memo || '').slice(0, 400),
      createdAt: Number(v.createdAt) || Date.now(),
      updatedAt: Number(v.updatedAt) || Number(v.createdAt) || Date.now(),
    }));
}

const state = load();

function save() {
  try {
    localStorage.setItem(KEY, JSON.stringify(state));
    return true;
  } catch (err) {
    toast('저장 공간이 부족해요. 사진을 줄이거나 백업 후 정리해 주세요.');
    return false;
  }
}

/* ── 작은 도구들 ───────────────────────── */
let seq = 0;
function uid(prefix) {
  seq += 1;
  return `${prefix}-${Date.now().toString(36)}-${seq}`;
}

function pad2(n) { return String(n).padStart(2, '0'); }
function todayISO() {
  const d = new Date();
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
}
function nowHM() {
  const d = new Date();
  return `${pad2(d.getHours())}:${pad2(d.getMinutes())}`;
}
function parseISO(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || '');
  if (!m) return null;
  return new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
}
function won(n) {
  const v = Math.round(Number(n) || 0);
  return `${v.toLocaleString('ko-KR')}원`;
}
function comma(n) {
  const v = Math.max(0, Math.round(Number(n) || 0));
  return v.toLocaleString('ko-KR');
}
function digitsOnly(value) {
  return String(value || '').replace(/[^\d]/g, '');
}
function fmtMD(iso) {
  const d = parseISO(iso);
  return d ? `${d.getMonth() + 1}. ${d.getDate()}.` : iso;
}
function fmtWD(iso) {
  const d = parseISO(iso);
  return d ? WEEKDAYS[d.getDay()] : '';
}
function fmtFull(iso) {
  const d = parseISO(iso);
  return d ? `${d.getFullYear()}년 ${d.getMonth() + 1}월 ${d.getDate()}일` : iso;
}
function fmtShortFull(iso) {
  const d = parseISO(iso);
  return d ? `${d.getFullYear()}. ${pad2(d.getMonth() + 1)}. ${pad2(d.getDate())}.` : iso;
}
function fmtDot(iso) {
  const d = parseISO(iso);
  return d ? `${d.getFullYear()}.${pad2(d.getMonth() + 1)}.${pad2(d.getDate())}` : String(iso || '');
}
/* 시작일에서 months 개월을 더하고 하루를 빼서 마지막 이용일을 구한다. */
function addMonthsISO(iso, months) {
  const d = parseISO(iso);
  if (!d) return '';
  const end = new Date(d.getFullYear(), d.getMonth() + months, d.getDate());
  end.setDate(end.getDate() - 1);
  return `${end.getFullYear()}-${pad2(end.getMonth() + 1)}-${pad2(end.getDate())}`;
}
function periodDays(start, end) {
  const a = parseISO(start);
  const b = parseISO(end);
  if (!a || !b) return null;
  return Math.round((b - a) / 86400000) + 1;
}
function annualStatus(endIso) {
  const n = daysFromToday(endIso);
  if (n === null) return null;
  if (n < 0) return { label: '만료', expired: true, days: n };
  if (n === 0) return { label: 'D-DAY', expired: false, days: n };
  return { label: `D-${n}`, expired: false, days: n };
}
function hasAnnual(v) {
  return !!(v && (Number(v.annualCost) > 0 || v.annualStart || v.annualEnd));
}
function annualRange(v) {
  if (v.annualStart && v.annualEnd) return `${fmtDot(v.annualStart)} ~ ${fmtDot(v.annualEnd)}`;
  if (v.annualEnd) return `~ ${fmtDot(v.annualEnd)}`;
  if (v.annualStart) return `${fmtDot(v.annualStart)} ~`;
  return '';
}
function daysFromToday(iso) {
  const d = parseISO(iso);
  if (!d) return null;
  const t = parseISO(todayISO());
  return Math.round((d - t) / 86400000);
}
function dday(iso) {
  const n = daysFromToday(iso);
  if (n === null) return '';
  return n === 0 ? 'D-DAY' : n > 0 ? `D-${n}` : `D+${Math.abs(n)}`;
}
function timeLabel(time) { return /^\d{2}:\d{2}$/.test(time || '') ? time : ''; }
function whoLabel(target) { return target === 'wife' ? '아내' : '나'; }

function toast(message) {
  const el = $('#toast');
  el.textContent = message;
  el.hidden = false;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => { el.hidden = true; }, 2600);
}

/* ── 사용가능액 계산 ───────────────────────── */
function poolById(id) { return state.pools.find((p) => p.id === id) || null; }

function poolCharged(pool) {
  return (pool.topups || []).reduce((sum, t) => sum + t.amount, 0);
}
function poolTotal(pool) {
  return (Number(pool.base) || 0) + poolCharged(pool);
}
function poolSpent(pool) {
  return state.visits
    .filter((v) => v.payMode === 'pool' && v.poolId === pool.id)
    .reduce((sum, v) => sum + v.cost, 0);
}
function poolRemaining(pool) {
  return poolTotal(pool) - poolSpent(pool);
}
function allTotal() { return state.pools.reduce((s, p) => s + poolTotal(p), 0); }
function allRemaining() { return state.pools.reduce((s, p) => s + poolRemaining(p), 0); }

/* 충전과 차감을 시간순으로 엮어 각 시점 잔액을 계산한다. */
function ledger(pool) {
  const events = [];
  if (pool.base > 0) {
    events.push({
      type: 'base', date: pool.startDate || todayISO(), time: '00:00',
      createdAt: 0, amount: pool.base, label: '처음 등록',
    });
  }
  (pool.topups || []).forEach((t) => {
    events.push({
      type: 'charge', id: t.id, date: t.date, time: '00:00',
      createdAt: t.createdAt, amount: t.amount, memo: t.memo || '금액 추가',
    });
  });
  state.visits
    .filter((v) => v.payMode === 'pool' && v.poolId === pool.id && v.cost > 0)
    .forEach((v) => {
      events.push({
        type: 'visit', id: v.id, date: v.date, time: timeLabel(v.time) || '00:00',
        createdAt: v.createdAt, amount: -v.cost, visit: v,
      });
    });
  events.sort((a, b) => {
    const ka = `${a.date} ${a.time || '00:00'}`;
    const kb = `${b.date} ${b.time || '00:00'}`;
    if (ka !== kb) return ka < kb ? -1 : 1;
    return (a.createdAt || 0) - (b.createdAt || 0);
  });
  let balance = 0;
  events.forEach((e) => {
    balance += e.amount;
    e.balance = balance;
  });
  return events;
}

function balanceForVisit(visitId) {
  for (const pool of state.pools) {
    const hit = ledger(pool).find((e) => e.type === 'visit' && e.id === visitId);
    if (hit) return hit.balance;
  }
  return null;
}

function nextAppointment() {
  const today = todayISO();
  const upcoming = state.visits
    .filter((v) => v.nextDate && v.nextDate >= today)
    .sort((a, b) => {
      const ka = `${a.nextDate} ${a.nextTime || '99:99'}`;
      const kb = `${b.nextDate} ${b.nextTime || '99:99'}`;
      return ka < kb ? -1 : ka > kb ? 1 : 0;
    });
  return upcoming[0] || null;
}

function activePool() {
  if (!state.pools.length) return null;
  return poolById(ui.poolId) || state.pools[0];
}

/* ── 화면 상태 ───────────────────────── */
const ui = {
  poolId: null,
  historyOpen: false,
  target: 'all',
  mode: 'all',
  q: '',
};

let form = null;          // 진료 입력 중인 값
let detailId = null;      // 열린 상세
let chargingPoolId = null;
let chargeAmount = 0;
let editingPoolId = null;
let poolDraftAmount = 0;
let confirmAction = null;

/* ── 렌더 ───────────────────────── */
function renderAll() {
  renderPools();
  renderNext();
  renderSummary();
  renderFilters();
  renderList();
}

function renderFilters() {
  $$('#targetFilters button').forEach((b) => {
    b.setAttribute('aria-selected', String(b.dataset.target === ui.target));
  });
  $$('#modeFilters button').forEach((b) => {
    b.setAttribute('aria-selected', String(b.dataset.mode === ui.mode));
  });
  $('#searchClear').hidden = !ui.q;
}

function renderPools() {
  const pools = state.pools;
  const has = pools.length > 0;
  $('#poolEmpty').hidden = has;
  $('#poolBody').hidden = !has;
  $('#chargeBtn').hidden = !has;
  $('#poolTabs').hidden = !has;

  if (!has) {
    $('#poolTabs').innerHTML = '';
    return;
  }

  if (!poolById(ui.poolId)) ui.poolId = pools[0].id;
  const pool = activePool();
  const total = poolTotal(pool);
  const spent = poolSpent(pool);
  const remain = total - spent;

  $('#poolTabs').innerHTML = pools.map((p) => `
    <button type="button" class="pool-tab" role="tab" data-pool="${esc(p.id)}"
      aria-selected="${p.id === pool.id}">${esc(p.name)}</button>
  `).join('') + `
    <button type="button" class="pool-tab add" data-pool-add="1">＋ 추가</button>
  `;

  const remainEl = $('#poolRemain');
  remainEl.textContent = won(remain);
  remainEl.classList.toggle('negative', remain < 0);

  const pct = total > 0 ? Math.max(0, Math.min(100, (remain / total) * 100)) : 0;
  const bar = $('#poolBar');
  bar.style.width = `${pct}%`;
  bar.classList.toggle('low', pct > 0 && pct < 20);
  bar.classList.toggle('empty', pct <= 0);
  $('#poolBarWrap').setAttribute('aria-valuenow', String(Math.round(pct)));

  $('#poolTotal').textContent = won(total);
  $('#poolSpent').textContent = won(spent);

  const warn = $('#poolWarn');
  if (remain < 0) {
    warn.hidden = false;
    warn.textContent = `총 사용가능액보다 ${won(-remain)} 더 썼어요.`;
  } else {
    warn.hidden = true;
  }

  $('#historyToggle').setAttribute('aria-expanded', String(ui.historyOpen));
  $('#poolHistory').hidden = !ui.historyOpen;
  $('#poolLinks').hidden = !ui.historyOpen;
  renderHistory(pool);
}

function renderHistory(pool) {
  const list = $('#poolHistory');
  const events = ledger(pool).slice().reverse();
  if (!events.length) {
    list.innerHTML = '<li class="history-empty">아직 충전·사용 내역이 없어요</li>';
    return;
  }
  list.innerHTML = events.map((e) => {
    if (e.type === 'visit') {
      const v = e.visit;
      return `
        <li class="history-item visit">
          <span class="history-icon" aria-hidden="true">🏥</span>
          <span class="history-copy">
            <strong>${esc(v.hospital || '진료')}</strong>
            <small>${esc(fmtMD(v.date))}${timeLabel(v.time) ? ' ' + esc(timeLabel(v.time)) : ''} 차감</small>
          </span>
          <span class="history-money">
            <strong>-${comma(v.cost)}원</strong>
            <small>잔액 ${comma(e.balance)}원</small>
          </span>
        </li>`;
    }
    const label = e.type === 'base' ? '처음 등록' : (e.memo || '금액 추가');
    const when = e.type === 'base' ? '사용가능액 시작' : `${fmtMD(e.date)} 충전`;
    return `
      <li class="history-item charge">
        <span class="history-icon" aria-hidden="true">＋</span>
        <span class="history-copy">
          <strong>${esc(label)}</strong>
          <small>${esc(when)}</small>
        </span>
        <span class="history-money">
          <strong>+${comma(e.amount)}원</strong>
          <small>잔액 ${comma(e.balance)}원</small>
        </span>
      </li>`;
  }).join('');
}

function renderNext() {
  const next = nextAppointment();
  const card = $('#nextCard');
  if (!next) {
    card.hidden = true;
    return;
  }
  card.hidden = false;
  card.dataset.visit = next.id;
  const d = dday(next.nextDate);
  const badge = $('#nextDday');
  badge.textContent = d;
  badge.classList.toggle('today', d === 'D-DAY');
  $('#nextTitle').textContent = next.hospital || '병원';
  const bits = [`${fmtMD(next.nextDate)} (${fmtWD(next.nextDate)})`];
  if (timeLabel(next.nextTime)) bits.push(timeLabel(next.nextTime));
  bits.push(whoLabel(next.target));
  $('#nextMeta').textContent = bits.join(' · ');
}

function renderSummary() {
  $('#sumRemain').textContent = won(allRemaining());
  $('#sumTotal').textContent = won(allTotal());
  const oneoff = state.visits
    .filter((v) => v.payMode === 'oneoff')
    .reduce((s, v) => s + v.cost, 0);
  $('#sumOneoff').textContent = won(oneoff);
  const pending = state.visits.filter((v) => v.reimb === 'pending').length;
  $('#sumUnclaimed').textContent = `${pending}건`;
}

function filteredVisits() {
  const q = ui.q.trim().toLowerCase();
  return state.visits
    .filter((v) => {
      if (ui.target !== 'all' && v.target !== ui.target) return false;
      if (ui.mode === 'pool' && v.payMode !== 'pool') return false;
      if (ui.mode === 'oneoff' && v.payMode !== 'oneoff') return false;
      if (ui.mode === 'unclaimed' && v.reimb !== 'pending') return false;
      if (q) {
        const hay = `${v.hospital} ${v.item} ${v.memo}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    })
    .sort((a, b) => {
      const ka = `${a.date} ${timeLabel(a.time) || '00:00'}`;
      const kb = `${b.date} ${timeLabel(b.time) || '00:00'}`;
      if (ka !== kb) return ka < kb ? 1 : -1;
      return (b.createdAt || 0) - (a.createdAt || 0);
    });
}

function renderList() {
  const list = $('#visitList');
  const items = filteredVisits();

  const targetLabel = { all: '전체', me: '나', wife: '아내' }[ui.target];
  const modeLabel = { all: '', pool: '차감', oneoff: '일회성', unclaimed: '실비 미청구' }[ui.mode];
  $('#listCount').textContent = `${[targetLabel, modeLabel].filter(Boolean).join(' · ')} ${items.length}건`;

  list.innerHTML = items.map(visitCard).join('');
  renderEmpty(items.length);
}

function visitCard(v) {
  const pool = v.poolId ? poolById(v.poolId) : null;
  const bal = v.payMode === 'pool' ? balanceForVisit(v.id) : null;
  const annual = hasAnnual(v);
  const annualOnly = annual && v.cost === 0;
  const totalLabel = annualOnly ? v.annualCost : v.cost;
  const payLabel = annualOnly
    ? '연간 결제권'
    : v.payMode === 'pool' ? '차감' : '일회성';
  const reimbTag = v.reimb === 'pending'
    ? '<span class="reimb-tag pending">실비 청구 전</span>'
    : v.reimb === 'done'
      ? '<span class="reimb-tag done">실비 청구 완료</span>'
      : '';

  const foot = [];
  if (!annualOnly) {
    if (v.payMode === 'pool' && bal !== null) {
      foot.push(`<span class="bal">잔액 ${won(bal)}</span>`);
    } else if (v.payMode === 'pool') {
      foot.push('<span class="bal">사용가능액</span>');
    } else {
      foot.push('<span>일회성 지출</span>');
    }
  }
  if (v.nextDate) {
    foot.push(`<span class="nextchip">다음 예약 ${esc(fmtMD(v.nextDate))}</span>`);
  }
  if (v.photos.length) {
    foot.push(`<span class="photo">사진 ${v.photos.length}</span>`);
  }

  return `
    <li class="visit-item">
      <button type="button" class="visit-btn" data-open="${esc(v.id)}">
        <span class="visit-top">
          <span class="visit-date">${esc(fmtMD(v.date))} (${esc(fmtWD(v.date))})</span>
          ${timeLabel(v.time) ? `<span class="visit-time">${esc(timeLabel(v.time))}</span>` : ''}
          <span class="who ${v.target === 'wife' ? 'who-wife' : 'who-me'}">${whoLabel(v.target)}</span>
          ${reimbTag}
        </span>
        <span class="visit-mid">
          <span class="visit-main">
            <span class="visit-hospital">${esc(v.hospital || '병원')}</span>
            ${v.item ? `<span class="visit-items">${esc(v.item)}</span>` : ''}
          </span>
          <span class="visit-cost">
            <strong>${comma(totalLabel)}원</strong>
            <span class="pay ${annualOnly ? 'pay-annual' : v.payMode === 'pool' ? 'pay-pool' : 'pay-oneoff'}">${payLabel}</span>
          </span>
        </span>
        ${annualBoxHTML(v, annualOnly)}
        ${foot.length ? `<span class="visit-foot">${foot.join('<span class="dot" aria-hidden="true"></span>')}</span>` : ''}
      </button>
    </li>`;
}

function annualBoxHTML(v, annualOnly) {
  if (!hasAnnual(v)) return '';
  const st = annualStatus(v.annualEnd);
  const range = annualRange(v);
  const amount = v.annualCost > 0 && !annualOnly
    ? `<span class="annual-amount">${won(v.annualCost)}</span>`
    : '';
  const badge = st
    ? `<span class="annual-dday${st.expired ? ' expired' : ''}">${esc(st.label)}</span>`
    : '';
  return `
    <span class="visit-annual">
      <span class="annual-top">
        <span class="annual-ico" aria-hidden="true">🎫</span>
        <span class="annual-name">연간 결제권</span>
        ${amount}
        ${badge}
      </span>
      ${range ? `<span class="annual-period">${esc(range)}</span>` : ''}
    </span>`;
}

function renderEmpty(count) {
  const empty = $('#emptyState');
  if (count > 0) {
    empty.hidden = true;
    return;
  }
  empty.hidden = false;
  const noneAtAll = state.visits.length === 0;
  $('#emptyTitle').textContent = noneAtAll ? '아직 진료 기록이 없어요' : '조건에 맞는 기록이 없어요';
  $('#emptyDesc').innerHTML = noneAtAll
    ? '진료비를 적어 두면 사용가능액 잔액과<br>실비 청구할 건을 알아서 모아 드려요.'
    : '검색어나 필터를 바꿔 보세요.';
  $('#emptyReset').hidden = noneAtAll;
}

/* ── 진료 입력 ───────────────────────── */
function setSeg(sel, attr, value) {
  $$(`${sel} button`).forEach((b) => {
    b.setAttribute('aria-selected', String(b.dataset[attr] === value));
  });
}

function openVisit(id) {
  const edit = id ? state.visits.find((v) => v.id === id) : null;
  if (edit) {
    form = { ...edit, photos: [...edit.photos] };
  } else {
    form = {
      id: null,
      target: 'me',
      date: todayISO(),
      time: '',
      hospital: '',
      item: '',
      cost: 0,
      annualCost: 0,
      annualStart: '',
      annualEnd: '',
      payMode: state.pools.length ? 'pool' : 'oneoff',
      poolId: activePool() ? activePool().id : null,
      reimb: 'none',
      nextDate: '',
      nextTime: '',
      photos: [],
      memo: '',
    };
  }
  $('#visitTitle').textContent = edit ? '진료 기록 수정' : '진료 기록 추가';
  fillVisitForm();
  show('#visitWrap');
  $('#visitBody').scrollTop = 0;
}

function fillVisitForm() {
  setSeg('#targetSeg', 'target', form.target);
  $('#fDate').value = form.date || todayISO();
  $('#fTime').value = form.time || '';
  $('#fHospital').value = form.hospital || '';
  $('#fItem').value = form.item || '';
  $('#fCost').value = form.cost ? comma(form.cost) : '';
  $('#fAnnualCost').value = form.annualCost ? comma(form.annualCost) : '';
  $('#fAnnualStart').value = form.annualStart || '';
  $('#fAnnualEnd').value = form.annualEnd || '';
  setSeg('#paySeg', 'pay', form.payMode);
  setSeg('#reimbSeg', 'reimb', form.reimb);
  $('#fNextDate').value = form.nextDate || '';
  $('#fNextTime').value = form.nextTime || '';
  $('#fMemo').value = form.memo || '';
  renderHospitalChips();
  renderPoolPick();
  renderPayState();
  renderPhotos();
  renderNextCalc();
  renderAnnualCalc();
}

function renderHospitalChips() {
  const wrap = $('#hospitalChips');
  const seen = [];
  [...state.visits]
    .sort((a, b) => (b.updatedAt || b.createdAt || 0) - (a.updatedAt || a.createdAt || 0))
    .forEach((v) => {
      const name = (v.hospital || '').trim();
      if (name && !seen.includes(name)) seen.push(name);
    });
  const items = seen.slice(0, 4);
  wrap.innerHTML = items.map((name) => `<button type="button" data-hospital="${esc(name)}">${esc(name)}</button>`).join('');
  wrap.hidden = items.length === 0;
}

function renderPoolPick() {
  const wrap = $('#poolPickChips');
  wrap.innerHTML = state.pools.map((p) => {
    const selected = p.id === form.poolId;
    return `<button type="button" role="tab" data-pick-pool="${esc(p.id)}" aria-selected="${selected}">${esc(p.name)} · ${comma(formRemaining(p))}원</button>`;
  }).join('');
  wrap.hidden = state.pools.length === 0;
}

function formRemaining(pool) {
  let remain = poolRemaining(pool);
  if (form && form.id) {
    const old = state.visits.find((v) => v.id === form.id);
    if (old && old.payMode === 'pool' && old.poolId === pool.id) remain += old.cost;
  }
  return remain;
}

function renderPayState() {
  const isPool = form.payMode === 'pool';
  $('#poolPick').hidden = !isPool;
  $('#payHint').hidden = isPool;

  if (!isPool) {
    $('#payPreview').textContent = '';
    return;
  }
  const pool = form.poolId ? poolById(form.poolId) : null;
  const preview = $('#payPreview');
  if (!pool) {
    preview.textContent = '사용가능액을 먼저 등록해 주세요.';
    preview.classList.add('warn');
    return;
  }
  const after = formRemaining(pool) - (Number(form.cost) || 0);
  if (after < 0) {
    preview.textContent = `차감 후 잔액 ${won(after)} · 잔액보다 ${won(-after)} 많아요`;
    preview.classList.add('warn');
  } else {
    preview.textContent = `차감 후 잔액 ${won(after)}`;
    preview.classList.remove('warn');
  }
}

function renderAnnualCalc() {
  const el = $('#annualCalc');
  if (!form) {
    el.textContent = '';
    el.classList.remove('warn');
    return;
  }
  const cost = Number(form.annualCost) || 0;
  const start = form.annualStart || '';
  const end = form.annualEnd || '';
  el.classList.remove('warn');

  if (!start && !end) {
    el.textContent = cost > 0 ? `연간 결제권 ${won(cost)} · 기간을 적으면 만료일을 세어 드려요` : '';
    return;
  }
  if (start && end && end < start) {
    el.textContent = '종료일이 시작일보다 빨라요';
    el.classList.add('warn');
    return;
  }
  if (start && !end) {
    el.textContent = `${fmtDot(start)} ~ · 종료일을 정해 주세요`;
    return;
  }
  if (!start && end) {
    el.textContent = `~ ${fmtDot(end)} · 시작일을 정해 주세요`;
    return;
  }
  const days = periodDays(start, end);
  const st = annualStatus(end);
  const bits = [`${fmtDot(start)} ~ ${fmtDot(end)}`];
  if (days !== null) bits.push(`${days}일`);
  if (st) bits.push(st.label);
  el.textContent = bits.join(' · ');
  if (st && st.expired) el.classList.add('warn');
}

function renderNextCalc() {
  const el = $('#nextCalc');
  if (!form || !form.nextDate) {
    el.textContent = '';
    el.classList.remove('warn');
    return;
  }
  el.classList.remove('warn');
  el.textContent = `다음 예약 ${fmtFull(form.nextDate)} (${fmtWD(form.nextDate)})${timeLabel(form.nextTime) ? ' ' + form.nextTime : ''} · ${dday(form.nextDate)}`;
}

function renderPhotos() {
  const grid = $('#photoGrid');
  const cells = form.photos.map((src, i) => `
    <div class="photo-cell">
      <button type="button" class="photo" data-photo="${i}" aria-label="첨부 사진 ${i + 1} 크게 보기" style="width:100%;height:100%;display:block">
        <img src="${src}" alt="첨부 사진 ${i + 1}">
      </button>
      <button type="button" class="photo-del" data-remove="${i}" aria-label="사진 ${i + 1} 빼기">×</button>
    </div>
  `).join('');
  const add = form.photos.length < MAX_PHOTOS
    ? `<button type="button" class="photo-add" id="photoAdd" aria-label="사진 첨부"><span aria-hidden="true">＋</span>사진</button>`
    : '';
  grid.innerHTML = cells + add;
}

function compressImage(file) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      try {
        const scale = Math.min(1, MAX_PHOTO_PX / Math.max(img.width, img.height));
        const w = Math.max(1, Math.round(img.width * scale));
        const h = Math.max(1, Math.round(img.height * scale));
        const canvas = document.createElement('canvas');
        canvas.width = w;
        canvas.height = h;
        const ctx = canvas.getContext('2d');
        ctx.fillStyle = '#fff';
        ctx.fillRect(0, 0, w, h);
        ctx.drawImage(img, 0, 0, w, h);
        URL.revokeObjectURL(url);
        resolve(canvas.toDataURL('image/jpeg', 0.82));
      } catch (err) {
        URL.revokeObjectURL(url);
        reject(err);
      }
    };
    img.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new Error('image load failed'));
    };
    img.src = url;
  });
}

async function handlePhotoFiles(files) {
  for (const file of files) {
    if (!file.type.startsWith('image/')) {
      toast('사진 파일만 담을 수 있어요.');
      continue;
    }
    if (form.photos.length >= MAX_PHOTOS) {
      toast(`사진은 ${MAX_PHOTOS}장까지 담을 수 있어요.`);
      break;
    }
    try {
      const data = await compressImage(file);
      form.photos.push(data);
    } catch (err) {
      toast('사진을 읽지 못했어요. 다른 사진으로 해 보세요.');
    }
  }
  renderPhotos();
}

function saveVisit() {
  const wasEdit = !!form.id;
  if (!form.hospital.trim()) {
    toast('병원명을 적어 주세요.');
    $('#fHospital').focus();
    return;
  }
  if (form.payMode === 'pool' && (!form.poolId || !poolById(form.poolId))) {
    toast('차감할 사용가능액을 먼저 등록해 주세요.');
    return;
  }
  if (form.annualStart && form.annualEnd && form.annualEnd < form.annualStart) {
    toast('연간 결제권 종료일이 시작일보다 빨라요.');
    $('#fAnnualEnd').focus();
    return;
  }
  if (!form.annualStart && form.annualEnd) {
    form.annualStart = form.date || todayISO();
    $('#fAnnualStart').value = form.annualStart;
  }
  const now = Date.now();
  const record = {
    id: form.id || uid('visit'),
    target: form.target === 'wife' ? 'wife' : 'me',
    date: form.date || todayISO(),
    time: timeLabel(form.time),
    hospital: form.hospital.trim().slice(0, 60),
    item: form.item.trim().slice(0, 80),
    cost: Math.max(0, Math.round(Number(form.cost) || 0)),
    annualCost: Math.max(0, Math.round(Number(form.annualCost) || 0)),
    annualStart: form.annualStart || '',
    annualEnd: form.annualEnd || '',
    payMode: form.payMode === 'oneoff' ? 'oneoff' : 'pool',
    poolId: form.payMode === 'oneoff' ? null : form.poolId,
    reimb: form.reimb,
    nextDate: form.nextDate || '',
    nextTime: form.nextDate ? timeLabel(form.nextTime) : '',
    photos: [...form.photos],
    memo: form.memo.trim().slice(0, 400),
    createdAt: now,
    updatedAt: now,
  };
  if (form.id) {
    const idx = state.visits.findIndex((v) => v.id === form.id);
    if (idx >= 0) {
      record.createdAt = state.visits[idx].createdAt || now;
      state.visits[idx] = record;
    } else {
      state.visits.push(record);
    }
  } else {
    state.visits.push(record);
  }
  if (!save()) return;
  hide('#visitWrap');
  form = null;
  ensureVisible(record);
  renderAll();
  toast(wasEdit ? '수정했어요' : '진료 기록을 저장했어요');
}

function ensureVisible(record) {
  const matches = () => {
    if (ui.target !== 'all' && record.target !== ui.target) return false;
    if (ui.mode === 'pool' && record.payMode !== 'pool') return false;
    if (ui.mode === 'oneoff' && record.payMode !== 'oneoff') return false;
    if (ui.mode === 'unclaimed' && record.reimb !== 'pending') return false;
    if (ui.q.trim()) {
      const hay = `${record.hospital} ${record.item} ${record.memo}`.toLowerCase();
      if (!hay.includes(ui.q.trim().toLowerCase())) return false;
    }
    return true;
  };
  if (matches()) return;
  ui.target = 'all';
  ui.mode = 'all';
  ui.q = '';
  $('#searchInput').value = '';
}

/* ── 상세 ───────────────────────── */
function openDetail(id) {
  const v = state.visits.find((x) => x.id === id);
  if (!v) return;
  detailId = id;
  renderDetail();
  show('#detailWrap');
}

function renderDetail() {
  const v = state.visits.find((x) => x.id === detailId);
  if (!v) return;
  const pool = v.poolId ? poolById(v.poolId) : null;
  const bal = v.payMode === 'pool' ? balanceForVisit(v.id) : null;
  const annual = hasAnnual(v);
  const annualOnly = annual && v.cost === 0;

  const tags = [
    `<span class="who ${v.target === 'wife' ? 'who-wife' : 'who-me'}">${whoLabel(v.target)}</span>`,
    annualOnly
      ? '<span class="pay pay-annual">연간 결제권</span>'
      : `<span class="pay ${v.payMode === 'pool' ? 'pay-pool' : 'pay-oneoff'}">${v.payMode === 'pool' ? '사용가능액 차감' : '일회성 지출'}</span>`,
  ];
  if (v.reimb === 'pending') tags.push('<span class="reimb-tag pending">실비 청구 전</span>');
  if (v.reimb === 'done') tags.push('<span class="reimb-tag done">실비 청구 완료</span>');

  const rows = [];
  rows.push(row('진료 항목', v.item ? esc(v.item) : '—', v.item ? '' : 'muted'));
  if (v.cost > 0) {
    rows.push(row('결제 구분', v.payMode === 'pool'
      ? `${esc(pool ? pool.name : '사용가능액')}에서 차감`
      : '일회성 지출 (사용가능액 그대로)'));
  } else {
    rows.push(row('결제 구분', annual ? '차감 없음 (연간 결제권만 기록)' : '차감 없음', 'muted'));
  }
  if (v.payMode === 'pool' && v.cost > 0) {
    rows.push(row('차감 후 잔액', bal === null ? '—' : `<span class="hl">${won(bal)}</span>`));
  }
  if (annual) {
    if (v.annualCost > 0) rows.push(row('연간 결제권', `<span class="hl">${won(v.annualCost)}</span>`));
    const range = annualRange(v);
    const st = annualStatus(v.annualEnd);
    if (range) {
      rows.push(row('이용 기간', `${esc(range)}${st ? ` <span class="annual-dday${st.expired ? ' expired' : ''}">${esc(st.label)}</span>` : ''}`));
    }
    if (!v.annualCost && !range) rows.push(row('연간 결제권', '기록됨'));
  }
  rows.push(row('실비 청구', v.reimb === 'none' ? '해당 없음' : `<span class="${v.reimb === 'pending' ? 'reimb-tag pending' : 'reimb-tag done'}">${v.reimb === 'pending' ? '청구 전' : '청구 완료'}</span>`));
  if (v.nextDate) {
    rows.push(row('다음 예약', `${fmtFull(v.nextDate)} (${fmtWD(v.nextDate)})${timeLabel(v.nextTime) ? ' ' + esc(v.nextTime) : ''} · <span class="hl">${dday(v.nextDate)}</span>`));
  }

  const photos = v.photos.length
    ? `<div class="detail-photos">${v.photos.map((src, i) => `<button type="button" data-zoom="${i}" aria-label="사진 ${i + 1} 크게 보기"><img src="${src}" alt="첨부 사진 ${i + 1}"></button>`).join('')}</div>`
    : '';

  $('#detailTitle').textContent = v.hospital || '진료 상세';
  $('#detailBody').innerHTML = `
    <div class="detail-hero">
      <div class="detail-tags">${tags.join('')}</div>
      <p class="detail-cost">${comma(annualOnly ? v.annualCost : v.cost)}원${annualOnly ? '<span class="detail-cost-tag">연간 결제권</span>' : ''}</p>
      <p class="detail-sub">${esc(v.hospital || '병원')}</p>
      <p class="detail-sub">${fmtFull(v.date)} (${fmtWD(v.date)})${timeLabel(v.time) ? ' · ' + esc(timeLabel(v.time)) : ''}</p>
    </div>
    <div class="detail-rows">${rows.join('')}</div>
    ${v.memo ? `<p class="field-label mt">메모</p><div class="detail-memo">${esc(v.memo)}</div>` : ''}
    ${photos ? `<p class="field-label mt">사진 ${v.photos.length}장</p>${photos}` : ''}
  `;

  const reimbBtn = $('#detailReimb');
  reimbBtn.hidden = v.reimb === 'none';
  reimbBtn.textContent = v.reimb === 'pending' ? '실비 청구 완료로 바꾸기' : '청구 전으로 되돌리기';
}

function row(label, value, cls = '') {
  return `<div class="detail-row"><span class="detail-k">${label}</span><span class="detail-v ${cls}">${value}</span></div>`;
}

function toggleReimb() {
  const v = state.visits.find((x) => x.id === detailId);
  if (!v) return;
  v.reimb = v.reimb === 'pending' ? 'done' : 'pending';
  v.updatedAt = Date.now();
  save();
  renderDetail();
  renderAll();
  toast(v.reimb === 'done' ? '실비 청구 완료로 표시했어요' : '실비 청구 전으로 되돌렸어요');
}

/* ── 사용가능액 등록·수정 ───────────────────────── */
function openPoolSheet(id) {
  editingPoolId = id || null;
  const pool = id ? poolById(id) : null;
  $('#poolTitle').textContent = pool ? '사용가능액 수정' : '사용가능액 추가';
  $('#fPoolName').value = pool ? pool.name : (state.pools.length ? '' : '병원 사용가능액');
  poolDraftAmount = pool ? pool.base : 0;
  $('#fPoolAmount').value = poolDraftAmount ? comma(poolDraftAmount) : '';
  $('#poolAmountLabel').textContent = pool ? '처음 금액' : '처음 금액';
  $('#poolEditNote').hidden = !pool;
  renderPoolCalc();
  show('#poolWrap');
}

function renderPoolCalc() {
  const el = $('#poolCalc');
  const pool = editingPoolId ? poolById(editingPoolId) : null;
  if (pool && poolCharged(pool) > 0) {
    el.textContent = `처음 ${won(poolDraftAmount)} + 충전 ${won(poolCharged(pool))} = 총 ${won(poolDraftAmount + poolCharged(pool))}`;
  } else if (poolDraftAmount > 0) {
    el.textContent = `총 사용가능액 ${won(poolDraftAmount)}`;
  } else {
    el.textContent = '';
  }
}

function savePool() {
  const name = ($('#fPoolName').value || '').trim().slice(0, 30) || '사용가능액';
  const base = Math.max(0, Math.round(poolDraftAmount));
  if (editingPoolId) {
    const pool = poolById(editingPoolId);
    if (!pool) return;
    pool.name = name;
    pool.base = base;
  } else {
    const pool = {
      id: uid('pool'),
      name,
      base,
      startDate: todayISO(),
      topups: [],
      createdAt: Date.now(),
    };
    state.pools.push(pool);
    ui.poolId = pool.id;
    ui.historyOpen = false;
  }
  save();
  hide('#poolWrap');
  renderAll();
  toast(editingPoolId ? '사용가능액을 수정했어요' : '사용가능액을 등록했어요');
  editingPoolId = null;
}

function deletePool() {
  const pool = activePool();
  if (!pool) return;
  const linked = state.visits.filter((v) => v.payMode === 'pool' && v.poolId === pool.id).length;
  if (linked > 0) {
    toast(`이 사용가능액으로 기록한 진료 ${linked}건이 있어 삭제할 수 없어요.`);
    return;
  }
  const extra = pool.topups.length ? ` 충전 내역 ${pool.topups.length}건도 함께 지워져요.` : '';
  askConfirm('사용가능액을 삭제할까요?', `‘${pool.name}’을 목록에서 지웁니다.${extra}`, () => {
    state.pools = state.pools.filter((p) => p.id !== pool.id);
    ui.poolId = state.pools.length ? state.pools[0].id : null;
    ui.historyOpen = false;
    save();
    renderAll();
    toast('사용가능액을 삭제했어요');
  });
}

/* ── 금액 추가(충전) ───────────────────────── */
function openCharge(id) {
  const pool = poolById(id) || activePool();
  if (!pool) {
    openPoolSheet(null);
    return;
  }
  chargingPoolId = pool.id;
  chargeAmount = 0;
  $('#chargeTitle').textContent = '금액 추가';
  $('#chargePoolName').textContent = pool.name;
  $('#fChargeAmount').value = '';
  $('#fChargeDate').value = todayISO();
  $('#fChargeMemo').value = '';
  renderChargePreview();
  show('#chargeWrap');
}

function renderChargePreview() {
  const pool = poolById(chargingPoolId);
  if (!pool) return;
  const total = poolTotal(pool) + chargeAmount;
  const remain = poolRemaining(pool) + chargeAmount;
  $('#chargePreview').textContent = chargeAmount > 0
    ? `추가 후 총 ${won(total)} · 남은 금액 ${won(remain)}`
    : `지금 총 ${won(poolTotal(pool))} · 남은 금액 ${won(poolRemaining(pool))}`;
}

function saveCharge() {
  const pool = poolById(chargingPoolId);
  if (!pool) return;
  if (chargeAmount <= 0) {
    toast('추가할 금액을 넣어 주세요.');
    $('#fChargeAmount').focus();
    return;
  }
  pool.topups.push({
    id: uid('topup'),
    amount: Math.round(chargeAmount),
    date: $('#fChargeDate').value || todayISO(),
    memo: ($('#fChargeMemo').value || '').trim().slice(0, 60),
    createdAt: Date.now(),
  });
  save();
  const amount = chargeAmount;
  hide('#chargeWrap');
  ui.poolId = pool.id;
  ui.historyOpen = true;
  renderAll();
  toast(`${won(amount)}을 추가했어요`);
}

/* ── 백업·복원 ───────────────────────── */
function openMore() {
  const photos = state.visits.reduce((s, v) => s + v.photos.length, 0);
  $('#moreInfo').textContent = `사용가능액 ${state.pools.length}개 · 진료 기록 ${state.visits.length}건 · 사진 ${photos}장`;
  show('#moreWrap');
}

function backup() {
  const payload = {
    app: 'hospital-note',
    version: 1,
    exportedAt: new Date().toISOString(),
    pools: state.pools,
    visits: state.visits,
  };
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `hospital-note-backup-${todayISO()}.json`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
  hide('#moreWrap');
  toast('백업 파일을 내려받았어요');
}

async function restoreFrom(file) {
  let data;
  try {
    data = JSON.parse(await file.text());
  } catch (err) {
    toast('백업 파일을 읽을 수 없어요.');
    return;
  }
  if (!data || (!Array.isArray(data.pools) && !Array.isArray(data.visits))) {
    toast('병원노트 백업 파일이 아니에요.');
    return;
  }
  const pools = normalisePools(Array.isArray(data.pools) ? data.pools : []);
  const visits = normaliseVisits(Array.isArray(data.visits) ? data.visits : []);
  askConfirm(
    '백업으로 복원할까요?',
    `지금 기록 ${state.visits.length}건이 백업 내용 ${visits.length}건으로 바뀌어요. 사용가능액도 함께 되살아납니다.`,
    () => {
      state.pools = pools;
      state.visits = visits;
      ui.poolId = pools.length ? pools[0].id : null;
      ui.historyOpen = false;
      ui.target = 'all';
      ui.mode = 'all';
      ui.q = '';
      $('#searchInput').value = '';
      save();
      hide('#moreWrap');
      renderAll();
      toast('백업으로 복원했어요');
    },
  );
}

/* ── 확인 창 ───────────────────────── */
function askConfirm(title, desc, onOk) {
  $('#confirmTitle').textContent = title;
  $('#confirmDesc').textContent = desc;
  confirmAction = onOk;
  show('#confirmWrap');
}

/* ── 오버레이 ───────────────────────── */
function show(sel) {
  const el = $(sel);
  el.hidden = false;
  updateLock();
}
function hide(sel) {
  const el = $(sel);
  el.hidden = true;
  updateLock();
}
function updateLock() {
  const open = $$('.overlay').some((el) => !el.hidden) || !$('#zoomWrap').hidden;
  document.body.classList.toggle('locked', open);
}
function closeAll() {
  $$('.overlay').forEach((el) => { el.hidden = true; });
  $('#zoomWrap').hidden = true;
  updateLock();
}

function openZoom(src) {
  $('#zoomImg').src = src;
  $('#zoomWrap').hidden = false;
  updateLock();
}
function closeZoom() {
  $('#zoomWrap').hidden = true;
  $('#zoomImg').removeAttribute('src');
  updateLock();
}

/* ── 이벤트 연결 ───────────────────────── */
function bindEvents() {
  // 사용가능액 카드
  $('#chargeBtn').addEventListener('click', () => openCharge(activePool() ? activePool().id : null));
  $('#poolEmptyAdd').addEventListener('click', () => openPoolSheet(null));
  $('#poolTabs').addEventListener('click', (e) => {
    const tab = e.target.closest('[data-pool]');
    if (tab) {
      ui.poolId = tab.dataset.pool;
      renderPools();
      return;
    }
    if (e.target.closest('[data-pool-add]')) openPoolSheet(null);
  });
  $('#historyToggle').addEventListener('click', () => {
    ui.historyOpen = !ui.historyOpen;
    renderPools();
  });
  $('#poolEdit').addEventListener('click', () => {
    const pool = activePool();
    if (pool) openPoolSheet(pool.id);
  });
  $('#poolDelete').addEventListener('click', deletePool);

  // 다음 예약
  $('#nextCard').addEventListener('click', () => {
    const id = $('#nextCard').dataset.visit;
    if (id) openDetail(id);
  });

  // 요약 → 실비 미청구 필터
  $('#sumUnclaimedBtn').addEventListener('click', () => {
    ui.mode = ui.mode === 'unclaimed' ? 'all' : 'unclaimed';
    renderFilters();
    renderList();
    if (window.innerWidth < 960) {
      $('.main').scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  });

  // 필터
  $('#targetFilters').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-target]');
    if (!b) return;
    ui.target = b.dataset.target;
    renderFilters();
    renderList();
  });
  $('#modeFilters').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-mode]');
    if (!b) return;
    ui.mode = b.dataset.mode;
    renderFilters();
    renderList();
  });

  // 검색
  let searchTimer = null;
  $('#searchInput').addEventListener('input', (e) => {
    const value = e.target.value;
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      ui.q = value;
      renderFilters();
      renderList();
    }, 120);
  });
  $('#searchClear').addEventListener('click', () => {
    $('#searchInput').value = '';
    ui.q = '';
    renderFilters();
    renderList();
    $('#searchInput').focus();
  });
  $('#emptyReset').addEventListener('click', () => {
    ui.target = 'all';
    ui.mode = 'all';
    ui.q = '';
    $('#searchInput').value = '';
    renderFilters();
    renderList();
  });

  // 목록 → 상세
  $('#visitList').addEventListener('click', (e) => {
    const btn = e.target.closest('[data-open]');
    if (btn) openDetail(btn.dataset.open);
  });

  // 추가·수정 시트
  $('#addBtn').addEventListener('click', () => openVisit(null));
  $('#visitClose').addEventListener('click', () => { hide('#visitWrap'); form = null; });
  $('#visitSave').addEventListener('click', () => saveVisit());

  $('#targetSeg').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-target]');
    if (!b || !form) return;
    form.target = b.dataset.target;
    setSeg('#targetSeg', 'target', form.target);
  });
  $('#fDate').addEventListener('change', (e) => { if (form) form.date = e.target.value; });
  $('#fTime').addEventListener('change', (e) => { if (form) form.time = e.target.value; });
  $('#nowBtn').addEventListener('click', () => {
    if (!form) return;
    form.date = todayISO();
    form.time = nowHM();
    $('#fDate').value = form.date;
    $('#fTime').value = form.time;
    toast('지금 시각으로 채웠어요');
  });
  $('#fHospital').addEventListener('input', (e) => { if (form) form.hospital = e.target.value; });
  $('#hospitalChips').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-hospital]');
    if (!b || !form) return;
    form.hospital = b.dataset.hospital;
    $('#fHospital').value = form.hospital;
  });
  $('#fItem').addEventListener('input', (e) => { if (form) form.item = e.target.value; });
  $('#fCost').addEventListener('input', (e) => {
    if (!form) return;
    const raw = digitsOnly(e.target.value);
    form.cost = raw ? Number(raw) : 0;
    e.target.value = raw ? comma(form.cost) : '';
    renderPayState();
  });
  $('#fAnnualCost').addEventListener('input', (e) => {
    if (!form) return;
    const raw = digitsOnly(e.target.value);
    form.annualCost = raw ? Number(raw) : 0;
    e.target.value = raw ? comma(form.annualCost) : '';
    renderAnnualCalc();
  });
  $('#fAnnualStart').addEventListener('change', (e) => {
    if (!form) return;
    form.annualStart = e.target.value;
    renderAnnualCalc();
  });
  $('#fAnnualEnd').addEventListener('change', (e) => {
    if (!form) return;
    form.annualEnd = e.target.value;
    renderAnnualCalc();
  });
  $('#annualQuick').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-months]');
    if (!b || !form) return;
    const start = form.annualStart || form.date || todayISO();
    form.annualStart = start;
    form.annualEnd = addMonthsISO(start, Number(b.dataset.months));
    $('#fAnnualStart').value = form.annualStart;
    $('#fAnnualEnd').value = form.annualEnd;
    renderAnnualCalc();
  });
  $('#paySeg').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-pay]');
    if (!b || !form) return;
    form.payMode = b.dataset.pay;
    if (form.payMode === 'pool' && !form.poolId && state.pools.length) form.poolId = state.pools[0].id;
    setSeg('#paySeg', 'pay', form.payMode);
    renderPoolPick();
    renderPayState();
  });
  $('#poolPickChips').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-pick-pool]');
    if (!b || !form) return;
    form.poolId = b.dataset.pickPool;
    renderPoolPick();
    renderPayState();
  });
  $('#reimbSeg').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-reimb]');
    if (!b || !form) return;
    form.reimb = b.dataset.reimb;
    setSeg('#reimbSeg', 'reimb', form.reimb);
  });
  $('#fNextDate').addEventListener('change', (e) => {
    if (!form) return;
    form.nextDate = e.target.value;
    renderNextCalc();
  });
  $('#fNextTime').addEventListener('change', (e) => {
    if (!form) return;
    form.nextTime = e.target.value;
    renderNextCalc();
  });
  $('#fMemo').addEventListener('input', (e) => { if (form) form.memo = e.target.value; });

  // 사진
  $('#photoInput').addEventListener('change', async (e) => {
    const files = Array.from(e.target.files || []);
    e.target.value = '';
    if (files.length && form) await handlePhotoFiles(files);
  });
  $('#photoGrid').addEventListener('click', (e) => {
    if (!form) return;
    const add = e.target.closest('#photoAdd');
    if (add) { $('#photoInput').click(); return; }
    const del = e.target.closest('[data-remove]');
    if (del) {
      form.photos.splice(Number(del.dataset.remove), 1);
      renderPhotos();
      return;
    }
    const photo = e.target.closest('[data-photo]');
    if (photo) openZoom(form.photos[Number(photo.dataset.photo)]);
  });

  // 상세
  $('#detailClose').addEventListener('click', () => { hide('#detailWrap'); detailId = null; });
  $('#detailReimb').addEventListener('click', toggleReimb);
  $('#detailEdit').addEventListener('click', () => {
    const id = detailId;
    hide('#detailWrap');
    detailId = null;
    openVisit(id);
  });
  $('#detailDelete').addEventListener('click', () => {
    const v = state.visits.find((x) => x.id === detailId);
    if (!v) return;
    askConfirm('이 진료 기록을 삭제할까요?', `${v.hospital || '진료'} · ${fmtFull(v.date)} · ${won(v.cost)} 기록을 지웁니다.`, () => {
      state.visits = state.visits.filter((x) => x.id !== v.id);
      save();
      hide('#detailWrap');
      detailId = null;
      renderAll();
      toast('삭제했어요');
    });
  });
  $('#detailBody').addEventListener('click', (e) => {
    const b = e.target.closest('[data-zoom]');
    const v = state.visits.find((x) => x.id === detailId);
    if (b && v) openZoom(v.photos[Number(b.dataset.zoom)]);
  });

  // 금액 추가
  $('#chargeClose').addEventListener('click', () => hide('#chargeWrap'));
  $('#chargeSave').addEventListener('click', saveCharge);
  $('#fChargeAmount').addEventListener('input', (e) => {
    const raw = digitsOnly(e.target.value);
    chargeAmount = raw ? Number(raw) : 0;
    e.target.value = raw ? comma(chargeAmount) : '';
    renderChargePreview();
  });
  $('#chargeChips').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-amount]');
    if (!b) return;
    chargeAmount += Number(b.dataset.amount);
    $('#fChargeAmount').value = comma(chargeAmount);
    renderChargePreview();
  });
  $('#fChargeDate').addEventListener('change', renderChargePreview);

  // 사용가능액 등록·수정
  $('#poolClose').addEventListener('click', () => hide('#poolWrap'));
  $('#poolSave').addEventListener('click', savePool);
  $('#fPoolAmount').addEventListener('input', (e) => {
    const raw = digitsOnly(e.target.value);
    poolDraftAmount = raw ? Number(raw) : 0;
    e.target.value = raw ? comma(poolDraftAmount) : '';
    renderPoolCalc();
  });
  $('#poolAmountChips').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-amount]');
    if (!b) return;
    poolDraftAmount = Number(b.dataset.amount);
    $('#fPoolAmount').value = comma(poolDraftAmount);
    renderPoolCalc();
  });

  // 사진 확대
  $('#zoomClose').addEventListener('click', closeZoom);
  $('#zoomWrap').addEventListener('click', (e) => {
    if (e.target.id === 'zoomWrap') closeZoom();
  });

  // 백업·복원
  $('#moreBtn').addEventListener('click', openMore);
  $('#moreClose').addEventListener('click', () => hide('#moreWrap'));
  $('#backupBtn').addEventListener('click', backup);
  $('#restoreBtn').addEventListener('click', () => $('#restoreInput').click());
  $('#restoreInput').addEventListener('change', async (e) => {
    const file = (e.target.files || [])[0];
    e.target.value = '';
    if (file) await restoreFrom(file);
  });

  // 확인 창
  $('#confirmCancel').addEventListener('click', () => {
    hide('#confirmWrap');
    confirmAction = null;
  });
  $('#confirmOk').addEventListener('click', () => {
    const action = confirmAction;
    confirmAction = null;
    hide('#confirmWrap');
    if (action) action();
  });

  // 오버레이 바깥 누르면 닫기 (시트 제외)
  $$('.overlay').forEach((overlay) => {
    overlay.addEventListener('mousedown', (e) => {
      if (e.target !== overlay) return;
      if (overlay.id === 'confirmWrap') {
        hide('#confirmWrap');
        confirmAction = null;
      } else if (overlay.id === 'zoomWrap') {
        closeZoom();
      } else {
        overlay.hidden = true;
        updateLock();
      }
    });
  });

  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Escape') return;
    if (!$('#zoomWrap').hidden) { closeZoom(); return; }
    if (!$('#confirmWrap').hidden) { hide('#confirmWrap'); confirmAction = null; return; }
    const openSheet = ['#detailWrap', '#visitWrap', '#chargeWrap', '#poolWrap', '#moreWrap']
      .map((s) => $(s)).find((el) => el && !el.hidden);
    if (openSheet) {
      openSheet.hidden = true;
      updateLock();
      if (openSheet.id === 'detailWrap') detailId = null;
      if (openSheet.id === 'visitWrap') form = null;
    }
  });
}

/* HTML 이스케이프 */
function esc(value) {
  return String(value == null ? '' : value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

/* ── 시작 ───────────────────────── */
function init() {
  bindEvents();
  ui.poolId = state.pools.length ? state.pools[0].id : null;
  renderAll();
  document.documentElement.dataset.ready = '1';
  if ('serviceWorker' in navigator && /^https?:$/.test(location.protocol)) {
    window.addEventListener('load', () => {
      navigator.serviceWorker.register('./sw.js').catch(() => {});
    });
  }
}

init();

/* 테스트·디버그용 (읽기 전용 참조) */
window.__hospital = {
  get state() { return state; },
  get form() { return form; },
  get ui() { return ui; },
  poolById, poolTotal, poolSpent, poolRemaining, ledger, balanceForVisit,
  nextAppointment, activePool, save,
};
