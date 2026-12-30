"""Compare clean builds of the deployed commit and the candidate; never publish from PRs."""
from pathlib import Path
import os, re, json, hashlib, subprocess, tempfile, shutil
from risk import scan, tree, read, RASTER, HTML, TRACK, CODE, git
from publish_guard import compare
here=Path(__file__).resolve().parent
cfg=json.loads((here/'publication.json').read_text())
base=os.environ['BASE_SHA']
head=git('rev-parse','HEAD').decode().strip()
assert re.fullmatch('[0-9a-f]{40}',base) and int(base,16)
before,after=tree(base),tree(head)
delta=sorted(p for p in before.keys()|after.keys() if before.get(p)!=after.get(p))
for p in ['.github/workflows/pages.yml','.mina/publication.json']:
    if p in before:assert before[p]==after.get(p), 'Review changes in the publication contract separately: '+p
for p in cfg['required_repo_files']:assert p in after,p
assert not (before.keys()-after.keys()),'Removed source, archive or QA file'
for p in delta:
    assert after[p][0] in ('100644','100755'),p
def build(work,ref):
    env=dict(os.environ,BASE_URL=cfg['site_url'],GITHUB_SHA=ref)
    for command in cfg['build_commands']:
        subprocess.run(command,cwd=work,env=env,check=True,timeout=300)
    out=work/cfg['public_root']
    assert (out/'index.html').is_file() and (out/'sitemap.xml').is_file()
    return out
def manifest(root):
    entries={}
    for p in root.rglob('*'):
        assert not p.is_symlink()
        if p.is_file():entries[p.relative_to(root).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    return entries
def verify_base_ogp(expected):
    """The exact previous Pages deployment must still serve every generated OGP byte."""
    import concurrent.futures as cf
    import time
    from urllib.request import Request, urlopen
    from urllib.parse import quote
    paths = {p: h for p, h in expected.items() if p.startswith('ogp/') and p.endswith('.png')}
    if not paths:
        raise ValueError('No generated OGP images in the base manifest')
    def match(p):
        url = cfg['site_url'] + quote(p)
        try:
            with urlopen(Request(url, headers={'Cache-Control': 'no-cache',
                         'User-Agent': 'MINA-publication-check/2'}), timeout=15) as response:
                return (response.status == 200 and response.url == url and
                        hashlib.sha256(response.read()).hexdigest() == paths[p])
        except (OSError, ValueError):
            return False
    pending = set(paths)
    with cf.ThreadPoolExecutor(max_workers=4) as pool:
        for delay in (0, 3, 10):
            if delay: time.sleep(delay)
            queued = sorted(pending)
            for p, ok in zip(queued, pool.map(match, queued)):
                if ok: pending.remove(p)
            if not pending: break
    print(f'Previous production OGP bytes: {len(paths)-len(pending)}/{len(paths)}', flush=True)
    if pending:
        raise ValueError('Previous production OGP mismatch: ' + str(sorted(pending)[:20]))

def equal(a,b):
    if a!=b:raise ValueError('Build drift: '+str(sorted(k for k in a.keys()|b.keys() if a.get(k)!=b.get(k))[:10]))
def snapshot(target,src):
    for p in target.iterdir():
        if p.name=='.git':continue
        if p.is_dir():shutil.rmtree(p)
        else:p.unlink()
    shutil.copytree(src,target,dirs_exist_ok=True)
    def run(*args):return subprocess.check_output(['git',*args],cwd=target)
    run('add','-f','-A')
    run('-c','user.name=MINA QA','-c','user.email=check@example.invalid','commit','--allow-empty','-qm','release')
    return run('rev-parse','HEAD').decode().strip()
with tempfile.TemporaryDirectory(prefix='mina-release-') as temp:
    tmp=Path(temp)
    deployed=tmp/'deployed'
    git('worktree','add','--detach',str(deployed),base)
    try:
        old=build(deployed,base)
        baseline=manifest(old)
        if os.environ['GITHUB_EVENT_NAME']=='pull_request':
            verify_base_ogp(baseline)
        fresh=tmp/'fresh'
        git('worktree','add','--detach',str(fresh),head)
        try:
            first=manifest(build(fresh,head))
        finally:git('worktree','remove','--force',str(fresh))
        current=build(Path.cwd(),head)
        candidate=manifest(current)
        ledger=json.loads(Path('data/published-anchors.json').read_text())
        assert len(ledger)>=78
        if 'data/published-anchors.json' in before:
            assert json.loads(read(base,'data/published-anchors.json')).items()<=ledger.items()
        def anchors(directory):
            return re.findall(r'<span class="yr" id="([^"]+)"',(directory/'timeline/index.html').read_text())
        ids=anchors(current)
        assert len(ids)==len(set(ids)) and set(ledger.values())<=set(ids), 'timeline anchor lost or duplicated'
        if 'data/published-anchors.json' in before:
            assert set(anchors(old))<=set(ids)
        else:
            from urllib.request import urlopen
            for path in ['timeline/','equations/adam-smith/','equations/aurora/','equations/beck/','equations/noel-gallagher/']:
                with urlopen(cfg['site_url']+path,timeout=30) as r:
                    actual=re.findall(r'<span class="yr" id="([^"]+)"',r.read().decode('utf-8'))
                proposed=re.findall(r'<span class="yr" id="([^"]+)"',(current/path/'index.html').read_text())
                assert actual and actual==proposed,path
                print('Preserved live anchors',path,len(actual))
        equal(first,candidate)
        try:equal(first,{**candidate,'index.html':'fault'})
        except ValueError:print('Injected output drift rejected')
        else:raise RuntimeError('Failure injection not detected')
        assert not git('diff','HEAD','--name-only','--','.',':!dist'), 'Build modified committed source outside dist'
        assert read(base,cfg['loader'])==read(head,cfg['loader']), 'Consent or owner-exclusion change requires migration'
        loader=(current/'mina-measure.js').read_text()
        assert all(x in loader for x in ['GTM-5C8NB8QH','G-H8FLV1B8H1','consent'])
        if set(delta).issubset({p for p in delta if p.startswith(('.mina/','.github/'))}):
            equal(baseline,candidate)
        assert not (baseline.keys()-candidate.keys()),'Lost a deployed path'
        for p in candidate:
            ext=Path(p).suffix.lower()
            if ext in CODE|HTML|{'.json','.xml','.webmanifest'}:
                data=(current/p).read_text(encoding='utf-8-sig')
                if ext in HTML:
                    if p!='404.html':
                        assert 'mina-measure.js' in data and 'data-mina-consent' in data, ('consent missing',p)
                    assert not re.search(r'googletagmanager[.]com|google-analytics[.]com|adsbygoogle|googlesyndication',data,re.I),p
                if ext in CODE and p!='mina-measure.js':
                    previous=(old/p).read_text(encoding='utf-8-sig') if p in baseline else ''
                    assert TRACK.findall(data)==TRACK.findall(previous), ('unexpected measurement changes',p)
        relcfg={**cfg,'public_root':'.','required_repo_files':[],'source_mode':'static'}
        report=compare(relcfg,baseline,candidate,lambda side,p:((old if side=='base' else current)/p).read_bytes())
        assert not report['errors'],report['errors']
        target=tmp/'published'
        git('init','-q',str(target))
        left=snapshot(target,old)
        right=snapshot(target,current)
        original=Path.cwd()
        try:
            os.chdir(target)
            plan=scan(left,right,'auto',relcfg)
        finally:os.chdir(original)
        assert not plan['errors'],plan['errors']
        from risk import release_level
        def content(ref,p):
            if Path(p).suffix.lower() in {'.js','.mjs','.css','.md'}:
                return read(ref,p).decode('utf-8-sig')
            return ''
        level=release_level(plan,delta,before,lambda p:content(base,p),lambda p:content(head,p))
        if any(after[p][0]!='100644' for p in delta):level=4
        assert level in (1,2,3,4)
        assert all(p in candidate for p in cfg['live_samples'])
        plan.update(level=level,base=base,head=head,source_changes=delta,files=len(candidate))
        for key in ['html','images']:plan[key]=[str(Path(cfg['public_root'])/p) for p in plan[key]]
        for p in plan['images']:
            from PIL import Image
            with Image.open(p) as image:image.load()
        for name,obj in [('mina-risk',plan),('mina-publication-report',report)]:
            (Path(os.environ['RUNNER_TEMP'])/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=2))
        print('MINA L',level,'published',len(baseline),'candidate',len(candidate),'clean builds identical')
        with open(os.environ['GITHUB_OUTPUT'],'a') as f:print('level='+str(level),file=f)
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:print(f"L{level}  {base} → {head}  {len(candidate)} files, consent preserved",file=f)
    finally:git('worktree','remove','--force',str(deployed))
