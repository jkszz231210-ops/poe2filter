"""Public upstream read-only transport from dev.29."""
import re, urllib.request, zipfile
import stage

UPSTREAM_API='https://api.github.com/repos/NeverSinkDev/NeverSink-Filter-for-PoE2/commits/main'


def fetch(url,limit=20_000_000):
    req=urllib.request.Request(url,headers={'User-Agent':'Whisper-maintenance/1.0','Accept':'application/vnd.github+json' if 'api.github.com' in url else '*/*'})
    with urllib.request.urlopen(req,timeout=30) as r:
        b=r.read(limit+1)
    if len(b)>limit:raise ValueError('upstream response exceeds size limit')
    return b


def version(path):
    with zipfile.ZipFile(path) as z:
        return [re.search(r'(?m)^#\s*VERSION:\s*(\S+)',stage.source(z,i))[1] for i in range(7)]

