#!/usr/bin/env python3
"""병원노트 · 진료비·사용가능액 관리 PWA · 자동 검증

    LD_LIBRARY_PATH=/workspace/.browserlibs/lib python3 test_app.py

검증 항목
  · PWA 자원(manifest·sw·아이콘)과 첫 화면(빈 사용가능액·빈 목록)
  · 사용가능액 100만 설정 → 30만 충전(총 130만) → 진행 막대·충전 내역
  · 진료 기록: 나/아내, 날짜·진료 시간(지금 버튼), 병원명·최근 병원 칩
  · 진료 항목·사용가능액 이름 추천 칩 제거 확인
  · 비용 · 사용가능액 차감(잔액 감소) / 일회성(잔액 불변)
  · 연간 결제권 비용·이용 기간(1년 빠른 채움·만료 D-day) 기록, 사용가능액 차감 없음
  · 목록 카드·상세의 연간 결제권 표시, 수정·백업 호환
  · 다음 예약일 → 상단 D-day 카드
  · 실비 청구 상태 · 원터치 전환
  · 영수증 사진 canvas 900px 이하 JPEG 압축 · 2장 제한 · 눌러서 확대
  · 여러 사용가능액(국민행복카드) 각각의 잔액
  · 대상·구분 필터, 검색, 요약(남은/총/일회성/실비 미청구)
  · 상세 · 수정(잔액 재계산) · 삭제 · 사용가능액 삭제(확인 창)
  · JSON 백업 내려받기 / 복원(사진 포함)
  · 390 / 1280 가로 넘침 0 · 오프라인 실행 · 콘솔 오류 0 · 외부 전송 0
  · v3: 큰 남은 금액 블록 제거, 통계 3열(총 사용가능액·사용한 금액·남은 금액) 같은 크기 한 줄
  · v4: 빠른 금액 버튼(+10만/＋30만 …)을 누를 때마다 누적 가산, 초기화 버튼
  · v4: 연간 결제권 등록·금액 추가·카드 클릭(잔액/기간/D-day/차감 내역)·진료비 차감
  · v4: 결제 구간 사용가능액 차감 / 연간 결제권 / 일회성, 차감 후 잔액 미리보기
  · v4: 여러 연간권 각각 선택·차감, 수정 시 잔액 재계산
  · v4: v2·v3 데이터(annualAmount / annualCost) 호환 — 연간권으로 이어받기
  · v4: 아이폰 화면 고정 — viewport 고정, 입력 16px 이상, touch-action·overscroll
  · v4 스크린샷 downloads/hospital_note/08_v4_home_390 · 09_v4_deduct_390
  · 스크린샷 downloads/hospital_note/01~07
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

PASS, FAIL, WARN, ERRORS, EXTERNAL = [], [], [], [], []

# 64MB /dev/shm · 낮은 프로세스 한도 환경에서도 안정적으로 돌게 하는 실행 옵션
LAUNCH_ARGS = [
    "--disable-dev-shm-usage",
    "--disable-gpu",
    "--disable-software-rasterizer",
    "--renderer-process-limit=2",
]
# /dev/shm·/tmp 가 작은 환경이라 크로미움 임시 파일은 작업공간 디스크에 둔다.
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
    """영수증·진료확인서처럼 보이는 세로 사진 (PNG 원본)."""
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


# ── 서버 (스레드 없이 asyncio로 정적 파일 제공) ─────────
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
    ctx = await browser.new_context(
        viewport={"width": width, "height": height},
        device_scale_factor=2,
        accept_downloads=True,
        locale="ko-KR",
    )
    page = await ctx.new_page()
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
    await page.wait_for_timeout(220)


async def state_of(page):
    return await page.evaluate("() => JSON.parse(JSON.stringify(window.__hospital.state))")


async def open_detail(page, vid):
    await page.click(f'[data-open="{vid}"]')
    await page.wait_for_selector("#detailWrap:not([hidden])")
    await page.wait_for_timeout(200)


async def run():
    os.makedirs(SHOTS, exist_ok=True)
    os.makedirs(FIX, exist_ok=True)
    photo_path = make_receipt(os.path.join(FIX, "receipt.png"))

    sock, port, server_task = start_server()
    print(f"· 검증 서버 http://127.0.0.1:{port}")

    async with async_playwright() as p:
        os.makedirs(CHROME_TMP, exist_ok=True)
        browser = await p.chromium.launch(args=LAUNCH_ARGS, env=BROWSER_ENV)

        # ─────────────────────────────────────────────
        print("\n[1] 첫 화면 · PWA 자원")
        ctx0, page0 = await new_page(browser)
        await goto(page0, port)
        check("앱 제목", "병원노트" in (await page0.title()), await page0.title())
        check("브랜드 제목", (await page0.inner_text(".brand-title")) == "병원노트")
        check("첫 카드 제목 충전 사용 내역", (await page0.inner_text("#poolToggle")) == "충전 사용 내역",
              await page0.inner_text("#poolToggle"))
        check("첫 카드 펼침 상태", await page0.get_attribute("#poolToggle", "aria-expanded") == "true")
        check("사용가능액 없음 안내", await page0.is_visible("#poolEmpty"))
        check("빈 카드 안내에 추가 버튼", await page0.is_visible("#poolEmptyAdd"))
        check("사용가능액 상세 숨김", await page0.is_hidden("#poolBody"))
        check("금액 추가 버튼 숨김", await page0.is_hidden("#chargeBtn"))
        check("빈 목록 안내", await page0.is_visible("#emptyState"))
        check("빈 목록 문구", "아직 진료 기록이 없어요" in (await page0.inner_text("#emptyTitle")))
        check("처음엔 남은 금액 0원", (await page0.inner_text("#poolRemain") if await page0.is_visible("#poolRemain") else "0원") == "0원")
        check("처음엔 요약 0원", (await page0.inner_text("#sumRemain")) == "0원")
        check("처음엔 총 사용가능액 0원", (await page0.inner_text("#sumTotal")) == "0원")
        check("처음엔 일회성 0원", (await page0.inner_text("#sumOneoff")) == "0원")
        check("처음엔 실비 미청구 0건", (await page0.inner_text("#sumUnclaimed")) == "0건")
        check("다음 예약 카드 숨김", await page0.is_hidden("#nextCard"))
        check("진료 기록 버튼", await page0.is_visible("#addBtn"))
        check("처음엔 저장된 기록 없음",
              await page0.evaluate("() => localStorage.getItem('hospitalnote.v1')") is None)

        manifest = await page0.evaluate("fetch('./manifest.webmanifest').then(r => r.json())")
        check("manifest 이름", manifest.get("short_name") == "병원노트", str(manifest.get("short_name")))
        check("manifest 아이콘 3종", len(manifest.get("icons", [])) == 3)
        check("manifest 테마", manifest.get("theme_color") == "#F2F4F6")
        check("manifest standalone", manifest.get("display") == "standalone")
        sw = await page0.evaluate("fetch('./sw.js').then(r => r.text())")
        check("sw 캐시 이름 hospital-note-v4", "hospital-note-v4" in sw)
        check("sw가 v4 자원을 미리 받음", "styles.css?v=4" in sw and "app.js?v=4" in sw)
        html = await page0.evaluate("fetch('./index.html').then(r => r.text())")
        check("index ?v=4", "styles.css?v=4" in html and "app.js?v=4" in html)
        for asset in ["icon.svg", "icon-192.png", "icon-512.png", "apple-touch-icon.png",
                      "manifest.webmanifest", "icon-maskable-512.png"]:
            ok = await page0.evaluate(f"fetch('./{asset}').then(r => r.ok)")
            check(f"{asset} 제공", ok)
        with Image.open(os.path.join(BASE, "icon-512.png")) as im:
            check("icon-512 512×512", im.size == (512, 512), str(im.size))
            core = im.convert("L").crop((150, 92, 362, 320))
            light = sum(1 for px in core.tobytes() if px > 230)
            check("icon-512에 흰 십자 그림", light > 12000, f"{light}px")
        app_src = open(os.path.join(BASE, "app.js"), encoding="utf-8").read()
        check("실시간 공유 코드 없음",
              "firebase" not in app_src.lower() and "websocket" not in app_src.lower())
        check("저장 키 hospitalnote.v1", "hospitalnote.v1" in app_src)

        # ─────────────────────────────────────────────
        print("\n[2] 사용가능액 100만 설정")
        await page0.click("#poolEmptyAdd")
        await page0.wait_for_selector("#addTypeWrap:not([hidden])")
        await page0.wait_for_timeout(180)
        check("추가 종류 선택 창", "무엇을 추가할까요" in (await page0.inner_text("#addTypeTitle")),
              await page0.inner_text("#addTypeTitle"))
        check("사용가능액·연간권 같은 추가 창",
              await page0.locator("#addTypePool").count() == 1
              and await page0.locator("#addTypeAnnual").count() == 1)
        await page0.click("#addTypePool")
        await page0.wait_for_selector("#poolWrap:not([hidden])")
        await page0.wait_for_timeout(200)
        check("사용가능액 시트 열림", await page0.is_visible("#poolWrap"))
        check("제목 '사용가능액 추가'", (await page0.inner_text("#poolTitle")) == "사용가능액 추가")
        check("기본 이름 '병원 사용가능액'", (await page0.input_value("#fPoolName")) == "병원 사용가능액")
        check("사용가능액 이름 추천 칩 제거", await page0.locator("#poolPresets").count() == 0)
        check("이름 아래에 추천 버튼 없음",
              await page0.locator('#poolWrap .chip-row button[data-name]').count() == 0)

        # v4 — 빠른 금액 버튼은 누를 때마다 누적 가산
        labels = [t.strip() for t in await page0.locator("#poolAmountChips button[data-amount]").all_inner_texts()]
        check("사용가능액 빠른 금액 라벨 +", labels == ["+10만", "+30만", "+50만", "+100만"], str(labels))
        await page0.click('#poolAmountChips button[data-amount="300000"]')
        await page0.wait_for_timeout(120)
        check("+30만 한 번 → 300,000", (await page0.input_value("#fPoolAmount")) == "300,000",
              await page0.input_value("#fPoolAmount"))
        await page0.click('#poolAmountChips button[data-amount="300000"]')
        await page0.wait_for_timeout(120)
        check("+30만 반복 → 600,000 (덮어쓰지 않고 누적)",
              (await page0.input_value("#fPoolAmount")) == "600,000",
              await page0.input_value("#fPoolAmount"))
        await page0.click('#poolAmountChips button[data-amount="100000"]')
        await page0.wait_for_timeout(120)
        check("+10만 더 → 700,000", (await page0.input_value("#fPoolAmount")) == "700,000",
              await page0.input_value("#fPoolAmount"))
        check("누적 합계 미리보기", "총 사용가능액 700,000원" in (await page0.inner_text("#poolCalc")),
              await page0.inner_text("#poolCalc"))
        check("누적 안내 문구", "누를 때마다" in (await page0.inner_text("#poolWrap")))
        await page0.click("#poolAmountChips [data-reset]")
        await page0.wait_for_timeout(120)
        check("초기화 버튼 → 빈 값", (await page0.input_value("#fPoolAmount")) == "",
              await page0.input_value("#fPoolAmount"))
        check("초기화 후 미리보기 빔", (await page0.inner_text("#poolCalc")) == "")

        await page0.fill("#fPoolAmount", "1000000")
        check("금액 콤마 표시", (await page0.input_value("#fPoolAmount")) == "1,000,000")
        check("처음 금액 미리보기",
              "총 사용가능액 1,000,000원" in (await page0.inner_text("#poolCalc")),
              await page0.inner_text("#poolCalc"))
        await page0.click("#poolSave")
        await page0.wait_for_timeout(450)
        check("저장 후 시트 닫힘", await page0.is_hidden("#poolWrap"))
        check("사용가능액 카드 보임", await page0.is_visible("#poolBody"))
        check("남은 금액 1,000,000원", (await page0.inner_text("#poolRemain")) == "1,000,000원")
        check("총 사용가능액 1,000,000원", (await page0.inner_text("#poolTotal")) == "1,000,000원")
        check("사용한 금액 0원", (await page0.inner_text("#poolSpent")) == "0원")
        check("진행 막대 100%", await page0.evaluate(
            "parseFloat(document.getElementById('poolBar').style.width)") == 100.0)
        check("금액 추가 버튼 나타남", await page0.is_visible("#chargeBtn"))
        st = await state_of(page0)
        check("localStorage 사용가능액 1개", len(st["pools"]) == 1, str(len(st["pools"])))
        check("처음 금액 100만 저장", st["pools"][0]["base"] == 1000000, str(st["pools"][0]["base"]))
        check("이름 저장", st["pools"][0]["name"] == "병원 사용가능액")
        check("요약 총 사용가능액 100만", (await page0.inner_text("#sumTotal")) == "1,000,000원")
        check("요약 남은 금액 100만", (await page0.inner_text("#sumRemain")) == "1,000,000원")

        # v3 상단 카드 — 큰 남은 금액 블록 없이 통계 3열 한 줄
        check("큰 남은 금액 블록 제거",
              await page0.locator("#poolCard .pool-remain, #poolCard .pool-remain-label").count() == 0)
        check("남은 금액은 통계 행 안에만",
              await page0.locator("#poolRemain").count() == 1
              and await page0.locator("#poolFigures #poolRemain").count() == 1)
        check("통계 3열", await page0.locator("#poolFigures .figure").count() == 3,
              str(await page0.locator("#poolFigures .figure").count()))
        check("3열 라벨 순서",
              [t.strip() for t in await page0.locator("#poolFigures .figure span").all_inner_texts()]
              == ["총 사용가능액", "사용한 금액", "남은 금액"],
              str(await page0.locator("#poolFigures .figure span").all_inner_texts()))
        lay = await page0.evaluate("""() => {
            const bar = document.getElementById('poolBarWrap').getBoundingClientRect();
            const figs = document.getElementById('poolFigures');
            const fr = figs.getBoundingClientRect();
            const items = Array.from(figs.querySelectorAll('.figure')).map((f) => {
                const label = f.querySelector('span');
                const num = f.querySelector('strong');
                const lr = label.getBoundingClientRect();
                const nr = num.getBoundingClientRect();
                return {
                    label: label.textContent.trim(), num: num.textContent.trim(),
                    left: nr.left, right: nr.right, numTop: nr.top, labelTop: lr.top,
                    numW: nr.width, figW: f.getBoundingClientRect().width,
                    labelFs: parseFloat(getComputedStyle(label).fontSize),
                    numFs: parseFloat(getComputedStyle(num).fontSize),
                    numH: nr.height,
                    numScroll: num.scrollWidth, numClient: num.clientWidth,
                };
            });
            const card = document.getElementById('poolCard').getBoundingClientRect();
            return {
                barBottom: bar.bottom, figsTop: fr.top, figsRight: fr.right,
                figsScroll: figs.scrollWidth, figsClient: figs.clientWidth,
                cardRight: card.right, items,
            };
        }""")
        it = lay["items"]
        check("진행 막대가 통계 행 위", lay["barBottom"] <= lay["figsTop"] + 1,
              f"{lay['barBottom']} / {lay['figsTop']}")
        check("3열 숫자 같은 줄", max(x["numTop"] for x in it) - min(x["numTop"] for x in it) <= 1,
              str([round(x["numTop"], 1) for x in it]))
        check("3열 라벨 같은 줄", max(x["labelTop"] for x in it) - min(x["labelTop"] for x in it) <= 1)
        check("세 열 순서 왼쪽→오른쪽", it[0]["left"] < it[1]["left"] < it[2]["left"])
        check("남은 금액이 맨 오른쪽", abs(it[2]["right"] - max(x["right"] for x in it)) < 1)
        check("3열 라벨 글자 크기 동일",
              len({round(x["labelFs"], 2) for x in it}) == 1, str([x["labelFs"] for x in it]))
        check("3열 숫자 글자 크기 동일",
              len({round(x["numFs"], 2) for x in it}) == 1, str([x["numFs"] for x in it]))
        check("남은 금액이 다른 열과 같은 크기",
              it[2]["numFs"] == it[0]["numFs"] == it[1]["numFs"],
              str([x["numFs"] for x in it]))
        check("3열 숫자 줄바꿈·잘림 없음",
              all(x["numScroll"] <= x["numClient"] + 1 and x["numW"] <= x["figW"] + 1 for x in it),
              str([(x["num"], round(x["numScroll"]), x["numClient"], round(x["figW"])) for x in it]))
        check("통계 행이 카드 밖으로 안 넘침",
              lay["figsScroll"] <= lay["figsClient"] + 1 and it[2]["right"] <= lay["cardRight"] + 1,
              f"{lay['figsScroll']}/{lay['figsClient']} right {it[2]['right']} card {lay['cardRight']}")

        # ─────────────────────────────────────────────
        print("\n[3] 금액 추가(충전) 30만 → 총 130만")
        await page0.click("#chargeBtn")
        await page0.wait_for_selector("#chargeWrap:not([hidden])")
        await page0.wait_for_timeout(180)
        check("금액 추가 시트", (await page0.inner_text("#chargeTitle")) == "금액 추가")
        check("충전 대상 표시", (await page0.inner_text("#chargePoolName")) == "병원 사용가능액")
        charge_labels = [t.strip() for t in await page0.locator("#chargeChips button[data-amount]").all_inner_texts()]
        check("금액 추가 빠른 버튼 라벨 +", charge_labels == ["+10만", "+30만", "+50만", "+100만"], str(charge_labels))
        await page0.click('#chargeChips button[data-amount="100000"]')
        await page0.wait_for_timeout(120)
        check("+10만 한 번 → 100,000", (await page0.input_value("#fChargeAmount")) == "100,000")
        await page0.click('#chargeChips button[data-amount="100000"]')
        await page0.wait_for_timeout(120)
        check("+10만 반복 → 200,000 (누적)", (await page0.input_value("#fChargeAmount")) == "200,000",
              await page0.input_value("#fChargeAmount"))
        check("충전 누적 미리보기", "추가 후 총 1,200,000원" in (await page0.inner_text("#chargePreview")),
              await page0.inner_text("#chargePreview"))
        await page0.click("#chargeChips [data-reset]")
        await page0.wait_for_timeout(120)
        check("금액 추가 초기화", (await page0.input_value("#fChargeAmount")) == "",
              await page0.input_value("#fChargeAmount"))
        await page0.click('#chargeChips button[data-amount="300000"]')
        await page0.wait_for_timeout(150)
        check("+30만 칩 → 300,000", (await page0.input_value("#fChargeAmount")) == "300,000")
        check("충전 미리보기",
              "추가 후 총 1,300,000원" in (await page0.inner_text("#chargePreview"))
              and "남은 금액 1,300,000원" in (await page0.inner_text("#chargePreview")),
              await page0.inner_text("#chargePreview"))
        await page0.click("#chargeSave")
        await page0.wait_for_timeout(500)
        check("충전 후 남은 금액 130만", (await page0.inner_text("#poolRemain")) == "1,300,000원")
        check("충전 후 총 130만", (await page0.inner_text("#poolTotal")) == "1,300,000원")
        check("충전 후 사용 0원", (await page0.inner_text("#poolSpent")) == "0원")
        check("진행 막대 그대로 100%", await page0.evaluate(
            "parseFloat(document.getElementById('poolBar').style.width)") == 100.0)
        history = await page0.inner_text("#poolHistory")
        check("충전 내역 펼쳐짐", await page0.is_visible("#poolHistory"))
        check("내역에 충전 +300,000", "+300,000원" in history, history[:200])
        check("내역에 잔액 1,300,000", "잔액 1,300,000원" in history, history[:200])
        check("내역에 처음 등록", "처음 등록" in history and "+1,000,000원" in history, history[:200])
        st = await state_of(page0)
        check("충전 1건 저장", len(st["pools"][0]["topups"]) == 1
              and st["pools"][0]["topups"][0]["amount"] == 300000, str(st["pools"][0]["topups"]))
        check("요약 총 사용가능액 130만", (await page0.inner_text("#sumTotal")) == "1,300,000원")

        # ─────────────────────────────────────────────
        print("\n[3b] 충전 사용 내역 카드 — 제목 통일 · 접기")
        check("카드 제목 충전 사용 내역", (await page0.inner_text("#poolToggle")) == "충전 사용 내역")
        check("안쪽 충전·사용 내역 아코디언 제거", await page0.locator("#historyToggle").count() == 0)
        check("내역 항상 보임", await page0.is_visible("#poolHistory"))
        check("관리 링크 항상 보임", await page0.is_visible("#poolLinks"))
        check("접힘 전엔 남은 금액 칩 숨김", await page0.is_hidden("#poolChip"))
        await page0.click("#poolToggle")
        await page0.wait_for_timeout(300)
        check("헤더 누르면 접힘", await page0.is_hidden("#poolContent"))
        check("접힘 aria", await page0.get_attribute("#poolToggle", "aria-expanded") == "false")
        check("접히면 남은 금액 칩", await page0.is_visible("#poolChip"))
        check("접힌 칩 금액", (await page0.inner_text("#poolChip")) == "남은 금액 1,300,000원",
              await page0.inner_text("#poolChip"))
        check("접혀도 제목 보임", (await page0.inner_text("#poolToggle")) == "충전 사용 내역")
        check("접혀도 금액 추가 버튼", await page0.is_visible("#chargeBtn"))
        await page0.click("#poolToggle")
        await page0.wait_for_timeout(300)
        check("다시 펼침", await page0.is_visible("#poolContent"))
        check("펼치면 칩 숨김", await page0.is_hidden("#poolChip"))

        # ─────────────────────────────────────────────
        print("\n[4] 진료 기록 — 사용가능액 차감 · 시간 · 사진")
        await open_form(page0)
        check("진료 시트 열림", await page0.is_visible("#visitWrap"))
        check("제목 '진료 기록 추가'", (await page0.inner_text("#visitTitle")) == "진료 기록 추가")
        check("기본 대상 나", await page0.get_attribute('#targetSeg button[data-target="me"]', "aria-selected") == "true")
        check("날짜 기본 오늘", (await page0.input_value("#fDate")) == TODAY.isoformat())
        check("기본 결제 사용가능액 차감",
              await page0.get_attribute('#paySeg button[data-pay="pool"]', "aria-selected") == "true")
        check("기본 실비 해당 없음",
              await page0.get_attribute('#reimbSeg button[data-reimb="none"]', "aria-selected") == "true")
        check("사용가능액 선택 칩 1개", await page0.locator("#poolPickChips button").count() == 1)
        check("사용가능액 칩 선택됨",
              await page0.get_attribute("#poolPickChips button", "aria-selected") == "true")

        sels = ["#targetSeg", "#fDate", "#fTime", "#fHospital", "#fItem", "#fCost",
                "#annualBox", "#paySeg", "#reimbSeg", "#fNextDate", "#photoGrid", "#fMemo"]
        tops = await page0.evaluate(
            "(sels) => sels.map(s => { const el = document.querySelector(s); return el ? Math.round(el.getBoundingClientRect().top) : null; })",
            sels,
        )
        check("입력 순서: 대상→날짜→시간→병원→항목→비용→연간 결제권→결제→실비→예약→사진→메모",
              None not in tops and all(tops[i] < tops[i + 1] for i in range(len(tops) - 1)), str(tops))
        check("진료 항목 추천 칩 제거", await page0.locator("#itemChips").count() == 0)
        check("진료 항목 아래 추천 버튼 없음",
              await page0.locator('#visitWrap .chip-row button[data-item]').count() == 0)

        await page0.click("#nowBtn")
        await page0.wait_for_timeout(150)
        now_hm = datetime.now().strftime("%H:%M")
        got_time = await page0.input_value("#fTime")
        check("지금 버튼 → 진료 시간", got_time == now_hm, f"{got_time} vs {now_hm}")
        check("지금 버튼 → 오늘 날짜", (await page0.input_value("#fDate")) == TODAY.isoformat())

        await page0.fill("#fHospital", "일산차병원")
        await page0.fill("#fItem", "산부인과")
        check("진료 항목 직접 입력", (await page0.input_value("#fItem")) == "산부인과")
        await page0.fill("#fCost", "120000")
        check("비용 콤마 표시", (await page0.input_value("#fCost")) == "120,000")
        check("차감 후 잔액 미리보기",
              (await page0.inner_text("#payPreview")) == "차감 후 잔액 1,180,000원",
              await page0.inner_text("#payPreview"))

        # 연간 결제권 — 등록 전에는 안내, 결제 구간은 3가지
        check("연간 결제권 영역 보임", await page0.is_visible("#annualBox"))
        check("연간권 없을 때 안내", "등록된 연간 결제권이 없어요" in (await page0.inner_text("#annualNone")),
              await page0.inner_text("#annualNone"))
        check("결제 구간 3가지", await page0.locator("#paySeg button").count() == 3,
              str(await page0.locator("#paySeg button").count()))
        check("결제 구간에 연간 결제권", await page0.locator('#paySeg button[data-pay="annual"]').count() == 1)
        await page0.click('#paySeg button[data-pay="annual"]')
        await page0.wait_for_timeout(150)
        check("연간권 없이 고르면 등록 안내", "연간 결제권을 먼저 등록" in (await page0.inner_text("#payHint")),
              await page0.inner_text("#payHint"))
        await page0.click('#paySeg button[data-pay="pool"]')
        await page0.wait_for_timeout(150)
        check("다시 사용가능액 차감",
              await page0.get_attribute('#paySeg button[data-pay="pool"]', "aria-selected") == "true")
        check("사용가능액 미리보기 복귀",
              (await page0.inner_text("#payPreview")) == "차감 후 잔액 1,180,000원",
              await page0.inner_text("#payPreview"))

        await page0.click('#reimbSeg button[data-reimb="pending"]')
        check("실비 청구 전 선택",
              await page0.get_attribute('#reimbSeg button[data-reimb="pending"]', "aria-selected") == "true")
        await page0.fill("#fNextDate", NEXT_DATE.isoformat())
        await page0.fill("#fNextTime", "10:30")
        await page0.wait_for_timeout(150)
        calc = await page0.inner_text("#nextCalc")
        check("다음 예약 미리보기", full(NEXT_DATE) in calc and "D-7" in calc, calc)

        # 사진 900px 이하 JPEG 압축 · 2장 제한 · 확대
        await page0.set_input_files("#photoInput", [photo_path])
        await page0.wait_for_selector(".photo-cell")
        await page0.wait_for_timeout(300)
        check("사진 1장 첨부", await page0.locator(".photo-cell").count() == 1)
        stored = await page0.evaluate("() => window.__hospital.form.photos[0]")
        check("사진은 data URL JPEG", stored.startswith("data:image/jpeg;base64,"), stored[:32])
        raw = base64.b64decode(stored.split(",", 1)[1])
        with Image.open(io.BytesIO(raw)) as im:
            check("사진 900px 이하", max(im.size) <= 900, str(im.size))
            check("사진 비율 유지(3:4)", abs(im.size[0] / im.size[1] - 3 / 4) < 0.03, str(im.size))
        check("원본보다 작게 압축", len(raw) < os.path.getsize(photo_path) / 4,
              f"{len(raw)} vs {os.path.getsize(photo_path)}")

        await page0.set_input_files("#photoInput", [photo_path])
        await page0.wait_for_timeout(600)
        check("사진 2장까지", await page0.locator(".photo-cell").count() == 2,
              str(await page0.locator(".photo-cell").count()))
        await page0.set_input_files("#photoInput", [photo_path])
        await page0.wait_for_timeout(600)
        check("3장째는 토스트 안내", "2장까지" in (await page0.inner_text("#toast")),
              await page0.inner_text("#toast"))
        check("3장째는 담기지 않음", await page0.locator(".photo-cell").count() == 2)
        await page0.click('.photo-del[data-remove="1"]')
        await page0.wait_for_timeout(200)
        check("사진 빼기", await page0.locator(".photo-cell").count() == 1)
        await page0.click('.photo[data-photo="0"]')
        await page0.wait_for_timeout(250)
        check("폼에서 사진 크게 보기", await page0.is_visible("#zoomWrap"))
        check("확대 사진 = 첨부 사진", (await page0.get_attribute("#zoomImg", "src")) == stored)
        await page0.click("#zoomClose")
        await page0.wait_for_timeout(150)
        check("확대 닫힘", await page0.is_hidden("#zoomWrap"))

        await page0.click("#visitSave")
        await page0.wait_for_timeout(600)
        check("진료 기록 저장", await page0.locator(".visit-item").count() == 1,
              str(await page0.locator(".visit-item").count()))
        card = await page0.inner_text(".visit-item")
        check("카드 병원명", "일산차병원" in card)
        check("카드 진료 항목", "산부인과" in card)
        check("카드 비용", "120,000원" in card)
        check("카드 대상 나", "나" in card)
        check("카드 차감 배지", "차감" in card)
        check("카드 실비 청구 전", "실비 청구 전" in card)
        check("카드 잔액 1,180,000", "잔액 1,180,000원" in card, card)
        check("카드에 진료 시간", got_time in card, card)
        check("카드 사진 1", "사진 1" in card, card)
        check("차감 후 남은 금액 118만", (await page0.inner_text("#poolRemain")) == "1,180,000원")
        check("사용한 금액 12만", (await page0.inner_text("#poolSpent")) == "120,000원")
        bar = await page0.evaluate("parseFloat(document.getElementById('poolBar').style.width)")
        check("진행 막대 90.8% 근처", 89.5 <= bar <= 92.0, f"{bar}%")
        history = await page0.inner_text("#poolHistory")
        check("내역에 차감 -120,000", "-120,000원" in history, history[:260])
        check("내역에 차감 후 잔액", "잔액 1,180,000원" in history, history[:260])
        check("내역에 병원명", "일산차병원" in history)
        check("요약 남은 금액 118만", (await page0.inner_text("#sumRemain")) == "1,180,000원")
        check("요약 실비 미청구 1건", (await page0.inner_text("#sumUnclaimed")) == "1건")

        check("다음 예약 카드 보임", await page0.is_visible("#nextCard"))
        check("다음 예약 D-7", (await page0.inner_text("#nextDday")) == "D-7")
        check("다음 예약 병원", (await page0.inner_text("#nextTitle")) == "일산차병원")
        meta = await page0.inner_text("#nextMeta")
        check("다음 예약 날짜·시간·대상", "10:30" in meta and "나" in meta and mdy(NEXT_DATE) in meta, meta)

        st = await state_of(page0)
        v1 = st["visits"][0]
        check("저장 대상 나", v1["target"] == "me", str(v1["target"]))
        check("저장 진료 시간", v1["time"] == got_time, str(v1["time"]))
        check("저장 결제 차감", v1["payMode"] == "pool" and v1["poolId"] == st["pools"][0]["id"], str(v1))
        check("저장 실비 청구 전", v1["reimb"] == "pending", str(v1["reimb"]))
        check("저장 다음 예약", v1["nextDate"] == NEXT_DATE.isoformat(), str(v1.get("nextDate")))
        check("저장 사진 1장", len(v1["photos"]) == 1 and v1["photos"][0].startswith("data:image/jpeg"))
        check("이번 기록은 연간권 차감 아님", v1.get("payMode") == "pool" and not v1.get("annualCost"),
              f"{v1.get('payMode')} / {v1.get('annualCost')}")

        # ─────────────────────────────────────────────
        print("\n[5] 일회성 지출 — 잔액 불변")
        await open_form(page0)
        chips = await page0.locator("#hospitalChips button").count()
        check("최근 병원 칩 생김", chips >= 1, str(chips))
        await page0.click('#hospitalChips button[data-hospital="일산차병원"]')
        check("최근 병원 칩 → 입력", (await page0.input_value("#fHospital")) == "일산차병원")

        await page0.click('#targetSeg button[data-target="wife"]')
        check("대상 아내 선택",
              await page0.get_attribute('#targetSeg button[data-target="wife"]', "aria-selected") == "true")
        await page0.fill("#fDate", YESTERDAY.isoformat())
        await page0.fill("#fTime", "14:20")
        await page0.fill("#fHospital", "미소치과")
        await page0.fill("#fItem", "치과 스케일링")
        await page0.fill("#fCost", "80000")
        await page0.click('#paySeg button[data-pay="oneoff"]')
        await page0.wait_for_timeout(150)
        check("일회성 → 사용가능액 선택 숨김", await page0.is_hidden("#poolPick"))
        check("일회성 → 안내 문구", await page0.is_visible("#payHint"))
        await page0.click('#reimbSeg button[data-reimb="done"]')
        await page0.click("#visitSave")
        await page0.wait_for_timeout(600)

        check("기록 2건", await page0.locator(".visit-item").count() == 2,
              str(await page0.locator(".visit-item").count()))
        cards = await page0.locator(".visit-item").all_inner_texts()
        dental = [c for c in cards if "미소치과" in c][0]
        check("일회성 카드 배지", "일회성" in dental, dental)
        check("일회성 카드 아내", "아내" in dental)
        check("일회성 카드 비용", "80,000원" in dental)
        check("일회성 카드 실비 완료", "실비 청구 완료" in dental)
        check("일회성 카드엔 잔액 없음", "잔액" not in dental, dental)
        check("일회성 카드 진료 시간", "14:20" in dental, dental)
        check("일회성 기록해도 사용가능액 불변",
              (await page0.inner_text("#poolRemain")) == "1,180,000원")
        check("사용한 금액 그대로 12만", (await page0.inner_text("#poolSpent")) == "120,000원")
        check("요약 일회성 80,000원", (await page0.inner_text("#sumOneoff")) == "80,000원")
        check("요약 실비 미청구 여전히 1건", (await page0.inner_text("#sumUnclaimed")) == "1건")
        check("요약 남은 금액 그대로", (await page0.inner_text("#sumRemain")) == "1,180,000원")

        # ─────────────────────────────────────────────
        print("\n[6] 두 번째 사용가능액 — 국민행복카드 50만")
        await page0.click("#poolTabs [data-pool-add]")
        await page0.wait_for_selector("#addTypeWrap:not([hidden])")
        await page0.wait_for_timeout(180)
        check("＋추가 → 종류 선택", await page0.is_visible("#addTypePool"))
        await page0.click("#addTypePool")
        await page0.wait_for_selector("#poolWrap:not([hidden])")
        await page0.wait_for_timeout(200)
        check("두 번째 등록 제목", (await page0.inner_text("#poolTitle")) == "사용가능액 추가")
        check("두 번째는 이름 비어 있음", (await page0.input_value("#fPoolName")) == "")
        await page0.fill("#fPoolName", "국민행복카드")
        check("이름 직접 입력", (await page0.input_value("#fPoolName")) == "국민행복카드")
        await page0.click('#poolAmountChips button[data-amount="500000"]')
        check("처음 금액 50만", (await page0.input_value("#fPoolAmount")) == "500,000")
        await page0.click("#poolSave")
        await page0.wait_for_timeout(500)
        check("사용가능액 2개 탭", await page0.locator("#poolTabs [data-pool]").count() == 2,
              str(await page0.locator("#poolTabs [data-pool]").count()))
        check("새 사용가능액이 선택됨", (await page0.inner_text("#poolRemain")) == "500,000원")
        check("새 사용가능액 총 50만", (await page0.inner_text("#poolTotal")) == "500,000원")
        st = await state_of(page0)
        pool1, pool2 = st["pools"][0], st["pools"][1]
        check("두 번째 이름 저장", pool2["name"] == "국민행복카드", pool2["name"])
        check("두 번째 처음 금액 50만", pool2["base"] == 500000)
        check("요약 남은 금액 합계 168만", (await page0.inner_text("#sumRemain")) == "1,680,000원")
        check("요약 총 사용가능액 180만", (await page0.inner_text("#sumTotal")) == "1,800,000원")
        await page0.click(f'#poolTabs [data-pool="{pool1["id"]}"]')
        await page0.wait_for_timeout(250)
        check("첫 사용가능액으로 전환", (await page0.inner_text("#poolRemain")) == "1,180,000원")

        # ─────────────────────────────────────────────
        print("\n[7] 국민행복카드에서 차감 · 시간 미입력")
        await open_form(page0)
        await page0.click('#targetSeg button[data-target="wife"]')
        await page0.fill("#fHospital", "고양여성병원")
        await page0.fill("#fItem", "초음파")
        await page0.fill("#fCost", "50000")
        check("사용가능액 칩 2개", await page0.locator("#poolPickChips button").count() == 2)
        await page0.click(f'#poolPickChips button[data-pick-pool="{pool2["id"]}"]')
        await page0.wait_for_timeout(150)
        check("국민행복카드 선택",
              await page0.get_attribute(f'#poolPickChips button[data-pick-pool="{pool2["id"]}"]', "aria-selected") == "true")
        check("국민행복카드 차감 후 잔액",
              (await page0.inner_text("#payPreview")) == "차감 후 잔액 450,000원",
              await page0.inner_text("#payPreview"))
        await page0.click("#visitSave")
        await page0.wait_for_timeout(600)
        check("기록 3건", await page0.locator(".visit-item").count() == 3)
        await page0.click(f'#poolTabs [data-pool="{pool2["id"]}"]')
        await page0.wait_for_timeout(250)
        check("국민행복카드 잔액 45만", (await page0.inner_text("#poolRemain")) == "450,000원")
        check("국민행복카드 사용 5만", (await page0.inner_text("#poolSpent")) == "50,000원")
        cards = await page0.locator(".visit-item").all_inner_texts()
        prenatal = [c for c in cards if "고양여성병원" in c][0]
        check("시간 없으면 시간 표시 없음", ":" not in prenatal.split("고양여성병원")[0], prenatal)
        check("요약 남은 금액 163만", (await page0.inner_text("#sumRemain")) == "1,630,000원")

        # ─────────────────────────────────────────────
        print("\n[8] 필터 · 검색")
        await page0.click('#targetFilters button[data-target="me"]')
        await page0.wait_for_timeout(250)
        check("나 필터 1건", await page0.locator(".visit-item").count() == 1)
        check("나 필터 문구", (await page0.inner_text("#listCount")) == "나 1건",
              await page0.inner_text("#listCount"))
        await page0.click('#targetFilters button[data-target="wife"]')
        await page0.wait_for_timeout(250)
        check("아내 필터 2건", await page0.locator(".visit-item").count() == 2)
        await page0.click('#targetFilters button[data-target="all"]')
        await page0.wait_for_timeout(200)
        await page0.click('#modeFilters button[data-mode="pool"]')
        await page0.wait_for_timeout(250)
        check("차감 필터 2건", await page0.locator(".visit-item").count() == 2)
        await page0.click('#modeFilters button[data-mode="oneoff"]')
        await page0.wait_for_timeout(250)
        check("일회성 필터 1건", await page0.locator(".visit-item").count() == 1)
        await page0.click('#modeFilters button[data-mode="unclaimed"]')
        await page0.wait_for_timeout(250)
        check("실비 미청구 필터 1건", await page0.locator(".visit-item").count() == 1)
        await page0.click('#modeFilters button[data-mode="all"]')
        await page0.wait_for_timeout(200)

        await page0.fill("#searchInput", "일산")
        await page0.wait_for_timeout(350)
        check("병원명 검색", await page0.locator(".visit-item").count() == 1)
        await page0.fill("#searchInput", "치과")
        await page0.wait_for_timeout(350)
        check("진료 항목 검색", await page0.locator(".visit-item").count() == 1
              and "미소치과" in (await page0.inner_text(".visit-item")))
        await page0.fill("#searchInput", "없는병원")
        await page0.wait_for_timeout(350)
        check("검색 결과 없음 안내", await page0.is_visible("#emptyState")
              and "조건에 맞는" in (await page0.inner_text("#emptyTitle")))
        check("필터 초기화 버튼", await page0.is_visible("#emptyReset"))
        await page0.click("#emptyReset")
        await page0.wait_for_timeout(350)
        check("초기화 후 3건", await page0.locator(".visit-item").count() == 3)

        await page0.click("#sumUnclaimedBtn")
        await page0.wait_for_timeout(400)
        check("요약 실비 미청구 → 필터", await page0.get_attribute(
            '#modeFilters button[data-mode="unclaimed"]', "aria-selected") == "true")
        check("실비 미청구 1건만", await page0.locator(".visit-item").count() == 1)
        await page0.click("#sumUnclaimedBtn")
        await page0.wait_for_timeout(300)
        check("한 번 더 누르면 전체", await page0.locator(".visit-item").count() == 3)

        # ─────────────────────────────────────────────
        print("\n[9] 상세 · 실비 원터치 · 수정")
        st = await state_of(page0)
        v1_id = [v["id"] for v in st["visits"] if v["hospital"] == "일산차병원"][0]
        v3_id = [v["id"] for v in st["visits"] if v["hospital"] == "고양여성병원"][0]
        await open_detail(page0, v1_id)
        body = await page0.inner_text("#detailBody")
        check("상세 제목 병원명", (await page0.inner_text("#detailTitle")) == "일산차병원")
        check("상세 비용", "120,000원" in body, body[:200])
        check("상세 진료 항목", "산부인과" in body)
        check("상세 결제 구분", "병원 사용가능액에서 차감" in body, body[:300])
        check("상세 차감 후 잔액", "차감 후 잔액" in body and "1,180,000원" in body, body[:300])
        check("상세 실비 청구 전", "청구 전" in body)
        check("상세 다음 예약 D-7", "D-7" in body and full(NEXT_DATE) in body, body[:500])
        check("상세 시간", got_time in body)
        check("상세 사진 1장", await page0.locator(".detail-photos button").count() == 1)
        await page0.click('.detail-photos button[data-zoom="0"]')
        await page0.wait_for_timeout(250)
        check("상세 사진 크게 보기", await page0.is_visible("#zoomWrap"))
        check("확대 사진 = 저장 사진", (await page0.get_attribute("#zoomImg", "src")) == stored)
        await page0.click("#zoomWrap", position={"x": 8, "y": 8})
        await page0.wait_for_timeout(150)
        check("배경 누르면 확대 닫힘", await page0.is_hidden("#zoomWrap"))

        check("실비 전환 버튼 보임", await page0.is_visible("#detailReimb"))
        check("실비 전환 버튼 문구",
              (await page0.inner_text("#detailReimb")) == "실비 청구 완료로 바꾸기")
        await page0.click("#detailReimb")
        await page0.wait_for_timeout(450)
        check("실비 청구 완료로 전환", (await page0.inner_text("#detailReimb")) == "청구 전으로 되돌리기")
        check("요약 실비 미청구 0건", (await page0.inner_text("#sumUnclaimed")) == "0건")
        st = await state_of(page0)
        check("localStorage 실비 완료",
              [v for v in st["visits"] if v["id"] == v1_id][0]["reimb"] == "done")
        await page0.click("#detailReimb")
        await page0.wait_for_timeout(400)
        check("한 번 더 누르면 청구 전", (await page0.inner_text("#detailReimb")) == "실비 청구 완료로 바꾸기")
        check("요약 실비 미청구 1건 복귀", (await page0.inner_text("#sumUnclaimed")) == "1건")
        await page0.click("#detailReimb")
        await page0.wait_for_timeout(350)

        await page0.click("#detailEdit")
        await page0.wait_for_timeout(400)
        check("수정 시트 열림", await page0.is_visible("#visitWrap"))
        check("수정 제목", (await page0.inner_text("#visitTitle")) == "진료 기록 수정")
        check("병원명 채워짐", (await page0.input_value("#fHospital")) == "일산차병원")
        check("비용 채워짐", (await page0.input_value("#fCost")) == "120,000")
        check("대상 유지", await page0.get_attribute('#targetSeg button[data-target="me"]', "aria-selected") == "true")
        check("결제 유지", await page0.get_attribute('#paySeg button[data-pay="pool"]', "aria-selected") == "true")
        check("사진 유지", await page0.locator(".photo-cell").count() == 1)
        check("이전 연간권 안내 없음", await page0.is_hidden("#annualLegacy"))
        check("다음 예약 유지", (await page0.input_value("#fNextDate")) == NEXT_DATE.isoformat())
        await page0.fill("#fCost", "130000")
        check("수정 시 차감 후 잔액 다시 계산",
              (await page0.inner_text("#payPreview")) == "차감 후 잔액 1,170,000원",
              await page0.inner_text("#payPreview"))
        await page0.click("#visitSave")
        await page0.wait_for_timeout(600)
        await page0.click(f'#poolTabs [data-pool="{pool1["id"]}"]')
        await page0.wait_for_timeout(300)
        check("수정 후 남은 금액 117만", (await page0.inner_text("#poolRemain")) == "1,170,000원",
              await page0.inner_text("#poolRemain"))
        check("수정 후 사용 13만", (await page0.inner_text("#poolSpent")) == "130,000원",
              await page0.inner_text("#poolSpent"))
        cards = await page0.locator(".visit-item").all_inner_texts()
        edited = [c for c in cards if "일산차병원" in c][0]
        check("수정 비용 반영", "130,000원" in edited, edited)
        check("수정 잔액 반영", "잔액 1,170,000원" in edited, edited)
        history = await page0.inner_text("#poolHistory")
        check("내역 차감 -130,000", "-130,000원" in history, history[:260])
        check("내역 잔액 1,170,000", "잔액 1,170,000원" in history, history[:260])
        check("수정해도 사진 유지", await page0.locator(f'[data-open="{v1_id}"]').count() == 1)

        # 사용가능액 삭제 — 진료 기록이 있어도 확인 창을 거쳐 삭제
        check("내역 아래 관리 링크", await page0.is_visible("#poolLinks"))
        await page0.click("#poolDelete")
        await page0.wait_for_selector("#confirmWrap:not([hidden])")
        await page0.wait_for_timeout(250)
        del_desc = await page0.inner_text("#confirmDesc")
        check("삭제 확인 창", await page0.is_visible("#confirmWrap"))
        check("삭제 확인 문구에 남는 기록", "남고" in del_desc and "진료 기록" in del_desc, del_desc)
        await page0.click("#confirmCancel")
        await page0.wait_for_timeout(300)
        st = await state_of(page0)
        check("삭제 취소하면 그대로 2개", len(st["pools"]) == 2)

        # ─────────────────────────────────────────────
        print("\n[10] 삭제")
        await open_detail(page0, v3_id)
        await page0.click("#detailDelete")
        await page0.wait_for_timeout(300)
        check("삭제 확인 창", await page0.is_visible("#confirmWrap"))
        check("확인 창에 병원명", "고양여성병원" in (await page0.inner_text("#confirmDesc")),
              await page0.inner_text("#confirmDesc"))
        await page0.click("#confirmCancel")
        await page0.wait_for_timeout(300)
        check("취소하면 그대로 3건", await page0.locator(".visit-item").count() == 3)
        await page0.click("#detailDelete")
        await page0.wait_for_timeout(250)
        await page0.click("#confirmOk")
        await page0.wait_for_timeout(500)
        check("삭제 후 2건", await page0.locator(".visit-item").count() == 2,
              str(await page0.locator(".visit-item").count()))
        check("삭제 후 상세 닫힘", await page0.is_hidden("#detailWrap"))
        st = await state_of(page0)
        check("localStorage 2건", len(st["visits"]) == 2, str(len(st["visits"])))
        await page0.click(f'#poolTabs [data-pool="{pool2["id"]}"]')
        await page0.wait_for_timeout(250)
        check("삭제 후 국민행복카드 잔액 복구", (await page0.inner_text("#poolRemain")) == "500,000원")
        check("요약 남은 금액 167만", (await page0.inner_text("#sumRemain")) == "1,670,000원")

        # ─────────────────────────────────────────────
        print("\n[11] JSON 백업 · 복원")
        await page0.click("#moreBtn")
        await page0.wait_for_timeout(300)
        check("백업 시트 열림", await page0.is_visible("#moreWrap"))
        info = await page0.inner_text("#moreInfo")
        check("백업 정보 표시", "사용가능액 2개" in info and "진료 기록 2건" in info and "사진 1장" in info, info)
        backup_path = None
        try:
            async with page0.expect_download(timeout=12000) as dl_info:
                await page0.click("#backupBtn")
            dl = await dl_info.value
            backup_path = os.path.join(FIX, "backup.json")
            await dl.save_as(backup_path)
            check("백업 파일 이름", dl.suggested_filename == f"hospital-note-backup-{TODAY.isoformat()}.json",
                  dl.suggested_filename)
            data = json.load(open(backup_path, encoding="utf-8"))
            check("백업 JSON app", data.get("app") == "hospital-note", str(data.get("app")))
            check("백업 사용가능액 2개", len(data.get("pools", [])) == 2)
            check("백업 진료 2건", len(data.get("visits", [])) == 2)
            check("백업에 충전 내역", len(data["pools"][0].get("topups", [])) == 1)
            check("백업에 사진 포함", any(v.get("photos") for v in data["visits"]))
            check("백업에 연간권 목록", isinstance(data.get("annuals"), list))
            check("백업 후 시트 닫힘", await page0.is_hidden("#moreWrap"))
        except Exception as exc:
            check("백업 내려받기", False, str(exc))
        await ctx0.close()

        if backup_path:
            ctx_r, page_r = await new_page(browser, clear=False)
            await goto(page_r, port)
            check("복원 전 빈 목록", await page_r.locator(".visit-item").count() == 0)
            await page_r.click("#moreBtn")
            await page_r.wait_for_timeout(250)
            await page_r.set_input_files("#restoreInput", backup_path)
            await page_r.wait_for_selector("#confirmWrap:not([hidden])")
            await page_r.wait_for_timeout(300)
            desc = await page_r.inner_text("#confirmDesc")
            check("복원 확인 창", "2건" in desc, desc)
            await page_r.click("#confirmOk")
            await page_r.wait_for_timeout(700)
            check("복원 후 2건", await page_r.locator(".visit-item").count() == 2,
                  str(await page_r.locator(".visit-item").count()))
            check("복원된 남은 금액 167만", (await page_r.inner_text("#sumRemain")) == "1,670,000원")
            check("복원된 사진", "사진 1" in (await page_r.inner_text("#visitList")))
            st = await state_of(page_r)
            v1r = [v for v in st["visits"] if v["hospital"] == "일산차병원"][0]
            check("복원 비용 13만", v1r["cost"] == 130000, str(v1r["cost"]))
            check("복원 실비 완료", v1r["reimb"] == "done", str(v1r["reimb"]))
            check("복원 사진 동일", v1r["photos"][0] == stored)
            check("복원 사용가능액 2개", len(st["pools"]) == 2)
            raw_restored = await page_r.evaluate("() => localStorage.getItem('hospitalnote.v1')")
            v1r_id = v1r["id"]
            await ctx_r.close()
            # 브라우저를 새로 띄워 메모리를 비운 뒤 다음 구간을 검사한다.
            await browser.close()
            browser = await p.chromium.launch(args=LAUNCH_ARGS, env=BROWSER_ENV)

            # ─────────────────────────────────────────
            print("\n[12] v2·v3 데이터 호환 — 예전 연간권 금액 이어받기")
            anchor_start = TODAY - timedelta(days=30)
            anchor_end = anchor_start + timedelta(days=365)
            pid = "pool-anchor"
            annual_storage = {
                "version": 1,
                "pools": [{
                    "id": pid, "name": "병원 사용가능액", "base": 1000000,
                    "startDate": (TODAY - timedelta(days=60)).isoformat(),
                    "topups": [], "createdAt": 1,
                }],
                "visits": [
                    {
                        "id": "visit-annual", "target": "me", "date": anchor_start.isoformat(),
                        "time": "", "hospital": "벤스의원 일산", "item": "제모",
                        "cost": 0, "annualAmount": 300000,
                        "annualStart": anchor_start.isoformat(), "annualEnd": anchor_end.isoformat(),
                        "payMode": "pool", "poolId": pid, "reimb": "none",
                        "nextDate": "", "nextTime": "", "photos": [], "memo": "연간 결제권 12회",
                        "createdAt": 2, "updatedAt": 2,
                    },
                    {
                        "id": "visit-expired", "target": "wife",
                        "date": (TODAY - timedelta(days=400)).isoformat(),
                        "time": "", "hospital": "미소치과", "item": "스케일링",
                        "cost": 0, "annualCost": 150000,
                        "annualStart": (TODAY - timedelta(days=400)).isoformat(),
                        "annualEnd": (TODAY - timedelta(days=35)).isoformat(),
                        "payMode": "oneoff", "poolId": None, "reimb": "none",
                        "nextDate": "", "nextTime": "", "photos": [], "memo": "",
                        "createdAt": 1, "updatedAt": 1,
                    },
                    {
                        "id": "visit-legacy", "target": "me",
                        "date": (TODAY - timedelta(days=5)).isoformat(),
                        "time": "", "hospital": "동네의원", "item": "감기",
                        "cost": 50000, "payMode": "oneoff", "poolId": None, "reimb": "none",
                        "nextDate": "", "nextTime": "", "photos": [], "memo": "",
                        "createdAt": 3, "updatedAt": 3,
                    },
                ],
            }
            ctx_a, page_a = await new_page(browser, storage=annual_storage)
            await goto(page_a, port)
            await page_a.wait_for_timeout(300)
            check("이전 기록 3건", await page_a.locator(".visit-item").count() == 3,
                  str(await page_a.locator(".visit-item").count()))
            cards_a = await page_a.locator(".visit-item").all_inner_texts()
            annual_card = [c for c in cards_a if "벤스의원 일산" in c][0]
            expired_card = [c for c in cards_a if "미소치과" in c][0]
            legacy_card = [c for c in cards_a if "동네의원" in c][0]
            check("이전 연간권 카드 표시", "연간 결제권" in annual_card, annual_card)
            check("이전 연간권 금액(annualAmount)", "300,000원" in annual_card, annual_card)
            check("이전 연간권 기간", f"{dot(anchor_start)} ~ {dot(anchor_end)}" in annual_card, annual_card)
            check("이전 연간권 D-335", "D-335" in annual_card, annual_card)
            pay_annual = await page_a.locator(".visit-item").filter(
                has_text="벤스의원 일산").locator(".pay").inner_text()
            check("이전 연간권 배지", pay_annual == "연간권 등록", pay_annual)
            check("만료된 연간권", "만료" in expired_card, expired_card)
            check("일반 기록엔 연간 표시 없음", "연간" not in legacy_card, legacy_card)
            check("이전 연간권은 잔액에서 안 빠짐",
                  (await page_a.inner_text("#poolRemain")) == "1,000,000원",
                  await page_a.inner_text("#poolRemain"))

            # v4 — 예전 연간권 금액이 실제 차감 가능한 연간권으로 이어짐
            rows_a = await page_a.locator("#poolTabs [data-annual-tab]").all_inner_texts()
            check("이전 연간권 2개가 탭으로 이어짐", len(rows_a) == 2, str(rows_a))
            check("이어받은 벤스 연간권 탭", any("벤스의원 일산 연간권" in r for r in rows_a), str(rows_a))
            check("이어받은 미소 연간권 탭", any("미소치과 연간권" in r for r in rows_a), str(rows_a))
            st = await state_of(page_a)
            bases = sorted(a["base"] for a in st["annuals"])
            check("이어받은 연간권 금액", bases == [150000, 300000], str(bases))
            an_ben = [a["id"] for a in st["annuals"] if a["base"] == 300000][0]
            an_miso = [a["id"] for a in st["annuals"] if a["base"] == 150000][0]
            await page_a.click(f'#poolTabs [data-annual-tab="{an_ben}"]')
            await page_a.wait_for_timeout(250)
            check("이어받은 벤스 잔액 30만", (await page_a.inner_text("#poolRemain")) == "300,000원",
                  await page_a.inner_text("#poolRemain"))
            check("이어받은 벤스 기간·D-day",
                  f"{dot(anchor_start)} ~ {dot(anchor_end)}" in (await page_a.inner_text("#poolPeriod"))
                  and "D-335" in (await page_a.inner_text("#poolPeriod")),
                  await page_a.inner_text("#poolPeriod"))
            await page_a.click(f'#poolTabs [data-annual-tab="{an_miso}"]')
            await page_a.wait_for_timeout(200)
            check("이어받은 미소 잔액 15만", (await page_a.inner_text("#poolRemain")) == "150,000원",
                  await page_a.inner_text("#poolRemain"))
            check("이전 기록에 연간권 id 연결",
                  [v for v in st["visits"] if v["id"] == "visit-annual"][0].get("annualId") == an_ben,
                  str(st["annuals"])[:160])
            check("이전 연간권 페이지 가로 넘침 0",
                  await page_a.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 1)
            try:
                await page_a.wait_for_selector("#toast", state="hidden", timeout=4000)
            except Exception:
                pass
            await page_a.locator(".visit-item").first.scroll_into_view_if_needed()
            await page_a.evaluate(
                "() => window.scrollTo(0, document.querySelector('.visit-list').getBoundingClientRect().top + window.scrollY - 92)"
            )
            await page_a.wait_for_timeout(350)
            await page_a.screenshot(path=os.path.join(SHOTS, "06_v2_home_annual_390.png"))
            check("06_v2_home_annual_390.png",
                  os.path.getsize(os.path.join(SHOTS, "06_v2_home_annual_390.png")) > 20000)

            await open_detail(page_a, "visit-annual")
            body = await page_a.inner_text("#detailBody")
            check("상세 대표 금액", "300,000원" in (await page_a.inner_text(".detail-cost")))
            check("상세 연간권 금액", "연간 결제권" in body and "300,000원" in body, body[:300])
            check("상세 이용 기간", "이용 기간" in body and f"{dot(anchor_start)} ~ {dot(anchor_end)}" in body,
                  body[:400])
            check("상세 연간 D-335", "D-335" in body, body[:400])
            check("상세 차감 없음", "차감 없음" in body, body[:300])
            check("상세엔 차감 후 잔액 없음", "차감 후 잔액" not in body, body[:300])
            await page_a.click("#detailEdit")
            await page_a.wait_for_timeout(400)
            check("수정에 이전 연간권 안내",
                  "300,000원" in (await page_a.inner_text("#annualLegacy")),
                  await page_a.inner_text("#annualLegacy"))
            check("수정 결제 유지",
                  await page_a.get_attribute('#paySeg button[data-pay="pool"]', "aria-selected") == "true")
            await page_a.click("#visitSave")
            await page_a.wait_for_timeout(600)
            st = await state_of(page_a)
            kept = [v for v in st["visits"] if v["id"] == "visit-annual"][0]
            check("수정해도 이전 연간권 값 유지",
                  kept["annualCost"] == 300000 and kept["annualEnd"] == anchor_end.isoformat(),
                  str(kept)[:180])

            # 연간권 등록 시트 — 기간 역전 경고·빠른 기간 채움
            await page_a.click("#poolTabs [data-pool-add]")
            await page_a.wait_for_selector("#addTypeWrap:not([hidden])")
            await page_a.click("#addTypeAnnual")
            await page_a.wait_for_selector("#annualWrap:not([hidden])")
            await page_a.wait_for_timeout(220)
            check("연간권 등록 시트", (await page_a.inner_text("#annualTitle")) == "연간권 등록")
            check("두 번째 연간권은 이름 비움", (await page_a.input_value("#fAnnualName")) == "",
                  await page_a.input_value("#fAnnualName"))
            await page_a.fill("#fAnnualName", "역전 연간권")
            await page_a.click('#annualAmountChips button[data-amount="100000"]')
            check("연간권 빠른 금액 누적", (await page_a.input_value("#fAnnualAmount")) == "100,000",
                  await page_a.input_value("#fAnnualAmount"))
            await page_a.fill("#fAnnualStart", TODAY.isoformat())
            await page_a.fill("#fAnnualEnd", (TODAY - timedelta(days=1)).isoformat())
            await page_a.wait_for_timeout(200)
            check("기간 역전 경고", "종료일이 시작일보다 빨라요" in (await page_a.inner_text("#annualSheetCalc")),
                  await page_a.inner_text("#annualSheetCalc"))
            await page_a.click("#annualSave")
            await page_a.wait_for_timeout(350)
            check("기간 역전 저장 차단", "빨라요" in (await page_a.inner_text("#toast")),
                  await page_a.inner_text("#toast"))
            await page_a.click('#annualQuick button[data-months="12"]')
            await page_a.wait_for_timeout(200)
            new_end = add_months(TODAY, 12)
            check("1년 빠른 채움",
                  (await page_a.input_value("#fAnnualStart")) == TODAY.isoformat()
                  and (await page_a.input_value("#fAnnualEnd")) == new_end.isoformat())
            overflow = await page_a.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("390 연간권 시트 가로 넘침 0", overflow <= 1, f"{overflow}px")
            await page_a.screenshot(path=os.path.join(SHOTS, "04_v2_add_annual_390.png"))
            check("04_v2_add_annual_390.png",
                  os.path.getsize(os.path.join(SHOTS, "04_v2_add_annual_390.png")) > 20000)
            await page_a.click("#annualSave")
            await page_a.wait_for_timeout(600)
            check("연간권 등록 (3개)", await page_a.locator("#poolTabs [data-annual-tab]").count() == 3,
                  str(await page_a.locator("#poolTabs [data-annual-tab]").count()))

            # 진료 기록을 연간권에서 차감
            await open_form(page_a)
            await page_a.fill("#fHospital", "새병원")
            await page_a.fill("#fItem", "보톡스")
            check("연간권 칩 3개", await page_a.locator("#annualPickChips button").count() == 3,
                  str(await page_a.locator("#annualPickChips button").count()))
            await page_a.click('#annualPickChips button:nth-child(1)')
            await page_a.wait_for_timeout(150)
            check("칩을 누르면 연간권 차감 선택",
                  await page_a.get_attribute('#paySeg button[data-pay="annual"]', "aria-selected") == "true")
            check("칩 선택 표시",
                  await page_a.get_attribute("#annualPickChips button:nth-child(1)", "aria-selected") == "true")
            await page_a.fill("#fCost", "120000")
            await page_a.wait_for_timeout(150)
            check("연간권 차감 후 잔액 미리보기",
                  "차감 후 잔액 180,000원" in (await page_a.inner_text("#annualCalc")),
                  await page_a.inner_text("#annualCalc"))
            await page_a.click("#visitSave")
            await page_a.wait_for_timeout(600)
            check("연간권 차감 기록 4건", await page_a.locator(".visit-item").count() == 4,
                  str(await page_a.locator(".visit-item").count()))
            await page_a.click(f'#poolTabs [data-annual-tab="{an_ben}"]')
            await page_a.wait_for_timeout(250)
            check("연간권에서 12만 차감", (await page_a.inner_text("#poolRemain")) == "180,000원",
                  await page_a.inner_text("#poolRemain"))
            await page_a.click(f'#poolTabs [data-annual-tab="{an_miso}"]')
            await page_a.wait_for_timeout(200)
            check("다른 연간권은 그대로", (await page_a.inner_text("#poolRemain")) == "150,000원",
                  await page_a.inner_text("#poolRemain"))
            await page_a.click(f'#poolTabs [data-pool="{pid}"]')
            await page_a.wait_for_timeout(250)
            check("사용가능액은 그대로", (await page_a.inner_text("#poolRemain")) == "1,000,000원",
                  await page_a.inner_text("#poolRemain"))
            check("연간권 차감은 사용가능액 사용 0원", (await page_a.inner_text("#poolSpent")) == "0원")
            st = await state_of(page_a)
            saved = [v for v in st["visits"] if v["hospital"] == "새병원"][0]
            check("저장된 연간권 차감", saved["payMode"] == "annual" and saved["cost"] == 120000
                  and bool(saved["annualId"]), str(saved)[:200])
            cards_b = await page_a.locator(".visit-item").all_inner_texts()
            new_card = [c for c in cards_b if "새병원" in c][0]
            check("카드 연간권 배지", "연간권 차감" in new_card, new_card)
            check("카드 연간권 잔액", "잔액 180,000원" in new_card, new_card)
            hist = await page_a.evaluate("() => document.getElementById('poolHistory').textContent")
            check("0원 차감 내역 없음", "-0원" not in hist, hist[:200])

            # 사용가능액 모달 — 이름 추천 칩 제거 확인
            try:
                await page_a.wait_for_selector("#toast", state="hidden", timeout=5000)
            except Exception:
                pass
            await page_a.click("#poolTabs [data-pool-add]")
            await page_a.wait_for_selector("#addTypeWrap:not([hidden])")
            await page_a.click("#addTypePool")
            await page_a.wait_for_selector("#poolWrap:not([hidden])")
            await page_a.wait_for_timeout(250)
            check("모달 이름 추천 칩 없음",
                  await page_a.locator("#poolPresets").count() == 0
                  and await page_a.locator('#poolWrap button[data-name]').count() == 0)
            overflow = await page_a.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("390 사용가능액 모달 가로 넘침 0", overflow <= 1, f"{overflow}px")
            await page_a.screenshot(path=os.path.join(SHOTS, "05_v2_voucher_modal_390.png"))
            check("05_v2_voucher_modal_390.png",
                  os.path.getsize(os.path.join(SHOTS, "05_v2_voucher_modal_390.png")) > 20000)
            await page_a.click("#poolClose")
            await page_a.wait_for_timeout(250)
            await ctx_a.close()

            # ─────────────────────────────────────────
            print("\n[13] v4 연간권 — 홈 카드 · 클릭 상세 · 금액 추가")
            v4_start = TODAY - timedelta(days=60)
            v4_end = v4_start + timedelta(days=365)
            v4_storage = {
                "version": 2,
                "pools": [{
                    "id": "pool-v4", "name": "병원 사용가능액", "base": 1000000,
                    "startDate": (TODAY - timedelta(days=90)).isoformat(),
                    "topups": [], "createdAt": 1,
                }],
                "annuals": [
                    {
                        "id": "an-ben", "name": "벤스의원 연간권", "base": 300000,
                        "startDate": v4_start.isoformat(), "endDate": v4_end.isoformat(),
                        "topups": [], "createdAt": 2,
                    },
                    {
                        "id": "an-miso", "name": "미소치과 연간권", "base": 200000,
                        "startDate": (TODAY - timedelta(days=20)).isoformat(),
                        "endDate": (TODAY + timedelta(days=160)).isoformat(),
                        "topups": [{
                            "id": "an-miso-topup", "amount": 100000, "memo": "추가 충전",
                            "date": (TODAY - timedelta(days=5)).isoformat(), "createdAt": 3,
                        }],
                        "createdAt": 3,
                    },
                ],
                "visits": [{
                    "id": "v4-miso", "target": "me", "date": (TODAY - timedelta(days=6)).isoformat(),
                    "time": "15:00", "hospital": "미소치과", "item": "스케일링",
                    "cost": 80000, "payMode": "annual", "annualId": "an-miso", "reimb": "none",
                    "nextDate": "", "nextTime": "", "photos": [], "memo": "",
                    "createdAt": 4, "updatedAt": 4,
                }],
            }
            ctx_v4, page_v4 = await new_page(browser, storage=v4_storage)
            await goto(page_v4, port)
            await page_v4.wait_for_timeout(350)
            check("연간권 탭 2개", await page_v4.locator("#poolTabs [data-annual-tab]").count() == 2,
                  str(await page_v4.locator("#poolTabs [data-annual-tab]").count()))
            tabs_v4 = await page_v4.locator("#poolTabs [data-annual-tab]").all_inner_texts()
            check("벤스 연간권 탭·D-day", any("벤스의원 연간권" in t and "D-305" in t for t in tabs_v4), str(tabs_v4))
            check("미소 연간권 탭", any("미소치과 연간권" in t for t in tabs_v4), str(tabs_v4))
            await page_v4.click('#poolTabs [data-annual-tab="an-ben"]')
            await page_v4.wait_for_timeout(250)
            check("벤스 연간권 잔액 30만", (await page_v4.inner_text("#poolRemain")) == "300,000원",
                  await page_v4.inner_text("#poolRemain"))
            check("연간권 기간·D-day 카드에 표시",
                  f"{dot(v4_start)} ~ {dot(v4_end)}" in (await page_v4.inner_text("#poolPeriod"))
                  and "D-305" in (await page_v4.inner_text("#poolPeriod")),
                  await page_v4.inner_text("#poolPeriod"))
            await page_v4.click('#poolTabs [data-annual-tab="an-miso"]')
            await page_v4.wait_for_timeout(200)
            check("미소 연간권 잔액 22만", (await page_v4.inner_text("#poolRemain")) == "220,000원",
                  await page_v4.inner_text("#poolRemain"))
            check("미소 연간권 총 30만(충전 포함)", (await page_v4.inner_text("#poolTotal")) == "300,000원",
                  await page_v4.inner_text("#poolTotal"))
            check("＋ 추가 버튼", await page_v4.locator("#poolTabs [data-pool-add]").count() == 1)
            check("연간권 차감 기록 카드", "연간권 차감" in (await page_v4.inner_text("#visitList")))
            check("v4 390 가로 넘침 0",
                  await page_v4.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 1)
            try:
                await page_v4.wait_for_selector("#toast", state="hidden", timeout=4000)
            except Exception:
                pass
            await page_v4.click('#poolTabs [data-annual-tab="an-ben"]')
            await page_v4.wait_for_timeout(250)
            await page_v4.evaluate("() => window.scrollTo(0, 0)")
            await page_v4.wait_for_timeout(300)
            shot08 = os.path.join(SHOTS, "08_v4_home_390.png")
            await page_v4.screenshot(path=shot08)
            check("08_v4_home_390.png", os.path.getsize(shot08) > 20000)

            await page_v4.click("#poolDetail")
            await page_v4.wait_for_selector("#annualDetailWrap:not([hidden])")
            await page_v4.wait_for_timeout(300)
            check("연간권 상세 제목", (await page_v4.inner_text("#annualDetailTitle")) == "벤스의원 연간권")
            body_v4 = await page_v4.inner_text("#annualDetailBody")
            check("상세 잔액 30만", "300,000원" in (await page_v4.inner_text(".detail-cost")), body_v4[:200])
            check("상세 총·사용·남은", "총 금액" in body_v4 and "사용한 금액" in body_v4 and "남은 금액" in body_v4,
                  body_v4[:300])
            check("상세 기간·D-day", f"{dot(v4_start)} ~ {dot(v4_end)}" in body_v4 and "D-305" in body_v4,
                  body_v4[:300])
            check("상세 차감 내역", "처음 등록" in body_v4, body_v4[-200:])
            overflow = await page_v4.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("390 연간권 상세 가로 넘침 0", overflow <= 1, f"{overflow}px")

            await page_v4.click("#annualDetailCharge")
            await page_v4.wait_for_selector("#chargeWrap:not([hidden])")
            await page_v4.wait_for_timeout(220)
            check("연간권 금액 추가 제목", (await page_v4.inner_text("#chargeTitle")) == "연간권 금액 추가",
                  await page_v4.inner_text("#chargeTitle"))
            check("금액 추가 대상", (await page_v4.inner_text("#chargePoolName")) == "벤스의원 연간권")
            await page_v4.click('#chargeChips button[data-amount="100000"]')
            await page_v4.click('#chargeChips button[data-amount="100000"]')
            await page_v4.wait_for_timeout(150)
            check("연간권 금액 누적 20만", (await page_v4.input_value("#fChargeAmount")) == "200,000",
                  await page_v4.input_value("#fChargeAmount"))
            check("연간권 충전 미리보기", "추가 후 총 500,000원" in (await page_v4.inner_text("#chargePreview")),
                  await page_v4.inner_text("#chargePreview"))
            await page_v4.click("#chargeSave")
            await page_v4.wait_for_timeout(600)
            check("충전 후 상세 잔액 50만", "500,000원" in (await page_v4.inner_text(".detail-cost")),
                  await page_v4.inner_text(".detail-cost"))
            check("충전 내역 표시", "추가 충전" in (await page_v4.inner_text("#annualDetailBody"))
                  or "금액 추가" in (await page_v4.inner_text("#annualDetailBody")))
            st = await state_of(page_v4)
            ben = [a for a in st["annuals"] if a["id"] == "an-ben"][0]
            check("연간권 충전 저장", len(ben["topups"]) == 1 and ben["topups"][0]["amount"] == 200000,
                  str(ben["topups"]))
            await page_v4.click("#annualDetailVisit")
            await page_v4.wait_for_selector("#visitWrap:not([hidden])")
            await page_v4.wait_for_timeout(280)
            check("연간권 상세 → 진료 기록 작성",
                  await page_v4.get_attribute('#paySeg button[data-pay="annual"]', "aria-selected") == "true")
            check("작성 시 그 연간권 선택됨",
                  await page_v4.get_attribute('#annualPickChips button[data-pick-annual="an-ben"]',
                                               "aria-selected") == "true")
            check("새 기록 병원명 비어 있음", (await page_v4.input_value("#fHospital")) == "")
            await page_v4.click("#visitClose")
            await page_v4.wait_for_timeout(300)

            # ─────────────────────────────────────────
            print("\n[14] v4 진료비 차감 — 연간권 클릭 선택 · 다른 연간권과 구분")
            await open_form(page_v4)
            check("연간권 선택 칩 2개", await page_v4.locator("#annualPickChips button").count() == 2,
                  str(await page_v4.locator("#annualPickChips button").count()))
            check("기본 결제는 사용가능액",
                  await page_v4.get_attribute('#paySeg button[data-pay="pool"]', "aria-selected") == "true")
            await page_v4.click('#annualPickChips button[data-pick-annual="an-ben"]')
            await page_v4.wait_for_timeout(180)
            check("칩 클릭 → 결제 구간 연간권",
                  await page_v4.get_attribute('#paySeg button[data-pay="annual"]', "aria-selected") == "true")
            check("칩 선택 표시",
                  await page_v4.get_attribute('#annualPickChips button[data-pick-annual="an-ben"]',
                                               "aria-selected") == "true")
            check("연간권 모드엔 사용가능액 칩 숨김", await page_v4.is_hidden("#poolPick"))
            check("연간권 모드엔 사용가능액 미리보기 빔", (await page_v4.inner_text("#payPreview")) == "")
            await page_v4.fill("#fCost", "150000")
            await page_v4.wait_for_timeout(180)
            calc_v4 = await page_v4.inner_text("#annualCalc")
            check("연간권 차감 후 잔액 35만", "차감 후 잔액 350,000원" in calc_v4, calc_v4)
            check("연간권 기간·D-day 미리보기", dot(v4_start) in calc_v4 and "D-305" in calc_v4, calc_v4)
            await page_v4.fill("#fHospital", "벤스의원 일산")
            await page_v4.fill("#fItem", "제모")
            try:
                await page_v4.wait_for_selector("#toast", state="hidden", timeout=4000)
            except Exception:
                pass
            await page_v4.evaluate(
                "() => { const body = document.getElementById('visitBody');"
                " const el = document.getElementById('fCost');"
                " body.scrollTop += el.getBoundingClientRect().top - body.getBoundingClientRect().top - 120; }"
            )
            await page_v4.wait_for_timeout(350)
            overflow = await page_v4.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("390 연간권 차감 시트 가로 넘침 0", overflow <= 1, f"{overflow}px")
            shot09 = os.path.join(SHOTS, "09_v4_deduct_390.png")
            await page_v4.screenshot(path=shot09)
            check("09_v4_deduct_390.png", os.path.getsize(shot09) > 20000)
            await page_v4.click("#visitSave")
            await page_v4.wait_for_timeout(650)
            check("차감 기록 2건", await page_v4.locator(".visit-item").count() == 2,
                  str(await page_v4.locator(".visit-item").count()))
            cards_v4 = await page_v4.locator(".visit-item").all_inner_texts()
            ben_card = [c for c in cards_v4 if "벤스의원 일산" in c][0]
            check("카드 연간권 차감 배지", "연간권 차감" in ben_card, ben_card)
            check("카드 차감 후 잔액 35만", "잔액 350,000원" in ben_card, ben_card)
            await page_v4.click('#poolTabs [data-annual-tab="an-ben"]')
            await page_v4.wait_for_timeout(250)
            check("연간권에서 15만 차감", (await page_v4.inner_text("#poolRemain")) == "350,000원",
                  await page_v4.inner_text("#poolRemain"))
            await page_v4.click('#poolTabs [data-pool="pool-v4"]')
            await page_v4.wait_for_timeout(250)
            check("사용가능액은 그대로", (await page_v4.inner_text("#poolRemain")) == "1,000,000원",
                  await page_v4.inner_text("#poolRemain"))
            check("사용가능액 사용 0원", (await page_v4.inner_text("#poolSpent")) == "0원")

            st = await state_of(page_v4)
            ben_visit = [v for v in st["visits"] if v["hospital"] == "벤스의원 일산"][0]
            check("저장된 연간권 차감", ben_visit["payMode"] == "annual"
                  and ben_visit["annualId"] == "an-ben" and ben_visit["cost"] == 150000,
                  str(ben_visit)[:200])
            await open_detail(page_v4, ben_visit["id"])
            dbody = await page_v4.inner_text("#detailBody")
            check("상세 결제 구분", "벤스의원 연간권에서 차감" in dbody, dbody[:300])
            check("상세 차감 후 잔액", "차감 후 잔액" in dbody and "350,000원" in dbody, dbody[:300])
            check("상세 연간권 이름·기간", "벤스의원 연간권" in dbody and dot(v4_end) in dbody, dbody[:400])
            await page_v4.click("#detailEdit")
            await page_v4.wait_for_timeout(400)
            check("수정 결제 연간권 유지",
                  await page_v4.get_attribute('#paySeg button[data-pay="annual"]', "aria-selected") == "true")
            await page_v4.fill("#fCost", "100000")
            await page_v4.wait_for_timeout(180)
            check("수정 시 연간권 잔액 재계산",
                  "차감 후 잔액 400,000원" in (await page_v4.inner_text("#annualCalc")),
                  await page_v4.inner_text("#annualCalc"))
            await page_v4.click("#visitSave")
            await page_v4.wait_for_timeout(600)
            await page_v4.click('#poolTabs [data-annual-tab="an-ben"]')
            await page_v4.wait_for_timeout(250)
            check("수정 후 연간권 잔액 40만", (await page_v4.inner_text("#poolRemain")) == "400,000원",
                  await page_v4.inner_text("#poolRemain"))

            # 다른 연간권을 골라 따로 차감
            await open_form(page_v4)
            await page_v4.click('#annualPickChips button[data-pick-annual="an-miso"]')
            await page_v4.wait_for_timeout(150)
            await page_v4.fill("#fCost", "50000")
            await page_v4.wait_for_timeout(150)
            check("두 번째 연간권 잔액 17만",
                  "차감 후 잔액 170,000원" in (await page_v4.inner_text("#annualCalc")),
                  await page_v4.inner_text("#annualCalc"))
            await page_v4.fill("#fHospital", "미소치과")
            await page_v4.fill("#fItem", "레진")
            await page_v4.click("#visitSave")
            await page_v4.wait_for_timeout(600)
            await page_v4.click('#poolTabs [data-annual-tab="an-miso"]')
            await page_v4.wait_for_timeout(250)
            check("두 번째 연간권에서 5만 차감", (await page_v4.inner_text("#poolRemain")) == "170,000원",
                  await page_v4.inner_text("#poolRemain"))
            await page_v4.click('#poolTabs [data-annual-tab="an-ben"]')
            await page_v4.wait_for_timeout(220)
            check("첫 연간권은 그대로 40만", (await page_v4.inner_text("#poolRemain")) == "400,000원",
                  await page_v4.inner_text("#poolRemain"))

            # 연간권 삭제 — 확인 창을 거쳐 삭제 (카드 안 삭제 버튼)
            await page_v4.click("#poolDetail")
            await page_v4.wait_for_selector("#annualDetailWrap:not([hidden])")
            await page_v4.wait_for_timeout(250)
            check("연간권 상세 삭제도 확인 창", await page_v4.is_visible("#annualDetailDelete"))
            await page_v4.click("#annualDetailDelete")
            await page_v4.wait_for_selector("#confirmWrap:not([hidden])")
            await page_v4.wait_for_timeout(250)
            ddesc = await page_v4.inner_text("#confirmDesc")
            check("연간권 삭제 확인 문구", "벤스의원 연간권" in ddesc and "남고" in ddesc, ddesc)
            await page_v4.click("#confirmCancel")
            await page_v4.wait_for_timeout(300)
            check("취소하면 연간권 그대로",
                  await page_v4.locator("#poolTabs [data-annual-tab]").count() == 2)
            await page_v4.click("#annualDetailClose")
            await page_v4.wait_for_timeout(250)

            # ─────────────────────────────────────────
            print("\n[15] v4 백업 — 연간권 포함")
            await page_v4.click("#moreBtn")
            await page_v4.wait_for_timeout(300)
            info = await page_v4.inner_text("#moreInfo")
            check("백업 정보에 연간권 2개", "연간권 2개" in info, info)
            v4_backup = None
            try:
                async with page_v4.expect_download(timeout=12000) as dl_v4:
                    await page_v4.click("#backupBtn")
                dl = await dl_v4.value
                v4_backup = os.path.join(FIX, "backup_v4.json")
                await dl.save_as(v4_backup)
                data = json.load(open(v4_backup, encoding="utf-8"))
                check("백업에 연간권 2개", len(data.get("annuals", [])) == 2, str(data.get("annuals"))[:120])
                ben_b = [a for a in data["annuals"] if a["id"] == "an-ben"][0]
                check("백업에 연간권 충전 내역", len(ben_b.get("topups", [])) == 1, str(ben_b)[:160])
                check("백업에 진료 3건", len(data.get("visits", [])) == 3, str(len(data.get("visits", []))))
                check("백업 후 시트 닫힘", await page_v4.is_hidden("#moreWrap"))
            except Exception as exc:
                check("v4 백업 내려받기", False, str(exc))

            # ─────────────────────────────────────────
            print("\n[15b] 충전 사용 내역 — 연간권·사용가능액 삭제")
            await page_v4.click('#poolTabs [data-annual-tab="an-miso"]')
            await page_v4.wait_for_timeout(250)
            await page_v4.click("#poolDelete")
            await page_v4.wait_for_selector("#confirmWrap:not([hidden])")
            await page_v4.wait_for_timeout(250)
            check("연간권 삭제 확인 창", "미소치과 연간권" in (await page_v4.inner_text("#confirmDesc")),
                  await page_v4.inner_text("#confirmDesc"))
            await page_v4.click("#confirmOk")
            await page_v4.wait_for_timeout(600)
            check("연간권 삭제 후 탭 1개",
                  await page_v4.locator("#poolTabs [data-annual-tab]").count() == 1,
                  str(await page_v4.locator("#poolTabs [data-annual-tab]").count()))
            check("연간권 기록은 남음", await page_v4.locator(".visit-item").count() == 3,
                  str(await page_v4.locator(".visit-item").count()))
            st_r = await state_of(page_v4)
            check("연간권 삭제 저장", len(st_r["annuals"]) == 1, str(len(st_r["annuals"])))
            check("삭제해도 사용가능액 그대로", (await page_v4.inner_text("#poolRemain")) == "1,000,000원",
                  await page_v4.inner_text("#poolRemain"))

            # ＋추가로 사용가능액 추가 후 삭제
            await page_v4.click("#poolTabs [data-pool-add]")
            await page_v4.wait_for_selector("#addTypeWrap:not([hidden])")
            await page_v4.click("#addTypePool")
            await page_v4.wait_for_selector("#poolWrap:not([hidden])")
            await page_v4.fill("#fPoolName", "임시 사용가능액")
            await page_v4.fill("#fPoolAmount", "50000")
            await page_v4.click("#poolSave")
            await page_v4.wait_for_timeout(600)
            check("사용가능액 추가됨",
                  await page_v4.locator("#poolTabs [data-pool]").count() == 2,
                  str(await page_v4.locator("#poolTabs [data-pool]").count()))
            check("새 사용가능액 잔액 5만", (await page_v4.inner_text("#poolRemain")) == "50,000원",
                  await page_v4.inner_text("#poolRemain"))
            await page_v4.click("#poolDelete")
            await page_v4.wait_for_selector("#confirmWrap:not([hidden])")
            await page_v4.wait_for_timeout(250)
            check("사용가능액 삭제 확인 문구",
                  "임시 사용가능액" in (await page_v4.inner_text("#confirmDesc")),
                  await page_v4.inner_text("#confirmDesc"))
            await page_v4.click("#confirmOk")
            await page_v4.wait_for_timeout(600)
            check("사용가능액 삭제 후 1개",
                  await page_v4.locator("#poolTabs [data-pool]").count() == 1,
                  str(await page_v4.locator("#poolTabs [data-pool]").count()))

            # ─────────────────────────────────────────
            print("\n[16] 전체 요약 접기·펼치기 (새로고침 유지)")
            check("요약 헤더 보임", await page_v4.is_visible("#summaryToggle"))
            check("요약 헤더 제목", "전체 요약" in (await page_v4.inner_text("#summaryToggle")))
            check("처음엔 펼쳐짐", await page_v4.is_visible("#summaryGrid"))
            check("펼침 상태 aria", await page_v4.get_attribute("#summaryToggle", "aria-expanded") == "true")
            check("펼쳤을 땐 칩 숨김", await page_v4.is_hidden("#summaryChip"))
            await page_v4.click("#summaryToggle")
            await page_v4.wait_for_timeout(300)
            check("헤더 누르면 접힘", await page_v4.is_hidden("#summaryGrid"))
            check("접힘 상태 aria", await page_v4.get_attribute("#summaryToggle", "aria-expanded") == "false")
            check("접히면 요약 칩", await page_v4.is_visible("#summaryChip"))
            chip_text = await page_v4.inner_text("#summaryChip")
            check("접힌 칩에 남은 금액", chip_text == "남은 사용가능액 1,000,000원", chip_text)
            check("접혀도 제목 보임", "전체 요약" in (await page_v4.inner_text("#summaryToggle")))
            saved_ui = await page_v4.evaluate("() => localStorage.getItem('hospitalnote.ui')")
            check("접힘 상태 저장", saved_ui is not None and '"summaryOpen":false' in saved_ui.replace(" ", ""),
                  str(saved_ui))
            await page_v4.reload(wait_until="networkidle")
            await page_v4.wait_for_function("document.documentElement.dataset.ready === '1'", timeout=15000)
            await page_v4.wait_for_timeout(400)
            check("새로고침해도 접힘", await page_v4.is_hidden("#summaryGrid"))
            check("새로고침 뒤 칩", await page_v4.is_visible("#summaryChip"))
            await page_v4.click("#summaryToggle")
            await page_v4.wait_for_timeout(300)
            check("한 번 더 누르면 펼침", await page_v4.is_visible("#summaryGrid"))
            check("펼치면 남은 금액 보임", (await page_v4.inner_text("#sumRemain")) == "1,000,000원",
                  await page_v4.inner_text("#sumRemain"))
            check("펼치면 칩 다시 숨김", await page_v4.is_hidden("#summaryChip"))

            # 충전 사용 내역 카드도 접기·새로고침 유지
            await page_v4.click("#poolToggle")
            await page_v4.wait_for_timeout(300)
            check("충전 카드 접힘", await page_v4.is_hidden("#poolContent"))
            pool_chip = await page_v4.inner_text("#poolChip")
            check("충전 카드 접힘 칩", pool_chip == "남은 금액 1,520,000원", pool_chip)
            saved_ui = await page_v4.evaluate("() => localStorage.getItem('hospitalnote.ui')")
            check("충전 카드 접힘 상태 저장", '"poolsOpen":false' in saved_ui.replace(" ", ""), str(saved_ui))
            await page_v4.reload(wait_until="networkidle")
            await page_v4.wait_for_function("document.documentElement.dataset.ready === '1'", timeout=15000)
            await page_v4.wait_for_timeout(400)
            check("새로고침해도 충전 카드 접힘", await page_v4.is_hidden("#poolContent"))
            check("새로고침 뒤 충전 카드 칩", await page_v4.is_visible("#poolChip"))
            check("요약은 펼침 유지", await page_v4.is_visible("#summaryGrid"))
            await page_v4.click("#poolToggle")
            await page_v4.wait_for_timeout(300)
            check("충전 카드 다시 펼침", await page_v4.is_visible("#poolContent"))
            check("펼치면 충전 칩 숨김", await page_v4.is_hidden("#poolChip"))

            # ─────────────────────────────────────────
            print("\n[17] 아이폰 화면 고정 — viewport · 입력 16px · touch-action")
            viewport = await page_v4.get_attribute("meta[name=viewport]", "content")
            check("viewport width=device-width", "width=device-width" in (viewport or ""), str(viewport))
            check("viewport initial-scale=1.0", "initial-scale=1.0" in (viewport or ""), str(viewport))
            check("viewport maximum-scale=1.0", "maximum-scale=1.0" in (viewport or ""), str(viewport))
            check("viewport user-scalable=no", "user-scalable=no" in (viewport or ""), str(viewport))
            check("viewport viewport-fit=cover", "viewport-fit=cover" in (viewport or ""), str(viewport))
            fields = await page_v4.evaluate("""() => Array.from(
                document.querySelectorAll('input, textarea, select')
            ).map((el) => ({ id: el.id || el.getAttribute('aria-label') || el.type,
                             fs: parseFloat(getComputedStyle(el).fontSize) }))""")
            check("입력 항목 15개 이상 검사", len(fields) >= 15, str(len(fields)))
            small = [f for f in fields if f["fs"] < 16]
            check("입력 최소 글자 크기 16px", not small, str(small))
            page_css = await page_v4.evaluate("""() => {
                const b = getComputedStyle(document.body);
                const h = getComputedStyle(document.documentElement);
                return {
                    bodyTouch: b.touchAction, htmlTouch: h.touchAction,
                    overflowX: b.overflowX, overscroll: b.overscrollBehaviorY,
                    htmlOverscroll: h.overscrollBehaviorY,
                    textAdjust: h.webkitTextSizeAdjust || h.textSizeAdjust,
                };
            }""")
            check("touch-action manipulation", page_css["htmlTouch"] == "manipulation"
                  and page_css["bodyTouch"] == "manipulation", str(page_css))
            check("overflow-x hidden", page_css["overflowX"] == "hidden", str(page_css))
            check("overscroll-behavior-y contain",
                  page_css["overscroll"] == "contain" and page_css["htmlOverscroll"] == "contain", str(page_css))
            check("text-size-adjust 100%", page_css["textAdjust"] in ("100%",), str(page_css))
            await ctx_v4.close()
            await browser.close()
            browser = await p.chromium.launch(args=LAUNCH_ARGS, env=BROWSER_ENV)

            # ─────────────────────────────────────────
            print("\n[18] 390 / 1280 레이아웃 · 스크린샷")
            ctx_r, page_r = await new_page(browser, storage=json.loads(raw_restored))
            await goto(page_r, port)
            await page_r.wait_for_timeout(400)
            v1r = {"id": v1r_id}
            try:
                await page_r.wait_for_selector("#toast", state="hidden", timeout=5000)
            except Exception:
                pass
            overflow = await page_r.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("390 목록 가로 넘침 0", overflow <= 1, f"{overflow}px")
            await page_r.screenshot(path=os.path.join(SHOTS, "01_home_390.png"))
            check("01_home_390.png", os.path.getsize(os.path.join(SHOTS, "01_home_390.png")) > 20000)

            await page_r.click("#addBtn")
            await page_r.wait_for_selector("#visitWrap:not([hidden])")
            await page_r.wait_for_timeout(300)
            overflow = await page_r.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("390 입력 시트 가로 넘침 0", overflow <= 1, f"{overflow}px")
            await page_r.screenshot(path=os.path.join(SHOTS, "02_add_modal_390.png"))
            check("02_add_modal_390.png", os.path.getsize(os.path.join(SHOTS, "02_add_modal_390.png")) > 20000)
            await page_r.click("#visitClose")
            await page_r.wait_for_timeout(250)

            await open_detail(page_r, v1r["id"])
            overflow = await page_r.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("390 상세 가로 넘침 0", overflow <= 1, f"{overflow}px")
            await page_r.screenshot(path=os.path.join(SHOTS, "03_detail_390.png"))
            check("03_detail_390.png", os.path.getsize(os.path.join(SHOTS, "03_detail_390.png")) > 20000)
            await page_r.click("#detailClose")
            await page_r.wait_for_timeout(200)

            # 1280
            raw = await page_r.evaluate("() => localStorage.getItem('hospitalnote.v1')")
            ctx_d, page_d = await new_page(browser, width=1280, height=900, storage=json.loads(raw))
            await goto(page_d, port)
            await page_d.wait_for_timeout(300)
            overflow = await page_d.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("1280 가로 넘침 0", overflow <= 1, f"{overflow}px")
            cols = await page_d.evaluate("""() => {
                const side = document.querySelector('.side').getBoundingClientRect();
                const main = document.querySelector('.main').getBoundingClientRect();
                return { sideRight: side.right, mainLeft: main.left, mainTop: main.top, sideTop: side.top };
            }""")
            check("1280 두 단 배치", cols["sideRight"] <= cols["mainLeft"] and cols["sideTop"] < 200, str(cols))
            await page_d.screenshot(path=os.path.join(SHOTS, "04_desktop_1280.png"))
            await page_d.click("#addBtn")
            await page_d.wait_for_selector("#visitWrap:not([hidden])")
            await page_d.wait_for_timeout(250)
            overflow = await page_d.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("1280 입력 시트 가로 넘침 0", overflow <= 1, f"{overflow}px")
            await page_d.click("#visitClose")

            # ─────────────────────────────────────────
            print("\n[19] 오프라인 실행")
            try:
                await page_r.evaluate("navigator.serviceWorker.ready.then(r => !!(r && r.active))")
                await page_r.wait_for_timeout(800)
                await ctx_r.set_offline(True)
                await page_r.reload(wait_until="domcontentloaded")
                await page_r.wait_for_function("document.documentElement.dataset.ready === '1'", timeout=12000)
                check("오프라인에서도 앱이 열림", True)
                check("오프라인에서도 기록 2건", await page_r.locator(".visit-item").count() == 2,
                      str(await page_r.locator(".visit-item").count()))
                check("오프라인에서도 요약", (await page_r.inner_text("#sumRemain")) == "1,670,000원")
            except Exception as exc:
                check("오프라인 실행", False, str(exc))
            finally:
                try:
                    await ctx_r.set_offline(False)
                except Exception:
                    pass
                await ctx_r.close()
            await ctx_d.close()

        # ─────────────────────────────────────────────
        print("\n[20] v3 상단 카드 — 남은 금액 3열 배치 (사용자 화면 금액)")
        v3_pool = {
            "id": "pool-v3", "name": "병원 사용가능액", "base": 1000000,
            "startDate": (TODAY - timedelta(days=90)).isoformat(),
            "topups": [{
                "id": "topup-v3", "amount": 1800000, "memo": "국민행복카드 충전",
                "date": (TODAY - timedelta(days=40)).isoformat(), "createdAt": 2,
            }],
            "createdAt": 1,
        }
        v3_visit = {
            "id": "visit-v3", "target": "me", "date": (TODAY - timedelta(days=3)).isoformat(),
            "time": "11:00", "hospital": "일산차병원", "item": "산부인과",
            "cost": 686400, "payMode": "pool", "poolId": "pool-v3", "reimb": "none",
            "nextDate": "", "nextTime": "", "photos": [], "memo": "",
            "createdAt": 3, "updatedAt": 3,
        }
        v3_storage = {"version": 1, "pools": [v3_pool], "visits": [v3_visit]}
        ctx_v, page_v = await new_page(browser, storage=v3_storage)
        await goto(page_v, port)
        await page_v.wait_for_timeout(300)
        check("v3 남은 금액 2,113,600원", (await page_v.inner_text("#poolRemain")) == "2,113,600원",
              await page_v.inner_text("#poolRemain"))
        check("v3 총 2,800,000원", (await page_v.inner_text("#poolTotal")) == "2,800,000원")
        check("v3 사용 686,400원", (await page_v.inner_text("#poolSpent")) == "686,400원")
        check("v3 큰 남은 금액 블록 없음",
              await page_v.locator(".pool-remain, .pool-remain-label").count() == 0)
        nums = await page_v.locator("#poolFigures .figure strong").all_inner_texts()
        check("v3 3열 숫자", nums == ["2,800,000원", "686,400원", "2,113,600원"], str(nums))
        v3lay = await page_v.evaluate("""() => {
            const figs = document.getElementById('poolFigures');
            const bar = document.getElementById('poolBarWrap').getBoundingClientRect();
            const card = document.getElementById('poolCard').getBoundingClientRect();
            const items = Array.from(figs.querySelectorAll('.figure')).map((f) => {
                const num = f.querySelector('strong');
                const nr = num.getBoundingClientRect();
                return {
                    top: nr.top, left: nr.left, right: nr.right, w: nr.width,
                    figW: f.getBoundingClientRect().width,
                    fs: parseFloat(getComputedStyle(num).fontSize),
                    scroll: num.scrollWidth, client: num.clientWidth,
                };
            });
            const labels = Array.from(figs.querySelectorAll('.figure span')).map(
                (s) => parseFloat(getComputedStyle(s).fontSize));
            return {
                figsTop: figs.getBoundingClientRect().top, barBottom: bar.bottom,
                figsScroll: figs.scrollWidth, figsClient: figs.clientWidth,
                cardRight: card.right, items, labels,
                pageOverflow: document.documentElement.scrollWidth - window.innerWidth,
            };
        }""")
        i3 = v3lay["items"]
        check("v3 막대 아래에 통계 3열", v3lay["barBottom"] <= v3lay["figsTop"] + 1)
        check("v3 3열 한 줄(같은 top)", max(x["top"] for x in i3) - min(x["top"] for x in i3) <= 1)
        check("v3 남은 금액 맨 오른쪽", i3[2]["left"] > i3[1]["left"] > i3[0]["left"]
              and abs(i3[2]["right"] - max(x["right"] for x in i3)) < 1)
        check("v3 숫자 글자 크기 모두 같음",
              len({round(x["fs"], 2) for x in i3}) == 1, str([x["fs"] for x in i3]))
        check("v3 라벨 글자 크기 모두 같음",
              len({round(f, 2) for f in v3lay["labels"]}) == 1, str(v3lay["labels"]))
        check("v3 남은 금액 줄바꿈 없음",
              all(x["scroll"] <= x["client"] + 1 and x["w"] <= x["figW"] + 1 for x in i3),
              str([(round(x["scroll"]), x["client"], round(x["figW"])) for x in i3]))
        check("v3 통계 행 카드 안에 들어감",
              v3lay["figsScroll"] <= v3lay["figsClient"] + 1
              and i3[2]["right"] <= v3lay["cardRight"] + 1)
        check("v3 390 가로 넘침 0", v3lay["pageOverflow"] <= 1, f"{v3lay['pageOverflow']}px")
        try:
            await page_v.wait_for_selector("#toast", state="hidden", timeout=4000)
        except Exception:
            pass
        await page_v.evaluate("() => window.scrollTo(0, 0)")
        await page_v.wait_for_timeout(250)
        shot_v3 = os.path.join(SHOTS, "07_v3_home_390.png")
        await page_v.screenshot(path=shot_v3)
        check("07_v3_home_390.png", os.path.getsize(shot_v3) > 20000)

        # 큰 금액에서도 세 열이 한 줄에 들어가는지
        big_storage = {
            "version": 1,
            "pools": [{
                "id": "pool-big", "name": "병원 사용가능액", "base": 12345600,
                "startDate": TODAY.isoformat(), "topups": [], "createdAt": 1,
            }],
            "visits": [],
        }
        ctx_b, page_b = await new_page(browser, storage=big_storage)
        await goto(page_b, port)
        await page_b.wait_for_timeout(250)
        check("큰 금액 12,345,600원", (await page_b.inner_text("#poolTotal")) == "12,345,600원",
              await page_b.inner_text("#poolTotal"))
        big = await page_b.evaluate("""() => {
            const figs = document.getElementById('poolFigures');
            const card = document.getElementById('poolCard').getBoundingClientRect();
            const items = Array.from(figs.querySelectorAll('.figure strong')).map((n) => {
                const r = n.getBoundingClientRect();
                return { top: r.top, right: r.right, w: r.width,
                         figW: n.parentElement.getBoundingClientRect().width,
                         scroll: n.scrollWidth, client: n.clientWidth };
            });
            return { items, figsScroll: figs.scrollWidth, figsClient: figs.clientWidth,
                     cardRight: card.right,
                     pageOverflow: document.documentElement.scrollWidth - window.innerWidth };
        }""")
        bi = big["items"]
        check("큰 금액도 한 줄", max(x["top"] for x in bi) - min(x["top"] for x in bi) <= 1)
        check("큰 금액 잘림 없음",
              all(x["scroll"] <= x["client"] + 1 and x["w"] <= x["figW"] + 1 for x in bi),
              str([(round(x["scroll"]), x["client"], round(x["figW"])) for x in bi]))
        check("큰 금액 카드 밖으로 안 넘침",
              big["figsScroll"] <= big["figsClient"] + 1
              and all(x["right"] <= big["cardRight"] + 1 for x in bi))
        check("큰 금액 390 가로 넘침 0", big["pageOverflow"] <= 1, f"{big['pageOverflow']}px")
        await ctx_b.close()

        # 1280 넓은 화면에서도 세 열 유지
        ctx_w, page_w = await new_page(browser, width=1280, height=900, storage=v3_storage)
        await goto(page_w, port)
        await page_w.wait_for_timeout(300)
        wide = await page_w.evaluate("""() => {
            const items = Array.from(document.querySelectorAll('#poolFigures .figure strong'))
                .map((n) => n.getBoundingClientRect());
            return { tops: items.map((r) => r.top), lefts: items.map((r) => r.left),
                     fs: Array.from(document.querySelectorAll('#poolFigures .figure strong'))
                         .map((n) => parseFloat(getComputedStyle(n).fontSize)),
                     pageOverflow: document.documentElement.scrollWidth - window.innerWidth };
        }""")
        check("1280에서도 3열 한 줄",
              len(wide["tops"]) == 3 and max(wide["tops"]) - min(wide["tops"]) <= 1
              and wide["lefts"][0] < wide["lefts"][1] < wide["lefts"][2], str(wide["tops"]))
        check("1280 숫자 크기도 같음", len({round(f, 2) for f in wide["fs"]}) == 1)
        check("1280 가로 넘침 0 (v3)", wide["pageOverflow"] <= 1, f"{wide['pageOverflow']}px")
        await ctx_w.close()
        await ctx_v.close()

        await browser.close()
    server_task.cancel()
    sock.close()

    # ─────────────────────────────────────────────
    print("\n[21] 외부 전송 · 콘솔 오류")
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
