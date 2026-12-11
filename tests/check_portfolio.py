from pathlib import Path
import json
from xml.etree import ElementTree as ET
root=Path(__file__).resolve().parents[1]
for lang,rel in [('en','index.mdx'),('ko','ko/index.mdx')]:
 s=(root/rel).read_text()
 for product in ('Link','Reach','Control','Grant'):
  assert 'DataRelay '+product in s,(rel,product)
  assert f'https://{product.lower()}.datarelay.run/' in s,(rel,product)
 path=root/f'images/portfolio/four-layers-{lang}.svg'
 ET.parse(path)
 assert all('DataRelay '+v in path.read_text() for v in ('Link','Reach','Control','Grant'))
 assert f'/images/portfolio/four-layers-{lang}.svg' in s
 assert s.count('<Card ')==s.count('</Card>')
 assert s.count('<CardGroup ')==s.count('</CardGroup>')
 assert 'prefers-reduced-motion' in path.read_text() and '<script' not in path.read_text()
for path in (root/'images/portfolio').glob('*.svg'): ET.parse(path)
cfg=json.loads((root/'docs.json').read_text())
assert [x.get('label') for x in cfg['navbar']['links'][:6]]==['DataRelay','Link','Reach','Control','Grant','Engineering']
print('PASS: bilingual four-layer portfolio, product links, SVG and family navigation')
