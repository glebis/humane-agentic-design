from pathlib import Path
import json,subprocess,html
base=Path(__file__).resolve().parent
root=base.parents[1]
refs=json.loads((base/'sources.json').read_text())
studies=[
('Selvedge / Poster','Edit one, judge many',
'Selvedge puts a single tile beside a larger repeat. Session Press puts the poster beside its controls. In both, the result gets more room than the input.',
'When a small edit repeats, keep the editable unit and at least two consequences visible together. Derive every instance from one value.',
'Change the section mark. Every chapter should follow. If chapters need exceptions, expose those overrides before applying a global edit.',
'mark',1.55,'Give the repeated mark enough space to judge its shape in a short contents list.'),
('Erasure','Preserve the gaps',
'The left page keeps each surviving word in its old place. The pink card on the right removes the gaps. The same selection can explain its origin and read as a finished piece.',
'When editing an excerpt, offer a source view that holds line breaks steady and a reading view that closes the gaps. Keep the order identical.',
'Toggle context and check that the surviving words stay in order. Never use visual masking for confidential material. The source remains in the document.',
'line',1.9,'Leave visible air between separate lines of masked text.'),
('Thump / Muybridge','Keep a common clock',
'Thump repeats distinct shapes along instrument rows. In the horse sequence, equal frames let the eye follow a changing pose. The important constant is the interval.',
'When comparing two runs, align equal units on one grid. Encode the series in shape as well as colour. Leave empty slots intact.',
'Shift the second recording by one beat. The first should stay put. Irregular samples need a real time axis before this comparison works.',
'cell',1.75,'Keep the beat marks distinct on the narrowest row.'),
('Groove Pizza / Mix / Sheet','Choose the geometry of time',
'Groove Pizza returns to the first beat after one turn. Mix uses unequal wedges for a finite meeting. Sheet lists starts on a straight edge. A circle can mean recurrence or share of a total.',
'Use angle for a fraction of a whole. Label the whole and show a straight schedule for exact starts. Derive both from the same durations.',
'Move minutes between discussion and making. Check that the total stays fixed and the second start follows. A dial alone is a poor lookup tool.',
'dial',8,'Leave a clear centre for the total without pushing the schedule off the stage.'),
('Rosette / Flower / Frog','Protect the centre',
'The rosette leaves the centre empty. The flower puts a face there. The frog has two separate cheeks beside its smile. Each offers a perimeter that can change independently.',
'When a reading must stay legible, reserve a fixed centre. Let a ring or paired marks carry the change. Use a single state value for both.',
'Adjust the recording level. The number should stay centred as both sides grow. For separate left and right channels, use independent meters.',
'core',4.5,'Protect a three-digit value from the surrounding marks.'),
('Pufferfish / Tide','Choose what moves',
'The fish has a nearly circular silhouette. In the seascape, the boundary between water and sky cuts across the frame. One suggests changing the object, the other changing a boundary inside a fixed frame.',
'For a rough quantity, scale the area of an isolated object. For comparisons against a limit, keep the container fixed and vary fill height. Always give the number.',
'Set storage to 25%. The circle should have half the full diameter and the tank one quarter of its height. Avoid area when small differences matter.',
'capacity',7,'Give both quantities the same full-scale bounding box.'),
('Dynamics','Show the next turn',
'Closely spaced bars rise, crest and fall. The printed IN and OUT labels identify the two phases. The outline shows what comes next before the cursor gets there.',
'For a known sequence, draw the whole path and mark the present position separately. Keep the next change legible at rest.',
'Scrub through a rehearsal. The cue switches at the peak while the contour stays fixed. Never present an uncertain forecast as a scheduled event.',
'plot',6,'Keep the crest visible above the shortest bars.')]
tokens={'study':{k:{'$type':'dimension','$value':{'value':v,'unit':'rem'},'$description':sources+' — '+why} for sources,_,_,_,_,k,v,why in studies}}
(base/'study.tokens.json').write_text(json.dumps(tokens,indent=2,ensure_ascii=False))
tool=root/'humane/skills/design-tokens/scripts/tokens'
subprocess.run(['python3',tool,'validate',base/'study.tokens.json'],check=True)
css=subprocess.check_output(['python3',tool,'export-css',base/'study.tokens.json'],text=True)
(base/'study.css').write_text(css)
esc=html.escape
nav=[]
blocks=[]
for i,(sources,title,obs,rule,test,k,v,why) in enumerate(studies,1):
 nav.append(f'<a href="#{k}">0{i} &nbsp; {title}</a>')
 figures=''
 for n in sources.split(' / '):
  r=refs[n][0]
  origin=f' · <a href="{esc(r["url"])}">Original ↗</a>' if r.get('url') else ''
  figures+=f'<figure><a href="{r["file"]}"><img alt="{n} reference" src="{r["file"]}"></a><figcaption>{n}{origin}</figcaption></figure>'
 snippet=(base/(k+'.html')).read_text()
 declaration=next(line.strip() for line in css.splitlines() if '--study-'+k+':' in line)
 code=f'<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{title}</title><style>\n:root {{ {declaration} }}\n'+(base/'common.css').read_text()+'</style>\n'+snippet
 assert f'--study-{k}: {v}rem;' in css and f'var(--study-{k})' in snippet
 (base/'examples').mkdir(exist_ok=True)
 (base/'examples'/(k+'.html')).write_text(code)
 blocks.append(f'''<section id="{k}"><small>0{i} / {sources.replace(' / ',' · ')}</small><h2>{title}</h2>
 <div class="columns"><div><div class="refs">{figures}</div><p>{obs}</p><p><strong>Rule</strong> {rule}</p></div>
 <div><iframe title="{title}" srcdoc="{esc(code)}"></iframe><p>{test}</p>
 <p><a href="examples/{k}.html">Open standalone example ↗</a></p><details><summary>Token &amp; runnable code</summary><p><code>--study-{k} · {v}rem</code> {why}</p><pre>{esc(code)}</pre></details></div></div><a href="#top">↑ Index</a></section>''')
(base/'index.html').write_text((base/'intro.html').read_text()+'<nav>'+''.join(nav)+'</nav>'+''.join(blocks)+'</main>')
