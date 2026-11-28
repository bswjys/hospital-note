#!/usr/bin/env python3
"""병원노트 · 진료비·사용가능액 관리 PWA · 자동 검증 (v10)

    LD_LIBRARY_PATH=/workspace/.browserlibs/lib python3 test_app.py

검증 항목
  · PWA 자원(manifest·sw·아이콘)과 첫 화면, sw 캐시 hospital-note-v11 · ?v=11
  · v10 전체 요약 — `일회성 지출` 칸을 빼고 5칸(남은 사용가능액·총 충전액 / 병원비·약국비 / 실비 미청구 전체 너비)으로 정돈
  · v10 병원비·약국비는 **실제로 돈을 낸 일회성 기록만** — 결제권·사용가능액 차감분은 빼고(`사용한 금액`에 그대로)
  · v9 시점별 잔액 — 진료 목록 카드의 결제권 박스가 '그 진료 직후 당시' 남은 금액(횟수)을 보여 줌
    (11.27 11:30 수염 제모 686,400원 차감 후 2,113,600원 · 17:00 미간 보톡스 후 2,060,800원)
  · v9 2×2 요약 — 실제 결제 금액 · 총 충전액 / 사용한 금액 · 남은 금액 (횟수형은 총·사용·남은 횟수)
  · v9 실제 결제 금액 — ＋ 결제권 추가·기간·금액 수정 시트에서 입력·수정, 미입력이면 총액과 같게,
    금액 추가하면 실제 결제 금액도 함께 증가
  · v8 약국 — 기록 추가/수정 시트의 `🏥 병원 | 💊 약국` 전환, 약국명·처방 약·처방 병원 칸,
    약국 기본 결제 일회성(결제권 차감도 선택 가능), 실비·대상·사진·날짜 그대로
  · v8 약국 목록 — `💊 약국` 민트 배지, `처방: 병원` 줄, `💊 약국` 필터, 약국명·처방 약·처방 병원 검색,
    요약 병원비/약국비, 수정·삭제, 기존 v7 데이터(kind 없는 기록) 보존
  · v7 1회성 정리 — 사용 기록 있는 '병원 사용가능액' + 사용 0건 '벤스의원 연간권' → 결제권 1개로 합치고
    2,800,000 / 739,200 / 2,060,800 계산·진료 기록 연결 그대로 유지, 정리 플래그 저장·재실행 없음
  · 정리 뒤 단일 결제권 — 보라 탭·D-day, 하단 바·`＋ 진료 기록 추가`가 그 결제권에서 차감, 금액 추가·수정·삭제
  · 정리 플래그가 있으면 결제권 여러 개(사용가능액 + 연간권)가 그대로 유지
  · 충전 사용 내역 카드 — 결제권(연간권)이 첫 자리·기본 선택, 병원 사용가능액은 뒤, ＋ 결제권 추가
  · 빈 상태 — '＋ 결제권 추가'로 바로 등록, 사용가능액(바우처)은 보조 링크
  · ＋ 결제권 추가 → 금액형·횟수형 선택 등록 시트
  · 하단 결제권 바 100% 전체 너비(빈 점선 칸 없음) · '＋ 진료 기록 추가'와 같은 폭
  · 바 클릭 — 1개면 바로 그 결제권으로 진료 기록 시트, 여러 개면 선택 후 이어짐, 없으면 등록
  · 사용가능액 100만 → 30만 충전(총 130만) · 빠른 금액 누적/초기화 · 통계 3열
  · 진료 목록 카드 — 결제권 박스에 기간·남은 금액(횟수), 중복 '잔액' 줄 제거
  · 진료 기록: 나/아내, 날짜·시간, 병원명·최근 병원 칩, 사진 2장·확대, 다음 예약, 실비
  · 연간 결제권 금액형 등록·이용 기간·D-day · 진료비 차감
  · 연간 결제권 횟수형(총 횟수·참고 결제 금액) 등록 · 차감 횟수(기본 1회) · 남은 횟수
  · 연간권 차감 방식 금액↔횟수 변경·상세·횟수 추가
  · 기존 '사용가능액 차감' 기록 호환(목록·상세·수정 유지)
  · 상세·실비 원터치·수정(잔액/횟수 재계산)·삭제
  · 대상·구분 필터, 검색, 요약
  · JSON 백업·복원(연간권 방식·횟수 포함)
  · 모달 열림 중 배경 스크롤 잠금(body.modal-open) · 닫으면 스크롤 복원
  · 시트 overflow-x hidden · overscroll-behavior contain · touch-action pan-y
  · 아이폰 화면 고정 — viewport·입력 16px 이상·touch-action
  · 390 / 1280 가로 넘침 0 · 오프라인 · 콘솔 오류 0 · 외부 전송 0
  · v11 사진 자르기(크롭) — 사진을 고르면 바로 크롭 화면, 네 모서리 핸들·박스 이동 드래그,
    비율 자유/1:1/3:4/4:3 · ↺ 90° 회전 · `원본 그대로`/`자르기 적용`(잘라 JPEG 압축) · 여러 장은 1/N 순서
  · 스크린샷 downloads/hospital_note/21_v11_crop_modal_390 · 19_v10_summary_390 · 17_v9_home_2x2_390
    · 18_v9_list_balance_390
    (그밖에 15_v8_pharmacy_home_390 · 16_v8_pharmacy_add_390, 12_v6·13_v6·14_v7 것)
"""
import asyncio
import base64
import calendar
import io
import json
import os
import socket
import sys
from datetime import date, datetime, timedelta

from PIL import Image, ImageDraw, ImageFont
from playwright.async_api import async_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(BASE))
SHOTS = os.path.join(ROOT, "downloads", "hospital_note")
FIX = os.path.join(BASE, ".dev", "fixtures")
TODAY = date.today()
NEXT_DATE = TODAY + timedelta(days=7)
YESTERDAY = TODAY - timedelta(days=1)
ANNUAL_END = None  # 1년 빠른 채움 결과 (run() 안에서 계산)

PASS, FAIL, WARN, ERRORS, EXTERNAL = [], [], [], [], []

LAUNCH_ARGS = [
    "--disable-dev-shm-usage",
    "--disable-gpu",
    "--disable-software-rasterizer",
    "--renderer-process-limit=2",
]
CHROME_TMP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".chrometmp")
BROWSER_ENV = {**os.environ, "TMPDIR": CHROME_TMP}


def check(name, cond, detail=""):
    if cond:
        PASS.append(name)
        print(f"  ✓ {name}")
    else:
        FAIL.append(f"{name} — {detail}")
        print(f"  ✗ {name} — {detail}")


def warn(name, detail=""):
    WARN.append(f"{name} — {detail}")
    print(f"  ! {name} — {detail}")


def won(n):
    return f"{n:,}원"


def mdy(d):
    return f"{d.month}. {d.day}."


def full(d):
    return f"{d.year}년 {d.month}월 {d.day}일"


def weekday(d):
    return "월화수목금토일"[d.weekday()]


def dot(d):
    return f"{d.year:04d}.{d.month:02d}.{d.day:02d}"


def add_months(d, months):
    """앱의 빠른 채움과 같게: 시작일 + N개월 − 1일."""
    m = d.month - 1 + months
    y = d.year + m // 12
    m = m % 12 + 1
    day = min(d.day, calendar.monthrange(y, m)[1])
    return date(y, m, day) - timedelta(days=1)


# ── 테스트 사진 ─────────────────────────
def data_url_of(path):
    with open(path, "rb") as fh:
        return "data:image/jpeg;base64," + base64.b64encode(fh.read()).decode()


def make_receipt(path):
    W, H = 1500, 2000
    img = Image.new("RGB", (W, H), "#FBFAF7")
    d = ImageDraw.Draw(img)
    kr = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"

    def font(size):
        try:
            return ImageFont.truetype(kr, size)
        except Exception:
            try:
                return ImageFont.load_default(size=size)
            except Exception:
                return ImageFont.load_default()

    big, mid, small = font(64), font(38), font(31)
    d.rectangle([0, 0, W, 260], fill="#1B64DA")
    d.text((70, 62), "일산차병원", fill="white", font=big)
    d.text((70, 152), "진료비 영수증 · 계산서", fill="#CFE2FF", font=mid)
    rows = [
        ("진찰료", "42,000"),
        ("초음파 검사", "68,000"),
        ("처방 및 조제", "10,000"),
        ("합계", "120,000"),
    ]
    y = 340
    for label, price in rows:
        d.text((80, y), label, fill="#333333", font=mid)
        d.text((W - 380, y), price, fill="#333333", font=mid)
        y += 92
    d.line([80, y + 10, W - 80, y + 10], fill="#CCCCCC", width=4)
    y += 80
    d.text((80, y), f"진료일 {TODAY.isoformat()}  10:30", fill="#555555", font=small)
    d.text((80, y + 62), "환자 백승우", fill="#555555", font=small)
    d.text((80, y + 124), "영수증번호 2026-1126-0031", fill="#555555", font=small)
    d.rectangle([80, y + 230, W - 80, y + 520], outline="#DDDDDD", width=4)
    for i in range(30):
        x = 100 + i * 42
        h = 60 + (i * 53) % 190
        d.rectangle([x, y + 480 - h, x + 26, y + 480], fill="#222222")
    grain = Image.effect_noise((W, H), 22).convert("RGB")
    img = Image.blend(img, grain, 0.12)
    img.save(path, "PNG")
    return path


def make_plain_photo(path):
    """종이처럼 도드라지는 영역이 없는 사진 — 자동 맞춤이 기본 사각형으로 물러나는지 확인용."""
    W, H = 900, 1200
    img = Image.new("RGB", (W, H), "#E6E3DD")
    d = ImageDraw.Draw(img)
    for y in range(H):
        v = 228 - int(10 * y / H)
        d.line([0, y, W, y], fill=(v, v - 2, v - 6))
    grain = Image.effect_noise((W, H), 10).convert("RGB")
    img = Image.blend(img, grain, 0.05)
    img.save(path, "PNG")
    return path


def make_receipt_on_desk(path):
    """어두운 책상 위에 놓인 밝은 영수증 — 자동 맞춤(자동 영역 감지) 확인용.
    영수증이 차지하는 비율을 함께 돌려준다."""
    W, H = 1200, 1600
    img = Image.new("RGB", (W, H), "#3A342C")
    d = ImageDraw.Draw(img)
    for i in range(70):
        y0 = i * 24
        shade = 62 + (i * 7) % 20
        d.line([0, y0, W, y0 + (i % 4)], fill=(shade, shade - 8, shade - 18), width=7)
    x1, y1, x2, y2 = 240, 220, 960, 1180
    d.rectangle([x1 + 12, y1 + 16, x2 + 16, y2 + 18], fill="#221D17")   # 그림자
    d.rectangle([x1, y1, x2, y2], fill="#FBFAF7")                        # 영수증
    kr = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"

    def font(size):
        try:
            return ImageFont.truetype(kr, size)
        except Exception:
            try:
                return ImageFont.load_default(size=size)
            except Exception:
                return ImageFont.load_default()

    d.rectangle([x1, y1, x2, y1 + 120], fill="#1B64DA")
    d.text((x1 + 40, y1 + 22), "일산차병원", fill="white", font=font(52))
    d.text((x1 + 40, y1 + 82), "진료비 영수증", fill="#CFE2FF", font=font(30))
    y = y1 + 190
    for label, price in (("진찰료", "42,000"), ("초음파 검사", "68,000"), ("처방 및 조제", "10,000")):
        d.text((x1 + 40, y), label, fill="#333333", font=font(30))
        d.text((x2 - 300, y), price, fill="#333333", font=font(30))
        y += 74
    d.line([x1 + 40, y + 10, x2 - 40, y + 10], fill="#CCCCCC", width=3)
    y += 70
    d.text((x1 + 40, y), f"진료일 {TODAY.isoformat()}  10:30", fill="#555555", font=font(26))
    d.text((x1 + 40, y + 54), "환자 백승우", fill="#555555", font=font(26))
    grain = Image.effect_noise((W, H), 16).convert("RGB")
    img = Image.blend(img, grain, 0.08)
    img.save(path, "PNG")
    return path, {"x": x1 / W, "y": y1 / H, "w": (x2 - x1) / W, "h": (y2 - y1) / H}


# ── 서버 ─────────────────────────
MIME = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".webmanifest": "application/manifest+json",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
}


def read_asset(raw_path, directory=BASE):
    path = raw_path.split("?", 1)[0].split("#", 1)[0]
    if path in ("", "/"):
        path = "/index.html"
    rel = os.path.normpath(path.lstrip("/"))
    if rel.startswith(".."):
        return None, None
    full = os.path.join(directory, rel)
    if os.path.isdir(full):
        full = os.path.join(full, "index.html")
    if not os.path.isfile(full):
        return None, None
    with open(full, "rb") as fh:
        data = fh.read()
    ctype = MIME.get(os.path.splitext(full)[1].lower(), "application/octet-stream")
    return data, ctype


async def handle_conn(conn):
    loop = asyncio.get_running_loop()
    try:
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = await loop.sock_recv(conn, 65536)
            if not chunk:
                return
            buf += chunk
            if len(buf) > 262144:
                return
        head = buf.split(b"\r\n\r\n", 1)[0].decode("latin-1")
        line = head.split("\r\n")[0].split(" ")
        if len(line) < 2:
            return
        body, ctype = read_asset(line[1])
        status = "200 OK" if body is not None else "404 Not Found"
        if body is None:
            body, ctype = b"not found", "text/plain; charset=utf-8"
        headers = (
            f"HTTP/1.1 {status}\r\n"
            f"Content-Type: {ctype}\r\n"
            f"Content-Length: {len(body)}\r\n"
            "Cache-Control: no-store\r\n"
            "Connection: close\r\n\r\n"
        ).encode("latin-1")
        await loop.sock_sendall(conn, headers + body)
    except Exception:
        pass
    finally:
        try:
            conn.close()
        except OSError:
            pass


async def accept_loop(sock):
    loop = asyncio.get_running_loop()
    while True:
        try:
            conn, _ = await loop.sock_accept(sock)
        except (OSError, asyncio.CancelledError):
            return
        loop.create_task(handle_conn(conn))


def start_server():
    sock = socket.socket()
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("127.0.0.1", 0))
    sock.listen(128)
    sock.setblocking(False)
    port = sock.getsockname()[1]
    task = asyncio.get_running_loop().create_task(accept_loop(sock))
    return sock, port, task


# ── 페이지 ─────────────────────────
async def new_page(browser, width=390, height=844, storage=None, clear=True):
    last = None
    ctx = None
    page = None
    for _ in range(3):
        try:
            ctx = await browser.new_context(
                viewport={"width": width, "height": height},
                device_scale_factor=2,
                accept_downloads=True,
                locale="ko-KR",
            )
            page = await ctx.new_page()
            break
        except Exception as exc:   # 렌더러가 한 번 죽으면 새 컨텍스트로 다시
            last = exc
            page = None
            if ctx is not None:
                try:
                    await ctx.close()
                except Exception:
                    pass
            await asyncio.sleep(0.8)
    if page is None:
        raise last
    page.on("console", lambda m: ERRORS.append(f"[{m.type}] {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: ERRORS.append(f"[pageerror] {e}"))
    page.on(
        "request",
        lambda r: EXTERNAL.append(r.url)
        if r.url.startswith("http") and "127.0.0.1" not in r.url
        else None,
    )
    if storage:
        payload = json.dumps(storage)
        await page.add_init_script(
            "localStorage.setItem('hospitalnote.v1', " + json.dumps(payload) + ");"
        )
    elif clear:
        await page.add_init_script("try { localStorage.clear(); } catch (e) {}")
    return ctx, page


async def goto(page, port):
    await page.goto(f"http://127.0.0.1:{port}/index.html", wait_until="networkidle")
    await page.wait_for_function("document.documentElement.dataset.ready === '1'")


async def open_form(page):
    await page.click("#addBtn")
    await page.wait_for_selector("#visitWrap:not([hidden])")
    await page.wait_for_timeout(230)


async def state_of(page):
    return await page.evaluate("() => JSON.parse(JSON.stringify(window.__hospital.state))")


async def open_detail(page, vid):
    await page.click(f'[data-open="{vid}"]')
    await page.wait_for_selector("#detailWrap:not([hidden])")
    await page.wait_for_timeout(200)


async def settle(page, timeout=3500):
    try:
        await page.wait_for_selector("#toast", state="hidden", timeout=timeout)
    except Exception:
        pass


async def open_annual_picker(page):
    await page.click("#annualBarBtn")
    await page.wait_for_selector("#annualPickWrap:not([hidden])")
    await page.wait_for_timeout(220)


async def crop_upload(page, files, mode="apply", expect=None, sel="#photoInput"):
    """사진을 고르면 크롭 화면이 뜬다 — 자르기 적용(또는 원본 그대로)까지 마쳐 붙인다."""
    files = [files] if isinstance(files, str) else list(files)
    count = expect if expect is not None else len(files)
    await page.set_input_files(sel, files)
    for _ in range(count):
        await page.wait_for_selector("#cropWrap:not([hidden])", timeout=15000)
        await page.wait_for_timeout(200)
        await page.click("#cropApply" if mode == "apply" else "#cropOriginal")
        await page.wait_for_timeout(220)
    await page.wait_for_function("() => document.getElementById('cropWrap').hidden", timeout=15000)
    await page.wait_for_timeout(120)


async def crop_box(page):
    return await page.evaluate("""() => {
        const b = document.getElementById('cropBox').getBoundingClientRect();
        const f = document.getElementById('cropFrame').getBoundingClientRect();
        return { x: b.x - f.x, y: b.y - f.y, w: b.width, h: b.height, fw: f.width, fh: f.height };
    }""")


async def crop_drag(page, target, dx, dy):
    """크롭 박스(또는 모서리 핸들)를 손가락처럼 끌어 본다."""
    box = await page.locator(target).bounding_box()
    await page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    await page.mouse.down()
    await page.mouse.move(box["x"] + box["width"] / 2 + dx, box["y"] + box["height"] / 2 + dy, steps=12)
    await page.mouse.up()
    await page.wait_for_timeout(180)


async def run():
    os.makedirs(SHOTS, exist_ok=True)
    os.makedirs(FIX, exist_ok=True)
    photo_path = make_receipt(os.path.join(FIX, "receipt.png"))
    desk_path, desk_rect = make_receipt_on_desk(os.path.join(FIX, "receipt_on_desk.png"))
    plain_path = make_plain_photo(os.path.join(FIX, "plain.png"))
    annual_end = add_months(TODAY, 12)
    annual_dday = f"D-{(annual_end - TODAY).days}"

    sock, port, server_task = start_server()
    print(f"· 검증 서버 http://127.0.0.1:{port}")

    async with async_playwright() as p:
        os.makedirs(CHROME_TMP, exist_ok=True)
        browser = await p.chromium.launch(args=LAUNCH_ARGS, env=BROWSER_ENV)

        # ─────────────────────────────────────────────
        print("\n[1] 첫 화면 · 하단 2칸 바 · PWA v5 자원")
        ctx0, page0 = await new_page(browser)
        await goto(page0, port)
        check("앱 제목", "병원노트" in (await page0.title()), await page0.title())
        check("브랜드 제목", (await page0.inner_text(".brand-title")) == "병원노트")
        check("첫 카드 제목 충전 사용 내역", (await page0.inner_text("#poolToggle")) == "충전 사용 내역",
              await page0.inner_text("#poolToggle"))
        check("사용가능액 없음 안내", await page0.is_visible("#poolEmpty"))
        check("빈 상태 제목", (await page0.inner_text(".pool-empty-title")) == "아직 등록한 결제권이 없어요",
              await page0.inner_text(".pool-empty-title"))
        check("빈 상태 버튼 '＋ 결제권 추가'", (await page0.inner_text("#poolEmptyAdd")) == "＋ 결제권 추가",
              await page0.inner_text("#poolEmptyAdd"))
        check("빈 상태 사용가능액 보조 링크", await page0.is_visible("#poolEmptyPool"))
        check("결제권 없을 땐 ＋ 결제권 추가 숨김", await page0.is_hidden("#chargeBtn"))
        check("상단 버튼 글자 '＋ 결제권 추가'",
              (await page0.inner_text("#chargeBtn")).strip() == "＋ 결제권 추가",
              await page0.inner_text("#chargeBtn"))
        check("진료 기록 버튼", await page0.is_visible("#addBtn"))
        check("빈 목록 안내", await page0.is_visible("#emptyState"))

        check("하단 바로가기 바 보임", await page0.is_visible("#quickBar"))
        check("바 = 연간 결제권 한 칸", "연간 결제권" in (await page0.inner_text("#annualBarBtn")),
              await page0.inner_text("#annualBarBtn"))
        check("연간권 없으면 '등록하기'", (await page0.inner_text("#annualBarMeta")) == "등록하기",
              await page0.inner_text("#annualBarMeta"))
        cells = await page0.evaluate("""() => {
            const bar = document.getElementById('quickBar');
            return Array.from(bar.children).map((el) => ({
                tag: el.tagName.toLowerCase(), cls: el.className,
                h: el.getBoundingClientRect().height,
                w: el.getBoundingClientRect().width,
                border: getComputedStyle(el).borderTopStyle,
            }));
        }""")
        check("바는 1칸(빈 점선 칸 없음)", len(cells) == 1, str(cells))
        check("점선 빈 칸 요소 없음", await page0.locator(".quickbar-cell.slot").count() == 0)
        check("바 칸 높이 44px 이상", min(c["h"] for c in cells) >= 44, str([c["h"] for c in cells]))
        geo = await page0.evaluate("""() => {
            const bar = document.getElementById('quickBar').getBoundingClientRect();
            const cell = document.getElementById('annualBarBtn').getBoundingClientRect();
            const fab = document.getElementById('addBtn').getBoundingClientRect();
            return { barTop: bar.top, barBottom: bar.bottom, barLeft: bar.left, barRight: bar.right,
                     cellLeft: cell.left, cellRight: cell.right, cellW: cell.width,
                     fabTop: fab.top, fabBottom: fab.bottom, fabLeft: fab.left, fabRight: fab.right,
                     fabW: fab.width, vh: innerHeight };
        }""")
        check("바가 '진료 기록 추가' 바로 위", geo["barBottom"] <= geo["fabTop"] and geo["fabTop"] - geo["barBottom"] <= 12,
              str(geo))
        check("바와 버튼 왼·오른쪽 맞춤", abs(geo["barLeft"] - geo["fabLeft"]) <= 1
              and abs(geo["barRight"] - geo["fabRight"]) <= 1, str(geo))
        check("바가 버튼과 같은 전체 너비", abs(geo["cellW"] - geo["fabW"]) <= 1,
              f"{geo['cellW']} / {geo['fabW']}")
        check("바 칸이 바를 꽉 채움", abs(geo["cellLeft"] - geo["barLeft"]) <= 1
              and abs(geo["cellRight"] - geo["barRight"]) <= 1, str(geo))
        check("바가 화면 안에 있음", geo["barTop"] > 0 and geo["fabBottom"] <= geo["vh"] + 1, str(geo))
        check("처음엔 남은 금액 0원", (await page0.inner_text("#sumRemain")) == "0원")
        check("처음엔 실비 미청구 0건", (await page0.inner_text("#sumUnclaimed")) == "0건")

        # 결제권이 없을 때 바/빈 상태 버튼은 결제권 등록 시트로 바로 이어진다
        await page0.click("#annualBarBtn")
        await page0.wait_for_selector("#annualWrap:not([hidden])")
        await page0.wait_for_timeout(250)
        check("결제권 없으면 바는 등록 시트", (await page0.inner_text("#annualTitle")) == "결제권 추가",
              await page0.inner_text("#annualTitle"))
        mode_labels0 = [t.strip() for t in await page0.locator("#annualModeSeg button").all_inner_texts()]
        check("＋ 결제권 추가에 금액형·횟수형 선택", mode_labels0 == ["금액형", "횟수형"], str(mode_labels0))
        check("등록 시트 안내 문구", "금액형은 진료비만큼" in (await page0.inner_text("#annualWrap")))
        await page0.click("#annualClose")
        await page0.wait_for_timeout(200)
        check("등록 시트 닫힘", await page0.is_hidden("#annualWrap"))

        manifest = await page0.evaluate("fetch('./manifest.webmanifest').then(r => r.json())")
        check("manifest 이름", manifest.get("short_name") == "병원노트", str(manifest.get("short_name")))
        check("manifest 아이콘 3종", len(manifest.get("icons", [])) == 3)
        check("manifest 테마", manifest.get("theme_color") == "#F2F4F6")
        check("manifest standalone", manifest.get("display") == "standalone")
        sw = await page0.evaluate("fetch('./sw.js').then(r => r.text())")
        check("sw 캐시 이름 hospital-note-v11", "hospital-note-v11" in sw)
        check("sw가 v11 자원을 미리 받음", "styles.css?v=11" in sw and "app.js?v=11" in sw)
        html = await page0.evaluate("fetch('./index.html').then(r => r.text())")
        check("index ?v=11", "styles.css?v=11" in html and "app.js?v=11" in html)
        for asset in ["icon.svg", "icon-192.png", "icon-512.png", "apple-touch-icon.png",
                      "manifest.webmanifest", "icon-maskable-512.png"]:
            ok = await page0.evaluate(f"fetch('./{asset}').then(r => r.ok)")
            check(f"{asset} 제공", ok)
        app_src = open(os.path.join(BASE, "app.js"), encoding="utf-8").read()
        check("실시간 공유 코드 없음",
              "firebase" not in app_src.lower() and "websocket" not in app_src.lower())
        check("저장 키 hospitalnote.v1", "hospitalnote.v1" in app_src)

        # ─────────────────────────────────────────────
        print("\n[2] 사용가능액 100만")
        await page0.click("#poolEmptyPool")
        await page0.wait_for_selector("#addTypeWrap:not([hidden])")
        await page0.wait_for_timeout(180)
        await page0.click("#addTypePool")
        await page0.wait_for_selector("#poolWrap:not([hidden])")
        await page0.wait_for_timeout(200)
        check("사용가능액 시트 열림", (await page0.inner_text("#poolTitle")) == "사용가능액 추가")
        check("기본 이름 '병원 사용가능액'", (await page0.input_value("#fPoolName")) == "병원 사용가능액")
        labels = [t.strip() for t in await page0.locator("#poolAmountChips button[data-amount]").all_inner_texts()]
        check("빠른 금액 라벨 +", labels == ["+10만", "+30만", "+50만", "+100만"], str(labels))
        await page0.click('#poolAmountChips button[data-amount="300000"]')
        await page0.click('#poolAmountChips button[data-amount="300000"]')
        await page0.wait_for_timeout(150)
        check("빠른 금액 누적 60만", (await page0.input_value("#fPoolAmount")) == "600,000",
              await page0.input_value("#fPoolAmount"))
        await page0.click("#poolAmountChips [data-reset]")
        await page0.wait_for_timeout(120)
        check("초기화 → 빈 값", (await page0.input_value("#fPoolAmount")) == "")
        await page0.fill("#fPoolAmount", "1000000")
        check("금액 콤마 표시", (await page0.input_value("#fPoolAmount")) == "1,000,000")
        await page0.click("#poolSave")
        await page0.wait_for_timeout(450)
        check("저장 후 카드 보임", await page0.is_visible("#poolBody"))
        check("남은 금액 100만", (await page0.inner_text("#poolRemain")) == "1,000,000원")
        check("진행 막대 100%", await page0.evaluate(
            "parseFloat(document.getElementById('poolBar').style.width)") == 100.0)
        check("금액 추가 버튼 나타남", await page0.is_visible("#chargeBtn"))
        st = await state_of(page0)
        check("사용가능액 1개 저장", len(st["pools"]) == 1 and st["pools"][0]["base"] == 1000000, str(st["pools"]))
        check("요약 총 사용가능액 100만", (await page0.inner_text("#sumTotal")) == "1,000,000원")

        # ─────────────────────────────────────────────
        print("\n[3] 금액 추가(충전) 30만 → 총 130만")
        await page0.click("#poolCharge")
        await page0.wait_for_selector("#chargeWrap:not([hidden])")
        await page0.wait_for_timeout(180)
        check("금액 추가 시트", (await page0.inner_text("#chargeTitle")) == "금액 추가")
        check("사용가능액에선 충전 링크 보임", await page0.is_visible("#poolCharge"))
        check("충전 대상 표시", (await page0.inner_text("#chargePoolName")) == "병원 사용가능액")
        await page0.click("#chargeChips [data-reset]")
        await page0.click('#chargeChips button[data-amount="300000"]')
        await page0.wait_for_timeout(150)
        check("+30만 칩 → 300,000", (await page0.input_value("#fChargeAmount")) == "300,000")
        check("충전 미리보기",
              "추가 후 총 1,300,000원" in (await page0.inner_text("#chargePreview")),
              await page0.inner_text("#chargePreview"))
        await page0.click("#chargeSave")
        await page0.wait_for_timeout(500)
        check("충전 후 남은 금액 130만", (await page0.inner_text("#poolRemain")) == "1,300,000원")
        check("충전 후 총 130만", (await page0.inner_text("#poolTotal")) == "1,300,000원")
        history = await page0.inner_text("#poolHistory")
        check("내역에 충전 +300,000", "+300,000원" in history and "잔액 1,300,000원" in history, history[:200])
        check("내역에 처음 등록", "처음 등록" in history and "+1,000,000원" in history, history[:200])

        # ─────────────────────────────────────────────
        print("\n[4] 결제 구분 2개 · 일회성 진료 기록")
        await open_form(page0)
        check("진료 시트 열림", await page0.is_visible("#visitWrap"))
        check("제목 '진료 기록 추가'", (await page0.inner_text("#visitTitle")) == "진료 기록 추가")
        pay_labels = [t.strip() for t in await page0.locator("#paySeg button").all_inner_texts()]
        check("결제 구간 2개", pay_labels == ["연간 결제권", "일회성 지출"], str(pay_labels))
        check("'사용가능액 차감' 버튼 제거", await page0.locator('#paySeg button[data-pay="pool"]').count() == 0)
        check("진료 시트에 '사용가능액 차감' 글자 없음",
              "사용가능액 차감" not in (await page0.inner_text("#visitWrap")),
              (await page0.inner_text("#visitWrap"))[:200])
        check("사용가능액 선택 칩 영역 숨김", await page0.is_hidden("#poolPick"))
        check("연간권 없을 때 기본 일회성",
              await page0.get_attribute('#paySeg button[data-pay="oneoff"]', "aria-selected") == "true")
        check("일회성 안내 문구", await page0.is_visible("#payHint"))
        check("일회성엔 차감 미리보기 없음", (await page0.inner_text("#payPreview")) == "")
        check("날짜 기본 오늘", (await page0.input_value("#fDate")) == TODAY.isoformat())
        check("기본 대상 나", await page0.get_attribute('#targetSeg button[data-target="me"]', "aria-selected") == "true")

        sels = ["#targetSeg", "#fDate", "#fTime", "#fHospital", "#fItem", "#fCost",
                "#annualBox", "#paySeg", "#reimbSeg", "#fNextDate", "#photoGrid", "#fMemo"]
        tops = await page0.evaluate(
            "(sels) => sels.map(s => { const el = document.querySelector(s); return el ? Math.round(el.getBoundingClientRect().top) : null; })",
            sels,
        )
        check("입력 순서: 대상→날짜→시간→병원→항목→비용→연간권→결제→실비→예약→사진→메모",
              None not in tops and all(tops[i] < tops[i + 1] for i in range(len(tops) - 1)), str(tops))

        await page0.click("#nowBtn")
        await page0.wait_for_timeout(150)
        now_hm = datetime.now().strftime("%H:%M")
        got_time = await page0.input_value("#fTime")
        check("지금 버튼 → 진료 시간", got_time == now_hm, f"{got_time} vs {now_hm}")
        await page0.fill("#fHospital", "일산차병원")
        await page0.fill("#fItem", "산부인과")
        await page0.fill("#fCost", "120000")
        check("비용 콤마 표시", (await page0.input_value("#fCost")) == "120,000")

        await page0.click('#paySeg button[data-pay="annual"]')
        await page0.wait_for_timeout(150)
        check("결제권 없이 고르면 등록 안내", "결제권을 먼저 등록" in (await page0.inner_text("#payHint")),
              await page0.inner_text("#payHint"))
        await page0.click('#paySeg button[data-pay="oneoff"]')
        await page0.wait_for_timeout(150)

        await page0.click('#reimbSeg button[data-reimb="pending"]')
        await page0.fill("#fNextDate", NEXT_DATE.isoformat())
        await page0.fill("#fNextTime", "10:30")
        await page0.wait_for_timeout(150)
        calc = await page0.inner_text("#nextCalc")
        check("다음 예약 미리보기", full(NEXT_DATE) in calc and "D-7" in calc, calc)

        await crop_upload(page0, photo_path)
        await page0.wait_for_selector(".photo-cell")
        await page0.wait_for_timeout(200)
        check("사진 1장 첨부", await page0.locator(".photo-cell").count() == 1)
        stored = await page0.evaluate("() => window.__hospital.form.photos[0]")
        check("사진은 data URL JPEG", stored.startswith("data:image/jpeg;base64,"), stored[:32])
        raw = base64.b64decode(stored.split(",", 1)[1])
        with Image.open(io.BytesIO(raw)) as im:
            check("사진 900px 이하", max(im.size) <= 900, str(im.size))
            check("사진 비율 유지(3:4)", abs(im.size[0] / im.size[1] - 3 / 4) < 0.03, str(im.size))
        await crop_upload(page0, photo_path)
        check("사진 2장까지", await page0.locator(".photo-cell").count() == 2)
        await page0.set_input_files("#photoInput", [photo_path])
        await page0.wait_for_timeout(500)
        check("3장째는 토스트 안내", "2장까지" in (await page0.inner_text("#toast")),
              await page0.inner_text("#toast"))
        await page0.click('.photo-del[data-remove="1"]')
        await page0.wait_for_timeout(200)
        check("사진 빼기", await page0.locator(".photo-cell").count() == 1)

        await page0.click("#visitSave")
        await page0.wait_for_timeout(600)
        check("진료 기록 저장", await page0.locator(".visit-item").count() == 1,
              str(await page0.locator(".visit-item").count()))
        card = await page0.inner_text(".visit-item")
        check("카드 병원명", "일산차병원" in card)
        check("카드 비용", "120,000원" in card, card)
        check("카드 일회성 배지", "일회성" in card, card)
        check("카드 실비 청구 전", "실비 청구 전" in card)
        check("카드에 잔액 없음", "잔액" not in card, card)
        check("카드 진료 시간", got_time in card, card)
        check("카드 사진 1", "사진 1" in card, card)
        check("일회성 기록해도 사용가능액 그대로", (await page0.inner_text("#poolRemain")) == "1,300,000원")
        check("사용한 금액 0원", (await page0.inner_text("#poolSpent")) == "0원")
        check("요약에 일회성 지출 칸 없음", await page0.locator("#sumOneoff").count() == 0
              and "일회성 지출" not in (await page0.inner_text("#summaryCard")))
        check("요약 실비 미청구 1건", (await page0.inner_text("#sumUnclaimed")) == "1건")
        check("다음 예약 카드", (await page0.inner_text("#nextDday")) == "D-7"
              and (await page0.inner_text("#nextTitle")) == "일산차병원")
        st = await state_of(page0)
        v1 = st["visits"][0]
        check("저장 결제 일회성", v1["payMode"] == "oneoff" and v1["poolId"] is None, str(v1)[:180])
        check("저장 연간권 차감 없음", v1["annualId"] is None and v1["annualCount"] == 0, str(v1)[:180])
        check("저장 사진·예약·실비", len(v1["photos"]) == 1 and v1["nextDate"] == NEXT_DATE.isoformat()
              and v1["reimb"] == "pending")

        # ─────────────────────────────────────────────
        print("\n[5] 아내 · 일회성 두 번째 기록")
        await open_form(page0)
        chips = await page0.locator("#hospitalChips button").count()
        check("최근 병원 칩 생김", chips >= 1, str(chips))
        await page0.click('#hospitalChips button[data-hospital="일산차병원"]')
        check("최근 병원 칩 → 입력", (await page0.input_value("#fHospital")) == "일산차병원")
        await page0.click('#targetSeg button[data-target="wife"]')
        await page0.fill("#fDate", YESTERDAY.isoformat())
        await page0.fill("#fTime", "14:20")
        await page0.fill("#fHospital", "미소치과")
        await page0.fill("#fItem", "치과 스케일링")
        await page0.fill("#fCost", "80000")
        await page0.click('#paySeg button[data-pay="oneoff"]')
        await page0.click('#reimbSeg button[data-reimb="done"]')
        await page0.click("#visitSave")
        await page0.wait_for_timeout(600)
        check("기록 2건", await page0.locator(".visit-item").count() == 2)
        cards = await page0.locator(".visit-item").all_inner_texts()
        dental = [c for c in cards if "미소치과" in c][0]
        check("두 번째 카드 아내·80,000원·실비 완료",
              "아내" in dental and "80,000원" in dental and "실비 청구 완료" in dental, dental)
        check("목록 문구 전체 2건", (await page0.inner_text("#listCount")) == "전체 2건",
              await page0.inner_text("#listCount"))
        check("요약 병원비 — 직접 낸 일회성만 200,000원", (await page0.inner_text("#sumHospital")) == "200,000원"
              and (await page0.inner_text("#sumPharmacy")) == "0원",
              str([await page0.inner_text("#sumHospital"), await page0.inner_text("#sumPharmacy")]))

        # ─────────────────────────────────────────────
        print("\n[6] 두 번째 사용가능액 — 국민행복카드 50만")
        await page0.click("#poolTabs [data-pool-add]")
        await page0.wait_for_selector("#addTypeWrap:not([hidden])")
        await page0.click("#addTypePool")
        await page0.wait_for_selector("#poolWrap:not([hidden])")
        await page0.fill("#fPoolName", "국민행복카드")
        await page0.click('#poolAmountChips button[data-amount="500000"]')
        await page0.click("#poolSave")
        await page0.wait_for_timeout(500)
        check("사용가능액 2개 탭", await page0.locator("#poolTabs [data-pool]").count() == 2)
        check("새 사용가능액 잔액 50만", (await page0.inner_text("#poolRemain")) == "500,000원")
        st = await state_of(page0)
        pool1, pool2 = st["pools"][0], st["pools"][1]
        check("두 번째 이름 저장", pool2["name"] == "국민행복카드")
        check("요약 남은 금액 180만", (await page0.inner_text("#sumRemain")) == "1,800,000원")
        await page0.click(f'#poolTabs [data-pool="{pool1["id"]}"]')
        await page0.wait_for_timeout(250)
        check("첫 사용가능액으로 전환", (await page0.inner_text("#poolRemain")) == "1,300,000원")

        # ─────────────────────────────────────────────
        print("\n[7] 결제권 금액형 — ＋ 결제권 추가로 등록")
        await page0.click("#chargeBtn")
        await page0.wait_for_selector("#annualWrap:not([hidden])")
        await page0.wait_for_timeout(250)
        check("결제권 추가 시트", (await page0.inner_text("#annualTitle")) == "결제권 추가")
        mode_labels = [t.strip() for t in await page0.locator("#annualModeSeg button").all_inner_texts()]
        check("결제권 종류 2개", mode_labels == ["금액형", "횟수형"], str(mode_labels))
        check("기본은 금액형",
              await page0.get_attribute('#annualModeSeg button[data-amode="amount"]', "aria-selected") == "true")
        check("금액형엔 총 횟수 숨김", await page0.is_hidden("#annualCountGroup"))
        check("금액형 라벨 '금액'", (await page0.inner_text("#annualAmountLabel")) == "금액",
              await page0.inner_text("#annualAmountLabel"))
        await page0.fill("#fAnnualName", "벤스의원 연간권")
        await page0.click('#annualAmountChips button[data-amount="100000"]')
        await page0.click('#annualAmountChips button[data-amount="100000"]')
        await page0.wait_for_timeout(120)
        check("연간권 금액 누적 20만", (await page0.input_value("#fAnnualAmount")) == "200,000",
              await page0.input_value("#fAnnualAmount"))
        await page0.click("#annualAmountChips [data-reset]")
        await page0.fill("#fAnnualAmount", "686400")
        await page0.click('#annualQuick button[data-months="12"]')
        await page0.wait_for_timeout(200)
        check("1년 빠른 채움",
              (await page0.input_value("#fAnnualStart")) == TODAY.isoformat()
              and (await page0.input_value("#fAnnualEnd")) == annual_end.isoformat(),
              await page0.input_value("#fAnnualEnd"))
        sheet_calc = await page0.inner_text("#annualSheetCalc")
        check("금액형 미리보기", "금액 686,400원" in sheet_calc and annual_dday in sheet_calc, sheet_calc)
        await page0.click("#annualSave")
        await page0.wait_for_timeout(600)
        check("등록 후 시트 닫힘", await page0.is_hidden("#annualWrap"))
        check("바가 등록된 연간권 표시", (await page0.inner_text("#annualBarMeta")) == "1건 · 686,400원",
              await page0.inner_text("#annualBarMeta"))
        tabs = await page0.locator("#poolTabs [data-annual-tab]").all_inner_texts()
        check("연간권 탭 생김", len(tabs) == 1 and "벤스의원 연간권" in tabs[0] and annual_dday in tabs[0], str(tabs))
        order = await page0.locator("#poolTabs .pool-tab").all_inner_texts()
        check("결제권이 탭 첫 자리·사용가능액은 뒤", len(order) == 4 and "벤스의원 연간권" in order[0]
              and "병원 사용가능액" in order[1] and "추가" in order[-1], str(order))
        check("결제권 탭이 기본 선택", await page0.get_attribute(
            "#poolTabs [data-annual-tab]", "aria-selected") == "true")
        check("카드 총 금액", (await page0.inner_text("#poolTotal")) == "686,400원")
        check("카드 남은 금액", (await page0.inner_text("#poolRemain")) == "686,400원")
        check("카드 라벨 총 충전액", (await page0.inner_text("#poolTotalLabel")) == "총 충전액")
        check("카드 라벨 실제 결제 금액", (await page0.inner_text("#poolPaidLabel")) == "실제 결제 금액"
              and (await page0.inner_text("#poolPaid")) == "686,400원",
              str([await page0.inner_text("#poolPaidLabel"), await page0.inner_text("#poolPaid")]))
        per = await page0.inner_text("#poolPeriod")
        check("카드 기간·D-day", f"{dot(TODAY)} ~ {dot(annual_end)}" in per and annual_dday in per, per)
        check("연간권 상세 링크", await page0.is_visible("#poolDetail"))
        check("수정 문구 '기간·금액 수정'", (await page0.inner_text("#poolEdit")) == "기간·금액 수정",
              await page0.inner_text("#poolEdit"))
        st = await state_of(page0)
        ben = st["annuals"][0]
        check("금액형 저장", ben["mode"] == "amount" and ben["base"] == 686400 and ben["baseCount"] == 0, str(ben))

        # ─────────────────────────────────────────────
        print("\n[8] 결제권 횟수형 — 총 횟수·참고 금액")
        await page0.click("#chargeBtn")
        await page0.wait_for_selector("#annualWrap:not([hidden])")
        await page0.wait_for_timeout(250)
        await page0.fill("#fAnnualName", "라라피부 연간권")
        await page0.click('#annualModeSeg button[data-amode="count"]')
        await page0.wait_for_timeout(200)
        check("횟수 차감 선택", await page0.get_attribute(
            '#annualModeSeg button[data-amode="count"]', "aria-selected") == "true")
        check("총 횟수 입력 보임", await page0.is_visible("#annualCountGroup"))
        check("횟수형 라벨 참고용", "참고용" in (await page0.inner_text("#annualAmountLabel")),
              await page0.inner_text("#annualAmountLabel"))
        count_chips = [t.strip() for t in await page0.locator("#annualCountQuick button[data-count]").all_inner_texts()]
        check("빠른 횟수 버튼", count_chips == ["+1회", "+5회", "+10회"], str(count_chips))
        await page0.click('#annualCountQuick button[data-count="5"]')
        await page0.click('#annualCountQuick button[data-count="5"]')
        await page0.wait_for_timeout(150)
        check("빠른 횟수 누적 10회", (await page0.input_value("#fAnnualCountTotal")) == "10",
              await page0.input_value("#fAnnualCountTotal"))
        await page0.fill("#fAnnualAmount", "300000")
        await page0.wait_for_timeout(150)
        sheet_calc = await page0.inner_text("#annualSheetCalc")
        check("횟수형 미리보기", "총 10회" in sheet_calc and "결제 금액 300,000원" in sheet_calc, sheet_calc)
        overflow = await page0.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("390 연간권 시트 가로 넘침 0", overflow <= 1, f"{overflow}px")
        await page0.click("#annualSave")
        await page0.wait_for_timeout(600)
        check("횟수형 바 표시", (await page0.inner_text("#annualBarMeta")) == "2건 · 686,400원 · 10회",
              await page0.inner_text("#annualBarMeta"))
        check("카드 총 횟수 라벨", (await page0.inner_text("#poolTotalLabel")) == "총 횟수")
        check("카드 사용한 횟수 라벨", (await page0.inner_text("#poolSpentLabel")) == "사용한 횟수")
        check("카드 남은 횟수 라벨", (await page0.inner_text("#poolRemainLabel")) == "남은 횟수")
        check("카드 10회 / 0회 / 10회",
              (await page0.inner_text("#poolTotal")) == "10회"
              and (await page0.inner_text("#poolSpent")) == "0회"
              and (await page0.inner_text("#poolRemain")) == "10회",
              str([await page0.inner_text("#poolTotal"), await page0.inner_text("#poolSpent"),
                   await page0.inner_text("#poolRemain")]))
        st = await state_of(page0)
        lala = [a for a in st["annuals"] if a["name"] == "라라피부 연간권"][0]
        check("횟수형 저장", lala["mode"] == "count" and lala["baseCount"] == 10 and lala["base"] == 300000,
              str(lala))
        check("상단 버튼은 늘 '＋ 결제권 추가'", (await page0.inner_text("#chargeBtn")) == "＋ 결제권 추가",
              await page0.inner_text("#chargeBtn"))

        # ─────────────────────────────────────────────
        print("\n[9] 횟수형 연간권으로 진료 기록 — 차감 횟수")
        await open_form(page0)
        check("연간권 있으면 기본 연간권",
              await page0.get_attribute('#paySeg button[data-pay="annual"]', "aria-selected") == "true")
        check("금액형 선택 시 횟수 입력 숨김", await page0.is_hidden("#annualUsesBox"))
        await page0.click(f'#annualPickChips button[data-pick-annual="{lala["id"]}"]')
        await page0.wait_for_timeout(200)
        check("횟수형 선택 시 차감 횟수 보임", await page0.is_visible("#annualUsesBox"))
        check("차감 횟수 기본 1회", (await page0.input_value("#fAnnualCount")) == "1",
              await page0.input_value("#fAnnualCount"))
        check("횟수형 안내", "횟수형 연간권" in (await page0.inner_text("#payHint")),
              await page0.inner_text("#payHint"))
        calc = await page0.inner_text("#annualCalc")
        check("차감 후 남은 횟수 9회", "차감 후 남은 횟수 9회" in calc, calc)
        await page0.click('#annualCountChips button[data-uses="3"]')
        await page0.wait_for_timeout(150)
        check("3회 칩 → 7회", "차감 후 남은 횟수 7회" in (await page0.inner_text("#annualCalc")),
              await page0.inner_text("#annualCalc"))
        await page0.fill("#fAnnualCount", "2")
        await page0.wait_for_timeout(150)
        check("직접 입력 2회 → 8회", "차감 후 남은 횟수 8회" in (await page0.inner_text("#annualCalc")),
              await page0.inner_text("#annualCalc"))
        check("횟수형은 비용 없이도 저장 가능", (await page0.input_value("#fCost")) == "")
        await page0.fill("#fHospital", "라라피부과")
        await page0.fill("#fItem", "여드름")
        await settle(page0)
        await page0.click("#visitSave")
        await page0.wait_for_timeout(650)
        check("기록 3건", await page0.locator(".visit-item").count() == 3)
        cards = await page0.locator(".visit-item").all_inner_texts()
        lala_card = [c for c in cards if "라라피부과" in c][0]
        check("카드 2회 표시", "2회" in lala_card, lala_card)
        check("카드 연간권 차감 배지", "연간권 차감" in lala_card)
        check("카드 박스에 남은 횟수", "남은 횟수 8회" in lala_card, lala_card)
        check("카드 박스에 결제권 이름·유형", "라라피부 연간권" in lala_card and "횟수형" in lala_card, lala_card)
        check("카드 박스에 이용 기간", f"{dot(TODAY)} ~ {dot(annual_end)}" in lala_card, lala_card)
        check("카드에 중복 잔액 줄 없음", "잔액 " not in lala_card, lala_card)
        check("카드 잔액 표시", (await page0.inner_text("#poolRemain")) == "8회",
              await page0.inner_text("#poolRemain"))
        check("사용한 횟수 2회", (await page0.inner_text("#poolSpent")) == "2회")
        check("횟수 진행 막대 80%", 79.0 <= await page0.evaluate(
            "parseFloat(document.getElementById('poolBar').style.width)") <= 81.0)
        hist = await page0.inner_text("#poolHistory")
        check("내역 -2회·잔액 8회", "-2회" in hist and "잔액 8회" in hist, hist[:240])
        st = await state_of(page0)
        nv = [v for v in st["visits"] if v["hospital"] == "라라피부과"][0]
        check("저장 연간권·횟수", nv["payMode"] == "annual" and nv["annualId"] == lala["id"]
              and nv["annualCount"] == 2 and nv["cost"] == 0, str(nv)[:200])

        # ─────────────────────────────────────────────
        print("\n[10] 금액형 차감 · 차감 방식 변경")
        await open_form(page0)
        await page0.click(f'#annualPickChips button[data-pick-annual="{ben["id"]}"]')
        await page0.wait_for_timeout(180)
        check("금액형 선택 시 횟수 입력 숨김", await page0.is_hidden("#annualUsesBox"))
        await page0.fill("#fCost", "150000")
        await page0.wait_for_timeout(180)
        calc = await page0.inner_text("#annualCalc")
        check("금액형 차감 후 잔액 536,400원", "차감 후 잔액 536,400원" in calc, calc)
        await page0.fill("#fHospital", "벤스의원 일산")
        await page0.fill("#fItem", "제모")
        await settle(page0)
        await page0.click("#visitSave")
        await page0.wait_for_timeout(650)
        cards = await page0.locator(".visit-item").all_inner_texts()
        ben_card = [c for c in cards if "벤스의원 일산" in c][0]
        check("금액형 카드 150,000원·남은 금액", "150,000원" in ben_card and "남은 금액 536,400원" in ben_card,
              ben_card)
        check("금액형 카드에 기간·유형", "금액형" in ben_card and dot(annual_end) in ben_card, ben_card)
        check("금액형 카드에 잔액 줄 없음", "잔액 " not in ben_card, ben_card)
        await page0.click(f'#poolTabs [data-annual-tab="{ben["id"]}"]')
        await page0.wait_for_timeout(250)
        check("금액형 잔액 536,400원", (await page0.inner_text("#poolRemain")) == "536,400원")

        # 금액형 → 횟수형으로 변경
        await page0.click("#poolEdit")
        await page0.wait_for_selector("#annualWrap:not([hidden])")
        await page0.wait_for_timeout(250)
        check("수정 제목", (await page0.inner_text("#annualTitle")) == "결제권 수정")
        await page0.click('#annualModeSeg button[data-amode="count"]')
        await page0.wait_for_timeout(150)
        await page0.fill("#fAnnualCountTotal", "5")
        await page0.click("#annualSave")
        await page0.wait_for_timeout(600)
        check("횟수형으로 바뀌면 총 횟수 5회", (await page0.inner_text("#poolTotal")) == "5회",
              await page0.inner_text("#poolTotal"))
        check("바꾼 뒤 남은 횟수 5회", (await page0.inner_text("#poolRemain")) == "5회")
        st = await state_of(page0)
        ben_changed = [a for a in st["annuals"] if a["id"] == ben["id"]][0]
        check("차감 방식 변경 저장", ben_changed["mode"] == "count" and ben_changed["baseCount"] == 5,
              str(ben_changed))

        # 다시 금액형으로
        await page0.click("#poolEdit")
        await page0.wait_for_selector("#annualWrap:not([hidden])")
        await page0.wait_for_timeout(250)
        check("횟수형은 총 횟수 채워짐", (await page0.input_value("#fAnnualCountTotal")) == "5")
        await page0.click('#annualModeSeg button[data-amode="amount"]')
        await page0.wait_for_timeout(150)
        check("금액형으로 돌아가면 금액 칸", await page0.is_hidden("#annualCountGroup"))
        await page0.fill("#fAnnualAmount", "686400")
        await page0.click("#annualSave")
        await page0.wait_for_timeout(600)
        check("금액형 복귀 잔액 536,400원", (await page0.inner_text("#poolRemain")) == "536,400원",
              await page0.inner_text("#poolRemain"))

        # ─────────────────────────────────────────────
        print("\n[11] 결제권 선택 → 바로 진료 기록 · 상세 · 횟수 추가")
        await open_annual_picker(page0)
        check("결제권 여러 개면 선택 시트", (await page0.inner_text("#annualPickTitle")) == "결제권 선택")
        items = await page0.locator("#annualPickList .annual-manage-item").count()
        check("선택 시트에 결제권 2개", items == 2, str(items))
        overflow = await page0.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("390 결제권 선택 가로 넘침 0", overflow <= 1, f"{overflow}px")
        metas = await page0.locator("#annualPickList .annual-manage-meta").all_inner_texts()
        check("금액형 항목 남은 금액", any("금액형" in m and "536,400원" in m for m in metas), str(metas))
        check("횟수형 항목 남은 횟수", any("횟수형" in m and "8회" in m for m in metas), str(metas))
        await page0.click(f'#annualPickList [data-annual-pick="{lala["id"]}"]')
        await page0.wait_for_selector("#visitWrap:not([hidden])")
        await page0.wait_for_timeout(320)
        check("고른 결제권으로 진료 기록 시트", await page0.get_attribute(
            '#paySeg button[data-pay="annual"]', "aria-selected") == "true")
        check("고른 결제권이 차감 대상", await page0.get_attribute(
            f'#annualPickChips button[data-pick-annual="{lala["id"]}"]', "aria-selected") == "true")
        check("선택 시트는 닫힘", await page0.is_hidden("#annualPickWrap"))
        await page0.click("#visitClose")
        await page0.wait_for_timeout(280)

        # 상세는 상단 카드의 '연간권 상세'로 연다
        await page0.click(f'#poolTabs [data-annual-tab="{lala["id"]}"]')
        await page0.wait_for_timeout(220)
        await page0.click("#poolDetail")
        await page0.wait_for_selector("#annualDetailWrap:not([hidden])")
        await page0.wait_for_timeout(300)
        overflow = await page0.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("390 연간권 상세 가로 넘침 0", overflow <= 1, f"{overflow}px")
        check("상세 제목 = 연간권 이름", (await page0.inner_text("#annualDetailTitle")) == "라라피부 연간권")
        body = await page0.inner_text("#annualDetailBody")
        check("상세 총·사용·남은 횟수", "총 횟수" in body and "10회" in body and "사용한 횟수" in body
              and "8회" in body and "횟수형" in body, body[:320])
        check("상세 참고 결제 금액", "참고 금액" in body and "300,000원" in body, body[:400])
        check("상세 남은 횟수 대표값", (await page0.inner_text(".detail-cost")) == "8회",
              await page0.inner_text(".detail-cost"))
        check("상세 차감 내역", "-2회" in body, body[-240:])

        await page0.click("#annualDetailVisit")
        await page0.wait_for_selector("#visitWrap:not([hidden])")
        await page0.wait_for_timeout(300)
        check("상세 → 진료 기록 작성", await page0.get_attribute(
            '#paySeg button[data-pay="annual"]', "aria-selected") == "true")
        check("그 연간권 선택됨", await page0.get_attribute(
            f'#annualPickChips button[data-pick-annual="{lala["id"]}"]', "aria-selected") == "true")
        check("새 기록 차감 1회 기본", (await page0.input_value("#fAnnualCount")) == "1")
        await page0.click("#visitClose")
        await page0.wait_for_timeout(300)

        # 횟수 추가
        await page0.click(f'#poolTabs [data-annual-tab="{lala["id"]}"]')
        await page0.wait_for_timeout(220)
        await page0.click("#poolDetail")
        await page0.wait_for_selector("#annualDetailWrap:not([hidden])")
        await page0.wait_for_timeout(250)
        await page0.click("#annualDetailCharge")
        await page0.wait_for_selector("#chargeWrap:not([hidden])")
        await page0.wait_for_timeout(220)
        check("연간권 횟수 추가 제목", (await page0.inner_text("#chargeTitle")) == "연간권 횟수 추가",
              await page0.inner_text("#chargeTitle"))
        check("추가할 횟수 라벨", (await page0.inner_text("#chargeAmountLabel")) == "추가할 횟수")
        check("횟수 단위", (await page0.inner_text("#chargeAmountUnit")) == "회")
        check("금액 칩 대신 횟수 칩", await page0.is_hidden("#chargeChips")
              and await page0.is_visible("#chargeCountChips"))
        await page0.click('#chargeCountChips button[data-count-add="5"]')
        await page0.wait_for_timeout(150)
        check("횟수 추가 미리보기", "추가 후 총 15회" in (await page0.inner_text("#chargePreview"))
              and "남은 횟수 13회" in (await page0.inner_text("#chargePreview")),
              await page0.inner_text("#chargePreview"))
        await page0.click("#chargeSave")
        await page0.wait_for_timeout(600)
        check("횟수 추가 후 13회", (await page0.inner_text(".detail-cost")) == "13회",
              await page0.inner_text(".detail-cost"))
        check("횟수 추가 내역", "+5회" in (await page0.inner_text("#annualDetailBody")))
        await page0.click("#annualDetailClose")
        await page0.wait_for_timeout(250)

        # ─────────────────────────────────────────────
        print("\n[12] 필터 · 검색")
        await page0.click('#modeFilters button[data-mode="pool"]')
        await page0.wait_for_timeout(250)
        check("사용가능액 차감 필터 0건", await page0.locator(".visit-item").count() == 0)
        check("기록 없으면 안내", await page0.is_visible("#emptyState"))
        await page0.click('#modeFilters button[data-mode="all"]')
        await page0.wait_for_timeout(200)
        check("전체 4건", await page0.locator(".visit-item").count() == 4,
              str(await page0.locator(".visit-item").count()))
        await page0.click('#targetFilters button[data-target="me"]')
        await page0.wait_for_timeout(250)
        check("나 필터 3건", await page0.locator(".visit-item").count() == 3)
        await page0.click('#targetFilters button[data-target="wife"]')
        await page0.wait_for_timeout(250)
        check("아내 필터 1건", await page0.locator(".visit-item").count() == 1)
        await page0.click('#targetFilters button[data-target="all"]')
        await page0.click('#modeFilters button[data-mode="oneoff"]')
        await page0.wait_for_timeout(250)
        check("일회성 필터 2건", await page0.locator(".visit-item").count() == 2)
        await page0.click('#modeFilters button[data-mode="unclaimed"]')
        await page0.wait_for_timeout(250)
        check("실비 미청구 필터 1건", await page0.locator(".visit-item").count() == 1)
        await page0.click('#modeFilters button[data-mode="all"]')
        await page0.wait_for_timeout(200)
        await page0.fill("#searchInput", "일산")
        await page0.wait_for_timeout(350)
        check("병원명 검색 2건", await page0.locator(".visit-item").count() == 2)
        await page0.fill("#searchInput", "치과")
        await page0.wait_for_timeout(350)
        check("진료 항목 검색 1건", await page0.locator(".visit-item").count() == 1
              and "미소치과" in (await page0.inner_text(".visit-item")))
        await page0.fill("#searchInput", "없는병원")
        await page0.wait_for_timeout(350)
        check("검색 결과 없음 안내", await page0.is_visible("#emptyState"))
        await page0.click("#emptyReset")
        await page0.wait_for_timeout(350)
        check("초기화 후 4건", await page0.locator(".visit-item").count() == 4)

        # ─────────────────────────────────────────────
        print("\n[13] 상세 · 실비 원터치 · 수정")
        st = await state_of(page0)
        v1_id = [v["id"] for v in st["visits"] if v["hospital"] == "일산차병원"][0]
        benvid = [v["id"] for v in st["visits"] if v["hospital"] == "벤스의원 일산"][0]
        await open_detail(page0, v1_id)
        body = await page0.inner_text("#detailBody")
        check("상세 병원 제목", (await page0.inner_text("#detailTitle")) == "일산차병원")
        check("상세 일회성 결제", "일회성 지출" in body, body[:240])
        check("상세엔 차감 후 잔액 없음", "차감 후 잔액" not in body, body[:240])
        check("상세 다음 예약 D-7", "D-7" in body and full(NEXT_DATE) in body, body[:500])
        check("상세 사진 1장", await page0.locator(".detail-photos button").count() == 1)
        check("실비 전환 버튼", (await page0.inner_text("#detailReimb")) == "실비 청구 완료로 바꾸기")
        await page0.click("#detailReimb")
        await page0.wait_for_timeout(400)
        check("실비 완료로 전환", (await page0.inner_text("#sumUnclaimed")) == "0건")
        await page0.click("#detailReimb")
        await page0.wait_for_timeout(400)
        await page0.click("#detailEdit")
        await page0.wait_for_timeout(400)
        check("수정 시트 열림", (await page0.inner_text("#visitTitle")) == "진료 기록 수정")
        check("결제 유지 일회성", await page0.get_attribute(
            '#paySeg button[data-pay="oneoff"]', "aria-selected") == "true")
        await page0.fill("#fCost", "130000")
        await page0.click("#visitSave")
        await page0.wait_for_timeout(600)
        cards = await page0.locator(".visit-item").all_inner_texts()
        edited = [c for c in cards if "일산차병원" in c][0]
        check("수정 금액 반영", "130,000원" in edited, edited)
        check("요약 병원비 — 직접 낸 210,000원(결제권 차감 150,000원은 뺀다)",
              (await page0.inner_text("#sumHospital")) == "210,000원",
              await page0.inner_text("#sumHospital"))

        await open_detail(page0, benvid)
        body = await page0.inner_text("#detailBody")
        check("연간권 상세 결제 구분", "벤스의원 연간권에서 차감" in body, body[:300])
        check("연간권 상세 차감 후 잔액", "차감 후 잔액" in body and "536,400원" in body, body[:300])
        check("연간권 상세 이름·기간", "벤스의원 연간권" in body and dot(annual_end) in body, body[:400])
        await page0.click("#detailEdit")
        await page0.wait_for_timeout(400)
        await page0.fill("#fCost", "100000")
        await page0.wait_for_timeout(180)
        check("수정 시 잔액 재계산", "차감 후 잔액 586,400원" in (await page0.inner_text("#annualCalc")),
              await page0.inner_text("#annualCalc"))
        await page0.click("#visitSave")
        await page0.wait_for_timeout(600)
        await page0.click(f'#poolTabs [data-annual-tab="{ben["id"]}"]')
        await page0.wait_for_timeout(250)
        check("수정 후 잔액 586,400원", (await page0.inner_text("#poolRemain")) == "586,400원")

        # ─────────────────────────────────────────────
        print("\n[14] 기존 '사용가능액 차감' 기록 호환")
        legacy_storage = {
            "version": 2,
            "pools": [{
                "id": "pool-legacy", "name": "병원 사용가능액", "base": 1000000,
                "startDate": (TODAY - timedelta(days=60)).isoformat(), "topups": [], "createdAt": 1,
            }],
            "annuals": [],
            "visits": [
                {
                    "id": "visit-pool", "target": "me", "date": (TODAY - timedelta(days=2)).isoformat(),
                    "time": "10:00", "hospital": "동네의원", "item": "감기",
                    "cost": 120000, "payMode": "pool", "poolId": "pool-legacy", "reimb": "none",
                    "nextDate": "", "nextTime": "", "photos": [], "memo": "",
                    "createdAt": 2, "updatedAt": 2,
                },
                {
                    "id": "visit-one", "target": "wife", "date": (TODAY - timedelta(days=4)).isoformat(),
                    "time": "", "hospital": "미소치과", "item": "스케일링",
                    "cost": 50000, "payMode": "oneoff", "poolId": None, "reimb": "none",
                    "nextDate": "", "nextTime": "", "photos": [], "memo": "",
                    "createdAt": 3, "updatedAt": 3,
                },
            ],
        }
        ctx_l, page_l = await new_page(browser, storage=legacy_storage)
        await goto(page_l, port)
        await page_l.wait_for_timeout(350)
        check("이전 기록 2건", await page_l.locator(".visit-item").count() == 2)
        check("이전 사용가능액 사용 12만", (await page_l.inner_text("#poolSpent")) == "120,000원")
        check("이전 사용가능액 남은 88만", (await page_l.inner_text("#poolRemain")) == "880,000원")
        cards = await page_l.locator(".visit-item").all_inner_texts()
        pool_card = [c for c in cards if "동네의원" in c][0]
        check("기존 차감 기록 카드", "차감" in pool_card and "잔액 " not in pool_card, pool_card)
        await page_l.click('#modeFilters button[data-mode="pool"]')
        await page_l.wait_for_timeout(250)
        check("사용가능액 차감 필터 1건", await page_l.locator(".visit-item").count() == 1)
        await page_l.click('#modeFilters button[data-mode="all"]')
        await page_l.wait_for_timeout(200)
        await open_detail(page_l, "visit-pool")
        body = await page_l.inner_text("#detailBody")
        check("기존 기록 상세 차감", "병원 사용가능액에서 차감" in body and "880,000원" in body, body[:300])
        await page_l.click("#detailEdit")
        await page_l.wait_for_timeout(450)
        check("기존 기록 수정 시 결제 구간은 2개", await page_l.locator("#paySeg button").count() == 2)
        check("기존 기록은 사용가능액 차감 유지(선택 없음)",
              await page_l.get_attribute('#paySeg button[data-pay="annual"]', "aria-selected") == "false"
              and await page_l.get_attribute('#paySeg button[data-pay="oneoff"]', "aria-selected") == "false")
        check("기존 기록 안내 문구", "예전 기록은 사용가능액" in (await page_l.inner_text("#payHint")),
              await page_l.inner_text("#payHint"))
        check("사용가능액 칩 보임", await page_l.is_visible("#poolPick"))
        await page_l.fill("#fCost", "90000")
        await page_l.click("#visitSave")
        await page_l.wait_for_timeout(650)
        st_l = await state_of(page_l)
        kept = [v for v in st_l["visits"] if v["id"] == "visit-pool"][0]
        check("기존 기록 수정해도 차감 유지", kept["payMode"] == "pool" and kept["cost"] == 90000, str(kept)[:180])
        check("수정 후 남은 91만", (await page_l.inner_text("#poolRemain")) == "910,000원",
              await page_l.inner_text("#poolRemain"))
        check("이전 데이터 390 가로 넘침 0",
              await page_l.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 1)
        await ctx_l.close()

        # ─────────────────────────────────────────────
        print("\n[14b] v2·v3 데이터 호환 — 예전 연간권 금액 이어받기")
        anchor_start = TODAY - timedelta(days=30)
        anchor_end = anchor_start + timedelta(days=365)
        legacy_annual_storage = {
            "version": 1,
            "pools": [{"id": "pool-anchor", "name": "병원 사용가능액", "base": 1000000,
                       "startDate": (TODAY - timedelta(days=60)).isoformat(), "topups": [], "createdAt": 1}],
            "visits": [{
                "id": "visit-annual", "target": "me", "date": anchor_start.isoformat(), "time": "",
                "hospital": "벤스의원 일산", "item": "제모", "cost": 0, "annualAmount": 300000,
                "annualStart": anchor_start.isoformat(), "annualEnd": anchor_end.isoformat(),
                "payMode": "pool", "poolId": "pool-anchor", "reimb": "none",
                "nextDate": "", "nextTime": "", "photos": [], "memo": "연간 결제권 12회",
                "createdAt": 2, "updatedAt": 2,
            }],
        }
        ctx_a, page_a = await new_page(browser, storage=legacy_annual_storage)
        await goto(page_a, port)
        await page_a.wait_for_timeout(350)
        card = await page_a.inner_text(".visit-item")
        check("이전 연간권 카드 표시", "연간권" in card and "남은 금액 300,000원" in card, card)
        check("이전 연간권 기간", f"{dot(anchor_start)} ~ {dot(anchor_end)}" in card, card)
        pay_tag = await page_a.locator(".visit-item .pay").inner_text()
        check("이전 연간권 배지", pay_tag == "연간권 등록", pay_tag)
        st_a = await state_of(page_a)
        check("이전 금액이 연간권으로 이어짐", len(st_a["annuals"]) == 1
              and st_a["annuals"][0]["mode"] == "amount" and st_a["annuals"][0]["base"] == 300000,
              str(st_a["annuals"])[:200])
        await page_a.click("#poolTabs [data-annual-tab]")
        await page_a.wait_for_timeout(250)
        check("이어받은 연간권 잔액 30만", (await page_a.inner_text("#poolRemain")) == "300,000원",
              await page_a.inner_text("#poolRemain"))
        await open_detail(page_a, "visit-annual")
        body = await page_a.inner_text("#detailBody")
        check("이전 연간권 상세 기간", "이용 기간" in body and dot(anchor_end) in body, body[:300])
        check("이전 연간권 상세는 차감 없음", "차감 없음" in body, body[:300])
        await ctx_a.close()

        # ─────────────────────────────────────────────
        print("\n[14c] 비용이 함께 있는 횟수 차감")
        cnt_storage = {
            "version": 2,
            "pools": [],
            "annuals": [{"id": "ac", "name": "라라피부 연간권", "mode": "count", "base": 0,
                         "baseCount": 3, "startDate": (TODAY - timedelta(days=10)).isoformat(),
                         "endDate": (TODAY + timedelta(days=300)).isoformat(), "topups": [], "createdAt": 1}],
            "visits": [{"id": "vc", "target": "me", "date": TODAY.isoformat(), "time": "",
                        "hospital": "라라피부과", "item": "여드름", "cost": 40000, "annualCount": 1,
                        "annualId": "ac", "payMode": "annual", "poolId": None, "reimb": "none",
                        "nextDate": "", "nextTime": "", "photos": [], "memo": "",
                        "createdAt": 2, "updatedAt": 2}],
        }
        ctx_c, page_c = await new_page(browser, storage=cnt_storage)
        await goto(page_c, port)
        await page_c.wait_for_timeout(300)
        card = await page_c.inner_text(".visit-item")
        check("횟수+비용 카드 금액", "40,000원" in card, card)
        check("횟수+비용 카드 차감 표시", "남은 횟수 2회" in card and "횟수형" in card, card)
        check("횟수형 홈 카드 3회 중 2회", (await page_c.inner_text("#poolTotal")) == "3회"
              and (await page_c.inner_text("#poolSpent")) == "1회"
              and (await page_c.inner_text("#poolRemain")) == "2회",
              str([await page_c.inner_text("#poolTotal"), await page_c.inner_text("#poolSpent"),
                   await page_c.inner_text("#poolRemain")]))
        check("횟수형만 있으면 바에 횟수만", (await page_c.inner_text("#annualBarMeta")) == "1건 · 2회",
              await page_c.inner_text("#annualBarMeta"))
        await ctx_c.close()

        # ─────────────────────────────────────────────
        print("\n[14d] 진료 입력 중 '＋ 결제권'으로 횟수형 바로 등록")
        ctx_f, page_f = await new_page(browser)
        await goto(page_f, port)
        await open_form(page_f)
        await page_f.fill("#fHospital", "폼 등록 병원")
        await page_f.click("#annualAddBtn")
        await page_f.wait_for_selector("#annualWrap:not([hidden])")
        await page_f.wait_for_timeout(250)
        check("입력 중 결제권 시트", (await page_f.inner_text("#annualTitle")) == "결제권 추가")
        await page_f.fill("#fAnnualName", "폼 등록 연간권")
        await page_f.click('#annualModeSeg button[data-amode="count"]')
        await page_f.fill("#fAnnualCountTotal", "4")
        await page_f.click("#annualSave")
        await page_f.wait_for_timeout(650)
        check("등록 뒤 진료 입력 유지", await page_f.is_visible("#visitWrap"))
        check("등록한 연간권이 선택됨", await page_f.get_attribute(
            '#paySeg button[data-pay="annual"]', "aria-selected") == "true")
        check("바로 차감 횟수 입력", await page_f.is_visible("#annualUsesBox")
              and (await page_f.input_value("#fAnnualCount")) == "1")
        check("차감 후 3회 미리보기", "차감 후 남은 횟수 3회" in (await page_f.inner_text("#annualCalc")),
              await page_f.inner_text("#annualCalc"))
        await page_f.fill("#fItem", "진료")
        await page_f.click("#visitSave")
        await page_f.wait_for_timeout(650)
        check("폼에서 만든 연간권으로 차감", (await page_f.inner_text("#poolRemain")) == "3회",
              await page_f.inner_text("#poolRemain"))
        check("바 표시 1건 · 3회", (await page_f.inner_text("#annualBarMeta")) == "1건 · 3회",
              await page_f.inner_text("#annualBarMeta"))
        await ctx_f.close()

        # ─────────────────────────────────────────────
        print("\n[15] 백업 — 연간권 방식·횟수 포함")
        await settle(page0)
        await page0.click("#moreBtn")
        await page0.wait_for_timeout(300)
        info = await page0.inner_text("#moreInfo")
        check("백업 정보", "사용가능액 2개" in info and "연간권 2개" in info and "진료 기록 4건" in info, info)
        backup_path = os.path.join(FIX, "backup_v5.json")
        try:
            async with page0.expect_download(timeout=12000) as dl_info:
                await page0.click("#backupBtn")
            dl = await dl_info.value
            await dl.save_as(backup_path)
            data = json.load(open(backup_path, encoding="utf-8"))
            check("백업 파일 이름", dl.suggested_filename == f"hospital-note-backup-{TODAY.isoformat()}.json")
            check("백업 사용가능액 2개", len(data.get("pools", [])) == 2)
            check("백업 연간권 2개", len(data.get("annuals", [])) == 2, str(len(data.get("annuals", []))))
            modes = sorted(a["mode"] for a in data["annuals"])
            check("백업에 연간권 방식", modes == ["amount", "count"], str(modes))
            lala_b = [a for a in data["annuals"] if a["mode"] == "count"][0]
            check("백업에 총 횟수·참고 금액", lala_b["baseCount"] == 10 and lala_b["base"] == 300000, str(lala_b)[:200])
            check("백업에 횟수 충전 내역", any(t.get("count") == 5 for t in lala_b["topups"]), str(lala_b["topups"]))
            cnt_visit = [v for v in data["visits"] if v["hospital"] == "라라피부과"][0]
            check("백업에 차감 횟수", cnt_visit["annualCount"] == 2, str(cnt_visit)[:200])
            check("백업 진료 4건", len(data["visits"]) == 4)
            check("백업 후 시트 닫힘", await page0.is_hidden("#moreWrap"))
        except Exception as exc:
            check("백업 내려받기", False, str(exc))

        # ─────────────────────────────────────────────
        print("\n[16] 복원")
        ctx_r, page_r = await new_page(browser, clear=False)
        await goto(page_r, port)
        check("복원 전 빈 목록", await page_r.locator(".visit-item").count() == 0)
        await page_r.click("#moreBtn")
        await page_r.wait_for_timeout(250)
        await page_r.set_input_files("#restoreInput", backup_path)
        await page_r.wait_for_selector("#confirmWrap:not([hidden])")
        await page_r.wait_for_timeout(300)
        check("복원 확인 문구", "4건" in (await page_r.inner_text("#confirmDesc")),
              await page_r.inner_text("#confirmDesc"))
        await page_r.click("#confirmOk")
        await page_r.wait_for_timeout(700)
        check("복원 후 4건", await page_r.locator(".visit-item").count() == 4)
        check("복원 연간권 2개", await page_r.locator("#poolTabs [data-annual-tab]").count() == 2)
        check("복원 바 표시", (await page_r.inner_text("#annualBarMeta")) == "2건 · 586,400원 · 13회",
              await page_r.inner_text("#annualBarMeta"))
        st_r = await state_of(page_r)
        lala_r = [a for a in st_r["annuals"] if a["mode"] == "count"][0]
        check("복원 횟수형 연간권", lala_r["baseCount"] == 10, str(lala_r)[:160])
        cv = [v for v in st_r["visits"] if v["hospital"] == "라라피부과"][0]
        check("복원 차감 횟수", cv["annualCount"] == 2, str(cv)[:160])
        await page_r.click(f'#poolTabs [data-annual-tab="{lala_r["id"]}"]')
        await page_r.wait_for_timeout(250)
        check("복원 남은 횟수 13회", (await page_r.inner_text("#poolRemain")) == "13회",
              await page_r.inner_text("#poolRemain"))

        # ─────────────────────────────────────────────
        print("\n[17] 삭제 — 횟수 기록·연간권·기록")
        await open_detail(page_r, cv["id"])
        await page_r.click("#detailDelete")
        await page_r.wait_for_timeout(300)
        await page_r.click("#confirmOk")
        await page_r.wait_for_timeout(500)
        check("횟수 기록 삭제 후 3건", await page_r.locator(".visit-item").count() == 3)
        check("삭제하면 남은 횟수 복구 15회", (await page_r.inner_text("#poolRemain")) == "15회",
              await page_r.inner_text("#poolRemain"))
        await page_r.click("#poolDelete")
        await page_r.wait_for_selector("#confirmWrap:not([hidden])")
        await page_r.wait_for_timeout(250)
        check("연간권 삭제 확인 문구", "라라피부 연간권" in (await page_r.inner_text("#confirmDesc")),
              await page_r.inner_text("#confirmDesc"))
        await page_r.click("#confirmOk")
        await page_r.wait_for_timeout(600)
        check("연간권 삭제 후 1개", await page_r.locator("#poolTabs [data-annual-tab]").count() == 1)
        check("기록은 남음 3건", await page_r.locator(".visit-item").count() == 3)
        check("바 표시 갱신", (await page_r.inner_text("#annualBarMeta")) == "1건 · 586,400원",
              await page_r.inner_text("#annualBarMeta"))
        st_r = await state_of(page_r)
        check("연간권 삭제 저장", len(st_r["annuals"]) == 1)

        # ─────────────────────────────────────────────
        print("\n[18] 요약 · 충전 사용 내역 접기 (새로고침 유지)")
        check("처음엔 펼쳐짐", await page_r.is_visible("#summaryGrid"))
        await page_r.click("#summaryToggle")
        await page_r.wait_for_timeout(300)
        check("헤더 누르면 접힘", await page_r.is_hidden("#summaryGrid"))
        check("접히면 요약 칩", (await page_r.inner_text("#summaryChip")) == "남은 사용가능액 2,386,400원",
              await page_r.inner_text("#summaryChip"))
        saved_ui = await page_r.evaluate("() => localStorage.getItem('hospitalnote.ui')")
        check("접힘 상태 저장", '"summaryOpen":false' in saved_ui.replace(" ", ""), str(saved_ui))
        await page_r.reload(wait_until="networkidle")
        await page_r.wait_for_function("document.documentElement.dataset.ready === '1'", timeout=15000)
        await page_r.wait_for_timeout(400)
        check("새로고침해도 접힘", await page_r.is_hidden("#summaryGrid"))
        await page_r.click("#summaryToggle")
        await page_r.wait_for_timeout(300)
        check("한 번 더 누르면 펼침", await page_r.is_visible("#summaryGrid"))
        await page_r.click("#poolToggle")
        await page_r.wait_for_timeout(300)
        check("충전 카드 접힘", await page_r.is_hidden("#poolContent"))
        check("접힘 칩 금액", (await page_r.inner_text("#poolChip")) == "남은 금액 2,386,400원",
              await page_r.inner_text("#poolChip"))
        await page_r.click("#poolToggle")
        await page_r.wait_for_timeout(300)
        check("충전 카드 다시 펼침", await page_r.is_visible("#poolContent"))

        # ─────────────────────────────────────────────
        print("\n[19] 아이폰 화면 고정 + 모달 배경 스크롤 잠금")
        viewport = await page_r.get_attribute("meta[name=viewport]", "content")
        check("viewport width=device-width", "width=device-width" in (viewport or ""), str(viewport))
        check("viewport maximum-scale=1.0", "maximum-scale=1.0" in (viewport or ""), str(viewport))
        check("viewport user-scalable=no", "user-scalable=no" in (viewport or ""), str(viewport))
        check("viewport viewport-fit=cover", "viewport-fit=cover" in (viewport or ""), str(viewport))
        fields = await page_r.evaluate("""() => Array.from(
            document.querySelectorAll('input, textarea, select')
        ).map((el) => ({ id: el.id || el.getAttribute('aria-label') || el.type,
                         fs: parseFloat(getComputedStyle(el).fontSize) }))""")
        check("입력 항목 15개 이상 검사", len(fields) >= 15, str(len(fields)))
        small = [f for f in fields if f["fs"] < 16]
        check("입력 최소 글자 크기 16px", not small, str(small))
        page_css = await page_r.evaluate("""() => {
            const b = getComputedStyle(document.body);
            const h = getComputedStyle(document.documentElement);
            return { bodyTouch: b.touchAction, htmlTouch: h.touchAction,
                     overflowX: b.overflowX, overscroll: b.overscrollBehaviorY,
                     htmlOverscroll: h.overscrollBehaviorY,
                     textAdjust: h.webkitTextSizeAdjust || h.textSizeAdjust };
        }""")
        check("touch-action manipulation", page_css["htmlTouch"] == "manipulation"
              and page_css["bodyTouch"] == "manipulation", str(page_css))
        check("overflow-x hidden", page_css["overflowX"] == "hidden", str(page_css))
        check("overscroll-behavior-y contain",
              page_css["overscroll"] == "contain" and page_css["htmlOverscroll"] == "contain", str(page_css))
        check("text-size-adjust 100%", page_css["textAdjust"] in ("100%",), str(page_css))

        # 배경 스크롤 잠금 — 페이지를 내려 둔 채 모달 열기
        await page_r.evaluate("() => window.scrollTo(0, 260)")
        await page_r.wait_for_timeout(250)
        before_y = await page_r.evaluate("() => window.scrollY")
        check("모달 전 스크롤 위치", before_y >= 200, str(before_y))
        await page_r.click("#addBtn")
        await page_r.wait_for_selector("#visitWrap:not([hidden])")
        await page_r.wait_for_timeout(300)
        lock = await page_r.evaluate("""() => {
            const b = document.body;
            const cs = getComputedStyle(b);
            const sheet = document.querySelector('#visitWrap .sheet');
            const sbody = document.getElementById('visitBody');
            const scs = getComputedStyle(sheet);
            const bcs = getComputedStyle(sbody);
            return {
                cls: b.className, inlineTop: b.style.top,
                pos: cs.position, width: b.getBoundingClientRect().width,
                overflow: cs.overflow, bodyOverscroll: cs.overscrollBehaviorY,
                vw: innerWidth,
                sheetOverflowX: scs.overflowX, sheetOverscroll: scs.overscrollBehavior,
                sheetTouch: scs.touchAction,
                bodyOverflowX: bcs.overflowX, bodyOverscroll: bcs.overscrollBehavior,
                bodyTouch: bcs.touchAction,
                top: b.getBoundingClientRect().top,
                pageOverflow: document.documentElement.scrollWidth - innerWidth,
            };
        }""")
        check("모달 열리면 body.modal-open", "modal-open" in lock["cls"].split(), lock["cls"])
        check("body position fixed", lock["pos"] == "fixed", lock["pos"])
        check("body width 100%", abs(lock["width"] - lock["vw"]) <= 1, f"{lock['width']} / {lock['vw']}")
        check("body overflow hidden", lock["overflow"] == "hidden", lock["overflow"])
        check("body overscroll contain", lock["bodyOverscroll"] == "contain", lock["bodyOverscroll"])
        check("body top = -이전 스크롤", lock["inlineTop"] == f"-{before_y}px", lock["inlineTop"])
        check("뒤 배경이 그 자리에 고정됨", abs(lock["top"] + before_y) <= 2, str(lock["top"]))
        check("시트 overflow-x hidden", lock["sheetOverflowX"] == "hidden", lock["sheetOverflowX"])
        check("시트 overscroll contain", lock["sheetOverscroll"] == "contain", lock["sheetOverscroll"])
        check("시트 touch-action pan-y", lock["sheetTouch"] == "pan-y", lock["sheetTouch"])
        check("시트 본문 overflow-x hidden", lock["bodyOverflowX"] == "hidden", lock["bodyOverflowX"])
        check("시트 본문 overscroll contain", lock["bodyOverscroll"] == "contain", lock["bodyOverscroll"])
        check("시트 본문 touch-action pan-y", lock["bodyTouch"] == "pan-y", lock["bodyTouch"])
        check("모달 열린 채 가로 넘침 0", lock["pageOverflow"] <= 1, f"{lock['pageOverflow']}px")
        scrolled = await page_r.evaluate("""async () => {
            window.scrollTo(0, 600);
            await new Promise((r) => setTimeout(r, 120));
            return { y: window.scrollY, docTop: document.documentElement.scrollTop,
                     bodyTop: document.body.getBoundingClientRect().top };
        }""")
        check("모달 중 배경 스크롤 안 움직임",
              scrolled["y"] == 0 and scrolled["docTop"] == 0 and abs(scrolled["bodyTop"] + before_y) <= 2,
              str(scrolled))
        inner = await page_r.evaluate("""async () => {
            const b = document.getElementById('visitBody');
            const start = b.scrollTop;
            b.scrollTop = start + 180;
            await new Promise((r) => setTimeout(r, 80));
            return { start, now: b.scrollTop, scrollable: b.scrollHeight > b.clientHeight };
        }""")
        check("시트 안쪽은 스크롤됨", inner["scrollable"] and inner["now"] > inner["start"], str(inner))
        await page_r.click("#visitClose")
        await page_r.wait_for_timeout(350)
        after = await page_r.evaluate("""() => {
            const b = document.body;
            return { cls: b.className, pos: getComputedStyle(b).position, inlineTop: b.style.top,
                     y: window.scrollY };
        }""")
        check("닫으면 modal-open 해제", "modal-open" not in after["cls"].split(), after["cls"])
        check("닫으면 body 원래대로", after["pos"] != "fixed" and after["inlineTop"] == "", str(after))
        check("닫으면 스크롤 위치 복원", abs(after["y"] - before_y) <= 2, f"{after['y']} / {before_y}")

        # 상세 시트에서도 같은 잠금
        await page_r.click(".visit-item .visit-btn")
        await page_r.wait_for_selector("#detailWrap:not([hidden])")
        await page_r.wait_for_timeout(300)
        check("상세도 배경 잠금", "modal-open" in (await page_r.get_attribute("body", "class")).split())
        await page_r.click("#detailClose")
        await page_r.wait_for_timeout(300)
        check("상세 닫으면 해제", "modal-open" not in (await page_r.get_attribute("body", "class")).split())

        # ─────────────────────────────────────────────
        print("\n[20] 390 / 1280 레이아웃 · v5 스크린샷")
        shot_pool = {
            "id": "pool-shot", "name": "병원 사용가능액", "base": 400000,
            "startDate": (TODAY - timedelta(days=90)).isoformat(),
            "topups": [{"id": "tp-shot", "amount": 2350000, "memo": "국민행복카드 충전",
                        "date": (TODAY - timedelta(days=40)).isoformat(), "createdAt": 2}],
            "createdAt": 1,
        }
        shot_storage = {
            "version": 2,
            "pools": [shot_pool],
            "annuals": [
                {"id": "an-shot-ben", "name": "벤스의원 연간권", "mode": "amount", "base": 686400,
                 "baseCount": 0, "startDate": (TODAY - timedelta(days=1)).isoformat(),
                 "endDate": (TODAY + timedelta(days=699)).isoformat(),
                 "topups": [], "createdAt": 3},
                {"id": "an-shot-lala", "name": "라라피부 연간권", "mode": "count", "base": 300000,
                 "baseCount": 10, "startDate": (TODAY - timedelta(days=30)).isoformat(),
                 "endDate": (TODAY + timedelta(days=335)).isoformat(), "topups": [], "createdAt": 4},
            ],
            "visits": [
                {"id": "v-shot-1", "target": "me", "date": (TODAY - timedelta(days=1)).isoformat(),
                 "time": "17:00", "hospital": "벤스의원 일산", "item": "미간 보톡스",
                 "cost": 52800, "payMode": "pool", "poolId": "pool-shot", "reimb": "none",
                 "nextDate": "", "nextTime": "", "photos": [], "memo": "",
                 "createdAt": 5, "updatedAt": 5},
                {"id": "v-shot-2", "target": "me", "date": (TODAY - timedelta(days=1)).isoformat(),
                 "time": "11:30", "hospital": "벤스의원", "item": "수염 제모",
                 "cost": 150000, "annualCost": 0, "annualId": "an-shot-ben",
                 "payMode": "annual", "poolId": None, "reimb": "none",
                 "nextDate": "", "nextTime": "", "photos": [], "memo": "",
                 "createdAt": 4, "updatedAt": 4},
                {"id": "v-shot-3", "target": "me", "date": (TODAY - timedelta(days=3)).isoformat(),
                 "time": "10:00", "hospital": "벤스의원 일산", "item": "겨드랑이 제모",
                 "cost": 636400, "payMode": "pool", "poolId": "pool-shot", "reimb": "pending",
                 "nextDate": "", "nextTime": "", "photos": [], "memo": "",
                 "createdAt": 3, "updatedAt": 3},
                {"id": "v-shot-4", "target": "wife", "date": (TODAY - timedelta(days=5)).isoformat(),
                 "time": "", "hospital": "라라피부과", "item": "여드름 관리",
                 "cost": 0, "annualCount": 1, "annualId": "an-shot-lala",
                 "payMode": "annual", "poolId": None, "reimb": "none",
                 "nextDate": (TODAY + timedelta(days=9)).isoformat(), "nextTime": "15:00",
                 "photos": [], "memo": "", "createdAt": 2, "updatedAt": 2},
            ],
        }
        ctx_s, page_s = await new_page(browser, storage=shot_storage)
        await goto(page_s, port)
        await page_s.wait_for_timeout(400)
        check("스크린샷용 남은 사용가능액(사용가능액+결제권) 2,597,200원",
              (await page_s.inner_text("#sumRemain")) == "2,597,200원",
              await page_s.inner_text("#sumRemain"))
        check("스크린샷용 바 표시", (await page_s.inner_text("#annualBarMeta")) == "2건 · 536,400원 · 9회",
              await page_s.inner_text("#annualBarMeta"))
        first_tab = (await page_s.locator("#poolTabs .pool-tab").first.inner_text()).strip()
        check("첫 탭이 결제권(보라)·기본 선택", "벤스의원 연간권" in first_tab and await page_s.get_attribute(
            "#poolTabs [data-annual-tab]", "aria-selected") == "true", first_tab)
        check("카드 라벨 총 충전액", (await page_s.inner_text("#poolTotalLabel")) == "총 충전액")
        check("카드 남은 금액 536,400원", (await page_s.inner_text("#poolRemain")) == "536,400원",
              await page_s.inner_text("#poolRemain"))
        cards = await page_s.locator(".visit-item").all_inner_texts()
        ben_s = [c for c in cards if "수염 제모" in c][0]
        check("목록 결제권 박스 — 남은 금액·기간", "남은 금액 536,400원" in ben_s
              and f"{dot(TODAY - timedelta(days=1))} ~ {dot(TODAY + timedelta(days=699))}" in ben_s, ben_s)
        check("목록 카드에 중복 잔액 줄 없음", all("잔액 " not in c for c in cards),
              " | ".join(c.replace("\n", " ") for c in cards)[:200])
        lala_s = [c for c in cards if "라라피부과" in c][0]
        check("횟수형 목록 박스 — 남은 횟수", "남은 횟수 9회" in lala_s, lala_s)
        overflow = await page_s.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("390 목록 가로 넘침 0", overflow <= 1, f"{overflow}px")

        # 12_v6_home_390 — 개편된 상단 카드(결제권 첫 자리·＋ 결제권 추가) + 전체 너비 하단 바
        await page_s.evaluate("() => window.scrollTo(0, 0)")
        await page_s.wait_for_timeout(300)
        geo_s = await page_s.evaluate("""() => {
            const cell = document.getElementById('annualBarBtn').getBoundingClientRect();
            const fab = document.getElementById('addBtn').getBoundingClientRect();
            return { cellW: cell.width, fabW: fab.width, cellLeft: cell.left, fabLeft: fab.left };
        }""")
        check("스크린샷 화면 바 = 버튼 폭", abs(geo_s["cellW"] - geo_s["fabW"]) <= 1
              and abs(geo_s["cellLeft"] - geo_s["fabLeft"]) <= 1, str(geo_s))
        await page_s.click("#summaryToggle")
        await page_s.wait_for_timeout(300)
        shot12 = os.path.join(SHOTS, "12_v6_home_390.png")
        await page_s.screenshot(path=shot12)
        check("12_v6_home_390.png", os.path.getsize(shot12) > 20000)
        await page_s.screenshot(path=os.path.join(SHOTS, "01_home_390.png"))

        # 12b_v6_list_390 — 진료 목록 카드(결제권 박스·잔액 줄 없음) + 전체 너비 바
        await page_s.evaluate("() => window.scrollTo(0, 560)")
        await page_s.wait_for_timeout(340)
        shot12b = os.path.join(SHOTS, "12b_v6_list_390.png")
        await page_s.screenshot(path=shot12b)
        check("12b_v6_list_390.png", os.path.getsize(shot12b) > 20000)
        await page_s.evaluate("() => window.scrollTo(0, 0)")
        await page_s.wait_for_timeout(260)
        await page_s.click("#summaryToggle")
        await page_s.wait_for_timeout(260)

        # 13_v6_add_pass_390 — ＋ 결제권 추가(금액형·횟수형) 모달
        await page_s.click("#chargeBtn")
        await page_s.wait_for_selector("#annualWrap:not([hidden])")
        await page_s.wait_for_timeout(360)
        check("＋ 결제권 추가 모달", (await page_s.inner_text("#annualTitle")) == "결제권 추가")
        mode_labels_s = [t.strip() for t in await page_s.locator("#annualModeSeg button").all_inner_texts()]
        check("모달에 금액형·횟수형", mode_labels_s == ["금액형", "횟수형"], str(mode_labels_s))
        overflow = await page_s.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("390 결제권 추가 시트 가로 넘침 0", overflow <= 1, f"{overflow}px")
        shot13 = os.path.join(SHOTS, "13_v6_add_pass_390.png")
        await page_s.screenshot(path=shot13)
        check("13_v6_add_pass_390.png", os.path.getsize(shot13) > 20000)
        await page_s.click("#annualClose")
        await page_s.wait_for_timeout(250)

        # 진료 입력 시트 — 390 넘침·스크린샷
        await page_s.click("#addBtn")
        await page_s.wait_for_selector("#visitWrap:not([hidden])")
        await page_s.wait_for_timeout(300)
        try:
            await page_s.wait_for_selector("#toast", state="hidden", timeout=3000)
        except Exception:
            pass
        overflow = await page_s.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("390 입력 시트 가로 넘침 0", overflow <= 1, f"{overflow}px")
        await page_s.click("#visitClose")
        await page_s.wait_for_timeout(250)

        # 1280
        raw = await page_s.evaluate("() => localStorage.getItem('hospitalnote.v1')")
        ctx_d, page_d = await new_page(browser, width=1280, height=900, storage=json.loads(raw))
        await goto(page_d, port)
        await page_d.wait_for_timeout(350)
        overflow = await page_d.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("1280 가로 넘침 0", overflow <= 1, f"{overflow}px")
        cols = await page_d.evaluate("""() => {
            const side = document.querySelector('.side').getBoundingClientRect();
            const main = document.querySelector('.main').getBoundingClientRect();
            const bar = document.getElementById('quickBar').getBoundingClientRect();
            const fab = document.getElementById('addBtn').getBoundingClientRect();
            return { sideRight: side.right, mainLeft: main.left, sideTop: side.top,
                     mainTop: main.top, barTop: bar.top, barRight: bar.right,
                     fabTop: fab.top, fabRight: fab.right };
        }""")
        check("1280 두 단 배치", cols["sideRight"] <= cols["mainLeft"] and cols["sideTop"] < 200, str(cols))
        check("1280 바가 버튼 위·오른쪽 정렬",
              cols["barTop"] < cols["fabTop"] and abs(cols["barRight"] - cols["fabRight"]) <= 2, str(cols))
        await page_d.screenshot(path=os.path.join(SHOTS, "04_desktop_1280.png"))
        await page_d.click("#addBtn")
        await page_d.wait_for_selector("#visitWrap:not([hidden])")
        await page_d.wait_for_timeout(250)
        overflow = await page_d.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("1280 입력 시트 가로 넘침 0", overflow <= 1, f"{overflow}px")
        await page_d.click("#visitClose")
        await ctx_d.close()
        await ctx_s.close()

        # ─────────────────────────────────────────────
        print("\n[23] v6 — 결제권 중심 카드 · 하단 바 동작")
        v6_storage = {
            "version": 2,
            "pools": [{"id": "p6", "name": "병원 사용가능액", "base": 2800000,
                       "startDate": (TODAY - timedelta(days=120)).isoformat(), "topups": [], "createdAt": 1}],
            "annuals": [{"id": "a6", "name": "벤스의원 연간권", "mode": "amount", "base": 686400,
                         "baseCount": 0, "startDate": (TODAY - timedelta(days=1)).isoformat(),
                         "endDate": (TODAY + timedelta(days=699)).isoformat(), "topups": [], "createdAt": 2}],
            "visits": [
                {"id": "v6-pool", "target": "me", "date": (TODAY - timedelta(days=2)).isoformat(),
                 "time": "10:00", "hospital": "동네의원", "item": "감기", "cost": 120000,
                 "payMode": "pool", "poolId": "p6", "reimb": "none", "nextDate": "", "nextTime": "",
                 "photos": [], "memo": "", "createdAt": 2, "updatedAt": 2},
                {"id": "v6-annual", "target": "me", "date": (TODAY - timedelta(days=1)).isoformat(),
                 "time": "11:30", "hospital": "벤스의원", "item": "수염 제모", "cost": 150000,
                 "annualId": "a6", "payMode": "annual", "poolId": None, "reimb": "none",
                 "nextDate": "", "nextTime": "", "photos": [], "memo": "", "createdAt": 3, "updatedAt": 3},
            ],
        }
        ctx_v, page_v = await new_page(browser, storage=v6_storage)
        await goto(page_v, port)
        await page_v.wait_for_timeout(350)
        check("기본 선택 = 결제권(연간권)",
              await page_v.get_attribute("#poolTabs [data-annual-tab]", "aria-selected") == "true")
        order_v = await page_v.locator("#poolTabs .pool-tab").all_inner_texts()
        check("결제권 → 사용가능액 → 추가 순서", len(order_v) == 3 and "연간권" in order_v[0]
              and "병원 사용가능액" in order_v[1], str(order_v))
        check("카드에 결제권 남은 금액 536,400원", (await page_v.inner_text("#poolRemain")) == "536,400원",
              await page_v.inner_text("#poolRemain"))
        check("기본 선택에서 ＋ 결제권 추가", (await page_v.inner_text("#chargeBtn")) == "＋ 결제권 추가")
        check("결제권엔 금액 추가 링크(충전)", await page_v.is_visible("#poolCharge")
              and (await page_v.inner_text("#poolCharge")) == "금액 추가",
              await page_v.inner_text("#poolCharge"))
        check("결제권엔 연간권 상세 링크", await page_v.is_visible("#poolDetail"))

        # 결제권 1개 → 바를 누르면 바로 진료 기록 시트
        await page_v.click("#annualBarBtn")
        await page_v.wait_for_selector("#visitWrap:not([hidden])")
        await page_v.wait_for_timeout(320)
        check("결제권 1개면 바로 진료 기록 시트(선택 단계 없음)", await page_v.is_hidden("#annualPickWrap"))
        check("바에서 연 시트는 연간권 차감", await page_v.get_attribute(
            '#paySeg button[data-pay="annual"]', "aria-selected") == "true")
        check("바에서 연 시트에 그 결제권 선택", await page_v.get_attribute(
            '#annualPickChips button[data-pick-annual="a6"]', "aria-selected") == "true")
        check("바에서 연 시트의 남은 금액", "남은 금액 536,400원" in (await page_v.inner_text("#annualCalc")),
              (await page_v.inner_text("#annualCalc"))[:160])
        await page_v.click("#visitClose")
        await page_v.wait_for_timeout(280)

        # 사용가능액 탭 — 충전은 링크로 남김
        await page_v.click('#poolTabs [data-pool="p6"]')
        await page_v.wait_for_timeout(250)
        check("사용가능액 선택 시 총 사용가능액", (await page_v.inner_text("#poolTotalLabel")) == "총 사용가능액")
        check("사용가능액엔 충전 링크 보임", await page_v.is_visible("#poolCharge"))
        check("사용가능액엔 연간권 상세 없음", await page_v.is_hidden("#poolDetail"))
        await page_v.click("#poolCharge")
        await page_v.wait_for_selector("#chargeWrap:not([hidden])")
        await page_v.wait_for_timeout(220)
        await page_v.fill("#fChargeAmount", "200000")
        await page_v.click("#chargeSave")
        await page_v.wait_for_timeout(500)
        check("사용가능액 충전 유지", (await page_v.inner_text("#poolTotal")) == "3,000,000원",
              await page_v.inner_text("#poolTotal"))

        # ＋ 결제권 추가로 두 번째 결제권(횟수형)
        await page_v.click("#chargeBtn")
        await page_v.wait_for_selector("#annualWrap:not([hidden])")
        await page_v.wait_for_timeout(250)
        await page_v.fill("#fAnnualName", "라라피부 연간권")
        await page_v.click('#annualModeSeg button[data-amode="count"]')
        await page_v.wait_for_timeout(150)
        await page_v.fill("#fAnnualCountTotal", "5")
        await page_v.click("#annualSave")
        await page_v.wait_for_timeout(600)
        check("두 번째 결제권 등록", (await page_v.inner_text("#annualBarMeta")) == "2건 · 536,400원 · 5회",
              await page_v.inner_text("#annualBarMeta"))
        await page_v.click("#poolTabs [data-pool-add]")
        await page_v.wait_for_selector("#addTypeWrap:not([hidden])")
        await page_v.wait_for_timeout(180)
        check("＋ 추가엔 사용가능액도 있음", await page_v.is_visible("#addTypePool"))
        await page_v.click("#addTypeClose")
        await page_v.wait_for_timeout(200)

        cards_v = await page_v.locator(".visit-item").all_inner_texts()
        annual_card_v = [c for c in cards_v if "수염 제모" in c][0]
        check("진료 카드 결제권 박스 — 금액형·기간·남은 금액", "금액형" in annual_card_v
              and "남은 금액 536,400원" in annual_card_v
              and f"{dot(TODAY - timedelta(days=1))} ~ {dot(TODAY + timedelta(days=699))}" in annual_card_v,
              annual_card_v)
        pool_card_v = [c for c in cards_v if "감기" in c][0]
        check("일반 진료 카드에 잔액 줄 없음", "잔액 " not in pool_card_v, pool_card_v)
        check("일반 진료 카드는 차감 배지", "차감" in pool_card_v, pool_card_v)

        # 결제권 2개 → 바는 선택 시트부터
        await page_v.click("#annualBarBtn")
        await page_v.wait_for_selector("#annualPickWrap:not([hidden])")
        await page_v.wait_for_timeout(250)
        check("결제권 2개면 선택 시트", (await page_v.inner_text("#annualPickTitle")) == "결제권 선택")
        await page_v.click('#annualPickList [data-annual-pick="a6"]')
        await page_v.wait_for_selector("#visitWrap:not([hidden])")
        await page_v.wait_for_timeout(320)
        check("선택 뒤 바로 진료 기록 시트", await page_v.is_hidden("#annualPickWrap")
              and await page_v.get_attribute('#annualPickChips button[data-pick-annual="a6"]',
                                             "aria-selected") == "true")
        await page_v.click("#visitClose")
        await page_v.wait_for_timeout(250)
        overflow = await page_v.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("390 v6 화면 가로 넘침 0", overflow <= 1, f"{overflow}px")
        await ctx_v.close()

        # ─────────────────────────────────────────────
        print("\n[24] v7 — 중복 결제권 1회성 정리(벤스의원 연간권 하나로)")
        v7_end = TODAY + timedelta(days=699)
        v7_start = TODAY - timedelta(days=1)
        v7_storage = {
            "version": 2,
            "pools": [{"id": "p7", "name": "병원 사용가능액", "base": 2800000,
                       "startDate": (TODAY - timedelta(days=120)).isoformat(), "topups": [], "createdAt": 1}],
            "annuals": [{"id": "a7", "name": "벤스의원 연간권", "mode": "amount", "base": 2800000,
                         "baseCount": 0, "startDate": v7_start.isoformat(),
                         "endDate": v7_end.isoformat(), "topups": [], "createdAt": 2}],
            "visits": [
                {"id": "v7-1", "target": "me", "date": v7_start.isoformat(), "time": "11:30",
                 "hospital": "벤스의원", "item": "수염 제모", "cost": 686400,
                 "payMode": "pool", "poolId": "p7", "reimb": "none", "nextDate": "", "nextTime": "",
                 "photos": [], "memo": "", "createdAt": 3, "updatedAt": 3},
                {"id": "v7-2", "target": "me", "date": v7_start.isoformat(), "time": "17:00",
                 "hospital": "벤스의원 일산", "item": "미간 보톡스", "cost": 52800,
                 "payMode": "pool", "poolId": "p7", "reimb": "none", "nextDate": "", "nextTime": "",
                 "photos": [], "memo": "", "createdAt": 4, "updatedAt": 4},
            ],
        }
        ctx_7, page_7 = await new_page(browser, storage=v7_storage)
        await goto(page_7, port)
        await page_7.wait_for_timeout(420)
        st7 = await state_of(page_7)
        check("v7 · 결제권은 '벤스의원 연간권' 1개", len(st7["annuals"]) == 1
              and st7["annuals"][0]["name"] == "벤스의원 연간권", str(st7["annuals"])[:220])
        check("v7 · 중복 사용가능액 탭 삭제", len(st7["pools"]) == 0, str(st7["pools"])[:200])
        check("v7 · 연간권 이름·기간·방식 그대로", st7["annuals"][0]["startDate"] == v7_start.isoformat()
              and st7["annuals"][0]["endDate"] == v7_end.isoformat()
              and st7["annuals"][0]["mode"] == "amount", str(st7["annuals"][0])[:220])
        check("v7 · 진료 기록은 결제권 차감으로 이어짐",
              len(st7["visits"]) == 2 and all(v["payMode"] == "annual" and v["annualId"] == "a7"
                                              and v["poolId"] is None for v in st7["visits"]),
              str(st7["visits"])[:260])
        check("v7 · 진료 기록 금액은 그대로", sorted(v["cost"] for v in st7["visits"]) == [52800, 686400],
              str([v["cost"] for v in st7["visits"]]))
        tabs7 = [t.strip() for t in await page_7.locator("#poolTabs .pool-tab").all_inner_texts()]
        check("v7 · 탭은 결제권 1개 + ＋ 추가", len(tabs7) == 2 and "벤스의원 연간권" in tabs7[0]
              and "추가" in tabs7[1], str(tabs7))
        check("v7 · 탭에 D-699", "D-699" in tabs7[0], str(tabs7))
        check("v7 · 탭이 보라색 활성 칩",
              await page_7.get_attribute("#poolTabs [data-annual-tab]", "aria-selected") == "true"
              and await page_7.evaluate("() => getComputedStyle(document.querySelector('#poolTabs [data-annual-tab]')).backgroundColor") == "rgb(107, 78, 230)",
              await page_7.evaluate("() => getComputedStyle(document.querySelector('#poolTabs [data-annual-tab]')).backgroundColor"))
        check("v7 · 카드 총 금액 2,800,000원", (await page_7.inner_text("#poolTotal")) == "2,800,000원",
              await page_7.inner_text("#poolTotal"))
        check("v7 · 카드 사용한 금액 739,200원", (await page_7.inner_text("#poolSpent")) == "739,200원",
              await page_7.inner_text("#poolSpent"))
        check("v7 · 카드 남은 금액 2,060,800원", (await page_7.inner_text("#poolRemain")) == "2,060,800원",
              await page_7.inner_text("#poolRemain"))
        check("v7 · 카드 라벨 총 충전액·남은 금액",
              (await page_7.inner_text("#poolTotalLabel")) == "총 충전액"
              and (await page_7.inner_text("#poolRemainLabel")) == "남은 금액")
        check("v7 · 카드 실제 결제 금액 미입력이면 총액과 같음",
              (await page_7.inner_text("#poolPaidLabel")) == "실제 결제 금액"
              and (await page_7.inner_text("#poolPaid")) == "2,800,000원",
              str([await page_7.inner_text("#poolPaidLabel"), await page_7.inner_text("#poolPaid")]))
        hist7 = await page_7.inner_text("#poolHistory")
        check("v7 · 내역 잔액 -686,400 → 2,113,600", "-686,400원" in hist7 and "잔액 2,113,600원" in hist7, hist7[:320])
        check("v7 · 내역 잔액 -52,800 → 2,060,800", "-52,800원" in hist7 and "잔액 2,060,800원" in hist7, hist7[:320])
        check("v7 · 내역 처음 등록 2,800,000원", "처음 등록" in hist7 and "+2,800,000원" in hist7, hist7[:320])
        check("v7 · 하단 바 '1건 · 2,060,800원'", (await page_7.inner_text("#annualBarMeta")) == "1건 · 2,060,800원",
              await page_7.inner_text("#annualBarMeta"))
        check("v7 · 요약 남은 사용가능액 2,060,800원", (await page_7.inner_text("#sumRemain")) == "2,060,800원",
              await page_7.inner_text("#sumRemain"))
        check("v7 · 요약 총 충전액 2,800,000원", (await page_7.inner_text("#sumTotal")) == "2,800,000원",
              await page_7.inner_text("#sumTotal"))
        saved7 = json.loads(await page_7.evaluate("() => localStorage.getItem('hospitalnote.v1')"))
        check("v7 · 정리 플래그 저장", saved7.get("v7Merged") is True, str(saved7.get("v7Merged")))
        check("v7 · 저장된 사용가능액 0개·결제권 1개",
              len(saved7.get("pools", [])) == 0 and len(saved7.get("annuals", [])) == 1)

        # 14_v7_merged_home_390.png — 단일 결제권으로 정리된 홈
        await page_7.evaluate("() => window.scrollTo(0, 0)")
        await page_7.wait_for_timeout(260)
        await page_7.click("#summaryToggle")
        await page_7.wait_for_timeout(300)
        check("v7 · 접힘 요약 칩 2,060,800원", (await page_7.inner_text("#summaryChip")) == "남은 사용가능액 2,060,800원",
              await page_7.inner_text("#summaryChip"))
        shot14 = os.path.join(SHOTS, "14_v7_merged_home_390.png")
        await page_7.screenshot(path=shot14)
        check("14_v7_merged_home_390.png", os.path.getsize(shot14) > 20000)
        check("v7 · 390 가로 넘침 0",
              await page_7.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 1)
        await page_7.click("#summaryToggle")
        await page_7.wait_for_timeout(240)

        # 새로고침해도 같은 정리가 다시 돌지 않는다
        await page_7.reload(wait_until="networkidle")
        await page_7.wait_for_function("document.documentElement.dataset.ready === '1'", timeout=15000)
        await page_7.wait_for_timeout(360)
        check("v7 · 새로고침해도 결제권 1개", await page_7.locator("#poolTabs [data-annual-tab]").count() == 1
              and await page_7.locator("#poolTabs [data-pool]").count() == 0)
        check("v7 · 새로고침해도 남은 금액 2,060,800원", (await page_7.inner_text("#poolRemain")) == "2,060,800원",
              await page_7.inner_text("#poolRemain"))

        # 하단 결제권 바 → 단일 결제권에서 차감
        await page_7.click("#annualBarBtn")
        await page_7.wait_for_selector("#visitWrap:not([hidden])")
        await page_7.wait_for_timeout(320)
        check("v7 · 바를 누르면 바로 진료 기록 시트", await page_7.is_hidden("#annualPickWrap"))
        check("v7 · 바에서 연 시트는 연간권 차감",
              await page_7.get_attribute('#paySeg button[data-pay="annual"]', "aria-selected") == "true")
        check("v7 · 그 결제권이 차감 대상",
              await page_7.get_attribute('#annualPickChips button[data-pick-annual="a7"]', "aria-selected") == "true")
        check("v7 · 차감 전 남은 금액 미리보기",
              "남은 금액 2,060,800원" in (await page_7.inner_text("#annualCalc")),
              (await page_7.inner_text("#annualCalc"))[:200])
        await page_7.fill("#fHospital", "벤스의원")
        await page_7.fill("#fItem", "레이저 제모")
        await page_7.fill("#fCost", "100000")
        await page_7.wait_for_timeout(220)
        check("v7 · 차감 후 잔액 1,960,800원",
              "차감 후 잔액 1,960,800원" in (await page_7.inner_text("#annualCalc")),
              (await page_7.inner_text("#annualCalc"))[:200])
        await settle(page_7)
        await page_7.click("#visitSave")
        await page_7.wait_for_timeout(680)
        check("v7 · 저장 후 카드 남은 금액 1,960,800원", (await page_7.inner_text("#poolRemain")) == "1,960,800원",
              await page_7.inner_text("#poolRemain"))
        cards7 = await page_7.locator(".visit-item").all_inner_texts()
        laser7 = [c for c in cards7 if "레이저 제모" in c][0]
        check("v7 · 목록 카드 남은 금액이 카드와 일치", "남은 금액 1,960,800원" in laser7
              and "벤스의원 연간권" in laser7 and "연간권 차감" in laser7, laser7)
        check("v7 · 목록 카드 잔액 줄 없음", all("잔액 " not in c for c in cards7),
              " | ".join(c.replace("\n", " ") for c in cards7)[:240])

        # ＋ 진료 기록 추가도 그 결제권 기본
        await open_form(page_7)
        check("v7 · ＋ 진료 기록 추가는 연간권 기본",
              await page_7.get_attribute('#paySeg button[data-pay="annual"]', "aria-selected") == "true")
        await page_7.click("#visitClose")
        await page_7.wait_for_timeout(260)

        # 링크줄 — 금액 추가(충전)·기간·금액 수정·삭제
        await page_7.click("#poolCharge")
        await page_7.wait_for_selector("#chargeWrap:not([hidden])")
        await page_7.wait_for_timeout(260)
        check("v7 · 결제권 금액 추가 시트", (await page_7.inner_text("#chargeTitle")) == "연간권 금액 추가",
              await page_7.inner_text("#chargeTitle"))
        check("v7 · 금액 추가 대상 결제권", (await page_7.inner_text("#chargePoolName")) == "벤스의원 연간권")
        await page_7.fill("#fChargeAmount", "100000")
        await page_7.click("#chargeSave")
        await page_7.wait_for_timeout(600)
        check("v7 · 금액 추가 후 총 2,900,000원", (await page_7.inner_text("#poolTotal")) == "2,900,000원",
              await page_7.inner_text("#poolTotal"))
        check("v7 · 금액 추가 후 남은 2,060,800원", (await page_7.inner_text("#poolRemain")) == "2,060,800원",
              await page_7.inner_text("#poolRemain"))
        await page_7.click("#poolEdit")
        await page_7.wait_for_selector("#annualWrap:not([hidden])")
        await page_7.wait_for_timeout(260)
        check("v7 · 수정 시트 제목", (await page_7.inner_text("#annualTitle")) == "결제권 수정",
              await page_7.inner_text("#annualTitle"))
        check("v7 · 수정 시트 이름·금액 채워짐",
              (await page_7.input_value("#fAnnualName")) == "벤스의원 연간권"
              and (await page_7.input_value("#fAnnualAmount")) == "2,800,000",
              str([await page_7.input_value("#fAnnualName"), await page_7.input_value("#fAnnualAmount")]))
        check("v7 · 수정 링크 문구 '기간·금액 수정'", (await page_7.inner_text("#poolEdit")) == "기간·금액 수정",
              await page_7.inner_text("#poolEdit"))
        await page_7.click("#annualClose")
        await page_7.wait_for_timeout(240)
        await page_7.click("#poolDelete")
        await page_7.wait_for_selector("#confirmWrap:not([hidden])")
        await page_7.wait_for_timeout(220)
        check("v7 · 삭제 확인에 결제권 이름", "벤스의원 연간권" in (await page_7.inner_text("#confirmDesc")),
              await page_7.inner_text("#confirmDesc"))
        await page_7.click("#confirmCancel")
        await page_7.wait_for_timeout(220)
        check("v7 · 삭제 취소하면 그대로", (await page_7.inner_text("#poolRemain")) == "2,060,800원")
        await ctx_7.close()

        # 정리 플래그가 있으면 결제권 여러 개가 그대로 유지된다
        v7_keep_storage = {
            "version": 2,
            "v7Merged": True,
            "pools": [{"id": "p8", "name": "병원 사용가능액", "base": 500000,
                       "startDate": (TODAY - timedelta(days=30)).isoformat(), "topups": [], "createdAt": 1}],
            "annuals": [{"id": "a8", "name": "라라피부 연간권", "mode": "amount", "base": 300000,
                         "baseCount": 0, "startDate": TODAY.isoformat(),
                         "endDate": (TODAY + timedelta(days=365)).isoformat(), "topups": [], "createdAt": 2}],
            "visits": [],
        }
        ctx_k, page_k = await new_page(browser, storage=v7_keep_storage)
        await goto(page_k, port)
        await page_k.wait_for_timeout(360)
        stk = await state_of(page_k)
        check("v7 · 정리한 뒤엔 결제권 2개 유지", len(stk["pools"]) == 1 and len(stk["annuals"]) == 1,
              str([len(stk["pools"]), len(stk["annuals"])]))
        check("v7 · 탭 2개 + 추가", await page_k.locator("#poolTabs .pool-tab").count() == 3,
              str(await page_k.locator("#poolTabs .pool-tab").count()))
        check("v7 · 요약에 둘 다 합산 800,000원", (await page_k.inner_text("#sumRemain")) == "800,000원",
              await page_k.inner_text("#sumRemain"))
        await ctx_k.close()

        # ─────────────────────────────────────────────
        print("\n[25] v8 — 약국 기록 · 배지 · 필터 · 요약")
        v8_start = TODAY - timedelta(days=30)
        v8_end = TODAY + timedelta(days=300)
        v8_storage = {
            "version": 2,
            "v7Merged": True,
            "pools": [{"id": "p8", "name": "병원 사용가능액", "base": 500000,
                       "startDate": (TODAY - timedelta(days=90)).isoformat(), "topups": [], "createdAt": 1}],
            "annuals": [{"id": "a8", "name": "벤스의원 연간권", "mode": "amount", "base": 600000,
                         "baseCount": 0, "startDate": v8_start.isoformat(), "endDate": v8_end.isoformat(),
                         "topups": [], "createdAt": 2}],
            "visits": [
                {"id": "v8-h1", "target": "me", "date": (TODAY - timedelta(days=1)).isoformat(),
                 "time": "10:00", "hospital": "벤스의원 일산", "item": "감기 진료", "cost": 12000,
                 "payMode": "oneoff", "poolId": None, "reimb": "pending",
                 "nextDate": "", "nextTime": "", "photos": [], "memo": "",
                 "createdAt": 3, "updatedAt": 3},
                {"id": "v8-h2", "target": "wife", "date": (TODAY - timedelta(days=5)).isoformat(),
                 "time": "15:00", "hospital": "일산차병원", "item": "산부인과", "cost": 120000,
                 "annualId": "a8", "payMode": "annual", "poolId": None, "reimb": "none",
                 "nextDate": "", "nextTime": "", "photos": [], "memo": "",
                 "createdAt": 4, "updatedAt": 4},
            ],
        }
        ctx_8, page_8 = await new_page(browser, storage=v8_storage)
        await goto(page_8, port)
        await page_8.wait_for_timeout(420)
        st8 = await state_of(page_8)
        check("v8 · kind 없는 기존 기록은 병원", all(v["kind"] == "hospital" for v in st8["visits"])
              and all(v["rxHospital"] == "" for v in st8["visits"]), str(st8["visits"])[:220])
        check("v8 · 기존 v7 결제권·기록 그대로", len(st8["pools"]) == 1 and len(st8["annuals"]) == 1
              and len(st8["visits"]) == 2, str([len(st8["pools"]), len(st8["annuals"])]))
        check("v8 · 결제권 남은 금액 480,000원", (await page_8.inner_text("#annualBarMeta")) == "1건 · 480,000원",
              await page_8.inner_text("#annualBarMeta"))
        check("v8 · 요약 병원비 — 직접 낸 12,000원(연간권 차감 120,000원 제외)",
              (await page_8.inner_text("#sumHospital")) == "12,000원",
              await page_8.inner_text("#sumHospital"))
        check("v8 · 요약 약국비 0원", (await page_8.inner_text("#sumPharmacy")) == "0원")
        filter_labels8 = [t.strip() for t in await page_8.locator("#modeFilters button").all_inner_texts()]
        check("v8 · 필터에 💊 약국", "💊 약국" in filter_labels8, str(filter_labels8))

        # 기록 시트 — 🏥 병원 | 💊 약국 전환
        await open_form(page_8)
        kind_labels8 = [t.strip() for t in await page_8.locator("#kindSeg button").all_inner_texts()]
        check("v8 · 병원·약국 구분 2개", len(kind_labels8) == 2 and "🏥 병원" in kind_labels8[0]
              and "💊 약국" in kind_labels8[1], str(kind_labels8))
        check("v8 · 기본은 병원", await page_8.get_attribute('#kindSeg button[data-kind="hospital"]',
                                                         "aria-selected") == "true")
        check("v8 · 병원일 땐 처방 칸 없음", await page_8.is_hidden("#rxSection"))
        check("v8 · 병원일 땐 다음 예약 보임", await page_8.is_visible("#nextSection"))

        await page_8.click('#kindSeg button[data-kind="pharmacy"]')
        await page_8.wait_for_timeout(280)
        check("v8 · 약국 선택", await page_8.get_attribute('#kindSeg button[data-kind="pharmacy"]',
                                                         "aria-selected") == "true")
        check("v8 · 제목 '약국 기록 추가'", (await page_8.inner_text("#visitTitle")) == "약국 기록 추가",
              await page_8.inner_text("#visitTitle"))
        check("v8 · 라벨 약 받은 날짜·약국명·처방 약",
              (await page_8.inner_text("#fDateLabel")) == "약 받은 날짜"
              and (await page_8.inner_text("#fHospitalLabel")) == "약국명"
              and (await page_8.inner_text("#fItemLabel")) == "처방 약 · 내용",
              str([await page_8.inner_text("#fDateLabel"), await page_8.inner_text("#fHospitalLabel"),
                   await page_8.inner_text("#fItemLabel")]))
        check("v8 · 약국명 예시 플레이스홀더", "온누리약국" in (await page_8.get_attribute("#fHospital", "placeholder")),
              await page_8.get_attribute("#fHospital", "placeholder"))
        check("v8 · 처방 약 예시 플레이스홀더", "감기약 3일분" in (await page_8.get_attribute("#fItem", "placeholder")),
              await page_8.get_attribute("#fItem", "placeholder"))
        check("v8 · '어느 병원 처방?' 칸 보임", await page_8.is_visible("#rxSection"))
        check("v8 · 약국은 다음 예약 없음", await page_8.is_hidden("#nextSection"))
        check("v8 · 약국 기본 결제는 일회성",
              await page_8.get_attribute('#paySeg button[data-pay="oneoff"]', "aria-selected") == "true")
        check("v8 · 약국 영수증·약봉투·처방전 사진 라벨", "약봉투" in (await page_8.inner_text("#visitWrap")))
        rx_chips8 = [t.strip() for t in await page_8.locator("#rxChips button").all_inner_texts()]
        check("v8 · 최근 병원 처방 칩", "벤스의원 일산" in rx_chips8 and "일산차병원" in rx_chips8
              and len(rx_chips8) <= 3, str(rx_chips8))

        # 결제권 차감도 원하면 고를 수 있다
        await page_8.click('#paySeg button[data-pay="annual"]')
        await page_8.wait_for_timeout(220)
        check("v8 · 약국도 결제권 차감 열려 있음", "남은 금액 480,000원" in (await page_8.inner_text("#annualCalc")),
              (await page_8.inner_text("#annualCalc"))[:160])
        await page_8.click('#paySeg button[data-pay="oneoff"]')
        await page_8.wait_for_timeout(200)

        await page_8.click('#rxChips button[data-rx="벤스의원 일산"]')
        check("v8 · 처방 병원 칩 → 입력", (await page_8.input_value("#fRx")) == "벤스의원 일산",
              await page_8.input_value("#fRx"))
        await page_8.fill("#fHospital", "온누리약국")
        await page_8.fill("#fItem", "감기약 3일분")
        await page_8.fill("#fCost", "8500")
        await page_8.fill("#fTime", "10:40")
        await page_8.click('#reimbSeg button[data-reimb="pending"]')
        await crop_upload(page_8, photo_path)
        await page_8.wait_for_selector(".photo-cell")
        await page_8.wait_for_timeout(200)
        check("v8 · 약국 기록 사진 1장(약봉투)", await page_8.locator(".photo-cell").count() == 1)
        await page_8.click("#visitSave")
        await page_8.wait_for_timeout(750)

        st8 = await state_of(page_8)
        ph = [v for v in st8["visits"] if v["hospital"] == "온누리약국"][0]
        check("v8 · 약국 기록 저장(종류·처방 병원·금액·일회성)",
              ph["kind"] == "pharmacy" and ph["rxHospital"] == "벤스의원 일산"
              and ph["cost"] == 8500 and ph["payMode"] == "oneoff" and ph["poolId"] is None,
              str(ph)[:240])
        check("v8 · 약국 기록 사진·실비·시간", len(ph["photos"]) == 1 and ph["reimb"] == "pending"
              and ph["time"] == "10:40", str(ph)[:200])
        check("v8 · 약국은 다음 예약 비움", ph["nextDate"] == "" and ph["nextTime"] == "")
        check("v8 · 약국 일회성이라 결제권 그대로", (await page_8.inner_text("#poolRemain")) == "480,000원",
              await page_8.inner_text("#poolRemain"))
        check("v8 · 약국 기록 저장 토스트", "약국" in (await page_8.inner_text("#toast")),
              await page_8.inner_text("#toast"))

        cards8 = await page_8.locator(".visit-item").all_inner_texts()
        phc = [c for c in cards8 if "온누리약국" in c][0]
        check("v8 · 카드에 💊 약국 배지", "💊 약국" in phc, phc)
        check("v8 · 카드 처방 병원 줄", "처방: 벤스의원 일산" in phc, phc)
        check("v8 · 카드 약국명·처방 약·금액·일회성", "감기약 3일분" in phc and "8,500원" in phc
              and "일회성" in phc, phc)
        hc8 = [c for c in cards8 if "감기 진료" in c][0]
        check("v8 · 병원 카드엔 약국 배지 없음", "💊 약국" not in hc8, hc8)
        badge_bg = await page_8.evaluate(
            "() => { const b = document.querySelector('.visit-item .kind-badge.pharmacy');"
            " return b ? getComputedStyle(b).backgroundColor : ''; }")
        check("v8 · 약국 배지는 민트톤", badge_bg == "rgb(228, 247, 239)", badge_bg)

        await page_8.click('#modeFilters button[data-mode="pharmacy"]')
        await page_8.wait_for_timeout(320)
        check("v8 · 💊 약국 필터 1건", await page_8.locator(".visit-item").count() == 1
              and "온누리약국" in (await page_8.inner_text(".visit-item")),
              str(await page_8.locator(".visit-item").count()))
        check("v8 · 필터 목록 문구 전체 · 약국 1건", (await page_8.inner_text("#listCount")) == "전체 · 약국 1건",
              await page_8.inner_text("#listCount"))
        await page_8.click('#modeFilters button[data-mode="all"]')
        await page_8.wait_for_timeout(260)

        check("v8 · 요약 약국비 8,500원", (await page_8.inner_text("#sumPharmacy")) == "8,500원",
              await page_8.inner_text("#sumPharmacy"))
        check("v8 · 요약 병원비 12,000원 그대로", (await page_8.inner_text("#sumHospital")) == "12,000원",
              await page_8.inner_text("#sumHospital"))

        await page_8.fill("#searchInput", "감기약")
        await page_8.wait_for_timeout(380)
        check("v8 · 처방 약으로 검색 1건", await page_8.locator(".visit-item").count() == 1
              and "온누리약국" in (await page_8.inner_text(".visit-item")))
        await page_8.fill("#searchInput", "벤스의원 일산")
        await page_8.wait_for_timeout(380)
        labels8 = await page_8.locator(".visit-item .visit-hospital").all_inner_texts()
        check("v8 · 처방 병원으로도 약국 검색", "온누리약국" in labels8 and len(labels8) == 2, str(labels8))
        await page_8.fill("#searchInput", "약국")
        await page_8.wait_for_timeout(380)
        check("v8 · '약국' 검색 1건", await page_8.locator(".visit-item").count() == 1,
              str(await page_8.locator(".visit-item").count()))
        await page_8.click("#searchClear")
        await page_8.wait_for_timeout(320)

        # 요약 약국비 → 약국만 보기
        await page_8.click("#sumPharmacyBtn")
        await page_8.wait_for_timeout(380)
        check("v8 · 요약 약국비를 누르면 약국만", await page_8.locator(".visit-item").count() == 1
              and await page_8.get_attribute('#modeFilters button[data-mode="pharmacy"]',
                                             "aria-selected") == "true")
        await page_8.click("#sumPharmacyBtn")
        await page_8.wait_for_timeout(320)
        check("v8 · 요약 약국비를 다시 누르면 전체", await page_8.locator(".visit-item").count() == 3,
              str(await page_8.locator(".visit-item").count()))

        # 15_v8_pharmacy_home_390 — 약국 필터를 켠 목록
        await page_8.click('#modeFilters button[data-mode="pharmacy"]')
        await page_8.wait_for_timeout(300)
        await page_8.evaluate(
            "() => { const el = document.querySelector('.filters');"
            " window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 68); }")
        await page_8.wait_for_timeout(360)
        overflow = await page_8.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("v8 · 390 약국 목록 가로 넘침 0", overflow <= 1, f"{overflow}px")
        shot15 = os.path.join(SHOTS, "15_v8_pharmacy_home_390.png")
        await page_8.screenshot(path=shot15)
        check("15_v8_pharmacy_home_390.png", os.path.getsize(shot15) > 20000)

        # 16_v8_pharmacy_add_390 — 약국 기록 추가 시트
        await page_8.click("#addBtn")
        await page_8.wait_for_selector("#visitWrap:not([hidden])")
        await page_8.wait_for_timeout(300)
        await page_8.click('#kindSeg button[data-kind="pharmacy"]')
        await page_8.wait_for_timeout(280)
        await page_8.fill("#fHospital", "일산대학약국")
        await page_8.fill("#fItem", "피부 연고")
        await page_8.click('#rxChips button[data-rx="벤스의원 일산"]')
        await page_8.fill("#fCost", "6000")
        await settle(page_8)
        await page_8.evaluate("() => { document.getElementById('visitBody').scrollTop = 0; }")
        await page_8.wait_for_timeout(360)
        overflow = await page_8.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("v8 · 390 약국 입력 시트 가로 넘침 0", overflow <= 1, f"{overflow}px")
        seg_top = await page_8.evaluate(
            "() => { const body = document.getElementById('visitBody');"
            " return Math.round(document.getElementById('kindSeg').getBoundingClientRect().top"
            " - body.getBoundingClientRect().top); }")
        check("v8 · 입력 시트 맨 위가 병원·약국", 0 <= seg_top <= 140, str(seg_top))
        shot16 = os.path.join(SHOTS, "16_v8_pharmacy_add_390.png")
        await page_8.screenshot(path=shot16)
        check("16_v8_pharmacy_add_390.png", os.path.getsize(shot16) > 20000)
        await page_8.click("#visitClose")
        await page_8.wait_for_timeout(260)
        await page_8.click('#modeFilters button[data-mode="all"]')
        await page_8.wait_for_timeout(280)

        # 상세 — 약국 배지·처방 병원·수정
        await open_detail(page_8, ph["id"])
        check("v8 · 상세 제목이 약국명", (await page_8.inner_text("#detailTitle")) == "온누리약국",
              await page_8.inner_text("#detailTitle"))
        check("v8 · 상세 태그에 💊 약국",
              "💊 약국" in (await page_8.inner_text("#detailBody .detail-tags")))
        body8 = await page_8.inner_text("#detailBody")
        check("v8 · 상세 처방 약·처방 병원", "처방 약 · 내용" in body8 and "처방 병원" in body8
              and "벤스의원 일산" in body8, body8[:320])
        await page_8.click("#detailEdit")
        await page_8.wait_for_timeout(500)
        check("v8 · 수정 제목 '약국 기록 수정'", (await page_8.inner_text("#visitTitle")) == "약국 기록 수정",
              await page_8.inner_text("#visitTitle"))
        check("v8 · 수정해도 약국·처방 병원 유지",
              await page_8.get_attribute('#kindSeg button[data-kind="pharmacy"]', "aria-selected") == "true"
              and (await page_8.input_value("#fRx")) == "벤스의원 일산")
        await page_8.fill("#fCost", "9500")
        await page_8.click("#visitSave")
        await page_8.wait_for_timeout(700)
        check("v8 · 수정 금액이 약국비에 반영", (await page_8.inner_text("#sumPharmacy")) == "9,500원",
              await page_8.inner_text("#sumPharmacy"))
        cards8 = await page_8.locator(".visit-item").all_inner_texts()
        phc = [c for c in cards8 if "온누리약국" in c][0]
        check("v8 · 수정 후 카드 9,500원", "9,500원" in phc and "처방: 벤스의원 일산" in phc, phc)

        # 1280 에서도 약국 카드가 넘치지 않는다
        raw8 = await page_8.evaluate("() => localStorage.getItem('hospitalnote.v1')")
        ctx_d8, page_d8 = await new_page(browser, width=1280, height=900, storage=json.loads(raw8))
        await goto(page_d8, port)
        await page_d8.wait_for_timeout(400)
        check("v8 · 1280 에서도 💊 약국 배지", "💊 약국" in (await page_d8.inner_text("#visitList")))
        overflow = await page_d8.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("v8 · 1280 약국 화면 가로 넘침 0", overflow <= 1, f"{overflow}px")
        await ctx_d8.close()

        # 삭제
        await open_detail(page_8, ph["id"])
        await page_8.click("#detailDelete")
        await page_8.wait_for_selector("#confirmWrap:not([hidden])")
        await page_8.wait_for_timeout(280)
        await page_8.click("#confirmOk")
        await page_8.wait_for_timeout(700)
        check("v8 · 약국 기록 삭제 후 2건", await page_8.locator(".visit-item").count() == 2,
              str(await page_8.locator(".visit-item").count()))
        check("v8 · 삭제 후 약국비 0원", (await page_8.inner_text("#sumPharmacy")) == "0원",
              await page_8.inner_text("#sumPharmacy"))
        st8 = await state_of(page_8)
        check("v8 · 병원 기록·결제권은 그대로", len(st8["pools"]) == 1 and len(st8["annuals"]) == 1
              and all(v["kind"] == "hospital" for v in st8["visits"])
              and (await page_8.inner_text("#annualBarMeta")) == "1건 · 480,000원",
              str([len(st8["pools"]), len(st8["annuals"]), len(st8["visits"])]))
        await ctx_8.close()

        # ─────────────────────────────────────────────
        print("\n[26] v9 — 시점별 잔액 · 2×2 요약(실제 결제 금액)")
        v9_start = TODAY - timedelta(days=1)
        v9_end = TODAY + timedelta(days=698)
        v9_storage = {
            "version": 2,
            "v7Merged": True,
            "pools": [],
            "annuals": [{"id": "a9", "name": "벤스의원 연간권", "mode": "amount", "base": 2800000,
                         "baseCount": 0, "startDate": v9_start.isoformat(),
                         "endDate": v9_end.isoformat(), "topups": [], "createdAt": 2}],
            "visits": [
                {"id": "v9-1", "target": "me", "date": v9_start.isoformat(), "time": "11:30",
                 "hospital": "벤스의원 일산", "item": "수염 제모", "cost": 686400,
                 "payMode": "annual", "annualId": "a9", "poolId": None,
                 "reimb": "none", "nextDate": "", "nextTime": "", "photos": [], "memo": "",
                 "createdAt": 3, "updatedAt": 3},
                {"id": "v9-2", "target": "me", "date": v9_start.isoformat(), "time": "17:00",
                 "hospital": "벤스의원 일산", "item": "미간 보톡스", "cost": 52800,
                 "payMode": "annual", "annualId": "a9", "poolId": None,
                 "reimb": "none", "nextDate": "", "nextTime": "", "photos": [], "memo": "",
                 "createdAt": 4, "updatedAt": 4},
            ],
        }
        ctx_9, page_9 = await new_page(browser, storage=v9_storage)
        await goto(page_9, port)
        await page_9.wait_for_timeout(420)

        # ① 2×2 그리드 — 실제 결제 금액 · 총 충전액 / 사용한 금액 · 남은 금액
        labels9 = [t.strip() for t in await page_9.locator("#poolFigures .figure span").all_inner_texts()]
        check("v9 · 2×2 라벨 4개", labels9 == ["실제 결제 금액", "총 충전액", "사용한 금액", "남은 금액"], str(labels9))
        values9 = [t.strip() for t in await page_9.locator("#poolFigures .figure strong").all_inner_texts()]
        check("v9 · 2×2 값 — 실제 결제(미입력이면 총액)·총 충전·사용·남은",
              values9 == ["2,800,000원", "2,800,000원", "739,200원", "2,060,800원"], str(values9))
        boxes9 = await page_9.evaluate("""() => Array.from(document.querySelectorAll('#poolFigures .figure')).map((el) => {
            const r = el.getBoundingClientRect();
            return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width) };
        })""")
        check("v9 · 2줄 2칸 배치(1행 실제·총, 2행 사용·남은)",
              abs(boxes9[0]["y"] - boxes9[1]["y"]) <= 1 and boxes9[2]["y"] > boxes9[0]["y"]
              and abs(boxes9[2]["x"] - boxes9[0]["x"]) <= 1 and boxes9[1]["x"] > boxes9[0]["x"],
              str(boxes9))
        check("v9 · 2×2 칸 폭이 같다", abs(boxes9[0]["w"] - boxes9[1]["w"]) <= 1
              and abs(boxes9[2]["w"] - boxes9[3]["w"]) <= 1, str([b["w"] for b in boxes9]))
        check("v9 · 390 가로 넘침 0(2×2)",
              await page_9.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 1)

        # ② 진료 카드 — 그 진료 직후 당시의 잔액(시점별)
        cards9 = await page_9.locator(".visit-item").all_inner_texts()
        noon9 = [c for c in cards9 if "수염 제모" in c][0]
        eve9 = [c for c in cards9 if "미간 보톡스" in c][0]
        check("v9 · 11:30 수염 제모 카드 — 그때 잔액 2,113,600원", "남은 금액 2,113,600원" in noon9, noon9)
        check("v9 · 17:00 미간 보톡스 카드 — 그때 잔액 2,060,800원", "남은 금액 2,060,800원" in eve9, eve9)
        check("v9 · 두 카드의 남은 금액이 서로 다르다", "남은 금액 2,060,800원" not in noon9
              and "남은 금액 2,113,600원" not in eve9, str(["2,113,600" in noon9, "2,060,800" in eve9]))
        check("v9 · 카드 순서는 최신(17:00)이 위", cards9[0] == eve9 and cards9[1] == noon9)
        await open_detail(page_9, "v9-1")
        check("v9 · 11:30 상세 '차감 후 잔액' 2,113,600원",
              "차감 후 잔액" in (await page_9.inner_text("#detailBody"))
              and "2,113,600원" in (await page_9.inner_text("#detailBody")),
              (await page_9.inner_text("#detailBody"))[:400])
        await page_9.click("#detailClose")
        await page_9.wait_for_timeout(220)

        # 18_v9_list_balance_390 — 두 카드의 시점별 잔액이 다르게 보이는 목록
        await page_9.evaluate("""() => {
            const list = document.getElementById('visitList');
            const top = list.getBoundingClientRect().top + window.scrollY;
            window.scrollTo(0, Math.round(top - 8));
        }""")
        await page_9.wait_for_timeout(360)
        shot18 = os.path.join(SHOTS, "18_v9_list_balance_390.png")
        await page_9.screenshot(path=shot18)
        check("18_v9_list_balance_390.png", os.path.getsize(shot18) > 20000)

        # ③ 실제 결제 금액 입력·수정 · 17_v9_home_2x2_390
        await page_9.evaluate("() => window.scrollTo(0, 0)")
        await page_9.wait_for_timeout(280)
        await page_9.click("#poolEdit")
        await page_9.wait_for_selector("#annualWrap:not([hidden])")
        await page_9.wait_for_timeout(300)
        check("v9 · 수정 시트 제목", (await page_9.inner_text("#annualTitle")) == "결제권 수정")
        check("v9 · 수정 시트에 실제 결제 금액 칸", await page_9.is_visible("#fAnnualPaid")
              and (await page_9.input_value("#fAnnualPaid")) == ""
              and "실제 결제 금액" in (await page_9.inner_text("#annualWrap")))
        check("v9 · 실제 결제 금액 안내 문구", "비워 두면 총 충전액" in (await page_9.inner_text("#annualPaidNote")),
              await page_9.inner_text("#annualPaidNote"))
        overflow = await page_9.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("v9 · 390 결제권 수정 시트 가로 넘침 0", overflow <= 1, f"{overflow}px")
        await page_9.fill("#fAnnualPaid", "2500000")
        await page_9.wait_for_timeout(180)
        check("v9 · 실제 결제 금액 쉼표 표시", (await page_9.input_value("#fAnnualPaid")) == "2,500,000",
              await page_9.input_value("#fAnnualPaid"))
        await page_9.click("#annualSave")
        await page_9.wait_for_timeout(700)
        check("v9 · 저장 뒤 실제 결제 금액 2,500,000원", (await page_9.inner_text("#poolPaid")) == "2,500,000원",
              await page_9.inner_text("#poolPaid"))
        check("v9 · 총 충전액·사용·남은은 그대로",
              (await page_9.inner_text("#poolTotal")) == "2,800,000원"
              and (await page_9.inner_text("#poolSpent")) == "739,200원"
              and (await page_9.inner_text("#poolRemain")) == "2,060,800원",
              str([await page_9.inner_text("#poolTotal"), await page_9.inner_text("#poolSpent"),
                   await page_9.inner_text("#poolRemain")]))
        st9 = await state_of(page_9)
        check("v9 · 저장된 실제 결제 금액 2,500,000",
              st9["annuals"][0].get("paid") == 2500000, str(st9["annuals"][0].get("paid")))
        await settle(page_9, 4000)
        await page_9.evaluate("() => window.scrollTo(0, 0)")
        await page_9.wait_for_timeout(300)
        shot17 = os.path.join(SHOTS, "17_v9_home_2x2_390.png")
        await page_9.screenshot(path=shot17)
        check("17_v9_home_2x2_390.png", os.path.getsize(shot17) > 20000)

        # 저장된 값으로 새로 연 화면에서도 실제 결제 금액·시점별 잔액 유지
        raw9r = await page_9.evaluate("() => localStorage.getItem('hospitalnote.v1')")
        ctx_r9, page_r9 = await new_page(browser, storage=json.loads(raw9r))
        await goto(page_r9, port)
        await page_r9.wait_for_timeout(420)
        check("v9 · 새로 열어도 실제 결제 금액 2,500,000원",
              (await page_r9.inner_text("#poolPaid")) == "2,500,000원",
              await page_r9.inner_text("#poolPaid"))
        cards9b = await page_r9.locator(".visit-item").all_inner_texts()
        check("v9 · 새로 열어도 시점별 잔액 유지",
              "남은 금액 2,113,600원" in [c for c in cards9b if "수염 제모" in c][0]
              and "남은 금액 2,060,800원" in [c for c in cards9b if "미간 보톡스" in c][0])
        await ctx_r9.close()

        # 금액 추가하면 실제 결제 금액도 함께 늘어난다
        await page_9.click("#poolCharge")
        await page_9.wait_for_selector("#chargeWrap:not([hidden])")
        await page_9.wait_for_timeout(260)
        await page_9.fill("#fChargeAmount", "100000")
        await page_9.click("#chargeSave")
        await page_9.wait_for_timeout(650)
        check("v9 · 금액 추가 후 총 2,900,000원", (await page_9.inner_text("#poolTotal")) == "2,900,000원",
              await page_9.inner_text("#poolTotal"))
        check("v9 · 금액 추가하면 실제 결제 금액도 2,600,000원",
              (await page_9.inner_text("#poolPaid")) == "2,600,000원",
              await page_9.inner_text("#poolPaid"))
        check("v9 · 금액 추가 후 남은 2,160,800원", (await page_9.inner_text("#poolRemain")) == "2,160,800원",
              await page_9.inner_text("#poolRemain"))

        # 1280 에서도 2×2 가 넘치지 않는다
        raw9 = await page_9.evaluate("() => localStorage.getItem('hospitalnote.v1')")
        ctx_d9, page_d9 = await new_page(browser, width=1280, height=900, storage=json.loads(raw9))
        await goto(page_d9, port)
        await page_d9.wait_for_timeout(420)
        check("v9 · 1280 2×2 라벨", [t.strip() for t in await page_d9.locator("#poolFigures .figure span").all_inner_texts()]
              == ["실제 결제 금액", "총 충전액", "사용한 금액", "남은 금액"])
        overflow = await page_d9.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("v9 · 1280 가로 넘침 0", overflow <= 1, f"{overflow}px")
        await ctx_d9.close()
        await ctx_9.close()

        # 횟수형도 2×2 · 사용가능액 실제 결제 금액
        v9c_storage = {
            "version": 2,
            "v7Merged": True,
            "pools": [],
            "annuals": [{"id": "a9c", "name": "라라피부 연간권", "mode": "count", "base": 300000,
                         "baseCount": 10, "startDate": (TODAY - timedelta(days=20)).isoformat(),
                         "endDate": (TODAY + timedelta(days=345)).isoformat(), "topups": [], "createdAt": 2}],
            "visits": [
                {"id": "v9c-1", "target": "wife", "date": (TODAY - timedelta(days=20)).isoformat(), "time": "15:00",
                 "hospital": "라라피부과", "item": "여드름 관리", "cost": 0, "annualCount": 1,
                 "payMode": "annual", "annualId": "a9c", "poolId": None, "reimb": "none",
                 "nextDate": "", "nextTime": "", "photos": [], "memo": "", "createdAt": 3, "updatedAt": 3},
            ],
        }
        ctx_c9, page_c9 = await new_page(browser, storage=v9c_storage)
        await goto(page_c9, port)
        await page_c9.wait_for_timeout(400)
        check("v9 · 횟수형 2×2 라벨", [t.strip() for t in await page_c9.locator("#poolFigures .figure span").all_inner_texts()]
              == ["실제 결제 금액", "총 횟수", "사용한 횟수", "남은 횟수"],
              str([t.strip() for t in await page_c9.locator("#poolFigures .figure span").all_inner_texts()]))
        check("v9 · 횟수형 2×2 값", [t.strip() for t in await page_c9.locator("#poolFigures .figure strong").all_inner_texts()]
              == ["300,000원", "10회", "1회", "9회"],
              str([t.strip() for t in await page_c9.locator("#poolFigures .figure strong").all_inner_texts()]))
        check("v9 · 횟수형 카드도 그때 남은 횟수 9회", "남은 횟수 9회" in (await page_c9.inner_text("#visitList")))
        await page_c9.click("#poolEdit")
        await page_c9.wait_for_selector("#annualWrap:not([hidden])")
        await page_c9.wait_for_timeout(260)
        check("v9 · 횟수형 수정 시트는 '기간·횟수 수정'",
              (await page_c9.inner_text("#poolEdit")) == "기간·횟수 수정",
              await page_c9.inner_text("#poolEdit"))
        check("v9 · 횟수형은 실제 결제 금액 칸 숨김(결제 금액 참고용)",
              await page_c9.is_hidden("#annualPaidGroup"))
        await page_c9.click("#annualClose")
        await page_c9.wait_for_timeout(240)

        # 사용가능액도 실제 결제 금액을 적을 수 있다
        await page_c9.click("#poolTabs [data-pool-add]")
        await page_c9.wait_for_selector("#addTypeWrap:not([hidden])")
        await page_c9.click("#addTypePool")
        await page_c9.wait_for_selector("#poolWrap:not([hidden])")
        await page_c9.wait_for_timeout(260)
        check("v9 · 사용가능액 시트에 실제 결제 금액 칸", await page_c9.is_visible("#fPoolPaid"))
        await page_c9.fill("#fPoolName", "국민행복카드")
        await page_c9.fill("#fPoolAmount", "500000")
        await page_c9.fill("#fPoolPaid", "450000")
        await page_c9.wait_for_timeout(180)
        await page_c9.click("#poolSave")
        await page_c9.wait_for_timeout(650)
        check("v9 · 사용가능액 실제 결제 금액 450,000원·총 사용가능액 500,000원",
              (await page_c9.inner_text("#poolPaid")) == "450,000원"
              and (await page_c9.inner_text("#poolTotalLabel")) == "총 사용가능액"
              and (await page_c9.inner_text("#poolTotal")) == "500,000원",
              str([await page_c9.inner_text("#poolPaid"), await page_c9.inner_text("#poolTotalLabel"),
                   await page_c9.inner_text("#poolTotal")]))
        overflow = await page_c9.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("v9 · 사용가능액 390 가로 넘침 0", overflow <= 1, f"{overflow}px")
        await ctx_c9.close()

        # ─────────────────────────────────────────────
        print("\n[27] v10 — 전체 요약에서 '일회성 지출' 제거 · 5칸 배치")
        v10_start = TODAY - timedelta(days=1)
        v10_storage = {
            "version": 2,
            "v7Merged": True,
            "pools": [],
            "annuals": [{"id": "a10", "name": "벤스의원 연간권", "mode": "amount", "base": 2800000,
                         "baseCount": 0, "startDate": v10_start.isoformat(),
                         "endDate": (TODAY + timedelta(days=698)).isoformat(), "topups": [], "createdAt": 2}],
            "visits": [
                {"id": "v10-1", "target": "me", "date": v10_start.isoformat(), "time": "11:30",
                 "hospital": "벤스의원 일산", "item": "수염 제모", "cost": 686400,
                 "payMode": "annual", "annualId": "a10", "poolId": None, "reimb": "none",
                 "nextDate": "", "nextTime": "", "photos": [], "memo": "", "createdAt": 3, "updatedAt": 3},
                {"id": "v10-2", "target": "me", "date": v10_start.isoformat(), "time": "17:00",
                 "hospital": "벤스의원 일산", "item": "미간 보톡스", "cost": 52800,
                 "payMode": "annual", "annualId": "a10", "poolId": None, "reimb": "none",
                 "nextDate": "", "nextTime": "", "photos": [], "memo": "", "createdAt": 4, "updatedAt": 4},
                {"id": "v10-3", "target": "me", "date": v10_start.isoformat(), "time": "12:10",
                 "hospital": "일산온누리약국", "item": "처방 약", "cost": 19200, "kind": "pharmacy",
                 "payMode": "oneoff", "annualId": None, "poolId": None, "reimb": "none",
                 "nextDate": "", "nextTime": "", "photos": [], "memo": "", "createdAt": 5, "updatedAt": 5},
                {"id": "v10-4", "target": "wife", "date": v10_start.isoformat(), "time": "15:00",
                 "hospital": "미소치과", "item": "스케일링", "cost": 80000,
                 "payMode": "oneoff", "annualId": None, "poolId": None, "reimb": "pending",
                 "nextDate": "", "nextTime": "", "photos": [], "memo": "", "createdAt": 6, "updatedAt": 6},
            ],
        }
        ctx_10, page_10 = await new_page(browser, storage=v10_storage)
        await goto(page_10, port)
        await page_10.wait_for_timeout(430)

        cells10 = page_10.locator("#summaryGrid > *")
        check("v10 · 요약 칸 5개", await cells10.count() == 5, str(await cells10.count()))
        labels10 = [t.strip() for t in await page_10.locator("#summaryGrid > * span").all_inner_texts()]
        check("v10 · 요약 라벨 — 일회성 지출이 빠진 5개",
              labels10 == ["남은 사용가능액", "총 충전액", "병원비", "약국비", "실비 미청구"], str(labels10))
        check("v10 · 요약에 '일회성 지출' 글자 없음",
              "일회성 지출" not in (await page_10.inner_text("#summaryCard")))
        check("v10 · #sumOneoff 요소도 없음", await page_10.locator("#sumOneoff").count() == 0)
        values10 = [t.strip() for t in await page_10.locator("#summaryGrid > * strong").all_inner_texts()]
        check("v10 · 요약 값 — 남은·총·직접 낸 병원비·약국비·실비 미청구",
              values10 == ["2,060,800원", "2,800,000원", "80,000원", "19,200원", "1건"], str(values10))
        check("v10 · 연간권 차감 진료는 병원비에서 빠진다(686,400+52,800)",
              (await page_10.inner_text("#sumHospital")) == "80,000원"
              and "739,200원" not in (await page_10.inner_text("#summaryGrid")),
              str([await page_10.inner_text("#sumHospital"), await page_10.inner_text("#summaryGrid")]))
        check("v10 · 그 차감액은 충전 사용 내역 '사용한 금액'에 그대로",
              (await page_10.inner_text("#poolSpent")) == "739,200원"
              and (await page_10.inner_text("#poolRemain")) == "2,060,800원",
              str([await page_10.inner_text("#poolSpent"), await page_10.inner_text("#poolRemain")]))
        check("v10 · 일회성 결제 80,000원은 병원비에 그대로 집계",
              (await page_10.inner_text("#sumHospital")) == "80,000원",
              await page_10.inner_text("#sumHospital"))

        boxes10 = await page_10.evaluate("""() => Array.from(document.querySelectorAll('#summaryGrid > *')).map((el) => {
            const r = el.getBoundingClientRect();
            return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) };
        })""")
        check("v10 · 1·2행 2칸, 3행 1칸 배치",
              abs(boxes10[0]["y"] - boxes10[1]["y"]) <= 1 and boxes10[2]["y"] > boxes10[0]["y"]
              and abs(boxes10[2]["y"] - boxes10[3]["y"]) <= 1 and boxes10[4]["y"] > boxes10[2]["y"]
              and abs(boxes10[4]["x"] - boxes10[0]["x"]) <= 1, str(boxes10))
        check("v10 · 1·2행 칸 폭이 같다", abs(boxes10[0]["w"] - boxes10[1]["w"]) <= 1
              and abs(boxes10[2]["w"] - boxes10[3]["w"]) <= 1, str([b["w"] for b in boxes10]))
        check("v10 · 3행 '실비 미청구'는 한 줄 전체 너비(빈칸 없음)",
              abs(boxes10[4]["w"] - (boxes10[1]["x"] + boxes10[1]["w"] - boxes10[0]["x"])) <= 2,
              f"{boxes10[4]['w']} vs {boxes10[1]['x'] + boxes10[1]['w'] - boxes10[0]['x']}")
        align10 = await page_10.evaluate("""() => {
            const row = document.querySelector('#sumUnclaimedBtn');
            const r = row.getBoundingClientRect();
            const v = row.querySelector('strong').getBoundingClientRect();
            return { cellLeft: Math.round(r.left), cellRight: Math.round(r.right),
                     valLeft: Math.round(v.left), valRight: Math.round(v.right) };
        }""")
        check("v10 · 실비 미청구 이름은 왼쪽·값은 오른쪽 정렬",
              align10["valLeft"] > align10["cellLeft"] + 100
              and abs(align10["valRight"] - align10["cellRight"]) <= 2, str(align10))
        check("v10 · 3행은 누를 수 있는 버튼", "BUTTON" in (await page_10.evaluate(
            "document.querySelector('#sumUnclaimedBtn').tagName")))
        overflow = await page_10.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("v10 · 390 가로 넘침 0(요약)", overflow <= 1, f"{overflow}px")

        # 3행(실비 미청구)을 누르면 그 기록만 보기 — 한 줄 전체가 눌린다
        await page_10.click("#sumUnclaimedBtn")
        await page_10.wait_for_timeout(400)
        check("v10 · 3행을 누르면 실비 미청구만", await page_10.locator(".visit-item").count() == 1,
              str(await page_10.locator(".visit-item").count()))
        await page_10.click("#sumUnclaimedBtn")
        await page_10.wait_for_timeout(400)
        check("v10 · 한 번 더 누르면 전체", await page_10.locator(".visit-item").count() == 4,
              str(await page_10.locator(".visit-item").count()))

        # 19_v10_summary_390 — 390 아이폰 화면의 전체 요약
        await page_10.evaluate("""() => {
            const card = document.getElementById('summaryCard');
            const top = card.getBoundingClientRect().top + window.scrollY;
            window.scrollTo(0, Math.round(top - 12));
        }""")
        await page_10.wait_for_timeout(360)
        shot19 = os.path.join(SHOTS, "19_v10_summary_390.png")
        await page_10.screenshot(path=shot19)
        check("19_v10_summary_390.png", os.path.getsize(shot19) > 20000)

        # 1280 에서도 5칸 그대로, 넘침 없음
        raw10 = await page_10.evaluate("() => localStorage.getItem('hospitalnote.v1')")
        ctx_d10, page_d10 = await new_page(browser, width=1280, height=1400, storage=json.loads(raw10))
        await goto(page_d10, port)
        await page_d10.wait_for_timeout(430)
        check("v10 · 1280 요약도 5칸", await page_d10.locator("#summaryGrid > *").count() == 5)
        overflow = await page_d10.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("v10 · 1280 가로 넘침 0(요약)", overflow <= 1, f"{overflow}px")
        await ctx_d10.close()
        await ctx_10.close()

        # ─────────────────────────────────────────────
        print("\n[21] v11 · 사진 자르기(크롭) — 고르면 바로 크롭, 비율·회전·드래그·적용")
        ctx_c, page_c = await new_page(browser)
        await goto(page_c, port)
        await open_form(page_c)

        # 여러 장을 한 번에 골라도 1 / N 순서로 한 장씩 (어두운 책상 위 영수증)
        await page_c.set_input_files("#photoInput", [desk_path, desk_path])
        await page_c.wait_for_selector("#cropWrap:not([hidden])", timeout=12000)
        await page_c.wait_for_timeout(340)
        check("v11 · 사진을 고르면 크롭 화면이 먼저 뜬다", await page_c.is_visible("#cropWrap"))
        check("v11 · 크롭 중 배경 스크롤 잠금(body.modal-open)",
              "modal-open" in (await page_c.get_attribute("body", "class") or ""),
              await page_c.get_attribute("body", "class"))
        check("v11 · 크롭 전에는 사진이 안 붙는다", await page_c.locator(".photo-cell").count() == 0)
        check("v11 · 여러 장이면 1 / 2 표시",
              (await page_c.inner_text("#cropCount")).replace(" ", "") == "1/2",
              await page_c.inner_text("#cropCount"))
        labels = await page_c.eval_on_selector_all("#cropRatios button", "els => els.map(e => e.textContent.trim())")
        check("v11 · 비율 칩 4개 — 자유·1:1·3:4·4:3", labels == ["자유", "1:1", "3:4", "4:3"], str(labels))
        check("v11 · 기본 비율은 자유",
              "on" in (await page_c.get_attribute('#cropRatios button[data-ratio="free"]', "class")))
        check("v11 · ↺ 90° 회전 버튼", "90" in (await page_c.inner_text("#cropRotate")),
              await page_c.inner_text("#cropRotate"))
        check("v11 · 원본 그대로 · 자르기 적용 버튼",
              (await page_c.inner_text("#cropOriginal")).strip() == "원본 그대로"
              and (await page_c.inner_text("#cropApply")).strip() == "자르기 적용")
        check("v11 · 모서리 핸들 4개", await page_c.locator("#cropHandles [data-h]").count() == 4)
        check("v11 · 캔버스에 사진이 그려진다", await page_c.evaluate(
            "() => { const c = document.getElementById('cropCanvas'); return c.width > 200 && c.height > 200; }"))
        check("v11 · 크롭 박스가 손가락 드래그를 받는다", await page_c.evaluate(
            "() => getComputedStyle(document.getElementById('cropBox')).touchAction") == "none")
        check("v11 · 프레임도 touch-action none(스크롤 방지)", await page_c.evaluate(
            "() => getComputedStyle(document.getElementById('cropFrame')).touchAction") == "none")
        check("v11 · ✨ 자동 맞춤 버튼", (await page_c.inner_text("#cropAuto")).strip().endswith("자동 맞춤"),
              await page_c.inner_text("#cropAuto"))
        b0 = await crop_box(page_c)
        auto_rect = {"x": b0["x"] / b0["fw"], "y": b0["y"] / b0["fh"],
                     "w": b0["w"] / b0["fw"], "h": b0["h"] / b0["fh"]}
        check("v11 · 열자마자 어두운 책상 위 영수증 영역을 자동으로 잡는다",
              abs(auto_rect["x"] - desk_rect["x"]) < 0.05 and abs(auto_rect["y"] - desk_rect["y"]) < 0.05
              and abs(auto_rect["w"] - desk_rect["w"]) < 0.07 and abs(auto_rect["h"] - desk_rect["h"]) < 0.07,
              f'{auto_rect} vs {desk_rect}')
        check("v11 · 자동 맞춤 박스는 사진 전체보다 작다",
              auto_rect["w"] < 0.85 and auto_rect["h"] < 0.85, str(auto_rect))

        # 21_v11_crop_modal_390 — 어두운 책상 위 영수증을 자동으로 잡은 390 화면
        await page_c.wait_for_timeout(260)
        shot21 = os.path.join(SHOTS, "21_v11_crop_modal_390.png")
        await page_c.screenshot(path=shot21)
        check("21_v11_crop_modal_390.png", os.path.getsize(shot21) > 20000, str(os.path.getsize(shot21)))
        overflow = await page_c.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("v11 · 390 가로 넘침 0(크롭)", overflow <= 1, f"{overflow}px")

        # 박스 안쪽 드래그 + 모서리 핸들 드래그
        await crop_drag(page_c, "#cropBox", 10, 8)
        b1 = await crop_box(page_c)
        check("v11 · 박스 안쪽을 끌면 통째로 움직인다",
              abs(b1["x"] - (b0["x"] + 10)) <= 3 and abs(b1["y"] - (b0["y"] + 8)) <= 3
              and abs(b1["w"] - b0["w"]) <= 2 and abs(b1["h"] - b0["h"]) <= 2, f"{b0} → {b1}")
        await crop_drag(page_c, '#cropHandles [data-h="se"]', -70, -110)
        b2 = await crop_box(page_c)
        check("v11 · 모서리 핸들로 자를 영역이 줄어든다",
              b2["w"] < b1["w"] - 40 and b2["h"] < b1["h"] - 60, f"{b1} → {b2}")
        await page_c.click("#cropAuto")
        await page_c.wait_for_timeout(320)
        b3 = await crop_box(page_c)
        check("v11 · ✨ 자동 맞춤을 누르면 다시 영수증 영역으로",
              abs(b3["x"] - b0["x"]) <= 3 and abs(b3["y"] - b0["y"]) <= 3
              and abs(b3["w"] - b0["w"]) <= 3 and abs(b3["h"] - b0["h"]) <= 3, f"{b3} vs {b0}")
        await crop_drag(page_c, '#cropHandles [data-h="se"]', -70, -110)
        b2 = await crop_box(page_c)
        check("v11 · 자를 크기가 px 로 보인다", "px" in (await page_c.inner_text("#cropInfo")),
              await page_c.inner_text("#cropInfo"))
        crop_ratio = b2["w"] / b2["h"]

        # 첫 장은 자르기 적용, 두 번째 장은 원본 그대로
        await page_c.click("#cropApply")
        await page_c.wait_for_timeout(500)
        check("v11 · 첫 장 자르면 사진 1장", await page_c.locator(".photo-cell").count() == 1)
        check("v11 · 다음 사진은 2 / 2 로 이어진다",
              (await page_c.inner_text("#cropCount")).replace(" ", "") == "2/2",
              await page_c.inner_text("#cropCount"))
        src1 = await page_c.evaluate("() => window.__hospital.form.photos[0]")
        with Image.open(io.BytesIO(base64.b64decode(src1.split(",", 1)[1]))) as im:
            check("v11 · 자른 사진은 JPEG", im.format == "JPEG", str(im.format))
            check("v11 · 자른 사진 900px 이하", max(im.size) <= 900, str(im.size))
            check("v11 · 자른 사진 비율 = 고른 영역 비율", abs(im.size[0] / im.size[1] - crop_ratio) < 0.04,
                  f"{im.size[0] / im.size[1]:.3f} vs {crop_ratio:.3f}")

        await page_c.click("#cropOriginal")
        await page_c.wait_for_timeout(500)
        check("v11 · 원본 그대로면 크롭 없이 붙는다", await page_c.locator(".photo-cell").count() == 2)
        check("v11 · 크롭 화면 닫힘", await page_c.evaluate("document.getElementById('cropWrap').hidden"))
        check("v11 · 닫으면 스크롤 잠금은 시트가 이어받는다",
              "modal-open" in (await page_c.get_attribute("body", "class") or ""))
        src2 = await page_c.evaluate("() => window.__hospital.form.photos[1]")
        with Image.open(io.BytesIO(base64.b64decode(src2.split(",", 1)[1]))) as im:
            check("v11 · 원본 그대로는 사진 비율 그대로(3:4)", abs(im.size[0] / im.size[1] - 3 / 4) < 0.03,
                  str(im.size))
            check("v11 · 원본 그대로도 900px 이하", max(im.size) <= 900, str(im.size))

        # 사진을 모두 뺀 뒤 — 비율 칩·회전·취소
        await page_c.click('.photo-del[data-remove="0"]')
        await page_c.wait_for_timeout(160)
        await page_c.click('.photo-del[data-remove="0"]')
        await page_c.wait_for_timeout(200)
        await page_c.set_input_files("#photoInput", [plain_path])
        await page_c.wait_for_selector("#cropWrap:not([hidden])", timeout=12000)
        await page_c.wait_for_timeout(320)
        bf = await crop_box(page_c)
        check("v11 · 감지할 영역이 없으면 기본 사각형으로(사진 전체 살짝 남김)",
              bf["w"] > bf["fw"] * 0.88 and bf["h"] > bf["fh"] * 0.88
              and bf["x"] > 0 and bf["y"] > 0, str(bf))
        check("v11 · 감지 실패해도 바로 손으로 다듬을 수 있다",
              await page_c.locator("#cropHandles [data-h]").count() == 4)
        await page_c.click('#cropRatios button[data-ratio="1:1"]')
        await page_c.wait_for_timeout(200)
        b = await crop_box(page_c)
        check("v11 · 1:1 은 정사각형", abs(b["w"] - b["h"]) <= 2, f'{b["w"]:.1f}×{b["h"]:.1f}')
        check("v11 · 고른 비율 칩이 켜진다",
              "on" in (await page_c.get_attribute('#cropRatios button[data-ratio="1:1"]', "class")))
        await page_c.click('#cropRatios button[data-ratio="3:4"]')
        await page_c.wait_for_timeout(200)
        b = await crop_box(page_c)
        check("v11 · 3:4 비율", abs(b["w"] / b["h"] - 0.75) < 0.02, f'{b["w"] / b["h"]:.3f}')
        await page_c.click('#cropRatios button[data-ratio="4:3"]')
        await page_c.wait_for_timeout(200)
        b = await crop_box(page_c)
        check("v11 · 4:3 비율", abs(b["w"] / b["h"] - 4 / 3) < 0.03, f'{b["w"] / b["h"]:.3f}')

        await page_c.click("#cropRotate")
        await page_c.wait_for_timeout(320)
        st_crop = await page_c.evaluate("() => window.__hospital.crop()")
        check("v11 · ↺ 90° 누르면 90도 돌아간다", st_crop["rot"] == 90, str(st_crop["rot"]))
        check("v11 · 돌아간 사진은 가로세로가 바뀐다",
              await page_c.evaluate(
                  "() => { const c = document.getElementById('cropCanvas');"
                  " return Math.abs(c.width / c.height - 4 / 3) < 0.02; }"))
        await page_c.click("#cropRotate")
        await page_c.wait_for_timeout(200)
        await page_c.click("#cropRotate")
        await page_c.wait_for_timeout(200)
        await page_c.click("#cropRotate")
        await page_c.wait_for_timeout(260)
        check("v11 · 네 번 돌면 제자리", (await page_c.evaluate("() => window.__hospital.crop()"))["rot"] == 0)

        await page_c.click("#cropCancel")
        await page_c.wait_for_timeout(300)
        check("v11 · 취소하면 사진이 붙지 않는다", await page_c.locator(".photo-cell").count() == 0)
        check("v11 · 취소하면 크롭 화면이 닫힌다",
              await page_c.evaluate("document.getElementById('cropWrap').hidden"))
        check("v11 · 취소해도 시트 스크롤 고정은 유지",
              "modal-open" in (await page_c.get_attribute("body", "class") or ""))
        check("v11 · 취소 후 시트는 그대로", await page_c.is_visible("#visitWrap .sheet"))
        await page_c.click("#visitClose")
        await page_c.wait_for_timeout(400)
        check("v11 · 시트를 닫으면 스크롤 잠금 풀림",
              "modal-open" not in (await page_c.get_attribute("body", "class") or ""),
              await page_c.get_attribute("body", "class"))
        await ctx_c.close()

        # ─────────────────────────────────────────────
        print("\n[22] 오프라인 실행")
        try:
            await page_r.evaluate("navigator.serviceWorker.ready.then(r => !!(r && r.active))")
            await page_r.wait_for_timeout(900)
            await ctx_r.set_offline(True)
            await page_r.reload(wait_until="domcontentloaded")
            await page_r.wait_for_function("document.documentElement.dataset.ready === '1'", timeout=15000)
            check("오프라인에서도 앱이 열림", True)
            check("오프라인에서도 기록 3건", await page_r.locator(".visit-item").count() == 3,
                  str(await page_r.locator(".visit-item").count()))
            check("오프라인에서도 연간권 1개",
                  await page_r.locator("#poolTabs [data-annual-tab]").count() == 1)
        except Exception as exc:
            check("오프라인 실행", False, str(exc))
        finally:
            try:
                await ctx_r.set_offline(False)
            except Exception:
                pass
            await ctx_r.close()
        await ctx0.close()
        await browser.close()
    server_task.cancel()
    sock.close()

    # ─────────────────────────────────────────────
    print("\n[23] 외부 전송 · 콘솔 오류")
    check("외부 서버로 보내는 요청 0", len(EXTERNAL) == 0, " | ".join(EXTERNAL[:3]))
    real_errors = [e for e in ERRORS if "favicon" not in e.lower()]
    check("콘솔 오류 0", len(real_errors) == 0, " | ".join(real_errors[:4]))

    print("\n" + "─" * 58)
    print(f"통과 {len(PASS)} · 실패 {len(FAIL)} · 경고 {len(WARN)}")
    if WARN:
        for w in WARN:
            print("  ! ", w)
    if FAIL:
        print("\n실패 항목:")
        for f in FAIL:
            print("  ✗ ", f)
        sys.exit(1)
    print("🎉 모든 검증 통과!")
    print("스크린샷:", SHOTS)


if __name__ == "__main__":
    asyncio.run(run())
