from playwright.sync_api import sync_playwright
from pathlib import Path
import json
base=Path(__file__).resolve().parent
for rows in json.loads((base/'sources.json').read_text()).values():
 for r in rows: assert (base/r['file']).is_file()
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome')
 p=b.new_page()
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto((base/'index.html').as_uri())
 assert p.evaluate('[...document.images].every(x=>x.naturalWidth>0)')
 assert len(p.frames)==8
 for w in [320,390,768,1280]:
  p.set_viewport_size(dict(width=w,height=850))
  p.evaluate('document.querySelectorAll("details").forEach(d=>d.open=true)')
  for frame in p.frames:
   size=frame.evaluate('[innerWidth,document.documentElement.scrollWidth,innerHeight,document.documentElement.scrollHeight]')
   if size[1]>size[0] or frame!=p.main_frame and size[3]>size[2]: print(w,frame.title(),size)
  mark,line,cell,dial,core,capacity,plot=p.frames[1:]
  mark.locator('select').select_option('§')
  assert mark.evaluate('getComputedStyle(document.querySelector("li"),"::before").content')=='"§"'
  line.locator('button').click()
  assert line.locator('article').inner_text()=='we listened until the room fell quiet.'
  line.locator('button').click()
  before=cell.locator('#second').inner_text()
  cell.locator('button').click()
  assert before!=cell.locator('#second').inner_text()
  for f,value,selector,expected in [(dial,35,'#start','10:35'),(core,100,'output','100'),(capacity,25,'output','25%'),(plot,9,'output','9 / 17 · Peak, then soften')]:
   f.locator('input').fill(str(value))
   assert f.locator(selector).inner_text()==expected
  assert abs(capacity.locator('#ball').bounding_box()['width']*2-capacity.locator('#tank').bounding_box()['width'])<1
  assert not errors,errors
  print(w,'interactions passed')
 b.close()
