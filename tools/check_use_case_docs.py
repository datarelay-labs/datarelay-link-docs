#!/usr/bin/env python3
"""Validate bilingual Data Relay Link v2.4 use-case navigation and links.

Run: python3 tools/check_use_case_docs.py
"""

from pathlib import Path
import re,json,sys
root=Path(__file__).resolve().parents[1]
nav=json.loads((root/'docs.json').read_text())
langs={z['language']:z for z in nav['navigation']['languages']}
assert set(langs)=={'en','ko'}
names=['index','remote-ssh','lan-relay','private-web','office-allowlist','fixed-tcp-database','ubuntu-updates','github-egress','ai-readonly','ai-full-access','ai-server-control','bulk-onboarding','configuration-bundle','backup-recovery']
pages=[*sorted((root/'use-cases').glob('*.mdx')),*sorted((root/'ko/use-cases').glob('*.mdx'))]
assert len(pages)==2*len(names), len(pages)
errors=[]
# The full MCP authorization scenario must exist in both languages and spell out
# all seven distinct capabilities, the separately authorized Server self-target,
# allowed calls, negative checks and revocation.
for prefix in ('', 'ko/'):
    full=(root/(prefix+'use-cases/ai-full-access.mdx')).read_text()
    for cap in ('host-info','process-read','file-read','file-write','file-upload','file-download','command-exec'):
        assert cap in full, ('Full MCP capability missing',prefix,cap)
    for item in ('server:self','DENY','unset ai-access','test ai-access','OAuth'):
        assert item in full, ('Full MCP procedure missing',prefix,item)

for lang in ['en','ko']:
    n=langs[lang]
    expected=[('ko/' if lang=='ko' else '')+'use-cases/'+name for name in names]
    groups=[g for g in n['groups'] if g['group'] in ['Practical Use Cases','실습: 활용 사례']]
    assert len(groups)==1 and groups[0]['pages']==expected,(lang,groups)
    for path in expected:
        assert (root/(path+'.mdx')).is_file(),path

all_nav=[]
for lang in langs.values():
    for group in lang['groups']:
        all_nav.extend(group['pages'])
for name in all_nav:
    if not (root/(name+'.mdx')).is_file() and not (root/(name+'.md')).is_file():
        errors.append('Navigation target missing: '+name)

linkrx=re.compile(r'\]\((/[^)#\s]+)(?:#[^)]+)?\)')
linkcount=0
for page in pages+[root/'index.mdx',root/'ko/index.mdx',root/'guides/internet-access.mdx',root/'ko/guides/internet-access.mdx']:
    t=page.read_text()
    if page in pages:
        if not t.startswith('---\n'): errors.append('Bad frontmatter start: '+str(page))
        fm=t.split('---\n',2)
        if len(fm)<3 or not re.search(r'^title: .+',fm[1],re.M) or not re.search(r'^description: .+',fm[1],re.M):
            errors.append('Bad frontmatter keys: '+str(page))
        if t.count('~~~')%2: errors.append('Odd code fence: '+str(page))
        if page.name!='index.mdx' and len(re.findall(r'^## (?:Step |[1-9]단계)',t,re.M))<4:
            errors.append('Insufficient stages: '+str(page))
    for link in linkrx.findall(t):
        linkcount+=1
        cand=root/link.lstrip('/')
        if cand.is_file() or (root/(link.lstrip('/')+'.mdx')).is_file() or (root/(link.lstrip('/')+'.md')).is_file():
            continue
        errors.append('Missing internal link '+str(page.relative_to(root))+' -> '+link)

# Parse documented MCP call examples; each line is one complete JSON object.
for page in root.rglob('*.mdx'):
    for block in re.findall(r'~~~json\n(.*?)~~~', page.read_text(), re.S):
        for line in block.strip().splitlines():
            try:
                example = json.loads(line)
                if not isinstance(example, dict):
                    errors.append('MCP example is not an object: '+str(page))
            except ValueError as exc:
                errors.append('Invalid MCP JSON example '+str(page)+': '+str(exc))

# Each operational scenario must include a specific first-use dependency sequence,
# not just generic install boilerplate.
for lang,first in (('en','**Scenario-specific first-use order:**'),('ko','**시나리오별 최초 사용 순서:**')):
    pref='' if lang=='en' else 'ko/'
    for name in names:
        if name in ('index','ai-full-access'): continue
        if first not in (root/(pref+'use-cases/'+name+'.mdx')).read_text():
            errors.append('Missing scenario-specific setup: '+pref+name)

# Agent deployment is outbound-only. Do not make Server-side NAT/firewall setup
# a required step inside the Agent Remote Access scenario workflow.
for prefix in ('', 'ko/'):
    path = root/(prefix+'use-cases/remote-ssh.mdx')
    txt = path.read_text()
    first_order = next(line for line in txt.splitlines()
                       if line.startswith('**Scenario-specific first-use order:**')
                       or line.startswith('**시나리오별 최초 사용 순서:**'))
    if any(route in first_order for route in ('/deployment/firewall-nat', '/deployment/modes')):
        errors.append('Remote SSH first-use order wrongly requires firewall/NAT: '+str(path))
    if 'Agent→Server' not in first_order:
        errors.append('Remote SSH missing outbound Agent direction: '+str(path))
    if ('No inbound' if not prefix else '인바운드') not in first_order:
        errors.append('Remote SSH missing Agent inbound/NAT distinction: '+str(path))
    for case in ('remote-ssh','office-allowlist','private-web','lan-relay','fixed-tcp-database'):
        page = root/(prefix+'use-cases/'+case+'.mdx')
        first_step = next(line for line in page.read_text().splitlines() if line.startswith('1. '))
        if any(route in first_step for route in ('/deployment/firewall-nat', '/deployment/modes')):
            errors.append('Agent use case wrongly requires firewall/NAT setup: '+str(page))

# Published product instructions must not depend on engineering rollout details.
for page in root.rglob('*.mdx'):
    text = page.read_text()
    for forbidden in ('operator-native-mcp-', '/path/to/verified-source', '--exec-user', '--allowed-root', 'PR #224', '개발 대상', 'development target'):
        if forbidden in text:
            errors.append('Engineering rollout detail in product manual '+str(page)+': '+forbidden)
    commit_refs = set(re.findall(r'\b[0-9a-f]{40}\b', text))
    if commit_refs:
        # Only the bilingual installer may publish an immutable source ref.
        # The pinned commands and public release tag must name the same candidate.
        rel = page.relative_to(root).as_posix()
        source_pins = re.findall(r'^\s*SOURCE_SHA="([0-9a-f]{40})"\s*$', text, re.M)
        allowed = (
            rel in {'getting-started/server-installation.mdx', 'ko/getting-started/server-installation.mdx'}
            and len(source_pins) == 2
            and len(commit_refs) == 1
            and set(source_pins) == commit_refs
            and re.search(r'https://github\.com/datarelay-labs/datarelay-link/releases/tag/public-preview-\d+\.\d+\.\d+-' + source_pins[0][:8] + r'\)', text)
        )
        if not allowed:
            errors.append('Unqualified commit SHA in product manual '+str(page))

# Policy regression: the three planes have different no-policy/disable semantics.
for lang in ['guides/internet-access.mdx','ko/guides/internet-access.mdx']:
    s=(root/lang).read_text()
    if 'WHITELIST' not in s or 'DENY ALL' not in s or 'BLACKLIST / WHITELIST and Enforcement' in s:
        errors.append('Misleading internet-access policy in '+lang)
for lang in ['index.mdx','ko/index.mdx']:
    s=(root/lang).read_text()
    if '/use-cases/index' not in s: errors.append('Homepage lacks scenarios '+lang)
for p in [str(x.relative_to(root)) for x in root.rglob('*.mdx')]:
    if 'show version' in (root/p).read_text():errors.append('Deprecated show version '+p)
for p in pages:
    txt=p.read_text()
    if any(x in txt for x in ['sudo frpctl','sudo frp-create-client','set egress-profile','allow all traffic']):
        errors.append('Legacy command found '+str(p))
    if 'v2.4.0 stable' in txt or 'v2.4.0 is stable' in txt:
        errors.append('Unqualified stable claim '+str(p))
# Verify that nested policy mutations are only enabled with whitelist.
for p in pages:
    t=p.read_text()
    for m in re.findall(r'(?m)^(?:set )?(?:internet-access|ai-access) .+mode (\w+)',t):
        if m!='whitelist':errors.append('Non-WHITELIST policy '+str(p)+':'+m)


# Authoritative landing/concept/security/lifecycle pages must agree with each plane.
for prefix in ('', 'ko/'):
    for name in ('getting-started/concepts', 'reference/architecture', 'operations/lifecycle', 'security/overview'):
        page = root/(prefix+name+'.mdx')
        text = page.read_text()
        expected = {
            'Remote Access': ('BLACKLIST', 'ALLOW ALL'),
            'Internet Access': ('WHITELIST', 'DENY ALL'),
            'AI Access': ('WHITELIST', 'DENY ALL'),
        }
        for plane, required in expected.items():
            rows = [line for line in text.splitlines() if line.startswith('| '+plane+' |')]
            if len(rows) != 1 or not all(value in rows[0] for value in required):
                errors.append('Inconsistent policy matrix '+str(page)+' '+plane)
        if 'same BLACKLIST/WHITELIST' in text or 'makes policy enforcement effectively ALLOW ALL' in text:
            errors.append('Legacy shared-policy semantics '+str(page))

# Real CLI capture image coverage: no fabricated Web UI and no broken media assets.
import struct
image_dir=root/'images/cli-captures'
provenance=json.loads((image_dir/'provenance.json').read_text())
evidence=provenance['items']
image_ids={v['image'] for v in evidence}
png_files={p.name for p in image_dir.glob('*.png')}
if image_ids!=png_files:
    errors.append('Provenance/PNG inventory mismatch: '+str(sorted(image_ids^png_files)))
for item in evidence:
    name=item['image']
    if item.get('source_kind') not in ('pty','json','stdout'):
        errors.append('Not an actual CLI evidence type: '+name)
    if not item.get('source_head') or not item.get('input_sha256'):
        errors.append('Missing source provenance: '+name)
    raw=(image_dir/name).read_bytes()
    if raw[:8]!=b'\x89PNG\r\n\x1a\n':
        errors.append('Not PNG: '+name)
    else:
        w,h=struct.unpack('>II',raw[16:24])
        if w<900 or h<380:errors.append('Screenshot too small: '+name)
language_image_sets={}
for english in sorted((root/'use-cases').glob('*.mdx')):
    name=english.name
    for page in [english,root/'ko/use-cases'/name]:
        txt=page.read_text()
        refs=re.findall(r'!\[[^\]]+\]\(/images/cli-captures/([a-z0-9-]+\.png)\)',txt)
        language_image_sets[str(page.relative_to(root))]=refs
        if name != 'ai-server-control.mdx' and len(refs)<2:
            errors.append('Insufficient real CLI screenshots for '+str(page))
        if len(refs)!=len(re.findall(r'(?m)^\*(?:그림|Figure) \d+\.',txt)):
            errors.append('Missing per-image captions '+str(page))
        for ref in refs:
            if ref not in image_ids: errors.append('Image without provenance: '+ref)
    en=language_image_sets['use-cases/'+name]
    ko=language_image_sets['ko/use-cases/'+name]
    if en!=ko:errors.append('Image parity mismatch: '+name)


if errors:
    print('FAILED VALIDATION:',len(errors))
    print('\n'.join(errors[:80]));sys.exit(2)
print('PASS',len(all_nav),'navigation page targets')
print('PASS',len(pages),'bilingual scenarios; 14 pages per language (13 workflows + landing)')
print('PASS',linkcount,'internal markdown links from scenario + modified landing and policy pages')
print('PASS','MDX frontmatter, code fences, >=4 stages, CLI version surface and fail-closed policy semantics')
print('PASS',len(image_ids),'provenance-linked real CLI PNGs and',sum(len(v) for v in language_image_sets.values()),'captioned references with English/Korean parity')
