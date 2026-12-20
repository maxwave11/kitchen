from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(args=['--enable-unsafe-swiftshader','--no-sandbox'])
 page=b.new_page(viewport={'width':1200,'height':760})
 page.on('pageerror',lambda e:print(str(e)[:280]))
 page.on('console',lambda m:print(m.text[:200]) if m.type=='error' else None)
 page.goto('http://127.0.0.1:8796/',wait_until='domcontentloaded')
 def shot(name):
  page.wait_for_function('document.querySelector("output").hidden',timeout=18000)
  page.wait_for_timeout(1750)
  page.screenshot(path=name+'.jpg',quality=91)
 shot('oak')
 for i in [1,2,3,0]:
  page.evaluate(f'pose({i})')
  shot('oak'+str(i))
 page.click('#a')
 shot('maxim')
 page.click('#b')
 page.select_option('select','night') if False else None
 page.wait_for_function('document.querySelector("output").hidden')
 page.select_option('select','night')
 shot('evening')
 b.close()
