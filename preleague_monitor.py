"""Poll a pinned upstream commit; keep the last verified candidate on failures.
State is a dedicated git worktree in CI. No account login or game publication.
"""
import argparse, datetime as dt, hashlib, json, os, re, tempfile, zipfile
from pathlib import Path
import season_bootstrap as b


def atomic(path, data):
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f: f.write(data)
        os.replace(name, path)
    finally:
        if os.path.exists(name): os.unlink(name)


def read(path):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}


def check_ready(root, status):
    sha = status.get('ready_commit')
    if not sha: return None
    if not re.fullmatch(r'[a-f0-9]{40}', sha): raise ValueError('invalid saved commit')
    p = root / (sha + '.zip')
    if not p.is_file() or b.digest(p.read_bytes()) != status.get('ready_sha256'):
        raise ValueError('previous candidate missing or corrupted')
    with zipfile.ZipFile(p) as z:
        if z.testzip(): raise ValueError('previous candidate ZIP damaged')
        r=json.loads(z.read('审计报告.json'))
        if r['upstream_commit'] != sha: raise ValueError('candidate commit mismatch')
        if any(b.digest(z.read(n))!=h for n,h in r['files'].items()): raise ValueError('candidate member mismatch')
    return p


def builder_fingerprint():
    """Hash the entire small public Python source set, not mutable Git metadata."""
    h=hashlib.sha256()
    for p in sorted(Path(__file__).resolve().parent.glob('*.py')):
        h.update(p.name.encode()+b'\0'+hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def checkpoint_due(prev, status, now):
    # Record transitions immediately; otherwise persist one heartbeat per hour.
    if {k:v for k,v in prev.items() if k!='checked_at'} != {k:v for k,v in status.items() if k!='checked_at'}:
        return True
    try:
        return now-dt.datetime.fromisoformat(prev['checked_at']) >= dt.timedelta(hours=1)
    except (KeyError, TypeError, ValueError):
        return True


def poll(root, fetch=None, now=None, builder=None):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    fetch=fetch or b.cloud.fetch
    now=now or dt.datetime.now(dt.timezone.utc)
    p=root/'status.json'; prev=read(p); ready=check_ready(root,prev)
    builder=builder or builder_fingerprint()
    if not re.fullmatch(r'[a-f0-9]{64}',builder): raise ValueError('invalid builder fingerprint')
    status={k:prev[k] for k in ('ready_commit','ready_sha256','ready_versions','ready_builder') if k in prev}
    status['checked_at']=now.isoformat()
    status['observed_builder']=builder
    try:
        head=json.loads(fetch(b.cloud.UPSTREAM_API))['sha']
        if not isinstance(head,str) or not re.fullmatch(r'[0-9a-f]{40}',head): raise ValueError('invalid upstream commit')
        status['observed_commit']=head
        if ready and head==prev['ready_commit'] and builder==prev.get('ready_builder'):
            status['status']='unchanged'
        else:
            with tempfile.TemporaryDirectory() as td:
                archive=Path(td)/'source.zip';out=Path(td)/'candidate.zip'
                archive.write_bytes(fetch('https://codeload.github.com/NeverSinkDev/NeverSink-Filter-for-PoE2/zip/'+head))
                rep=b.build(archive,out,head)
                data=out.read_bytes()
                atomic(root/(head+'.zip'),data)
                status.update(status='candidate_ready',ready_commit=head,ready_sha256=b.digest(data),ready_versions=rep['versions'],ready_builder=builder)
    except Exception as ex:
        status.update(status='blocked_preserved',error=f'{type(ex).__name__}: {str(ex)[:300]}')
    # Commit pointer after candidate. Keep former ZIPs until state has been safely committed.
    check_ready(root,status)
    if checkpoint_due(prev,status,now):
        atomic(p,json.dumps(status,ensure_ascii=False,indent=2).encode('utf-8'))
    # Exact file allowlist; prune old candidate copies, retained in Git history.
    for f in root.glob('*.zip'):
        if re.fullmatch(r'[a-f0-9]{40}\.zip',f.name) and f.name!=str(status.get('ready_commit'))+'.zip': f.unlink()
    return status


def main():
    p=argparse.ArgumentParser();p.add_argument('--state',type=Path,required=True);a=p.parse_args()
    s=poll(a.state);print(json.dumps(s,ensure_ascii=False,indent=2))
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as f:
            f.write('## Whisper pre-league compatibility\n\n```json\n'+json.dumps(s,ensure_ascii=False,indent=2)+'\n```\n\nCandidate only; confirm game version and client validation before use.\n')
    if os.getenv('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write('status='+s['status']+'\ncommit='+s.get('ready_commit','')+'\nbuilder='+s.get('ready_builder','')+'\n')
if __name__=='__main__':main()
