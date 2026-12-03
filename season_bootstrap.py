"""Pre-league compatibility candidate. Independent of all economic state.
No game installation, no official publishing, no private audio in output.
"""
import argparse, hashlib, json, re, shlex, tempfile, zipfile
from pathlib import Path
import stage, integrated as it, legacy_voice as old, cloud_maintain as cloud

# Exact known stable identities only; other items inherit the new upstream intact.
CORE={'Mirror of Kalandra':('M','01_mirror'), 'Divine Orb':('S','06_divine'), "Hinekora's Lock":('M','02_lock')}
REQUIRED={'Mirror of Kalandra','Divine Orb'}
KEYS=set('AlwaysShow AnyEnchantment AreaLevel BaseArmour BaseEnergyShield BaseEvasion BaseType Class Continue Corrupted DisableDropSound EnableDropSound GemLevel HasExplicitMod HasVaalUniqueMod Height Identified IsVaalUnique ItemLevel MinimapIcon Mirrored PlayAlertSound PlayAlertSoundPositional PlayEffect Quality Rarity SetBackgroundColor SetBorderColor SetFontSize SetTextColor Sockets StackSize TwiceCorrupted UnidentifiedItemTier WaystoneTier Width'.split())

def digest(b):return hashlib.sha256(b).hexdigest()
def lines(b):return stage.active(b)
def validate(text):
    pre,bs=old.blocks(text)
    if lines(pre) or not bs:raise ValueError('unexpected active preamble or empty source')
    for b in bs:
        a=lines(b)
        if a[0] not in ('Show','Hide'):raise ValueError('unsupported block header: '+a[0])
        for l in a[1:]:
            k=stage.key(l)
            if k not in KEYS:raise ValueError('unsupported upstream command: '+k)
            args=shlex.split(l)
            if (len(args)==1)!=(k=='Continue'):raise ValueError('missing/extra arguments: '+l)
            if k.startswith('Set') and k.endswith('Color') and (len(args) not in (4,5) or any(not x.isdigit() or not 0<=int(x)<=255 for x in args[1:])):raise ValueError('invalid color: '+l)
        if any(l.split()[0]=='SetBackgroundColor' and l.split()[1:4]==['255']*3 for l in a[1:]) and (a[0]!='Show' or 'Continue' in a or '!apex_stier' not in b[0]):raise ValueError('unreviewed inherited white background: '+b[0])
    r=stage.rows(text)
    if r[-1]['kind']!='Show' or r[-1]['cond']:raise ValueError('missing terminal unconditional Show')
    if not any(x['kind']=='Show' and not x['continue'] and 'Class == "Instance Local Items" "Quest Items"' in x['cond'] for x in r):raise ValueError('upstream quest class contract changed')
    return pre,bs,r

def render(t,i):
    pre,bs,rows=validate(t); found=set(); result=[]; inserts=[]; inherited_white=[]
    # Put task and mandatory flags before any upstream hide/Continue. No price assumptions.
    for label,conds in [('quest',['Class == "Instance Local Items" "Quest Items"']),('always',['AlwaysShow True'])]:
        b=stage.block('Whisper bootstrap '+label,conds,'Q'); inserts.append(b)
    result.extend(l for b in inserts for l in b)
    for b,r in zip(bs,rows):
        if r['props'].get('SetBackgroundColor',[])[:3]==['255']*3:inherited_white.append(r['header'])
        # Clone only exact, unconditional currency apex identities, no obsolete names.
        # Preserve preceding Continue behavior and upstream block order.
        if r['kind']=='Show' and not r['continue'] and '!apex_stier' in r['header'] and len(r['cond'])==2 and r['exact']:
            cls=next((x for x in r['cond'] if x.startswith('Class == ')),'')
            if 'Stackable Currency' in shlex.split(cls)[2:]:
                for n,(g,cue) in CORE.items():
                    if n not in r['names'] or n in found:continue
                    cond=['Class == "Stackable Currency"',f'BaseType == "{n}"']
                    new=stage.block('Whisper bootstrap '+g+' '+n,cond,g)
                    new=[l for l in new if stage.key(old.active(l)) not in it.SOUND]
                    new[-1:-1]=[f'\tPlayAlertSound {it.IDS[g]} {it.VOLUME[g]}',f'\tCustomAlertSoundOptional "{it.path(g,cue)}" {it.VOLUME[g]}']
                    result.extend(new);inserts.append(new);found.add(n)
        result.extend(b)
    if not REQUIRED<=found:raise ValueError('core currency identity/apex contract changed: '+str(REQUIRED-found))
    text='\n'.join(['# Whisper dev28 | PRELEAGUE CANDIDATE | not game validated',*pre,*result])+'\n'
    # Proof by exact active block subsequence. No modification of ANY inherited block.
    _,newbs=old.blocks(text)
    inherited=[lines(b) for b in newbs if 'Whisper bootstrap ' not in b[0]]
    if inherited!=[lines(b) for b in bs]:raise ValueError('upstream preservation audit failed')
    for b in newbs:
        if 'Whisper bootstrap ' in b[0] and lines(b)[0]!='Show':raise ValueError('new hide forbidden')
    return text,{'stage':i+1,'inherited_blocks':len(bs),'new_show':len(inserts),'new_hide':0,'core':sorted(found),'optional_missing':sorted(set(CORE)-found),'inherited_white_apex':inherited_white,'preserved_all_active_blocks':True}

def build(archive,output,commit=None):
    archive=Path(archive);output=Path(output)
    if output.exists():raise FileExistsError(output)
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or sum(x.file_size for x in z.infolist())>100_000_000 or z.testzip():raise ValueError('invalid or oversized source archive')
        versions=cloud.version(archive); family={re.match(r'\d+\.\d+\.\d+',v)[0] for v in versions}
        if len(family)!=1:raise ValueError('mixed upstream version families')
        lic=[n for n in names if n.endswith('/LICENSE') and n.count('/')==1]
        if len(lic)!=1:raise ValueError('missing upstream license')
        payload={'LICENSE-NeverSink.txt':z.read(lic[0])}; reports=[]
        for i,(num,zh,_) in enumerate(stage.STAGES):
            txt,rep=render(stage.source(z,i),i);reports.append(rep);payload[f'过滤器/微语 开服候选 {num} - {zh}.filter']=txt.encode()
    report={'status':'offline_preleague_candidate_not_game_validated','upstream_commit':commit,'upstream_sha256':digest(archive.read_bytes()),'versions':versions,'economy':'disabled; no old league overlays','stages':reports,'files':{n:digest(b) for n,b in payload.items()}}
    payload['审计报告.json']=json.dumps(report,ensure_ascii=False,indent=2).encode()
    payload['使用说明.txt']='仅为开服兼容候选，未经游戏验收。确认上游正式支持目标游戏版本后再使用。过滤器复制至游戏过滤器目录，复用原有 Whisper_RC4 声音目录。没有声音目录时依赖可选声音的内置兜底（仍需实机验证）。不覆盖原 RC4。继承上游所有活跃规则；白底继承上游 apex 高价值判断，不代表已实测价格。未知新装备可能匹配上游宽泛规则，不能保证全部新增物品均显示。若发生解析或客户端错误，使用最新版 NeverSink。\n'.encode()
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as td:
        p=Path(td)/'candidate.zip'
        with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:
            for n,b in payload.items():z.writestr(n,b)
        with zipfile.ZipFile(p) as z:
            if z.testzip() or any(digest(z.read(n))!=h for n,h in report['files'].items()):raise ValueError('candidate integrity failed')
        import os
        os.link(p,output)
    return report

def fetch_latest(output):
    # Pin the exact commit instead of fetching a mutable main ZIP.
    head=json.loads(cloud.fetch(cloud.UPSTREAM_API))['sha']
    if not isinstance(head,str) or not re.fullmatch('[0-9a-f]{40}',head):raise ValueError('invalid upstream commit')
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'upstream.zip';p.write_bytes(cloud.fetch('https://codeload.github.com/NeverSinkDev/NeverSink-Filter-for-PoE2/zip/'+head))
        return build(p,output,head)

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_mutually_exclusive_group(required=True);s.add_argument('--archive',type=Path);s.add_argument('--fetch',action='store_true');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=fetch_latest(a.output) if a.fetch else build(a.archive,a.output)
    print(json.dumps({k:v for k,v in r.items() if k!='files'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
