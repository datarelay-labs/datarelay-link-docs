from pathlib import Path
import re, json
from xml.etree import ElementTree as ET
root=Path(__file__).resolve().parents[1]
for language,rel in [('en','index.mdx'),('ko','ko/index.mdx')]:
 s=(root/rel).read_text()
 assert s.count('className="dr-preview"')==s.count('<Tab title=')
 assert '<Tabs>' in s and s.count('<Tab title=')==s.count('</Tab>')>=3
 assert s.count('<Step title=')==s.count('</Step>')==3
 assert s.count('<Card ')==s.count('</Card>')
 assert s.count('<CardGroup ')==s.count('</CardGroup>')
 assert s.count('~~~')%2==0 and s.count('```')%2==0
 for src in re.findall(r'src="(/images/showcase/[^"]+)"',s):
  p=root/src.lstrip('/'); ET.parse(p)
  svg=p.read_text()
  assert 'prefers-reduced-motion' in svg and 'linear 3' in svg
  assert '<script' not in svg and '<foreignObject' not in svg
 assert f'/images/showcase/workflow-{language}.svg' in s
 for match in re.findall(r'href="(/[^"]+)"|\]\((/[^)]+)\)',s):
  route=next(x for x in match if x).split('#')[0].strip('/')
  assert (root/(route+'.mdx')).exists(),(rel,route)
assert 'prefers-reduced-motion' in (root/'showcase.css').read_text()
assert json.loads((root/'docs.json').read_text())['navigation']
print('PASS: bilingual showcase, tabs, steps, local links, SVG assets and reduced-motion fallback')
