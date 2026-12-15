"""Brauzer sinovi: Mini App va admin panel haqiqiy API va PostgreSQL bilan (Chromium, telefon o'lchami).

FastAPI o'rniga sinov uchun standart HTTP server ishlatiladi. Ishga tushirish: python -m tests.test_ui
"""
import asyncio
import json
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from playwright.sync_api import sync_playwright

from backend import api
from backend.jsonutil import dumps
from services.security import RateLimiter
from tests import fakes

ROOT = Path(__file__).resolve().parent.parent
SHOTS = Path(sys.argv[1] if len(sys.argv) > 1 else "screenshots")
database = fakes.fresh_database("gamebot_ui")
telegram = fakes.FakeTelegram()
ctx = api.Context(database, fakes.settings(), telegram, RateLimiter(100000, 60))


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def translate_path(self, path):
        parts = urlsplit(path).path.lstrip("/").split("/")
        base = {"app": ROOT / "miniapp", "admin": ROOT / "admin", "games": ROOT / "games" / "engines"}[parts[0]]
        rest = "/".join(parts[1:]) or "index.html"
        return str(base / rest)

    def handle_api(self):
        url = urlsplit(self.path)
        size = int(self.headers.get("content-length") or 0)
        body = json.loads(self.rfile.read(size)) if size else {}

        async def run():
            result = await api.dispatch(ctx, self.command, url.path,
                                        {k.lower(): v for k, v in self.headers.items()}, body,
                                        dict(parse_qsl(url.query)))
            await asyncio.gather(*ctx.tasks, return_exceptions=True)
            return result

        status, result = asyncio.run(run())
        data = dumps(result).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        return self.handle_api() if self.path.startswith("/api/") else super().do_GET()

    do_POST = do_DELETE = handle_api


def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()

        def page_for(user_id):
            page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True)
            stub = ("window.Telegram={WebApp:{initData:%s,ready(){},expand(){},isVersionAtLeast(){return false},"
                    "openTelegramLink(){}}};" % json.dumps(fakes.init_data(user_id, "Ismoil")))
            page.route("https://telegram.org/**", lambda route: route.fulfill(body=stub, content_type="text/javascript"))
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: m.type == "error" and errors.append(m.text))
            page.on("dialog", lambda d: d.accept())
            return page

        page = page_for(77)
        page.goto(base + "/app/")
        page.wait_for_selector("[data-lang=uz]")
        page.screenshot(path=SHOTS / "lang.png")
        page.click("[data-lang=uz]")
        page.wait_for_selector(".tile")
        assert page.locator(".tile").count() == 14
        page.screenshot(path=SHOTS / "home.png")

        for index in range(14):
            page.click("nav button[data-t=games]")
            page.wait_for_selector(".tile")
            page.locator(".tile").nth(index).click()
            page.wait_for_selector("#gCanvas")
            page.click("#gStart")
            page.wait_for_function("document.querySelector('#gResult').textContent.includes('ketmoqda')")
            box = page.locator("#gCanvas").bounding_box()
            for i in range(6):
                page.mouse.click(box["x"] + box["width"] * (0.2 + 0.1 * i), box["y"] + box["height"] * 0.4)
                page.keyboard.press(["ArrowLeft", "ArrowDown", "ArrowRight", " "][i % 4])
                page.wait_for_timeout(150)
            page.screenshot(path=SHOTS / f"g{index}.png")
            if page.locator("#gEnd").is_enabled():
                page.click("#gEnd")
            page.wait_for_selector("#gResult >> text=Balans", timeout=15000)
            page.click("#gBack")
        print("OK brauzerda 14 ta o'yin ochildi, o'ynaldi va server natijani qabul qildi")

        async def give():
            async with database.tx() as db:
                from services import wallet
                await wallet.change_balance(db, 77, 3_000_000, "admin", "ui-seed-key", "Sinov")
        worker = threading.Thread(target=lambda: asyncio.run(give()))
        worker.start()
        worker.join()

        page.click("nav button[data-t=shop]")
        page.wait_for_selector("#uname")
        page.fill("#uname", "@ismoil_test")
        page.locator("[data-buy=stars]").first.click()
        page.wait_for_selector(".badge.pending")
        page.screenshot(path=SHOTS / "shop.png")
        for tab, marker in (("top", "text=TOP 100"), ("profile", "text=Achkolar tarixi"), ("home", "#redeem")):
            page.click(f"nav button[data-t={tab}]")
            page.wait_for_selector(marker, timeout=8000)
            page.wait_for_timeout(400)
            page.screenshot(path=SHOTS / f"{tab}.png")
        assert page.evaluate("document.documentElement.scrollWidth") <= 390
        print("OK do'kon buyurtmasi, reyting, profil, gorizontal surilishsiz")

        def run_async(factory):
            thread = threading.Thread(target=lambda: asyncio.run(factory()))
            thread.start()
            thread.join()

        async def payment():
            async with database.tx() as db:
                await db.all("UPDATE settings SET value = '8600123456789012' WHERE key = 'card_number'")
                await db.all("UPDATE settings SET value = 'Sinov Egasi' WHERE key = 'card_holder'")
        run_async(payment)

        def open_sub(name, marker):
            page.click("nav button[data-t=profile]")
            page.wait_for_selector(".menu")
            page.click(f".menu [data-go={name}]")
            page.wait_for_selector(marker)
            page.wait_for_timeout(350)
            assert page.evaluate("document.documentElement.scrollWidth") <= 390, name
            page.screenshot(path=SHOTS / f"{name}.png")

        open_sub("referral", ".hero.ref")
        open_sub("guide", ".guide")
        open_sub("support", "#msg")
        page.fill("#msg", "Salom, savolim bor")
        page.click("#sendMsg")
        page.wait_for_selector(".msg.mine")
        open_sub("buy", "[data-pack]")
        assert page.locator("[data-pack]").count() == 7
        page.locator("[data-pack='25000']").click()
        page.wait_for_selector(".cardno")
        page.screenshot(path=SHOTS / "pay.png")
        run_async(lambda: api.actions.submit_receipt(ctx, 77, "file-ui", "uid-ui"))
        page.click("nav button[data-t=home]")
        page.click("[data-go=rewards]")
        page.wait_for_selector("#bonus")
        page.click("#bonus")
        page.wait_for_selector("#bonus[disabled]")
        page.wait_for_timeout(500)
        page.screenshot(path=SHOTS / "rewards.png")
        assert page.evaluate("document.documentElement.scrollWidth") <= 390
        open_sub("settings", ".swatch")
        for kind in ("stars", "bubbles", "snow", "off", "aurora"):
            page.click(f"[data-fx={kind}]")
            page.wait_for_selector(f"[data-fx={kind}].on")
            page.wait_for_timeout(600)
            page.screenshot(path=SHOTS / f"fx-{kind}.png")
        print("OK bonus olindi, 5 xil fon effekti")
        for theme in ("ocean", "violet", "sunset", "rose", "gold", "emerald"):
            page.click(f"[data-theme-pick={theme}]")
            page.wait_for_function(f"document.documentElement.dataset.theme === '{theme}'")
            page.wait_for_timeout(200)
            if theme in ("violet", "gold"):
                page.click("nav button[data-t=home]")
                page.wait_for_selector("#redeem")
                page.wait_for_timeout(350)
                page.screenshot(path=SHOTS / f"home-{theme}.png")
                open_sub("settings", ".swatch")
        for lang, marker in (("ru", "text=Язык"), ("en", "text=Language")):
            page.click(f"[data-lang={lang}]")
            page.wait_for_function(f"document.documentElement.lang === '{lang}'")
            page.wait_for_selector(marker)
            for tab, sel in (("home", "#redeem"), ("shop", "#uname"), ("top", ".seg"), ("profile", ".menu")):
                page.click(f"nav button[data-t={tab}]")
                page.wait_for_selector(sel)
                page.wait_for_timeout(350)
                assert page.evaluate("document.documentElement.scrollWidth") <= 390, (lang, tab)
                page.screenshot(path=SHOTS / f"{tab}-{lang}.png")
            page.click("nav button[data-t=games]")
            page.wait_for_selector(".tile")
            page.locator(".tile").first.click()
            page.wait_for_selector("#gCanvas")
            page.screenshot(path=SHOTS / f"game-{lang}.png")
            page.click("#gBack")
            open_sub("settings", ".swatch")
        print("OK referal, qo'llanma, support, achko xaridi, 6 ta rang, ru/en tillari")

        admin = page_for(fakes.SUPER)
        admin.goto(base + "/admin/")
        admin.wait_for_selector(".stats")
        admin.screenshot(path=SHOTS / "admin.png")
        for tab in ("users", "orders", "topups", "support", "payment", "cast", "promo", "channels", "games", "admins",
                    "logs", "backup"):
            admin.click(f"#tabs button[data-t={tab}]")
            admin.wait_for_selector("#view .card, #view .chips")
            admin.wait_for_timeout(300)
        admin.click("#tabs button[data-t=topups]")
        admin.click("[data-ok]")
        admin.wait_for_selector("text=Bo'sh.")
        admin.click("#tabs button[data-t=support]")
        admin.click("[data-c='77']")
        admin.fill("#answer", "Javob")
        admin.click("#reply")
        admin.wait_for_selector(".msg.mine")
        admin.screenshot(path=SHOTS / "admin-support.png")
        admin.click("#tabs button[data-t=payment]")
        admin.wait_for_selector("#packs")
        admin.click("#saveP")
        admin.wait_for_selector("text=Saqlandi")
        admin.click("#tabs button[data-t=orders]")
        admin.click("[data-to=done]")
        admin.wait_for_selector("text=Bo'sh.")
        admin.click("#tabs button[data-t=promo]")
        admin.fill("#code", "UITEST")
        admin.fill("#reward", "100")
        admin.fill("#max", "5")
        admin.click("#save")
        admin.wait_for_selector("text=0/5")
        admin.click("#tabs button[data-t=users]")
        admin.fill("#q", "77")
        admin.click("#find")
        admin.click("[data-u='77']")
        admin.fill("#amt", "50")
        admin.click("[data-sign='1']")
        admin.wait_for_selector("text=Bajarildi")
        print("OK admin panelning barcha bo'limlari, buyurtma, promokod, achko qo'shish")
        browser.close()
    server.shutdown()
    assert not errors, errors
    print("OK brauzer konsolida xato yo'q")


main()
