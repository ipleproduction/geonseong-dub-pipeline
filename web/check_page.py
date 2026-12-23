"""Open the page at PC and phone size, click a line, switch the audio, list errors. Usage: check_page.py <url or file URL>"""
import sys
from playwright.sync_api import sync_playwright
u=sys.argv[1]
with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome")
    for n,w,h in(("pc",1280,850),("mo",390,844)):
        g=b.new_page(viewport=dict(width=w,height=h)); er=[]; g.on("pageerror",lambda e:er.append(str(e))); g.on("response",lambda r:er.append((r.status,r.url)) if r.status>=400 else None)
        g.goto(u); g.wait_for_timeout(2500)
        g.locator(".ln").last.click(); g.wait_for_timeout(1500); g.click("#b-dub"); g.wait_for_timeout(2500)
        print(n,g.evaluate("[document.querySelectorAll('.ln').length,v.currentTime,v.duration,v.paused,v.currentSrc,document.documentElement.scrollWidth,document.querySelector('.ln.now .txt').textContent]"),er)
        g.locator(".pill").nth(1).click(); g.wait_for_timeout(400); g.screenshot(path=f"chk_{n}.png"); g.close()
    b.close()
