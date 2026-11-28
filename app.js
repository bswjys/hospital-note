'use strict';

/* 병원노트 — 진료비 · 사용가능액(바우처/선결제) 관리
   모든 기록은 이 기기의 localStorage 에만 저장됩니다. 서버 전송 없음. */

const KEY = 'hospitalnote.v1';
const UI_KEY = 'hospitalnote.ui';
const MAX_PHOTOS = 2;
const MAX_PHOTO_PX = 900;
const WEEKDAYS = ['일', '월', '화', '수', '목', '금', '토'];

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

/* id 생성기 — 저장 데이터를 읽는 시점에도 쓸 수 있게 맨 위에 둔다. */
let seq = 0;
function uid(prefix) {
  seq += 1;
  return `${prefix}-${Date.now().toString(36)}-${seq}`;
}

/* ── 저장 ───────────────────────── */
function blankState() {
  return { version: 2, pools: [], annuals: [], visits: [], v7Merged: true };
}

function load() {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return blankState();
    const data = JSON.parse(raw);
    if (!data || typeof data !== 'object') return blankState();
    const pools = normalisePools(Array.isArray(data.pools) ? data.pools : []);
    const annuals = normaliseAnnuals(Array.isArray(data.annuals) ? data.annuals : []);
    const visits = normaliseVisits(Array.isArray(data.visits) ? data.visits : []);
    /* v7 1회성 정리 — 위에서 정리한 뒤에는 플래그를 남겨 다시 건드리지 않는다. */
    const cleaned = data.v7Merged === true;
    if (!cleaned) mergeDuplicateVoucher(pools, annuals, visits);
    const next = { version: 2, pools, annuals: adoptLegacyAnnuals(annuals, visits), visits, v7Merged: true };
    if (!cleaned) {
      // 정리 결과를 바로 저장해, 새로고침해도 같은 정리가 다시 돌지 않게 한다.
      try { localStorage.setItem(KEY, JSON.stringify(next)); } catch (err) { /* 저장 실패해도 화면은 그대로 */ }
    }
    return next;
  } catch (err) {
    return blankState();
  }
}

/* 같은 돈을 두 번 적어 둔 상태(사용 내역이 있는 사용가능액 + 사용 0건인 금액형 연간권)를
   결제권 한 개로 정리한다. 계산이 맞는 사용가능액의 금액·진료 기록 연결은 그대로 두고
   이름과 이용 기간만 연간권 것을 가져온 뒤, 중복 연간권은 지운다. */
function mergeDuplicateVoucher(pools, annuals, visits) {
  if (pools.length !== 1 || annuals.length !== 1) return false;
  const pool = pools[0];
  const pass = annuals[0];
  if (pass.mode !== 'amount') return false;
  if ((pass.topups || []).length) return false;
  const used = visits
    .filter((v) => v.payMode === 'annual' && v.annualId === pass.id)
    .reduce((sum, v) => sum + (Number(v.cost) || 0), 0);
  if (used > 0) return false;
  const poolBase = Number(pool.base) || 0;
  const chargedSum = (pool.topups || []).reduce((sum, t) => sum + (Number(t.amount) || 0), 0);
  if (poolBase + chargedSum <= 0) return false;

  const merged = {
    id: pass.id,
    name: pass.name,
    mode: 'amount',
    base: poolBase,
    baseCount: 0,
    startDate: pass.startDate || pool.startDate,
    endDate: pass.endDate || '',
    topups: (pool.topups || []).map((t) => ({ ...t, count: 0 })),
    createdAt: pool.createdAt || pass.createdAt,
  };

  pools.splice(0, pools.length);
  annuals.splice(0, annuals.length, merged);
  visits.forEach((v) => {
    if (v.payMode === 'pool' && v.poolId === pool.id) {
      v.payMode = 'annual';
      v.annualId = merged.id;
      v.poolId = null;
    }
  });
  return true;
}

function normalisePools(pools) {
  return pools
    .filter((p) => p && typeof p === 'object')
    .map((p) => ({
      id: String(p.id || uid('pool')),
      name: String(p.name || '사용가능액').slice(0, 30),
      base: Math.max(0, Math.round(Number(p.base) || 0)),
      paid: Math.max(0, Math.round(Number(p.paid) || 0)),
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
      kind: v.kind === 'pharmacy' ? 'pharmacy' : 'hospital',
      hospital: String(v.hospital || '').slice(0, 60),
      item: String(v.item || '').slice(0, 80),
      rxHospital: String(v.rxHospital || '').slice(0, 60),
      cost: Math.max(0, Math.round(Number(v.cost) || 0)),
      annualCost: Math.max(0, Math.round(Number(v.annualCost != null ? v.annualCost : v.annualAmount) || 0)),
      annualCount: Math.max(0, Math.round(Number(v.annualCount) || 0)),
      annualStart: String(v.annualStart || ''),
      annualEnd: String(v.annualEnd || ''),
      annualId: v.annualId ? String(v.annualId) : null,
      payMode: v.payMode === 'oneoff' ? 'oneoff' : v.payMode === 'annual' ? 'annual' : 'pool',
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

function normaliseAnnuals(annuals) {
  return annuals
    .filter((a) => a && typeof a === 'object')
    .map((a) => ({
      id: String(a.id || uid('annual')),
      name: String(a.name || '연간 결제권').slice(0, 30),
      mode: a.mode === 'count' ? 'count' : 'amount',
      base: Math.max(0, Math.round(Number(a.base != null ? a.base : a.amount) || 0)),
      baseCount: Math.max(0, Math.round(Number(a.baseCount) || 0)),
      paid: Math.max(0, Math.round(Number(a.paid) || 0)),
      startDate: String(a.startDate || todayISO()),
      endDate: String(a.endDate || ''),
      topups: (Array.isArray(a.topups) ? a.topups : [])
        .filter((t) => t && typeof t === 'object')
        .map((t) => ({
          id: String(t.id || uid('topup')),
          amount: Math.max(0, Math.round(Number(t.amount) || 0)),
          count: Math.max(0, Math.round(Number(t.count) || 0)),
          date: String(t.date || todayISO()),
          memo: String(t.memo || '').slice(0, 60),
          createdAt: Number(t.createdAt) || Date.now(),
        })),
      createdAt: Number(a.createdAt) || Date.now(),
    }));
}

/* v2·v3 기록에 annualCost(annualAmount) 로 남아 있던 연간권 금액을 실제 차감 가능한 연간권으로 이어 준다. */
function adoptLegacyAnnuals(annuals, visits) {
  visits.forEach((v) => {
    const cost = Number(v.annualCost) || 0;
    if (cost <= 0) return;
    if (v.annualId && annuals.some((a) => a.id === v.annualId)) return;
    const start = v.annualStart || v.date || todayISO();
    const end = v.annualEnd || '';
    let pass = annuals.find((a) => a.base === cost && a.startDate === start && a.endDate === end);
    if (!pass) {
      pass = {
        id: uid('annual'),
        name: `${v.hospital ? `${v.hospital} ` : ''}연간권`.slice(0, 30),
        mode: 'amount',
        base: cost,
        baseCount: 0,
        startDate: start,
        endDate: end,
        topups: [],
        createdAt: v.createdAt || Date.now(),
      };
      annuals.push(pass);
    }
    v.annualId = pass.id;
  });
  return annuals;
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
  return !!(v && (Number(v.annualCost) > 0 || v.annualStart || v.annualEnd
    || (v.payMode === 'annual' && v.annualId)));
}
function annualRange(v) {
  let start = v.annualStart;
  let end = v.annualEnd;
  if ((!start || !end) && v.annualId) {
    const pass = annualById(v.annualId);
    if (pass) {
      start = start || pass.startDate;
      end = end || pass.endDate;
    }
  }
  if (start && end) return `${fmtDot(start)} ~ ${fmtDot(end)}`;
  if (end) return `~ ${fmtDot(end)}`;
  if (start) return `${fmtDot(start)} ~`;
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
/* 기록 종류 — v7까지의 기록은 모두 병원 기록(kind 없음)으로 본다. */
function isPharmacy(v) { return !!(v && v.kind === 'pharmacy'); }
function placeFallback(v) { return isPharmacy(v) ? '약국' : '병원'; }
/* 병원비·약국비는 '실제로 돈을 낸' 기록만 센다.
   결제권(연간권)·사용가능액에서 차감한 진료는 빼고, 그 돈은 충전 사용 내역의 '사용한 금액'에 들어 있다. */
function paidCostOfKind(pharmacy) {
  return state.visits
    .filter((v) => isPharmacy(v) === !!pharmacy && v.payMode === 'oneoff')
    .reduce((sum, v) => sum + (Number(v.cost) || 0), 0);
}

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
/* 전체 요약은 사용가능액과 금액형 결제권을 함께 센다 — 어느 한쪽만 있으면 그쪽 숫자 그대로다. */
function allVouchersTotal() {
  return allTotal() + state.annuals.filter((a) => !annualIsCount(a)).reduce((s, a) => s + annualTotal(a), 0);
}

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
  for (const pass of state.annuals) {
    const hit = annualLedger(pass).find((e) => e.type === 'visit' && e.id === visitId);
    if (hit) return hit.balance;
  }
  return null;
}

/* ── 연간 결제권 계산 ───────────────────────── */
function annualById(id) { return state.annuals.find((a) => a.id === id) || null; }

/* 금액형·횟수형을 같은 잔액 계산으로 다루고, 화면에서는 각자의 단위로 보여 준다. */
function annualIsCount(pass) { return !!pass && pass.mode === 'count'; }
function countFmt(n) {
  const v = Math.round(Number(n) || 0);
  return `${v.toLocaleString('ko-KR')}회`;
}
function unitFmt(pass, n) { return annualIsCount(pass) ? countFmt(n) : won(n); }
function annualUsesOf(v) { return Math.max(0, Math.round(Number(v && v.annualCount) || 0)); }

function annualCharged(pass) {
  return (pass.topups || []).reduce((sum, t) => sum + t.amount, 0);
}
function annualCountCharged(pass) {
  return (pass.topups || []).reduce((sum, t) => sum + (Number(t.count) || 0), 0);
}
function annualTotal(pass) {
  return annualIsCount(pass)
    ? (Number(pass.baseCount) || 0) + annualCountCharged(pass)
    : (Number(pass.base) || 0) + annualCharged(pass);
}
function annualSpent(pass) {
  return state.visits
    .filter((v) => v.payMode === 'annual' && v.annualId === pass.id)
    .reduce((sum, v) => sum + (annualIsCount(pass) ? annualUsesOf(v) : v.cost), 0);
}
function annualRemaining(pass) {
  return annualTotal(pass) - annualSpent(pass);
}

/* 실제 결제 금액 — 보너스 충전이 붙어 액면과 다르게 샀을 때 적어 두는 값.
   비워 두면 액면(총 충전액·총 횟수)과 같은 돈으로 본다. */
function poolPaidValue(pool) {
  const paid = Math.max(0, Math.round(Number(pool.paid) || 0));
  return paid > 0 ? paid : poolTotal(pool);
}
function annualPaidValue(pass) {
  const paid = Math.max(0, Math.round(Number(pass.paid) || 0));
  if (paid > 0) return paid;
  return annualIsCount(pass) ? (Number(pass.base) || 0) : annualTotal(pass);
}
function balanceForAnnualVisit(visitId) {
  for (const pass of state.annuals) {
    const hit = annualLedger(pass).find((e) => e.type === 'visit' && e.id === visitId);
    if (hit) return hit.balance;
  }
  return null;
}
/* 남은 금액(원) 합계 — 횟수형 연간권은 금액이 아니라 횟수라서 여기에 넣지 않는다. */
function allAnnualRemaining() {
  return state.annuals.filter((a) => !annualIsCount(a)).reduce((s, a) => s + annualRemaining(a), 0);
}

function annualLedger(pass) {
  const count = annualIsCount(pass);
  const events = [];
  if (count ? pass.baseCount > 0 : pass.base > 0) {
    events.push({
      type: 'base', date: pass.startDate || todayISO(), time: '00:00',
      createdAt: 0, amount: count ? pass.baseCount : pass.base, label: '처음 등록',
    });
  }
  (pass.topups || []).forEach((t) => {
    const amount = count ? (Number(t.count) || 0) : t.amount;
    if (amount <= 0) return;
    events.push({
      type: 'charge', id: t.id, date: t.date, time: '00:00',
      createdAt: t.createdAt, amount, memo: t.memo || (count ? '횟수 추가' : '금액 추가'),
    });
  });
  state.visits
    .filter((v) => v.payMode === 'annual' && v.annualId === pass.id)
    .forEach((v) => {
      const amount = count ? annualUsesOf(v) : v.cost;
      if (amount <= 0) return;
      events.push({
        type: 'visit', id: v.id, date: v.date, time: timeLabel(v.time) || '00:00',
        createdAt: v.createdAt, amount: -amount, visit: v,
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

function nextAppointment() {
  const today = todayISO();
  const upcoming = state.visits
    .filter((v) => !isPharmacy(v) && v.nextDate && v.nextDate >= today)
    .sort((a, b) => {
      const ka = `${a.nextDate} ${a.nextTime || '99:99'}`;
      const kb = `${b.nextDate} ${b.nextTime || '99:99'}`;
      return ka < kb ? -1 : ka > kb ? 1 : 0;
    });
  return upcoming[0] || null;
}

function activePool() {
  if (!state.pools.length) return null;
  const pick = poolById(ui.voucherId);
  return pick || state.pools[0];
}

/* 지금 고른 충전 수단 — 일반 사용가능액·연간 결제권 중 하나. 결제권(연간권)이 있으면 그것을 먼저 보여 준다. */
function activeVoucher() {
  if (ui.voucherId) {
    const pass = annualById(ui.voucherId);
    if (pass) return { kind: 'annual', data: pass };
    const pool = poolById(ui.voucherId);
    if (pool) return { kind: 'pool', data: pool };
  }
  if (state.annuals.length) return { kind: 'annual', data: state.annuals[0] };
  if (state.pools.length) return { kind: 'pool', data: state.pools[0] };
  return null;
}

function allVouchersRemaining() { return allRemaining() + allAnnualRemaining(); }

/* ── 화면 상태 ───────────────────────── */
const ui = {
  voucherId: null,
  target: 'all',
  mode: 'all',
  q: '',
  summaryOpen: true,
  poolsOpen: true,
};

/* 화면 취향(카드 접힘)은 기록과 따로 저장해 새로고침해도 그대로 둔다. */
function readUiPrefs() {
  try {
    const raw = localStorage.getItem(UI_KEY);
    const data = raw ? JSON.parse(raw) : null;
    return {
      summaryOpen: !(data && data.summaryOpen === false),
      poolsOpen: !(data && data.poolsOpen === false),
    };
  } catch (err) {
    return { summaryOpen: true, poolsOpen: true };
  }
}
function writeUiPrefs() {
  try {
    localStorage.setItem(UI_KEY, JSON.stringify({
      summaryOpen: ui.summaryOpen,
      poolsOpen: ui.poolsOpen,
    }));
  } catch (err) {
    /* 저장 실패해도 화면은 그대로 동작 */
  }
}

let form = null;          // 진료 입력 중인 값
let detailId = null;      // 열린 상세
let chargingTarget = { kind: 'pool', id: null };
let chargeAmount = 0;
let editingPoolId = null;
let poolDraftAmount = 0;
let poolDraftPaid = 0;
let editingAnnualId = null;
let annualDraftAmount = 0;
let annualDraftPaid = 0;
let annualDraftMode = 'amount';
let annualDraftCount = 0;
let annualDetailId = null;
let annualFromVisit = false;
let confirmAction = null;

/* ── 렌더 ───────────────────────── */
function renderAll() {
  renderPools();
  renderNext();
  renderSummary();
  renderFilters();
  renderList();
  renderAnnualBar();
}

/* 하단 바로가기 바 — 연간권 개수와 남은 잔액(금액·횟수)을 함께 보여 준다. */
function renderAnnualBar() {
  const btn = $('#annualBarBtn');
  const meta = $('#annualBarMeta');
  if (!btn || !meta) return;
  const n = state.annuals.length;
  if (!n) {
    meta.textContent = '등록하기';
    btn.classList.add('is-empty');
    return;
  }
  btn.classList.remove('is-empty');
  const money = state.annuals.filter((a) => !annualIsCount(a));
  const counts = state.annuals.filter((a) => annualIsCount(a));
  const bits = [];
  if (money.length) bits.push(won(money.reduce((s, a) => s + annualRemaining(a), 0)));
  if (counts.length) bits.push(countFmt(counts.reduce((s, a) => s + annualRemaining(a), 0)));
  meta.textContent = `${n}건 · ${bits.join(' · ')}`;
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
  const has = state.pools.length + state.annuals.length > 0;
  const open = ui.poolsOpen;
  $('#poolContent').hidden = !open;

  const chip = $('#poolChip');
  chip.hidden = open || !has;
  chip.textContent = has ? `남은 금액 ${won(allVouchersRemaining())}` : '';
  $('#poolToggle').setAttribute('aria-expanded', String(open));
  $('#chargeBtn').hidden = !has;

  $('#poolEmpty').hidden = has;
  $('#poolBody').hidden = !has;
  if (!open || !has) {
    if (!has) {
      $('#poolTabs').innerHTML = '';
      $('#poolBody').hidden = true;
      $('#poolEmpty').hidden = false;
    }
    return;
  }

  const voucher = activeVoucher();
  if (!voucher) return;
  ui.voucherId = voucher.data.id;
  const isAnnual = voucher.kind === 'annual';
  const count = isAnnual && annualIsCount(voucher.data);
  const total = isAnnual ? annualTotal(voucher.data) : poolTotal(voucher.data);
  const spent = isAnnual ? annualSpent(voucher.data) : poolSpent(voucher.data);
  const remain = total - spent;
  const fmt = (n) => (count ? countFmt(n) : won(n));

  // 결제권(보라색)이 먼저, 사용가능액(기본 버킷)은 그 뒤에 이어진다.
  $('#poolTabs').innerHTML = state.annuals.map((a) => {
    const st = annualStatus(a.endDate);
    return `
    <button type="button" class="pool-tab annual-tab" role="tab" data-annual-tab="${esc(a.id)}"
      aria-selected="${isAnnual && a.id === voucher.data.id}">🎫 ${esc(a.name)}${st ? ` · ${esc(st.label)}` : ''}</button>`;
  }).join('') + state.pools.map((p) => `
    <button type="button" class="pool-tab" role="tab" data-pool="${esc(p.id)}"
      aria-selected="${!isAnnual && p.id === voucher.data.id}">${esc(p.name)}</button>
  `).join('') + `
    <button type="button" class="pool-tab add" data-pool-add="1">＋ 추가</button>
  `;

  $('#poolTotalLabel').textContent = isAnnual ? (count ? '총 횟수' : '총 충전액') : '총 사용가능액';
  $('#poolSpentLabel').textContent = count ? '사용한 횟수' : '사용한 금액';
  $('#poolRemainLabel').textContent = count ? '남은 횟수' : '남은 금액';
  // 2×2 요약 — 1행 실제 결제 금액·총 충전액, 2행 사용한 금액·남은 금액
  const paidValue = isAnnual ? annualPaidValue(voucher.data) : poolPaidValue(voucher.data);
  $('#poolPaid').textContent = paidValue > 0 ? won(paidValue) : '—';
  $('#poolTotal').textContent = fmt(total);
  $('#poolSpent').textContent = fmt(spent);

  const remainEl = $('#poolRemain');
  remainEl.textContent = fmt(remain);
  remainEl.classList.toggle('negative', remain < 0);

  const pct = total > 0 ? Math.max(0, Math.min(100, (remain / total) * 100)) : 0;
  const bar = $('#poolBar');
  bar.style.width = `${pct}%`;
  bar.classList.toggle('low', pct > 0 && pct < 20);
  bar.classList.toggle('empty', pct <= 0);
  $('#poolBarWrap').setAttribute('aria-valuenow', String(Math.round(pct)));

  const period = $('#poolPeriod');
  if (isAnnual) {
    const st = annualStatus(voucher.data.endDate);
    const range = voucher.data.endDate
      ? `${fmtDot(voucher.data.startDate)} ~ ${fmtDot(voucher.data.endDate)}`
      : (voucher.data.startDate ? `${fmtDot(voucher.data.startDate)} ~` : '기간 미정');
    period.hidden = false;
    period.textContent = `${voucher.data.name} · ${range}${st ? ` · ${st.label}` : ''}`;
  } else {
    period.hidden = true;
    period.textContent = '';
  }

  const warn = $('#poolWarn');
  if (remain < 0) {
    warn.hidden = false;
    warn.textContent = isAnnual
      ? (count ? `연간권 횟수보다 ${-remain}회 더 썼어요.` : `연간권 금액보다 ${won(-remain)} 더 썼어요.`)
      : `총 사용가능액보다 ${won(-remain)} 더 썼어요.`;
  } else {
    warn.hidden = true;
  }

  $('#poolCharge').hidden = false;
  $('#poolChargeDot').hidden = false;
  $('#poolCharge').textContent = isAnnual && count ? '횟수 추가' : '금액 추가';
  $('#poolDetail').hidden = !isAnnual;
  $('#poolDetailDot').hidden = !isAnnual;
  $('#poolEdit').textContent = isAnnual ? (count ? '기간·횟수 수정' : '기간·금액 수정') : '이름·처음 금액 수정';
  renderHistory(voucher);
}

function renderHistory(voucher) {
  const list = $('#poolHistory');
  const count = voucher.kind === 'annual' && annualIsCount(voucher.data);
  const unit = count ? '회' : '원';
  const events = (voucher.kind === 'annual' ? annualLedger(voucher.data) : ledger(voucher.data)).slice().reverse();
  if (!events.length) {
    list.innerHTML = '<li class="history-empty">아직 충전·사용 내역이 없어요</li>';
    return;
  }
  list.innerHTML = events.map((e) => {
    if (e.type === 'visit') {
      const v = e.visit;
      return `
        <li class="history-item visit">
          <span class="history-icon" aria-hidden="true">${isPharmacy(v) ? '💊' : '🏥'}</span>
          <span class="history-copy">
            <strong>${esc(v.hospital || placeFallback(v))}</strong>
            <small>${esc(fmtMD(v.date))}${timeLabel(v.time) ? ' ' + esc(timeLabel(v.time)) : ''} 차감</small>
          </span>
          <span class="history-money">
            <strong>-${comma(Math.abs(e.amount))}${unit}</strong>
            <small>잔액 ${comma(e.balance)}${unit}</small>
          </span>
        </li>`;
    }
    const label = e.type === 'base' ? '처음 등록' : (e.memo || (count ? '횟수 추가' : '금액 추가'));
    const when = e.type === 'base'
      ? (voucher.kind === 'annual' ? '연간권 시작' : '사용가능액 시작')
      : `${fmtMD(e.date)} 충전`;
    return `
      <li class="history-item charge">
        <span class="history-icon" aria-hidden="true">＋</span>
        <span class="history-copy">
          <strong>${esc(label)}</strong>
          <small>${esc(when)}</small>
        </span>
        <span class="history-money">
          <strong>+${comma(e.amount)}${unit}</strong>
          <small>잔액 ${comma(e.balance)}${unit}</small>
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
  const remain = allVouchersRemaining();
  $('#sumRemain').textContent = won(remain);
  $('#sumTotal').textContent = won(allVouchersTotal());
  $('#sumHospital').textContent = won(paidCostOfKind(false));
  $('#sumPharmacy').textContent = won(paidCostOfKind(true));
  const pending = state.visits.filter((v) => v.reimb === 'pending').length;
  $('#sumUnclaimed').textContent = `${pending}건`;

  const open = ui.summaryOpen;
  $('#summaryToggle').setAttribute('aria-expanded', String(open));
  $('#summaryGrid').hidden = !open;
  const chip = $('#summaryChip');
  chip.hidden = open;
  chip.textContent = `남은 사용가능액 ${won(remain)}`;
}

/* 검색어는 병원·약국 이름, 처방 약·처방 병원, 메모에서 찾는다. */
function searchHay(v) {
  return `${v.hospital} ${v.item} ${v.rxHospital || ''} ${v.memo}${isPharmacy(v) ? ' 약국' : ''}`.toLowerCase();
}

function visitMatches(v) {
  if (ui.target !== 'all' && v.target !== ui.target) return false;
  if (ui.mode === 'pharmacy') {
    if (!isPharmacy(v)) return false;
  } else if (ui.mode === 'pool' && v.payMode !== 'pool') {
    return false;
  } else if (ui.mode === 'oneoff' && v.payMode !== 'oneoff') {
    return false;
  } else if (ui.mode === 'unclaimed' && v.reimb !== 'pending') {
    return false;
  }
  const q = ui.q.trim().toLowerCase();
  if (q && !searchHay(v).includes(q)) return false;
  return true;
}

function filteredVisits() {
  return state.visits
    .filter(visitMatches)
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
  const modeLabel = { all: '', pool: '차감', oneoff: '일회성', unclaimed: '실비 미청구', pharmacy: '약국' }[ui.mode];
  $('#listCount').textContent = `${[targetLabel, modeLabel].filter(Boolean).join(' · ')} ${items.length}건`;

  list.innerHTML = items.map(visitCard).join('');
  renderEmpty(items.length);
}

function visitCard(v) {
  const pharmacy = isPharmacy(v);
  const pool = v.poolId ? poolById(v.poolId) : null;
  const annualPass = v.annualId ? annualById(v.annualId) : null;
  const countPay = v.payMode === 'annual' && annualIsCount(annualPass);
  const annual = hasAnnual(v);
  const annualOnly = annual && v.cost === 0 && v.payMode !== 'annual';
  const totalLabel = annualOnly ? v.annualCost : v.cost;
  const payLabel = annualOnly
    ? '연간권 등록'
    : v.payMode === 'annual' ? '연간권 차감'
      : v.payMode === 'pool' ? '차감' : '일회성';
  const priceText = countPay && v.cost === 0
    ? countFmt(annualUsesOf(v) || 1)
    : `${comma(totalLabel)}원`;
  const reimbTag = v.reimb === 'pending'
    ? '<span class="reimb-tag pending">실비 청구 전</span>'
    : v.reimb === 'done'
      ? '<span class="reimb-tag done">실비 청구 완료</span>'
      : '';

  /* 잔액은 카드 안쪽 결제권 박스에서만 보여 준다. 맨 아래 잔액 줄은 중복이라 두지 않는다. */
  const foot = [];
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
          ${pharmacy ? '<span class="kind-badge pharmacy">💊 약국</span>' : ''}
          <span class="who ${v.target === 'wife' ? 'who-wife' : 'who-me'}">${whoLabel(v.target)}</span>
          ${reimbTag}
        </span>
        <span class="visit-mid">
          <span class="visit-main">
            <span class="visit-hospital">${esc(v.hospital || placeFallback(v))}</span>
            ${v.item ? `<span class="visit-items">${esc(v.item)}</span>` : ''}
            ${pharmacy && v.rxHospital ? `<span class="visit-rx">처방: ${esc(v.rxHospital)}</span>` : ''}
          </span>
          <span class="visit-cost">
            <strong>${priceText}</strong>
            <span class="pay ${annualOnly || v.payMode === 'annual' ? 'pay-annual' : v.payMode === 'pool' ? 'pay-pool' : 'pay-oneoff'}">${payLabel}</span>
          </span>
        </span>
        ${annualBoxHTML(v, annualOnly, countPay)}
        ${foot.length ? `<span class="visit-foot">${foot.join('<span class="dot" aria-hidden="true"></span>')}</span>` : ''}
      </button>
    </li>`;
}

function annualBoxHTML(v, annualOnly, countPay) {
  if (!hasAnnual(v)) return '';
  const pass = v.annualId ? annualById(v.annualId) : null;
  const count = pass ? annualIsCount(pass) : !!countPay;
  const end = v.annualEnd || (pass ? pass.endDate : '');
  const st = annualStatus(end);
  const range = annualRange(v);
  const name = pass ? pass.name : '연간 결제권';
  let remain = '';
  if (pass) {
    /* 그 진료 직후 당시의 잔액 — 시간순 원장에서 이 기록 바로 뒤 잔액을 쓴다.
       (예: 11.27 11:30 수염 제모 686,400원 차감 후 2,113,600원 → 17:00 보톡스 후 2,060,800원) */
    const atTime = balanceForAnnualVisit(v.id);
    const remainValue = atTime === null ? annualRemaining(pass) : atTime;
    remain = `<span class="annual-remain">${count ? '남은 횟수' : '남은 금액'} ${unitFmt(pass, remainValue)}</span>`;
  } else if (v.annualCost > 0) {
    remain = `<span class="annual-remain">등록 금액 ${won(v.annualCost)}</span>`;
  }
  const badge = st
    ? `<span class="annual-dday${st.expired ? ' expired' : ''}">${esc(st.label)}</span>`
    : '';
  return `
    <span class="visit-annual">
      <span class="annual-top">
        <span class="annual-ico" aria-hidden="true">🎫</span>
        <span class="annual-name">${esc(name)}</span>
        <span class="annual-type">${count ? '횟수형' : '금액형'}</span>
        ${badge}
      </span>
      ${remain}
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
  $('#emptyTitle').textContent = noneAtAll ? '아직 진료·약국 기록이 없어요' : '조건에 맞는 기록이 없어요';
  $('#emptyDesc').innerHTML = noneAtAll
    ? '진료비와 약값을 적어 두면 사용가능액 잔액과<br>실비 청구할 건을 알아서 모아 드려요.'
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
    form.kind = isPharmacy(edit) ? 'pharmacy' : 'hospital';
    form.rxHospital = edit.rxHospital || '';
    // 기록에 연결됐던 사용가능액·연간권을 지운 경우엔 남아 있는 것으로 바꿔 준다.
    if (form.payMode === 'pool' && !poolById(form.poolId)) {
      form.poolId = state.pools.length ? state.pools[0].id : null;
      if (!form.poolId) form.payMode = 'oneoff';
    }
    if (form.payMode === 'annual' && !annualById(form.annualId)) {
      form.annualId = state.annuals.length ? state.annuals[0].id : null;
      if (!form.annualId) form.payMode = state.pools.length ? 'pool' : 'oneoff';
    }
    if (!Number(form.annualCount)) form.annualCount = 1;
  } else {
    const payMode = state.annuals.length ? 'annual' : 'oneoff';
    form = {
      id: null,
      kind: 'hospital',
      target: 'me',
      date: todayISO(),
      time: '',
      hospital: '',
      item: '',
      rxHospital: '',
      cost: 0,
      annualCost: 0,
      annualCount: 1,
      annualStart: '',
      annualEnd: '',
      annualId: payMode === 'annual' && state.annuals.length ? state.annuals[0].id : null,
      payMode,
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

/* 결제권을 골라 바로 진료 기록 작성 — 하단 결제권 바·결제권 상세에서 이어진다. */
function startVisitWithPass(annualId) {
  if (!annualById(annualId)) return;
  hide('#annualPickWrap');
  hide('#annualDetailWrap');
  annualDetailId = null;
  openVisit(null);
  if (!form) return;
  form.payMode = 'annual';
  form.annualId = annualId;
  setSeg('#paySeg', 'pay', 'annual');
  renderPoolPick();
  renderPayState();
}

function openVisitFromAnnual(annualId) {
  startVisitWithPass(annualId);
}

function fillVisitForm() {
  setSeg('#targetSeg', 'target', form.target);
  $('#fDate').value = form.date || todayISO();
  $('#fTime').value = form.time || '';
  $('#fHospital').value = form.hospital || '';
  $('#fItem').value = form.item || '';
  $('#fCost').value = form.cost ? comma(form.cost) : '';
  setSeg('#paySeg', 'pay', form.payMode);
  setSeg('#reimbSeg', 'reimb', form.reimb);
  $('#fNextDate').value = form.nextDate || '';
  $('#fNextTime').value = form.nextTime || '';
  $('#fMemo').value = form.memo || '';
  renderVisitKind();
  renderHospitalChips();
  renderPoolPick();
  renderPayState();
  renderPhotos();
  renderNextCalc();
}

/* 병원 · 약국 선택에 따라 입력칸 이름·안내·칸 구성을 바꾼다. */
const KIND_COPY = {
  hospital: {
    date: '진료 날짜', time: '진료 시간',
    place: '병원명', placePh: '예: 일산차병원',
    item: '진료 항목', itemPh: '예: 산부인과, 초음파',
    photo: '영수증·진료확인서 사진',
    photoHint: '영수증이나 진료확인서를 찍어 두면 실비 청구할 때 편해요.<br>사진을 누르면 크게 볼 수 있어요.',
    memoPh: '예: 피임약 처방, 다음 달 피검사',
    title: '진료 기록',
  },
  pharmacy: {
    date: '약 받은 날짜', time: '약 받은 시간',
    place: '약국명', placePh: '예: 온누리약국, 일산대학약국',
    item: '처방 약 · 내용', itemPh: '예: 감기약 3일분, 피부 연고',
    photo: '영수증·약봉투·처방전 사진',
    photoHint: '영수증이나 약봉투·처방전을 찍어 두면 실비 청구할 때 편해요.<br>사진을 누르면 크게 볼 수 있어요.',
    memoPh: '예: 감기약 3일분, 다음에 또 사기',
    title: '약국 기록',
  },
};

function renderVisitKind() {
  if (!form) return;
  const pharmacy = form.kind === 'pharmacy';
  const copy = pharmacy ? KIND_COPY.pharmacy : KIND_COPY.hospital;
  setSeg('#kindSeg', 'kind', pharmacy ? 'pharmacy' : 'hospital');
  $('#visitTitle').textContent = `${copy.title} ${form.id ? '수정' : '추가'}`;
  $('#fDateLabel').textContent = copy.date;
  $('#fTimeLabelText').textContent = copy.time;
  $('#fHospitalLabel').textContent = copy.place;
  $('#fHospital').placeholder = copy.placePh;
  $('#fItemLabel').textContent = copy.item;
  $('#fItem').placeholder = copy.itemPh;
  $('#photoLabelText').textContent = copy.photo;
  $('#photoHint').innerHTML = copy.photoHint;
  $('#fMemo').placeholder = copy.memoPh;
  $('#rxSection').hidden = !pharmacy;
  $('#fRx').value = form.rxHospital || '';
  // 약국에서는 다음 병원 예약을 받지 않는다.
  $('#nextSection').hidden = pharmacy;
  renderRxChips();
}

/* 약국 기록에서 '어느 병원 처방?'을 최근 병원 이름 3개로 바로 채운다. */
function renderRxChips() {
  const wrap = $('#rxChips');
  if (!wrap) return;
  const seen = [];
  [...state.visits]
    .filter((v) => !isPharmacy(v))
    .sort((a, b) => (b.updatedAt || b.createdAt || 0) - (a.updatedAt || a.createdAt || 0))
    .forEach((v) => {
      const name = (v.hospital || '').trim();
      if (name && !seen.includes(name)) seen.push(name);
    });
  const items = seen.slice(0, 3);
  wrap.innerHTML = items.map((name) => `<button type="button" data-rx="${esc(name)}">${esc(name)}</button>`).join('');
  wrap.hidden = items.length === 0;
}

function renderHospitalChips() {
  const wrap = $('#hospitalChips');
  const wantPharmacy = !!(form && form.kind === 'pharmacy');
  const seen = [];
  [...state.visits]
    .filter((v) => isPharmacy(v) === wantPharmacy)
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

/* 수정 중인 기록이 이 연간권에서 이미 차감한 금액은 잔액에 되돌려 놓고 계산한다. */
function formAnnualRemaining(pass) {
  let remain = annualRemaining(pass);
  if (form && form.id) {
    const old = state.visits.find((v) => v.id === form.id);
    if (old && old.payMode === 'annual' && old.annualId === pass.id) remain += old.cost;
  }
  return remain;
}

function renderAnnualPick() {
  const wrap = $('#annualPickChips');
  const has = state.annuals.length > 0;
  const selectedId = form && form.payMode === 'annual' ? form.annualId : null;
  wrap.innerHTML = state.annuals.map((pass) => {
    const st = annualStatus(pass.endDate);
    const sel = pass.id === selectedId;
    const remain = form ? formAnnualRemaining(pass) : annualRemaining(pass);
    return `<button type="button" role="tab" data-pick-annual="${esc(pass.id)}" aria-selected="${sel}">
      <span aria-hidden="true">🎫</span> ${esc(pass.name)} · ${unitFmt(pass, remain)}${annualIsCount(pass) ? ' 남음' : ''} ${st ? `<span class="pick-dday${st.expired ? ' expired' : ''}">${esc(st.label)}</span>` : ''}
    </button>`;
  }).join('');
  wrap.hidden = !has;
  $('#annualNone').hidden = has;
}

/* 선택한 연간권이 횟수형이면 '차감 횟수' 입력, 금액형이면 비용 기반 차감 */
function renderAnnualUses() {
  const box = $('#annualUsesBox');
  if (!box) return;
  const pass = form && form.payMode === 'annual' && form.annualId ? annualById(form.annualId) : null;
  const count = !!pass && annualIsCount(pass);
  box.hidden = !count;
  if (!count) return;
  const uses = Math.max(1, Math.round(Number(form.annualCount) || 1));
  form.annualCount = uses;
  $('#fAnnualCount').value = String(uses);
  $$('#annualCountChips button').forEach((b) => {
    b.setAttribute('aria-selected', String(Number(b.dataset.uses) === uses));
  });
}

function renderPayState() {
  if (!form) return;
  const mode = form.payMode;
  $('#poolPick').hidden = mode !== 'pool';

  const hint = $('#payHint');
  const pass = mode === 'annual' && form.annualId ? annualById(form.annualId) : null;
  if (mode === 'oneoff') {
    hint.hidden = false;
    hint.textContent = '사용가능액을 건드리지 않고 일회성 병원비로만 기록해요.';
  } else if (mode === 'annual' && !state.annuals.length) {
    hint.hidden = false;
    hint.textContent = '결제권을 먼저 등록해 주세요. 위 ＋ 결제권에서 바로 등록할 수 있어요.';
  } else if (mode === 'annual' && pass && annualIsCount(pass)) {
    hint.hidden = false;
    hint.textContent = '횟수형 연간권이라 차감 횟수만큼 줄어들어요. 비용은 진료비 참고로 남겨요.';
  } else if (mode === 'pool') {
    hint.hidden = false;
    hint.textContent = '예전 기록은 사용가능액에서 차감된 상태예요. 결제 구분을 바꾸면 사용가능액 잔액이 되돌아가요.';
  } else {
    hint.hidden = true;
  }

  const preview = $('#payPreview');
  preview.classList.remove('warn');
  if (mode !== 'pool') {
    preview.textContent = '';
  } else {
    const pool = form.poolId ? poolById(form.poolId) : null;
    if (!pool) {
      preview.textContent = '사용가능액을 먼저 등록해 주세요.';
      preview.classList.add('warn');
    } else {
      const after = formRemaining(pool) - (Number(form.cost) || 0);
      if (after < 0) {
        preview.textContent = `차감 후 잔액 ${won(after)} · 잔액보다 ${won(-after)} 많아요`;
        preview.classList.add('warn');
      } else {
        preview.textContent = `차감 후 잔액 ${won(after)}`;
      }
    }
  }

  renderAnnualPick();
  renderAnnualUses();
  renderAnnualCalc();
}

function renderAnnualCalc() {
  const el = $('#annualCalc');
  const legacy = $('#annualLegacy');
  if (!form) {
    el.textContent = '';
    el.classList.remove('warn');
    if (legacy) legacy.hidden = true;
    return;
  }
  el.classList.remove('warn');
  const pass = form.payMode === 'annual' && form.annualId ? annualById(form.annualId) : null;

  if (pass) {
    const count = annualIsCount(pass);
    const st = annualStatus(pass.endDate);
    const bits = [pass.name];
    if (pass.endDate) bits.push(`${fmtDot(pass.startDate)} ~ ${fmtDot(pass.endDate)}`);
    if (st) bits.push(st.label);
    const before = formAnnualRemaining(pass);
    const delta = count ? Math.max(0, Math.round(Number(form.annualCount) || 0)) : (Number(form.cost) || 0);
    const after = before - delta;
    const label = delta > 0
      ? (count ? '차감 후 남은 횟수' : '차감 후 잔액')
      : (count ? '남은 횟수' : '남은 금액');
    const over = after < 0 ? ` (${count ? `${-after}회` : won(-after)} 더 많아요)` : '';
    el.innerHTML = `${esc(bits.join(' · '))}<br><strong>${esc(label)} ${esc(unitFmt(pass, after))}</strong>${esc(over)}`;
    if (after < 0) el.classList.add('warn');
  } else if (state.annuals.length) {
    const money = allAnnualRemaining();
    const counts = state.annuals.filter((a) => annualIsCount(a))
      .reduce((s, a) => s + annualRemaining(a), 0);
    const bits = [`등록된 연간권 ${state.annuals.length}개`];
    if (state.annuals.some((a) => !annualIsCount(a))) bits.push(`남은 금액 합계 ${won(money)}`);
    if (state.annuals.some((a) => annualIsCount(a))) bits.push(`남은 횟수 합계 ${countFmt(counts)}`);
    el.textContent = bits.join(' · ');
  } else {
    el.textContent = '';
  }

  if (legacy) {
    const cost = Number(form.annualCost) || 0;
    const hasLegacy = cost > 0 || form.annualStart || form.annualEnd;
    legacy.hidden = !hasLegacy;
    if (hasLegacy) {
      const range = form.annualStart && form.annualEnd
        ? ` · ${fmtDot(form.annualStart)} ~ ${fmtDot(form.annualEnd)}` : '';
      legacy.textContent = `이전에 함께 기록한 연간권 ${won(cost)}${range} 정보는 그대로 보관돼요.`;
    }
  }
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

/* ── 사진 자르기(크롭) ─────────────────────────
   사진을 고르면 바로 붙이지 않고, 이 화면에서 자를 곳을 정한 뒤 붙인다.
   · 네 모서리 핸들 + 박스 안쪽 드래그로 자유롭게 조절 (Pointer Events, touch-action: none)
   · 비율 자유 / 1:1 / 3:4 / 4:3 · ↺ 90° 회전
   · `원본 그대로` 또는 `자르기 적용` → JPEG 로 압축해 넘긴다 */
function createCropper(options) {
  const LIMIT = Math.max(120, Number(options.maxSide) || 900);
  const QUALITY = Number(options.quality) || 0.8;
  const WORK_MAX = 1600;      // 자를 때 쓰는 작업 해상도(긴 변)
  const MIN_BOX = 44;         // 박스 최소 크기(화면 px)
  const RATIOS = { '1:1': 1, '3:4': 3 / 4, '4:3': 4 / 3 };
  const onLock = options.onLock || function () {};
  const notify = options.notify || function () {};

  const byId = (id) => document.getElementById(id);

  let queue = [];
  let pos = 0;
  let accept = null;
  let onFail = null;
  let busy = false;
  let wired = false;

  let img = null;             // 지금 사진
  let base = null;            // 회전 전 작업 캔버스
  let rot = 0;                // 0 / 90 / 180 / 270
  let ratio = 'free';
  let box = { x: 0, y: 0, w: 0, h: 0 };   // 화면 px, 프레임 기준
  let k = 1;                  // 작업 px / 화면 px
  let drag = null;

  /* ── 열기 / 닫기 ── */
  function open(files, hooks) {
    const list = Array.from(files || []).filter((f) => f && String(f.type || '').indexOf('image/') === 0);
    if (!list.length) {
      if (hooks && hooks.onError) hooks.onError(null);
      return false;
    }
    queue = list;
    pos = 0;
    busy = false;
    drag = null;
    accept = (hooks && hooks.accept) || function () { return true; };
    onFail = (hooks && hooks.onError) || null;
    wire();
    byId('cropWrap').hidden = false;
    onLock();
    load();
    return true;
  }

  function close() {
    byId('cropWrap').hidden = true;
    queue = [];
    pos = 0;
    drag = null;
    busy = false;
    img = null;
    base = null;
    const cv = byId('cropCanvas');
    if (cv) { cv.width = 0; cv.height = 0; }
    byId('cropInfo').textContent = '';
    byId('cropCount').textContent = '';
    onLock();
  }

  function shown() {
    return !byId('cropWrap').hidden;
  }

  /* ── 사진 읽기 ── */
  function load() {
    if (pos >= queue.length) { close(); return; }
    const file = queue[pos];
    const url = URL.createObjectURL(file);
    const im = new Image();
    im.onload = () => {
      URL.revokeObjectURL(url);
      img = im;
      rot = 0;
      ratio = 'free';
      paintRatios();
      byId('cropCount').textContent = queue.length > 1 ? `${pos + 1} / ${queue.length}` : '';
      base = makeBase(im);
      layout(true);
      autoFit(false);
    };
    im.onerror = () => {
      URL.revokeObjectURL(url);
      if (onFail) onFail(file);
      pos += 1;
      setTimeout(load, 0);
    };
    im.src = url;
  }

  function makeBase(image) {
    const w = image.naturalWidth || image.width || 1;
    const h = image.naturalHeight || image.height || 1;
    const s = Math.min(1, WORK_MAX / Math.max(w, h));
    const cv = document.createElement('canvas');
    cv.width = Math.max(1, Math.round(w * s));
    cv.height = Math.max(1, Math.round(h * s));
    const c = cv.getContext('2d');
    c.fillStyle = '#ffffff';
    c.fillRect(0, 0, cv.width, cv.height);
    c.drawImage(image, 0, 0, cv.width, cv.height);
    return cv;
  }

  function rotSize() {
    return rot % 180
      ? { w: base.height, h: base.width }
      : { w: base.width, h: base.height };
  }

  /* ── 그리기 ── */
  function layout(reset) {
    if (!img || !base) return;
    const stage = byId('cropStage');
    const frameEl = byId('cropFrame');
    const canvasEl = byId('cropCanvas');
    const cs = window.getComputedStyle(stage);
    const aw = Math.max(80, stage.clientWidth - (parseFloat(cs.paddingLeft) || 0) - (parseFloat(cs.paddingRight) || 0));
    const ah = Math.max(80, stage.clientHeight - (parseFloat(cs.paddingTop) || 0) - (parseFloat(cs.paddingBottom) || 0));
    const rs = rotSize();
    const fit = Math.min(aw / rs.w, ah / rs.h);
    const dw = Math.max(1, Math.floor(rs.w * fit));
    const dh = Math.max(1, Math.floor(rs.h * fit));
    k = rs.w / dw;

    const dpr = Math.min(2, window.devicePixelRatio || 1);
    canvasEl.width = Math.max(1, Math.round(dw * dpr));
    canvasEl.height = Math.max(1, Math.round(dh * dpr));
    canvasEl.style.width = dw + 'px';
    canvasEl.style.height = dh + 'px';
    frameEl.style.width = dw + 'px';
    frameEl.style.height = dh + 'px';

    drawCanvas();
    if (reset) resetBox();
  }

  function drawCanvas() {
    const canvasEl = byId('cropCanvas');
    const c = canvasEl.getContext('2d');
    const rs = rotSize();
    c.setTransform(1, 0, 0, 1, 0, 0);
    c.fillStyle = '#ffffff';
    c.fillRect(0, 0, canvasEl.width, canvasEl.height);
    const s = canvasEl.width / rs.w;
    c.translate(canvasEl.width / 2, canvasEl.height / 2);
    c.rotate((rot * Math.PI) / 180);
    c.scale(s, s);
    c.drawImage(base, -base.width / 2, -base.height / 2);
  }

  function frameW() { return parseFloat(byId('cropFrame').style.width) || byId('cropFrame').clientWidth || 1; }
  function frameH() { return parseFloat(byId('cropFrame').style.height) || byId('cropFrame').clientHeight || 1; }

  function paintBox() {
    const b = byId('cropBox');
    b.style.left = box.x + 'px';
    b.style.top = box.y + 'px';
    b.style.width = box.w + 'px';
    b.style.height = box.h + 'px';
    const holds = byId('cropHandles');
    const corners = [['nw', box.x, box.y], ['ne', box.x + box.w, box.y],
      ['sw', box.x, box.y + box.h], ['se', box.x + box.w, box.y + box.h]];
    corners.forEach(([name, x, y]) => {
      const el = holds.querySelector('[data-h="' + name + '"]');
      if (!el) return;
      el.style.left = (x - 22) + 'px';
      el.style.top = (y - 22) + 'px';
    });
    const info = byId('cropInfo');
    if (info) info.textContent = `${Math.round(box.w * k)} × ${Math.round(box.h * k)} px`;
  }

  function setBox(x, y, w, h) {
    const W = frameW();
    const H = frameH();
    w = Math.max(MIN_BOX, Math.min(W, w));
    h = Math.max(MIN_BOX, Math.min(H, h));
    box = {
      x: Math.max(0, Math.min(W - w, x)),
      y: Math.max(0, Math.min(H - h, y)),
      w: w,
      h: h,
    };
    paintBox();
  }

  /* ── 비율 ── */
  function paintRatios() {
    Array.prototype.forEach.call(document.querySelectorAll('#cropRatios button'), (b) => {
      const on = b.dataset.ratio === ratio;
      b.classList.toggle('on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  function applyRatio() {
    const W = frameW();
    const H = frameH();
    const R = RATIOS[ratio];
    if (!R) { paintBox(); return; }
    const cx = box.x + box.w / 2;
    const cy = box.y + box.h / 2;
    let w = Math.min(W, box.w);
    let h = Math.min(H, box.h);
    if (w / h > R) w = h * R; else h = w / R;
    w = Math.max(MIN_BOX, w);
    h = Math.max(MIN_BOX, h);
    setBox(cx - w / 2, cy - h / 2, w, h);
  }

  function pickRatio(name) {
    ratio = name;
    paintRatios();
    applyRatio();
  }

  /* 처음엔 사진 전체를 살짝 남긴 채 잡아, 자를 곳이 눈에 보이게 한다. */
  function resetBox() {
    const W = frameW();
    const H = frameH();
    const pad = Math.max(6, Math.min(16, Math.round(Math.min(W, H) * 0.035)));
    setBox(pad, pad, W - pad * 2, H - pad * 2);
    if (ratio !== 'free') applyRatio();
    else paintBox();
  }

  /* ── 자동 영역 감지 ──
     사진을 작게 줄여 밝기만 보고, 가장자리(배경)와 다른 종이 영역의 네모를 찾는다.
     너무 작거나 사진 전체와 비슷하면 null → 기본 사각형을 그대로 쓴다. */
  function detectPaper() {
    const rs = rotSize();
    const fit = Math.min(1, 160 / Math.max(rs.w, rs.h));
    const w = Math.max(8, Math.round(rs.w * fit));
    const h = Math.max(8, Math.round(rs.h * fit));
    const cv = document.createElement('canvas');
    cv.width = w;
    cv.height = h;
    const c = cv.getContext('2d');
    c.fillStyle = '#ffffff';
    c.fillRect(0, 0, w, h);
    const s = w / rs.w;
    c.translate(w / 2, h / 2);
    c.rotate((rot * Math.PI) / 180);
    c.scale(s, s);
    c.drawImage(base, -base.width / 2, -base.height / 2);
    let px = null;
    try { px = c.getImageData(0, 0, w, h).data; } catch (err) { return null; }
    const lum = new Float32Array(w * h);
    for (let i = 0; i < w * h; i += 1) {
      lum[i] = 0.299 * px[i * 4] + 0.587 * px[i * 4 + 1] + 0.114 * px[i * 4 + 2];
    }
    const bg = borderMedian(lum, w, h);
    const bright = bg < 215 ? boxOf(lum, w, h, (v) => v > bg + 22) : null;
    const dark = bg > 40 ? boxOf(lum, w, h, (v) => v < bg - 22) : null;
    if (bright && dark) return (bright.w * bright.h >= dark.w * dark.h) ? bright : dark;
    return bright || dark;
  }

  /* 가장자리 띠의 밝기 중앙값 = 배경 밝기 */
  function borderMedian(lum, w, h) {
    const ring = Math.max(1, Math.round(Math.min(w, h) * 0.05));
    const vals = [];
    for (let y = 0; y < h; y += 1) {
      for (let x = 0; x < w; x += 1) {
        if (x < ring || y < ring || x >= w - ring || y >= h - ring) vals.push(lum[y * w + x]);
      }
    }
    vals.sort((a, b) => a - b);
    return vals.length ? vals[Math.floor(vals.length / 2)] : 128;
  }

  function boxOf(lum, w, h, test) {
    const colHits = new Int32Array(w);
    const rowHits = new Int32Array(h);
    for (let y = 0; y < h; y += 1) {
      for (let x = 0; x < w; x += 1) {
        if (test(lum[y * w + x])) { colHits[x] += 1; rowHits[y] += 1; }
      }
    }
    const colMin = Math.max(2, Math.floor(h * 0.18));
    const rowMin = Math.max(2, Math.floor(w * 0.18));
    let x1 = -1;
    let x2 = -1;
    let y1 = -1;
    let y2 = -1;
    for (let x = 0; x < w; x += 1) if (colHits[x] >= colMin) { if (x1 < 0) x1 = x; x2 = x; }
    for (let y = 0; y < h; y += 1) if (rowHits[y] >= rowMin) { if (y1 < 0) y1 = y; y2 = y; }
    if (x1 < 0 || y1 < 0 || x2 <= x1 || y2 <= y1) return null;
    x1 = Math.max(0, x1 - 1);
    y1 = Math.max(0, y1 - 1);
    x2 = Math.min(w - 1, x2 + 1);
    y2 = Math.min(h - 1, y2 + 1);
    const bw = x2 - x1 + 1;
    const bh = y2 - y1 + 1;
    const share = (bw * bh) / (w * h);
    if (share < 0.12 || share > 0.95) return null;
    if (bw < w * 0.10 || bh < h * 0.10) return null;
    /* 글자 줄처럼 성긴 무늬가 아니라, 속이 꽉 찬 덩어리여야 종이로 본다. */
    let hits = 0;
    for (let y = y1; y <= y2; y += 1) {
      for (let x = x1; x <= x2; x += 1) if (test(lum[y * w + x])) hits += 1;
    }
    if (hits / (bw * bh) < 0.55) return null;
    return { x: x1 / w, y: y1 / h, w: bw / w, h: bh / h };
  }

  /* ✨ 자동 맞춤 — 찾으면 그 영역으로, 못 찾으면 기본 사각형으로 */
  function autoFit(loud) {
    if (!img || !base) return false;
    const r = detectPaper();
    const W = frameW();
    const H = frameH();
    if (!r) {
      resetBox();
      if (loud) notify('종이 영역을 찾지 못했어요. 손가락으로 맞춰 주세요.');
      return false;
    }
    setBox(r.x * W, r.y * H, r.w * W, r.h * H);
    if (ratio !== 'free') applyRatio();
    if (loud) notify('자를 곳을 자동으로 맞췄어요.');
    return true;
  }

  function rotate() {
    if (!img) return;
    rot = (rot + 90) % 360;
    layout(true);
  }

  /* ── 손가락 · 마우스 ── */
  function pointOf(e) {
    const r = byId('cropFrame').getBoundingClientRect();
    return { x: e.clientX - r.left, y: e.clientY - r.top };
  }

  function onDown(e) {
    if (!img) return;
    const t = e.target;
    const handle = t && t.closest ? t.closest('[data-h]') : null;
    const inBox = t && t.closest ? t.closest('#cropBox') : null;
    if (!handle && !inBox) return;
    e.preventDefault();
    const p = pointOf(e);
    drag = {
      id: e.pointerId,
      mode: handle ? handle.dataset.h : 'move',
      x: p.x,
      y: p.y,
      start: { x: box.x, y: box.y, w: box.w, h: box.h },
    };
    try { byId('cropFrame').setPointerCapture(e.pointerId); } catch (err) { /* 사파리 구버전 */ }
  }

  function onMove(e) {
    if (!drag || e.pointerId !== drag.id) return;
    e.preventDefault();
    const p = pointOf(e);
    const dx = p.x - drag.x;
    const dy = p.y - drag.y;
    const b = drag.start;
    if (drag.mode === 'move') {
      setBox(b.x + dx, b.y + dy, b.w, b.h);
      return;
    }
    resizeCorner(drag.mode, b, dx, dy);
  }

  function resizeCorner(mode, b, dx, dy) {
    const W = frameW();
    const H = frameH();
    const west = mode.indexOf('w') >= 0;
    const east = mode.indexOf('e') >= 0;
    const north = mode.indexOf('n') >= 0;
    const south = mode.indexOf('s') >= 0;

    let x1 = b.x;
    let y1 = b.y;
    let x2 = b.x + b.w;
    let y2 = b.y + b.h;
    if (west) x1 = Math.min(b.x + dx, x2 - MIN_BOX);
    if (east) x2 = Math.max(b.x + b.w + dx, x1 + MIN_BOX);
    if (north) y1 = Math.min(b.y + dy, y2 - MIN_BOX);
    if (south) y2 = Math.max(b.y + b.h + dy, y1 + MIN_BOX);
    x1 = Math.max(0, x1);
    y1 = Math.max(0, y1);
    x2 = Math.min(W, x2);
    y2 = Math.min(H, y2);

    const R = RATIOS[ratio];
    if (R) {
      /* 움직이지 않는 반대 모서리를 기준으로 비율을 맞춘다 */
      const ax = west ? x2 : x1;
      const ay = north ? y2 : y1;
      let w = Math.abs(x2 - x1);
      let h = Math.abs(y2 - y1);
      if (w / h > R) h = w / R; else w = h * R;
      const maxW = west ? ax : W - ax;
      const maxH = north ? ay : H - ay;
      if (w > maxW) { w = maxW; h = w / R; }
      if (h > maxH) { h = maxH; w = h * R; }
      w = Math.max(MIN_BOX, w);
      h = Math.max(MIN_BOX, h);
      setBox(west ? ax - w : ax, north ? ay - h : ay, w, h);
      return;
    }
    setBox(x1, y1, Math.max(MIN_BOX, x2 - x1), Math.max(MIN_BOX, y2 - y1));
  }

  function onUp(e) {
    if (!drag) return;
    if (e && e.pointerId !== undefined && e.pointerId !== drag.id) return;
    drag = null;
  }

  /* ── 잘라서 내보내기 ── */
  function rotatedCanvas() {
    const rs = rotSize();
    const cv = document.createElement('canvas');
    cv.width = rs.w;
    cv.height = rs.h;
    const c = cv.getContext('2d');
    c.fillStyle = '#ffffff';
    c.fillRect(0, 0, rs.w, rs.h);
    c.translate(rs.w / 2, rs.h / 2);
    c.rotate((rot * Math.PI) / 180);
    c.drawImage(base, -base.width / 2, -base.height / 2);
    return cv;
  }

  function encode(src, sx, sy, sw, sh) {
    const scale = Math.min(1, LIMIT / Math.max(sw, sh));
    const cv = document.createElement('canvas');
    cv.width = Math.max(1, Math.round(sw * scale));
    cv.height = Math.max(1, Math.round(sh * scale));
    const c = cv.getContext('2d');
    c.fillStyle = '#ffffff';
    c.fillRect(0, 0, cv.width, cv.height);
    c.drawImage(src, sx, sy, sw, sh, 0, 0, cv.width, cv.height);
    return cv.toDataURL('image/jpeg', QUALITY);
  }

  function cropDataUrl() {
    const src = rotatedCanvas();
    const sx = Math.max(0, Math.min(src.width - 1, Math.round(box.x * k)));
    const sy = Math.max(0, Math.min(src.height - 1, Math.round(box.y * k)));
    const sw = Math.max(1, Math.min(src.width - sx, Math.round(box.w * k)));
    const sh = Math.max(1, Math.min(src.height - sy, Math.round(box.h * k)));
    return encode(src, sx, sy, sw, sh);
  }

  function originalDataUrl() {
    const src = rotatedCanvas();
    return encode(src, 0, 0, src.width, src.height);
  }

  async function emit(mode) {
    if (!img || !base || busy) return;
    busy = true;
    let dataUrl = '';
    try {
      dataUrl = mode === 'crop' ? cropDataUrl() : originalDataUrl();
    } catch (err) {
      dataUrl = '';
    }
    let keep = false;
    if (dataUrl) {
      try { keep = await accept(dataUrl); } catch (err) { keep = false; }
    }
    busy = false;
    if (!keep) { close(); return; }
    pos += 1;
    if (pos >= queue.length) close();
    else load();
  }

  /* ── 연결 ── */
  function wire() {
    if (wired) return;
    wired = true;
    byId('cropCancel').addEventListener('click', close);
    byId('cropApply').addEventListener('click', () => emit('crop'));
    byId('cropOriginal').addEventListener('click', () => emit('original'));
    byId('cropRotate').addEventListener('click', rotate);
    byId('cropAuto').addEventListener('click', () => autoFit(true));
    byId('cropRatios').addEventListener('click', (e) => {
      const b = e.target.closest ? e.target.closest('button[data-ratio]') : null;
      if (b) pickRatio(b.dataset.ratio);
    });
    const frameEl = byId('cropFrame');
    frameEl.addEventListener('pointerdown', onDown);
    window.addEventListener('pointermove', onMove, { passive: false });
    window.addEventListener('pointerup', onUp);
    window.addEventListener('pointercancel', onUp);
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && shown()) close();
    });
    window.addEventListener('resize', () => {
      if (shown() && img) layout(true);
    });
  }

  return {
    open: open,
    close: close,
    isOpen: shown,
    rotate: rotate,
    ratio: pickRatio,
    auto: autoFit,
    /* 검증용 */
    state: () => ({
      open: shown(),
      index: pos + 1,
      total: queue.length,
      ratio: ratio,
      rot: rot,
      box: { x: box.x, y: box.y, w: box.w, h: box.h },
      frame: { w: frameW(), h: frameH() },
      source: base ? { w: base.width, h: base.height } : null,
    }),
  };
}

const cropper = createCropper({ maxSide: MAX_PHOTO_PX, quality: 0.84, onLock: updateLock, notify: toast });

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

/* 사진을 고르면 크롭 화면에서 자를 곳을 정한 뒤 붙인다. */
function handlePhotoFiles(files) {
  if (!form) return;
  const list = Array.from(files || []).filter((f) => String(f.type || '').startsWith('image/'));
  if (!list.length) {
    toast('사진 파일만 담을 수 있어요.');
    return;
  }
  if (form.photos.length >= MAX_PHOTOS) {
    toast(`사진은 ${MAX_PHOTOS}장까지 담을 수 있어요.`);
    return;
  }
  const room = MAX_PHOTOS - form.photos.length;
  if (list.length > room) toast(`사진은 ${MAX_PHOTOS}장까지라 ${room}장만 담을게요.`);
  cropper.open(list.slice(0, room), {
    accept: (dataUrl) => {
      if (!form) return false;
      if (form.photos.length >= MAX_PHOTOS) {
        toast(`사진은 ${MAX_PHOTOS}장까지 담을 수 있어요.`);
        return false;
      }
      form.photos.push(dataUrl);
      renderPhotos();
      return true;
    },
    onError: () => toast('사진을 읽지 못했어요. 다른 사진으로 해 보세요.'),
  });
}

function saveVisit() {
  const wasEdit = !!form.id;
  const pharmacy = form.kind === 'pharmacy';
  if (!form.hospital.trim()) {
    toast(pharmacy ? '약국명을 적어 주세요.' : '병원명을 적어 주세요.');
    $('#fHospital').focus();
    return;
  }
  if (form.payMode === 'annual' && (!form.annualId || !annualById(form.annualId))) {
    toast('차감할 연간 결제권을 먼저 선택해 주세요.');
    return;
  }
  const annualPass = form.payMode === 'annual' ? annualById(form.annualId) : null;
  if (annualPass && annualIsCount(annualPass) && !(Math.round(Number(form.annualCount) || 0) >= 1)) {
    toast('차감할 횟수를 1회 이상 넣어 주세요.');
    $('#fAnnualCount').focus();
    return;
  }
  if (form.payMode === 'pool' && (!form.poolId || !poolById(form.poolId))) {
    toast('차감할 사용가능액을 먼저 등록해 주세요.');
    return;
  }
  const now = Date.now();
  const record = {
    id: form.id || uid('visit'),
    kind: pharmacy ? 'pharmacy' : 'hospital',
    target: form.target === 'wife' ? 'wife' : 'me',
    date: form.date || todayISO(),
    time: timeLabel(form.time),
    hospital: form.hospital.trim().slice(0, 60),
    item: form.item.trim().slice(0, 80),
    rxHospital: pharmacy ? (form.rxHospital || '').trim().slice(0, 60) : '',
    cost: Math.max(0, Math.round(Number(form.cost) || 0)),
    annualCost: Math.max(0, Math.round(Number(form.annualCost) || 0)),
    annualCount: annualPass && annualIsCount(annualPass)
      ? Math.max(1, Math.round(Number(form.annualCount) || 1))
      : 0,
    annualStart: form.annualStart || '',
    annualEnd: form.annualEnd || '',
    annualId: form.annualId || null,
    payMode: form.payMode === 'oneoff' ? 'oneoff' : form.payMode === 'annual' ? 'annual' : 'pool',
    poolId: form.payMode === 'pool' ? form.poolId : null,
    reimb: form.reimb,
    nextDate: pharmacy ? '' : (form.nextDate || ''),
    nextTime: pharmacy ? '' : (form.nextDate ? timeLabel(form.nextTime) : ''),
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
  toast(wasEdit ? '수정했어요' : (pharmacy ? '약국 기록을 저장했어요' : '진료 기록을 저장했어요'));
}

function ensureVisible(record) {
  if (visitMatches(record)) return;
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
  const annualPass = v.annualId ? annualById(v.annualId) : null;
  const bal = v.payMode === 'pool'
    ? balanceForVisit(v.id)
    : v.payMode === 'annual' ? balanceForAnnualVisit(v.id) : null;
  const annual = hasAnnual(v);
  const annualOnly = annual && v.cost === 0 && v.payMode !== 'annual';
  const countPay = v.payMode === 'annual' && annualIsCount(annualPass);

  const tags = [
    isPharmacy(v) ? '<span class="kind-badge pharmacy">💊 약국</span>' : '',
    `<span class="who ${v.target === 'wife' ? 'who-wife' : 'who-me'}">${whoLabel(v.target)}</span>`,
    annualOnly
      ? '<span class="pay pay-annual">연간권 등록</span>'
      : v.payMode === 'annual'
        ? '<span class="pay pay-annual">연간권 차감</span>'
        : `<span class="pay ${v.payMode === 'pool' ? 'pay-pool' : 'pay-oneoff'}">${v.payMode === 'pool' ? '사용가능액 차감' : '일회성 지출'}</span>`,
  ].filter(Boolean);
  if (v.reimb === 'pending') tags.push('<span class="reimb-tag pending">실비 청구 전</span>');
  if (v.reimb === 'done') tags.push('<span class="reimb-tag done">실비 청구 완료</span>');

  const rows = [];
  rows.push(row(v.kind === 'pharmacy' ? '처방 약 · 내용' : '진료 항목', v.item ? esc(v.item) : '—', v.item ? '' : 'muted'));
  if (v.kind === 'pharmacy') {
    rows.push(v.rxHospital
      ? row('처방 병원', `<span class="hl-rx">${esc(v.rxHospital)}</span>`)
      : row('처방 병원', '적지 않음', 'muted'));
  }
  if (v.cost > 0 || countPay) {
    rows.push(row('결제 구분', v.payMode === 'pool'
      ? `${esc(pool ? pool.name : '사용가능액')}에서 차감`
      : v.payMode === 'annual'
        ? `${esc(annualPass ? annualPass.name : '연간 결제권')}에서 차감`
        : '일회성 지출 (사용가능액 그대로)'));
  } else {
    rows.push(row('결제 구분', annual ? '차감 없음 (연간 결제권만 기록)' : '차감 없음', 'muted'));
  }
  if (countPay) {
    rows.push(row('차감 횟수', `<span class="hl">${comma(annualUsesOf(v) || 1)}회</span>`));
  }
  if ((v.payMode === 'pool' || v.payMode === 'annual') && (v.cost > 0 || countPay)) {
    rows.push(row(countPay ? '차감 후 남은 횟수' : '차감 후 잔액',
      bal === null ? '—' : `<span class="hl">${countPay ? countFmt(bal) : won(bal)}</span>`));
  }
  if (v.payMode === 'annual' && annualPass) {
    const range = annualPass.endDate ? `${fmtDot(annualPass.startDate)} ~ ${fmtDot(annualPass.endDate)}` : '';
    const st = annualStatus(annualPass.endDate);
    const modeTag = annualIsCount(annualPass) ? ' <span class="muted">횟수형</span>' : '';
    rows.push(row('연간 결제권', `${esc(annualPass.name)}${modeTag}${range ? `<br><span class="muted">${esc(range)}</span>` : ''}${st ? ` <span class="annual-dday${st.expired ? ' expired' : ''}">${esc(st.label)}</span>` : ''}`));
  }
  if (annual) {
    const legacyInfo = v.annualCost > 0 || v.annualStart || v.annualEnd;
    if (legacyInfo && v.annualCost > 0) rows.push(row('연간 결제권', `<span class="hl">${won(v.annualCost)}</span>`));
    const range = legacyInfo ? annualRange(v) : '';
    const st = annualStatus(v.annualEnd);
    if (range) {
      rows.push(row('이용 기간', `${esc(range)}${st ? ` <span class="annual-dday${st.expired ? ' expired' : ''}">${esc(st.label)}</span>` : ''}`));
    }
    if (legacyInfo && !v.annualCost && !range) rows.push(row('연간 결제권', '기록됨'));
  }
  rows.push(row('실비 청구', v.reimb === 'none' ? '해당 없음' : `<span class="${v.reimb === 'pending' ? 'reimb-tag pending' : 'reimb-tag done'}">${v.reimb === 'pending' ? '청구 전' : '청구 완료'}</span>`));
  if (v.nextDate) {
    rows.push(row('다음 예약', `${fmtFull(v.nextDate)} (${fmtWD(v.nextDate)})${timeLabel(v.nextTime) ? ' ' + esc(v.nextTime) : ''} · <span class="hl">${dday(v.nextDate)}</span>`));
  }

  const photos = v.photos.length
    ? `<div class="detail-photos">${v.photos.map((src, i) => `<button type="button" data-zoom="${i}" aria-label="사진 ${i + 1} 크게 보기"><img src="${src}" alt="첨부 사진 ${i + 1}"></button>`).join('')}</div>`
    : '';

  $('#detailTitle').textContent = v.hospital || (v.kind === 'pharmacy' ? '약국 상세' : '진료 상세');
  const heroCost = countPay
    ? (v.cost > 0 ? `${comma(v.cost)}원` : countFmt(annualUsesOf(v) || 1))
    : `${comma(annualOnly ? v.annualCost : v.cost)}원`;
  $('#detailBody').innerHTML = `
    <div class="detail-hero">
      <div class="detail-tags">${tags.join('')}</div>
      <p class="detail-cost">${heroCost}${annualOnly ? '<span class="detail-cost-tag">연간 결제권</span>' : ''}</p>
      <p class="detail-sub">${esc(v.hospital || placeFallback(v))}</p>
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
  poolDraftPaid = pool ? Math.max(0, Math.round(Number(pool.paid) || 0)) : 0;
  $('#fPoolAmount').value = poolDraftAmount ? comma(poolDraftAmount) : '';
  $('#fPoolPaid').value = poolDraftPaid ? comma(poolDraftPaid) : '';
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
    pool.paid = Math.max(0, Math.round(poolDraftPaid));
  } else {
    const pool = {
      id: uid('pool'),
      name,
      base,
      paid: Math.max(0, Math.round(poolDraftPaid)),
      startDate: todayISO(),
      topups: [],
      createdAt: Date.now(),
    };
    state.pools.push(pool);
    ui.voucherId = pool.id;
  }
  save();
  hide('#poolWrap');
  renderAll();
  toast(editingPoolId ? '사용가능액을 수정했어요' : '사용가능액을 등록했어요');
  editingPoolId = null;
}

function deleteActiveVoucher() {
  const voucher = activeVoucher();
  if (!voucher) return;
  if (voucher.kind === 'annual') {
    confirmDeleteAnnual(voucher.data);
    return;
  }
  const pool = voucher.data;
  const linked = state.visits.filter((v) => v.payMode === 'pool' && v.poolId === pool.id).length;
  const extra = pool.topups.length ? ` 충전 내역 ${pool.topups.length}건도 함께 지워져요.` : '';
  const keep = linked ? ` 진료 기록 ${linked}건은 그대로 남고 잔액 표시만 사라져요.` : '';
  askConfirm('사용가능액을 삭제할까요?', `‘${pool.name}’을 목록에서 지웁니다.${extra}${keep}`, () => {
    state.pools = state.pools.filter((p) => p.id !== pool.id);
    ui.voucherId = state.annuals.length
      ? state.annuals[0].id
      : (state.pools.length ? state.pools[0].id : null);
    save();
    renderAll();
    toast('사용가능액을 삭제했어요');
  });
}

function confirmDeleteAnnual(pass) {
  if (!pass) return;
  const linked = state.visits.filter((v) => v.payMode === 'annual' && v.annualId === pass.id).length;
  const extra = pass.topups.length
    ? ` ${annualIsCount(pass) ? '횟수 추가' : '충전'} 내역 ${pass.topups.length}건도 함께 지워져요.`
    : '';
  const keep = linked ? ` 진료 기록 ${linked}건은 그대로 남고 연간권 차감 표시만 사라져요.` : '';
  askConfirm('연간권을 삭제할까요?', `‘${pass.name}’을 목록에서 지웁니다.${extra}${keep}`, () => {
    state.annuals = state.annuals.filter((a) => a.id !== pass.id);
    if (annualDetailId === pass.id) closeAnnualDetail();
    ui.voucherId = state.annuals.length
      ? state.annuals[0].id
      : (state.pools.length ? state.pools[0].id : null);
    save();
    renderAll();
    toast('연간권을 삭제했어요');
  });
}

/* ── 금액 추가(충전) ───────────────────────── */
function chargeTarget() {
  return chargingTarget.kind === 'annual'
    ? annualById(chargingTarget.id)
    : poolById(chargingTarget.id);
}

function chargeIsCount() {
  const target = chargeTarget();
  return chargingTarget.kind === 'annual' && annualIsCount(target);
}

function openCharge(id, kind = 'pool') {
  let count = false;
  if (kind === 'annual') {
    const pass = annualById(id) || state.annuals[0];
    if (!pass) {
      openAnnualSheet(null);
      return;
    }
    chargingTarget = { kind: 'annual', id: pass.id };
    count = annualIsCount(pass);
    $('#chargeTitle').textContent = count ? '연간권 횟수 추가' : '연간권 금액 추가';
    $('#chargePoolName').textContent = pass.name;
    $('#chargeFootNote').textContent = count
      ? '추가한 횟수는 연간권 남은 횟수에 더해져요.'
      : '추가한 금액은 연간권 잔액에 더해져요.';
  } else {
    const pool = poolById(id) || activePool();
    if (!pool) {
      openPoolSheet(null);
      return;
    }
    chargingTarget = { kind: 'pool', id: pool.id };
    $('#chargeTitle').textContent = '금액 추가';
    $('#chargePoolName').textContent = pool.name;
    $('#chargeFootNote').textContent = '충전한 금액은 총 사용가능액에 더해져요.';
  }
  $('#chargeAmountLabel').textContent = count ? '추가할 횟수' : '추가할 금액';
  $('#chargeAmountUnit').textContent = count ? '회' : '원';
  $('#chargeChips').hidden = count;
  $('#chargeCountChips').hidden = !count;
  $('#chargeAmountNote').textContent = count ? '누를 때마다 횟수가 더해져요.' : '누를 때마다 금액이 더해져요.';
  chargeAmount = 0;
  $('#fChargeAmount').value = '';
  $('#fChargeDate').value = todayISO();
  $('#fChargeMemo').value = '';
  renderChargePreview();
  show('#chargeWrap');
}

function renderChargePreview() {
  const target = chargeTarget();
  if (!target) return;
  const count = chargeIsCount();
  const u = (n) => (count ? countFmt(n) : won(n));
  const total = (count ? annualTotal(target) : (chargingTarget.kind === 'annual' ? annualTotal(target) : poolTotal(target))) + chargeAmount;
  const remain = (count ? annualRemaining(target) : (chargingTarget.kind === 'annual' ? annualRemaining(target) : poolRemaining(target))) + chargeAmount;
  const nowTotal = count ? annualTotal(target) : (chargingTarget.kind === 'annual' ? annualTotal(target) : poolTotal(target));
  const nowRemain = count ? annualRemaining(target) : (chargingTarget.kind === 'annual' ? annualRemaining(target) : poolRemaining(target));
  const remLabel = count ? '남은 횟수' : '남은 금액';
  $('#chargePreview').textContent = chargeAmount > 0
    ? `추가 후 총 ${u(total)} · ${remLabel} ${u(remain)}`
    : `지금 총 ${u(nowTotal)} · ${remLabel} ${u(nowRemain)}`;
}

function saveCharge() {
  const target = chargeTarget();
  if (!target) return;
  if (chargeAmount <= 0) {
    toast(chargeIsCount() ? '추가할 횟수를 넣어 주세요.' : '추가할 금액을 넣어 주세요.');
    $('#fChargeAmount').focus();
    return;
  }
  const count = chargeIsCount();
  if (!count) {
    /* 실제 결제 금액을 적어 둔 결제권은 추가로 낸 돈도 실제 결제 금액에 더해 둔다. */
    const paidNow = Math.max(0, Math.round(Number(target.paid) || 0));
    if (paidNow > 0) target.paid = paidNow + Math.round(chargeAmount);
  }
  target.topups.push({
    id: uid('topup'),
    amount: count ? 0 : Math.round(chargeAmount),
    count: count ? Math.round(chargeAmount) : 0,
    date: $('#fChargeDate').value || todayISO(),
    memo: ($('#fChargeMemo').value || '').trim().slice(0, 60) || (count ? '횟수 추가' : ''),
    createdAt: Date.now(),
  });
  save();
  const amount = chargeAmount;
  const kind = chargingTarget.kind;
  hide('#chargeWrap');
  ui.voucherId = target.id;
  renderAll();
  if (kind === 'annual' && annualDetailId === target.id) renderAnnualDetail();
  toast(`${count ? countFmt(amount) : won(amount)}을 추가했어요`);
}

/* ── 연간권 등록·수정 ───────────────────────── */
function openAnnualSheet(id) {
  editingAnnualId = id || null;
  const pass = id ? annualById(id) : null;
  annualFromVisit = !!form;
  $('#annualTitle').textContent = pass ? '결제권 수정' : '결제권 추가';
  $('#fAnnualName').value = pass ? pass.name : (state.annuals.length ? '' : '연간 결제권');
  annualDraftMode = pass ? pass.mode : 'amount';
  annualDraftAmount = pass ? pass.base : 0;
  annualDraftCount = pass ? (pass.baseCount || 0) : 0;
  annualDraftPaid = pass ? Math.max(0, Math.round(Number(pass.paid) || 0)) : 0;
  $('#fAnnualAmount').value = annualDraftAmount ? comma(annualDraftAmount) : '';
  $('#fAnnualPaid').value = annualDraftPaid ? comma(annualDraftPaid) : '';
  $('#fAnnualCountTotal').value = annualDraftCount ? String(annualDraftCount) : '';
  const start = pass ? pass.startDate : todayISO();
  $('#fAnnualStart').value = start;
  $('#fAnnualEnd').value = pass ? pass.endDate : addMonthsISO(start, 12);
  renderAnnualMode();
  renderAnnualSheetCalc();
  show('#annualWrap');
}

function renderAnnualMode() {
  const count = annualDraftMode === 'count';
  setSeg('#annualModeSeg', 'amode', annualDraftMode);
  $('#annualCountGroup').hidden = !count;
  // 횟수형은 '결제 금액(참고용)'이 곧 실제 낸 돈이라 별도 칸을 두지 않는다.
  $('#annualPaidGroup').hidden = count;
  $('#annualAmountLabel').textContent = count ? '결제 금액 · 참고용' : '금액';
  $('#annualAmountNote').textContent = count ? '결제한 금액은 참고로만 남겨 둬요.' : '누를 때마다 금액이 더해져요.';
  $('#annualSheetNote').textContent = count
    ? '등록한 횟수가 결제권 남은 횟수가 되어 진료마다 차감돼요.'
    : '등록한 금액이 결제권 잔액이 되어 진료비에서 차감돼요.';
}

function renderAnnualSheetCalc() {
  const el = $('#annualSheetCalc');
  el.classList.remove('warn');
  const count = annualDraftMode === 'count';
  const start = $('#fAnnualStart').value;
  const end = $('#fAnnualEnd').value;
  if (start && end && end < start) {
    el.textContent = '종료일이 시작일보다 빨라요';
    el.classList.add('warn');
    return;
  }
  const bits = [];
  if (count && annualDraftCount > 0) bits.push(`총 ${countFmt(annualDraftCount)}`);
  if (annualDraftAmount > 0) bits.push(`${count ? '결제 금액' : '금액'} ${won(annualDraftAmount)}`);
  if (start && end) {
    const days = periodDays(start, end);
    const st = annualStatus(end);
    bits.push(`${fmtDot(start)} ~ ${fmtDot(end)}`);
    if (days !== null) bits.push(`${days}일`);
    if (st) bits.push(st.label);
    if (st && st.expired) el.classList.add('warn');
  }
  el.textContent = bits.join(' · ');
}

function saveAnnual() {
  const wasEdit = !!editingAnnualId;
  const name = ($('#fAnnualName').value || '').trim().slice(0, 30) || '연간 결제권';
  const mode = annualDraftMode === 'count' ? 'count' : 'amount';
  const amount = Math.max(0, Math.round(annualDraftAmount));
  const countValue = Math.max(0, Math.round(annualDraftCount));
  const start = $('#fAnnualStart').value || todayISO();
  const end = $('#fAnnualEnd').value || '';
  if (end && end < start) {
    toast('연간권 종료일이 시작일보다 빨라요.');
    $('#fAnnualEnd').focus();
    return;
  }
  if (mode === 'count' && countValue <= 0) {
    toast('총 횟수를 넣어 주세요.');
    $('#fAnnualCountTotal').focus();
    return;
  }
  if (mode === 'amount' && amount <= 0) {
    toast('처음 금액을 넣어 주세요.');
    $('#fAnnualAmount').focus();
    return;
  }
  let pass;
  if (editingAnnualId) {
    pass = annualById(editingAnnualId);
    if (!pass) return;
    pass.name = name;
    pass.mode = mode;
    pass.base = amount;
    pass.baseCount = mode === 'count' ? countValue : 0;
    pass.paid = mode === 'count' ? 0 : Math.max(0, Math.round(annualDraftPaid));
    pass.startDate = start;
    pass.endDate = end;
  } else {
    pass = {
      id: uid('annual'),
      name,
      mode,
      base: amount,
      baseCount: mode === 'count' ? countValue : 0,
      paid: mode === 'count' ? 0 : Math.max(0, Math.round(annualDraftPaid)),
      startDate: start,
      endDate: end,
      topups: [],
      createdAt: Date.now(),
    };
    state.annuals.push(pass);
  }
  save();
  hide('#annualWrap');
  editingAnnualId = null;
  if (annualFromVisit && form) {
    form.payMode = 'annual';
    form.annualId = pass.id;
    if (!Number(form.annualCount)) form.annualCount = 1;
    setSeg('#paySeg', 'pay', 'annual');
    renderPayState();
  }
  annualFromVisit = false;
  ui.voucherId = pass.id;
  renderAll();
  if (!$('#annualPickWrap').hidden) renderAnnualPickSheet();
  if (annualDetailId === pass.id) renderAnnualDetail();
  toast(wasEdit ? '결제권을 수정했어요' : '결제권을 등록했어요');
}

/* ── 연간권 상세 ───────────────────────── */
function openAnnualDetail(id) {
  annualDetailId = id;
  renderAnnualDetail();
  show('#annualDetailWrap');
}
function closeAnnualDetail() {
  hide('#annualDetailWrap');
  annualDetailId = null;
}

/* ── 결제권 선택 (하단 바로가기 바) ───────────────────────── */
function openAnnualPick() {
  renderAnnualPickSheet();
  show('#annualPickWrap');
}
function closeAnnualPick() {
  hide('#annualPickWrap');
}
/* 하단 바는 결제권을 골라 바로 진료 기록(차감)으로 이어지는 길만 담당한다. */
function handleAnnualBar() {
  const n = state.annuals.length;
  if (!n) {
    openAnnualSheet(null);
    return;
  }
  if (n === 1) {
    startVisitWithPass(state.annuals[0].id);
    return;
  }
  openAnnualPick();
}

function renderAnnualPickSheet() {
  const list = $('#annualPickList');
  const has = state.annuals.length > 0;
  $('#annualPickEmpty').hidden = has;
  list.hidden = !has;
  if (!has) {
    list.innerHTML = '';
    return;
  }
  list.innerHTML = state.annuals.map((pass) => {
    const st = annualStatus(pass.endDate);
    const count = annualIsCount(pass);
    const meta = `${count ? '횟수형' : '금액형'} · 남은 ${unitFmt(pass, annualRemaining(pass))}`;
    return `
      <li class="annual-manage-item">
        <button type="button" class="annual-manage-main" data-annual-pick="${esc(pass.id)}">
          <span class="annual-manage-name">🎫 ${esc(pass.name)}</span>
          <span class="annual-manage-meta">${esc(meta)}</span>
        </button>
        ${st ? `<span class="annual-dday${st.expired ? ' expired' : ''}">${esc(st.label)}</span>` : ''}
        <svg class="annual-manage-chev" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M9 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
      </li>`;
  }).join('');
}

function renderAnnualDetail() {
  const pass = annualById(annualDetailId);
  if (!pass) {
    closeAnnualDetail();
    return;
  }
  const count = annualIsCount(pass);
  const total = annualTotal(pass);
  const spent = annualSpent(pass);
  const remain = total - spent;
  const st = annualStatus(pass.endDate);
  const pct = total > 0 ? Math.max(0, Math.min(100, (remain / total) * 100)) : 0;
  const range = pass.endDate
    ? `${fmtDot(pass.startDate)} ~ ${fmtDot(pass.endDate)}`
    : (pass.startDate ? `${fmtDot(pass.startDate)} ~` : '기간 미정');

  const events = annualLedger(pass).slice().reverse();
  const history = events.length
    ? events.map((e) => {
      if (e.type === 'visit') {
        const v = e.visit;
        return `
          <li class="history-item visit">
            <span class="history-icon" aria-hidden="true">${isPharmacy(v) ? '💊' : '🏥'}</span>
            <span class="history-copy">
              <strong>${esc(v.hospital || placeFallback(v))}</strong>
              <small>${esc(fmtMD(v.date))}${timeLabel(v.time) ? ' ' + esc(timeLabel(v.time)) : ''} 차감</small>
            </span>
            <span class="history-money">
              <strong>-${comma(Math.abs(e.amount))}${count ? '회' : '원'}</strong>
              <small>잔액 ${comma(e.balance)}${count ? '회' : '원'}</small>
            </span>
          </li>`;
      }
      const label = e.type === 'base' ? '처음 등록' : (e.memo || (count ? '횟수 추가' : '금액 추가'));
      const when = e.type === 'base' ? '연간권 시작' : `${fmtMD(e.date)} ${count ? '추가' : '충전'}`;
      return `
        <li class="history-item charge">
          <span class="history-icon" aria-hidden="true">＋</span>
          <span class="history-copy">
            <strong>${esc(label)}</strong>
            <small>${esc(when)}</small>
          </span>
          <span class="history-money">
            <strong>+${comma(e.amount)}${count ? '회' : '원'}</strong>
            <small>잔액 ${comma(e.balance)}${count ? '회' : '원'}</small>
          </span>
        </li>`;
    }).join('')
    : '<li class="history-empty">아직 충전·차감 내역이 없어요</li>';

  const extraRows = count && pass.base > 0 ? row('참고 금액', won(pass.base)) : '';
  $('#annualDetailTitle').textContent = pass.name;
  $('#annualDetailBody').innerHTML = `
    <div class="detail-hero">
      <div class="detail-tags">
        <span class="pay pay-annual">연간 결제권</span>
        <span class="pay pay-annual">${count ? '횟수형' : '금액형'}</span>
        ${st ? `<span class="annual-dday${st.expired ? ' expired' : ''}">${esc(st.label)}</span>` : ''}
      </div>
      <p class="detail-cost">${unitFmt(pass, remain)}</p>
      <p class="detail-sub">${esc(pass.name)} · ${count ? '남은 횟수' : '남은 금액'}</p>
      <p class="detail-sub">${esc(range)}</p>
    </div>
    <div class="bar annual-bar" role="progressbar" aria-label="남은 잔액 비율" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(pct)}">
      <span class="bar-fill${pct > 0 && pct < 20 ? ' low' : ''}${pct <= 0 ? ' empty' : ''}" style="width:${pct}%"></span>
    </div>
    <div class="detail-rows">
      ${!count ? row('실제 결제 금액', annualPaidValue(pass) > 0 ? `<span class="hl">${won(annualPaidValue(pass))}</span>` : '—') : ''}
      ${row(count ? '총 횟수' : '총 충전액', unitFmt(pass, total))}
      ${row(count ? '사용한 횟수' : '사용한 금액', unitFmt(pass, spent))}
      ${row(count ? '남은 횟수' : '남은 금액', `<span class="hl">${unitFmt(pass, remain)}</span>`)}
      ${extraRows}
    </div>
    <p class="field-label mt">${count ? '횟수·차감 내역' : '충전·차감 내역'}</p>
    <ul class="history-list annual-history">${history}</ul>
  `;
  $('#annualDetailCharge').textContent = count ? '＋ 횟수 추가' : '＋ 금액 추가';
}

function deleteAnnual() {
  const pass = annualById(annualDetailId);
  if (pass) confirmDeleteAnnual(pass);
}

/* ── 백업·복원 ───────────────────────── */
function openMore() {
  const photos = state.visits.reduce((s, v) => s + v.photos.length, 0);
  $('#moreInfo').textContent = `사용가능액 ${state.pools.length}개 · 연간권 ${state.annuals.length}개 · 진료 기록 ${state.visits.length}건 · 사진 ${photos}장`;
  show('#moreWrap');
}

function backup() {
  const payload = {
    app: 'hospital-note',
    version: 2,
    exportedAt: new Date().toISOString(),
    pools: state.pools,
    annuals: state.annuals,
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
  const annuals = normaliseAnnuals(Array.isArray(data.annuals) ? data.annuals : []);
  const visits = normaliseVisits(Array.isArray(data.visits) ? data.visits : []);
  askConfirm(
    '백업으로 복원할까요?',
    `지금 기록 ${state.visits.length}건이 백업 내용 ${visits.length}건으로 바뀌어요. 사용가능액과 연간권도 함께 되살아납니다.`,
    () => {
      state.pools = pools;
      state.annuals = adoptLegacyAnnuals(annuals, visits);
      state.visits = visits;
      ui.voucherId = pools.length
        ? pools[0].id
        : (state.annuals.length ? state.annuals[0].id : null);
      annualDetailId = null;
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
let scrollLockY = 0;

function updateLock() {
  const open = $$('.overlay').some((el) => !el.hidden) || !$('#zoomWrap').hidden || !$('#cropWrap').hidden;
  const locked = document.body.classList.contains('modal-open');
  if (open && !locked) {
    // 아이폰 사파리에서 뒤 배경이 스크롤·흔들리지 않게 body를 고정하고 위치를 기억한다.
    scrollLockY = window.scrollY || window.pageYOffset || 0;
    document.body.style.top = `-${scrollLockY}px`;
    document.body.classList.add('modal-open');
    document.body.classList.add('locked');
  } else if (!open && locked) {
    document.body.classList.remove('modal-open');
    document.body.classList.remove('locked');
    document.body.style.top = '';
    window.scrollTo(0, scrollLockY);
  }
}
function closeAll() {
  $$('.overlay').forEach((el) => { el.hidden = true; });
  $('#zoomWrap').hidden = true;
  cropper.close();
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
function openAddType() {
  show('#addTypeWrap');
}
function closeAddType() {
  hide('#addTypeWrap');
}

function bindEvents() {
  // 하단 바로가기 바 — 결제권을 골라 바로 진료 기록(차감)
  $('#annualBarBtn').addEventListener('click', handleAnnualBar);
  $('#annualPickClose').addEventListener('click', closeAnnualPick);
  $('#annualPickList').addEventListener('click', (e) => {
    const pick = e.target.closest('[data-annual-pick]');
    if (!pick) return;
    startVisitWithPass(pick.dataset.annualPick);
  });

  // 충전 사용 내역 카드 — ＋ 결제권 추가는 금액형·횟수형 결제권 등록으로 바로 이어진다.
  $('#chargeBtn').addEventListener('click', () => openAnnualSheet(null));
  $('#poolEmptyAdd').addEventListener('click', () => openAnnualSheet(null));
  $('#poolEmptyPool').addEventListener('click', openAddType);
  $('#poolCharge').addEventListener('click', () => {
    const voucher = activeVoucher();
    if (!voucher) return;
    openCharge(voucher.data.id, voucher.kind);
  });
  $('#poolToggle').addEventListener('click', () => {
    ui.poolsOpen = !ui.poolsOpen;
    writeUiPrefs();
    renderPools();
  });
  $('#poolTabs').addEventListener('click', (e) => {
    const tab = e.target.closest('[data-pool]');
    if (tab) {
      ui.voucherId = tab.dataset.pool;
      renderPools();
      return;
    }
    const annualTab = e.target.closest('[data-annual-tab]');
    if (annualTab) {
      ui.voucherId = annualTab.dataset.annualTab;
      renderPools();
      return;
    }
    if (e.target.closest('[data-pool-add]')) openAddType();
  });
  $('#poolEdit').addEventListener('click', () => {
    const voucher = activeVoucher();
    if (!voucher) return;
    if (voucher.kind === 'annual') openAnnualSheet(voucher.data.id);
    else openPoolSheet(voucher.data.id);
  });
  $('#poolDelete').addEventListener('click', deleteActiveVoucher);
  $('#poolDetail').addEventListener('click', () => {
    const voucher = activeVoucher();
    if (voucher && voucher.kind === 'annual') openAnnualDetail(voucher.data.id);
  });

  // 추가 종류 선택
  $('#addTypeClose').addEventListener('click', closeAddType);
  $('#addTypePool').addEventListener('click', () => {
    closeAddType();
    openPoolSheet(null);
  });
  $('#addTypeAnnual').addEventListener('click', () => {
    closeAddType();
    openAnnualSheet(null);
  });

  // 다음 예약
  $('#nextCard').addEventListener('click', () => {
    const id = $('#nextCard').dataset.visit;
    if (id) openDetail(id);
  });

  // 전체 요약 접기·펼치기
  $('#summaryToggle').addEventListener('click', () => {
    ui.summaryOpen = !ui.summaryOpen;
    writeUiPrefs();
    renderSummary();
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

  // 요약 → 약국 기록만 보기
  $('#sumPharmacyBtn').addEventListener('click', () => {
    ui.mode = ui.mode === 'pharmacy' ? 'all' : 'pharmacy';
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

  // 병원 ↔ 약국 전환 — 약국은 일회성 결제가 기본이고 다음 예약은 받지 않는다.
  $('#kindSeg').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-kind]');
    if (!b || !form) return;
    const next = b.dataset.kind === 'pharmacy' ? 'pharmacy' : 'hospital';
    if (next === form.kind) return;
    form.kind = next;
    if (next === 'pharmacy') {
      form.payMode = 'oneoff';
      form.nextDate = '';
      form.nextTime = '';
      $('#fNextDate').value = '';
      $('#fNextTime').value = '';
    }
    fillVisitForm();
  });
  $('#fRx').addEventListener('input', (e) => { if (form) form.rxHospital = e.target.value; });
  $('#rxChips').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-rx]');
    if (!b || !form) return;
    form.rxHospital = b.dataset.rx;
    $('#fRx').value = form.rxHospital;
  });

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
  $('#fAnnualCount').addEventListener('input', (e) => {
    if (!form) return;
    const raw = digitsOnly(e.target.value);
    form.annualCount = raw ? Number(raw) : 0;
    e.target.value = raw ? String(form.annualCount) : '';
    renderAnnualUses();
    renderAnnualCalc();
  });
  $('#annualCountChips').addEventListener('click', (e) => {
    if (!form) return;
    const b = e.target.closest('button[data-uses]');
    if (!b) return;
    form.annualCount = Math.max(1, Number(b.dataset.uses) || 1);
    renderAnnualUses();
    renderAnnualCalc();
  });
  $('#paySeg').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-pay]');
    if (!b || !form) return;
    form.payMode = b.dataset.pay;
    if (form.payMode === 'pool' && !form.poolId && state.pools.length) form.poolId = state.pools[0].id;
    if (form.payMode === 'annual' && state.annuals.length
      && (!form.annualId || !annualById(form.annualId))) form.annualId = state.annuals[0].id;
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
  $('#annualPickChips').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-pick-annual]');
    if (!b || !form) return;
    form.annualId = b.dataset.pickAnnual;
    form.payMode = 'annual';
    setSeg('#paySeg', 'pay', 'annual');
    renderPayState();
  });
  $('#annualAddBtn').addEventListener('click', () => openAnnualSheet(null));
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
    if (e.target.closest('[data-reset]')) {
      chargeAmount = 0;
      $('#fChargeAmount').value = '';
      renderChargePreview();
      return;
    }
    const b = e.target.closest('button[data-amount]');
    if (!b) return;
    chargeAmount += Number(b.dataset.amount);
    $('#fChargeAmount').value = comma(chargeAmount);
    renderChargePreview();
  });
  $('#chargeCountChips').addEventListener('click', (e) => {
    if (e.target.closest('[data-reset]')) {
      chargeAmount = 0;
      $('#fChargeAmount').value = '';
      renderChargePreview();
      return;
    }
    const b = e.target.closest('button[data-count-add]');
    if (!b) return;
    chargeAmount += Number(b.dataset.countAdd);
    $('#fChargeAmount').value = String(chargeAmount);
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
  $('#fPoolPaid').addEventListener('input', (e) => {
    const raw = digitsOnly(e.target.value);
    poolDraftPaid = raw ? Number(raw) : 0;
    e.target.value = raw ? comma(poolDraftPaid) : '';
  });
  $('#poolAmountChips').addEventListener('click', (e) => {
    if (e.target.closest('[data-reset]')) {
      poolDraftAmount = 0;
      $('#fPoolAmount').value = '';
      renderPoolCalc();
      return;
    }
    const b = e.target.closest('button[data-amount]');
    if (!b) return;
    poolDraftAmount = Math.max(0, Math.round(poolDraftAmount + Number(b.dataset.amount)));
    $('#fPoolAmount').value = comma(poolDraftAmount);
    renderPoolCalc();
  });

  // 연간 결제권
  $('#annualClose').addEventListener('click', () => { hide('#annualWrap'); annualFromVisit = false; });
  $('#annualSave').addEventListener('click', saveAnnual);
  $('#annualModeSeg').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-amode]');
    if (!b) return;
    annualDraftMode = b.dataset.amode === 'count' ? 'count' : 'amount';
    renderAnnualMode();
    renderAnnualSheetCalc();
  });
  $('#fAnnualCountTotal').addEventListener('input', (e) => {
    const raw = digitsOnly(e.target.value);
    annualDraftCount = raw ? Number(raw) : 0;
    e.target.value = raw ? String(annualDraftCount) : '';
    renderAnnualSheetCalc();
  });
  $('#annualCountQuick').addEventListener('click', (e) => {
    if (e.target.closest('[data-reset]')) {
      annualDraftCount = 0;
      $('#fAnnualCountTotal').value = '';
      renderAnnualSheetCalc();
      return;
    }
    const b = e.target.closest('button[data-count]');
    if (!b) return;
    annualDraftCount = Math.max(0, Math.round(annualDraftCount + Number(b.dataset.count)));
    $('#fAnnualCountTotal').value = String(annualDraftCount);
    renderAnnualSheetCalc();
  });
  $('#fAnnualAmount').addEventListener('input', (e) => {
    const raw = digitsOnly(e.target.value);
    annualDraftAmount = raw ? Number(raw) : 0;
    e.target.value = raw ? comma(annualDraftAmount) : '';
    renderAnnualSheetCalc();
  });
  $('#fAnnualPaid').addEventListener('input', (e) => {
    const raw = digitsOnly(e.target.value);
    annualDraftPaid = raw ? Number(raw) : 0;
    e.target.value = raw ? comma(annualDraftPaid) : '';
  });
  $('#annualAmountChips').addEventListener('click', (e) => {
    if (e.target.closest('[data-reset]')) {
      annualDraftAmount = 0;
      $('#fAnnualAmount').value = '';
      renderAnnualSheetCalc();
      return;
    }
    const b = e.target.closest('button[data-amount]');
    if (!b) return;
    annualDraftAmount = Math.max(0, Math.round(annualDraftAmount + Number(b.dataset.amount)));
    $('#fAnnualAmount').value = comma(annualDraftAmount);
    renderAnnualSheetCalc();
  });
  $('#fAnnualStart').addEventListener('change', renderAnnualSheetCalc);
  $('#fAnnualEnd').addEventListener('change', renderAnnualSheetCalc);
  $('#annualQuick').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-months]');
    if (!b) return;
    const start = $('#fAnnualStart').value || todayISO();
    $('#fAnnualStart').value = start;
    $('#fAnnualEnd').value = addMonthsISO(start, Number(b.dataset.months));
    renderAnnualSheetCalc();
  });
  $('#annualDetailClose').addEventListener('click', closeAnnualDetail);
  $('#annualDetailCharge').addEventListener('click', () => {
    if (annualDetailId) openCharge(annualDetailId, 'annual');
  });
  $('#annualDetailVisit').addEventListener('click', () => {
    if (annualDetailId) openVisitFromAnnual(annualDetailId);
  });
  $('#annualDetailEdit').addEventListener('click', () => {
    const id = annualDetailId;
    closeAnnualDetail();
    openAnnualSheet(id);
  });
  $('#annualDetailDelete').addEventListener('click', deleteAnnual);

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
    if (!$('#cropWrap').hidden) return;   // 크롭 화면이 알아서 닫는다
    if (!$('#zoomWrap').hidden) { closeZoom(); return; }
    if (!$('#confirmWrap').hidden) { hide('#confirmWrap'); confirmAction = null; return; }
    const openSheet = ['#detailWrap', '#visitWrap', '#chargeWrap', '#poolWrap', '#annualWrap', '#annualDetailWrap', '#annualPickWrap', '#moreWrap']
      .map((s) => $(s)).find((el) => el && !el.hidden);
    if (openSheet) {
      openSheet.hidden = true;
      updateLock();
      if (openSheet.id === 'detailWrap') detailId = null;
      if (openSheet.id === 'visitWrap') form = null;
      if (openSheet.id === 'annualWrap') annualFromVisit = false;
      if (openSheet.id === 'annualDetailWrap') annualDetailId = null;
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
  ui.voucherId = state.annuals.length
    ? state.annuals[0].id
    : (state.pools.length ? state.pools[0].id : null);
  const prefs = readUiPrefs();
  ui.summaryOpen = prefs.summaryOpen;
  ui.poolsOpen = prefs.poolsOpen;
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
  poolById, poolTotal, poolSpent, poolRemaining, poolPaidValue, ledger, balanceForVisit,
  annualById, annualTotal, annualSpent, annualRemaining, annualPaidValue, annualLedger,
  balanceForAnnualVisit,
  nextAppointment, activePool, save,
  crop: () => cropper.state(),
};
