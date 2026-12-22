"""Check the built HTML in local Chromium. The native error cases use a synthetic transport."""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "dist/Mugi.html"
CACHE = ROOT / ".local/web-check"
SIZES = [(1120, 740), (435, 365), (405, 329), (390, 844), (1366, 768), (650, 540), (600, 827)]
BOXES = """selectors => {
  const boxes=selectors.flatMap(s=>[...document.querySelectorAll(s)])
    .filter(e=>e.getClientRects().length)
    .map(e=>[e.id||e.textContent.trim(), e.getBoundingClientRect()])
  for(const [i,[a,x]] of boxes.entries()){
    if(x.left<-.1||x.right>innerWidth+.1||x.top<-.1||x.bottom>innerHeight+.1)return a+' clipped'
    for(const [b,y] of boxes.slice(i+1)){
      if(x.left<y.right-1&&x.right>y.left+1&&x.top<y.bottom-1&&x.bottom>y.top+1)return a+' overlaps '+b
    }
  }
  return ''
}"""
MOCK = """()=>{
 const sample=document.createElement('canvas').toDataURL('image/jpeg')
 const pet={game:null,vision:true,focus:0,pose:'idle',event:0,gaze:[.5,.5],age:1,bond:0,history:[],brightness:5,color:true}
 const mcu={pixels:'5'.repeat(104),online:true,leds:[0,0],pose:'idle',acknowledgements:1,errors:0}
 window.normal={connected:true,pet,mcu,vision:{state:'live',gain:1,direct:false,fps:5},relay:'open'}
 window.current=window.normal
 window.pywebview={api:{state:async()=>window.current,preview:async()=>sample,
 command:async()=>({error:'测试拒绝'}),compact:async()=>{}}}
 window.dispatchEvent(new Event('pywebviewready'))
}"""


def check():
    CACHE.mkdir(parents=True, exist_ok=True)
    errors = []
    native = PAGE.read_text(encoding="utf8").replace(
        '<body data-mode="demo"', '<body data-mode="native"', 1
    )
    with sync_playwright() as play:
        browser = play.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page()
        page.set_default_timeout(4400)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "request",
            lambda r: errors.append(r.url[:85]) if r.url.startswith(("https:", "http:")) else None,
        )
        page.goto(PAGE.as_uri())
        page.evaluate("document.fonts.ready")
        page.wait_for_selector('body[data-pose="idle"]')
        assert page.locator("#cameraText").inner_text() == "离线预览"
        assert page.locator("#compact").is_hidden()

        def boxes(*selectors):
            failing = page.evaluate(BOXES, list(selectors))
            if failing:
                page.screenshot(path=CACHE / "overlap.png")
            assert not failing, (page.viewport_size, failing)

        def click(selector):
            page.locator(selector).click()

        def pose(expected):
            page.wait_for_selector(f'body[data-pose="{expected}"]')

        for w, h in SIZES:
            page.set_viewport_size({"width": w, "height": h})
            page.mouse.move(1, 1)
            page.wait_for_timeout(140)
            boxes("header button", "nav button", "#speech", "#matrix")
            for key in ("guide", "timerPanel", "boardPanel", "cameraPanel", "album"):
                click(f'button[data-dialog="{key}"]:visible:not(#matrix)')
                boxes("#panel")
                assert page.locator("#panel").evaluate("e=>e.scrollWidth<=e.clientWidth+1"), (
                    w,
                    h,
                    key,
                )
                click("#close")
                page.wait_for_selector("#panel", state="hidden")
            page.keyboard.press("4")
            pose("stars")
            boxes("header button", "#round", "#matrix", "#playTip", "#target")
            click("#target")
            assert page.locator("#caught").inner_text() == "1"
            assert page.locator("#playTip").is_hidden()
            page.keyboard.press("Escape")
            pose("idle")
            assert not errors, errors
        page.set_viewport_size({"width": 1120, "height": 740})
        click("#settings")
        page.locator("#sceneChoice").select_option("day")
        click("#color")
        assert page.locator("#color").get_attribute("aria-checked") == "false"
        click("#close")
        for scene in ("dusk", "night", "day"):
            click("#scene")
            assert page.locator("body").get_attribute("data-scene") == scene
        for key in ("wave", "curl", "proud", "chase", "hop", "fish", "bubble", "love"):
            click('nav button[data-dialog="guide"]')
            click(f'#moves [data-act="{key}"]')
            pose(key)
        click("#sound")
        page.wait_for_selector('#sound[aria-pressed="true"]')
        click("#sound")
        page.wait_for_selector('#sound[aria-pressed="false"]')
        # Install the clock before the page starts to keep performance.now monotonic.
        page.close()
        page = browser.new_page(viewport={"width": 1120, "height": 740})
        page.set_default_timeout(4400)
        page.on("pageerror", lambda e: errors.append(e.stack or str(e)))
        page.clock.install()
        page.goto(PAGE.as_uri())
        page.wait_for_selector("body[data-pose=idle]")
        page.keyboard.press("5")
        click('[data-time="60"]')
        pose("focus")
        assert page.locator('nav [data-act="game"]').is_hidden()
        click("#timeLeft")
        click('[data-act="cancel"]')
        pose("idle")
        page.keyboard.press("5")
        click('[data-time="10"]')
        pose("focus")
        page.clock.fast_forward(10400)
        pose("party")
        page.keyboard.press("4")
        pose("stars")
        for _ in range(3):
            click("#target")
        page.clock.fast_forward(30600)
        pose("party")
        assert "3 颗" in page.locator("#speech").inner_text()
        click("#profile")
        assert page.locator("#recordStars").inner_text() == "3 颗"
        assert page.locator("#totalTime").inner_text() == "0 次 · 0 分钟"
        page.close()
        page = browser.new_page(viewport={"width": 435, "height": 365})
        page.set_default_timeout(4000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_content(native)
        pose("offline")
        assert page.locator('nav [data-act="pet"]').is_disabled()
        page.evaluate(MOCK)
        pose("idle")
        click("#camera")
        click("#showFeed")
        page.wait_for_selector("#feed")
        assert page.locator("#aim").is_visible()
        page.evaluate("window.current={connected:false}")
        pose("offline")
        assert page.locator("#feed").get_attribute("src") is None
        assert page.locator("#pixels").get_attribute("data-grid") == ""
        assert page.locator("#viewer").is_hidden()
        page.evaluate("window.current={...normal,mcu:{online:false}}")
        page.wait_for_function("document.querySelector('#cameraText').textContent==='点阵离线'")
        assert page.locator("#showFeed").is_hidden()
        click("#close")
        assert page.locator("#cat").is_disabled()
        page.evaluate("window.current=normal")
        pose("idle")
        click("#cat")
        page.wait_for_selector("#toast")
        assert page.locator("#toast").inner_text() == "测试拒绝"
        pose("idle")
        page.wait_for_selector("#toast", state="hidden")
        page.evaluate(
            "normal.pet.game={score:0,ticket:1,target:[6,1],cursor:[6,2],left:30};normal.pet.pose='stars';void 0"
        )
        pose("stars")
        boxes("header button", "#round", "#matrix", "#playTip", "#target")
        assert page.locator("#pawCursor").is_visible()
        assert page.locator("#best").inner_text() == "0"
        page.screenshot(path=CACHE / "small-play.png")
        page.evaluate("normal.pet.game.cursor=null")
        page.wait_for_selector("#pawCursor", state="hidden")
        browser.close()
    assert not errors, errors
    print(
        json.dumps(
            dict(
                viewports=SIZES,
                motions=8,
                timer=True,
                stars=True,
                offline_isolation=True,
                simulated_disconnect=True,
                browser_errors=errors,
            )
        )
    )


if __name__ == "__main__":
    check()
