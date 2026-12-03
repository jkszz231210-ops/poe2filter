import json,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
import preleague_monitor as m, season_bootstrap as b, stage

class Monitor(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.p=Path(self.t.name);self.src=(stage.ROOT/'cache/upstream.zip').read_bytes();self.calls=[]
    def tearDown(self):self.t.cleanup()
    def fetch(self,sha,archive=None):
        def f(url):
            self.calls.append(url)
            if url==b.cloud.UPSTREAM_API:return json.dumps({'sha':sha}).encode()
            if archive is False:raise OSError('fixture transport failure')
            self.assertTrue(url.endswith('/zip/'+sha));return self.src if archive is None else archive
        return f
    def test_first_and_unchanged(self):
        s=m.poll(self.p,self.fetch('a'*40));self.assertEqual(s['status'],'candidate_ready');old=m.check_ready(self.p,s).read_bytes();self.calls.clear()
        s=m.poll(self.p,self.fetch('a'*40));self.assertEqual(s['status'],'unchanged');self.assertEqual(self.calls,[b.cloud.UPSTREAM_API]);self.assertEqual(m.check_ready(self.p,s).read_bytes(),old)
    def test_failure_preserves_then_recovers(self):
        s=m.poll(self.p,self.fetch('a'*40));old=m.check_ready(self.p,s).read_bytes()
        s=m.poll(self.p,self.fetch('b'*40,False));self.assertEqual(s['status'],'blocked_preserved');self.assertEqual(m.check_ready(self.p,s).read_bytes(),old)
        s=m.poll(self.p,self.fetch('b'*40,b'not a zip'));self.assertEqual(s['status'],'blocked_preserved');self.assertEqual(s['ready_commit'],'a'*40)
        s=m.poll(self.p,self.fetch('b'*40));self.assertEqual(s['status'],'candidate_ready');self.assertEqual(s['ready_commit'],'b'*40);self.assertFalse((self.p/('a'*40+'.zip')).exists())
    def test_corrupt_saved_candidate_fails_closed(self):
        s=m.poll(self.p,self.fetch('a'*40));m.check_ready(self.p,s).write_bytes(b'tamper');self.calls.clear()
        with self.assertRaisesRegex(ValueError,'corrupted'):m.poll(self.p,self.fetch('b'*40))
        self.assertEqual(self.calls,[])
    def test_bad_head_never_downloads(self):
        s=m.poll(self.p,self.fetch('not-a-sha'));self.assertEqual(s['status'],'blocked_preserved');self.assertEqual(self.calls,[b.cloud.UPSTREAM_API]);self.assertNotIn('ready_commit',s)
    def test_git_checkpoint_roundtrip(self):
        import subprocess
        def git(cwd,*args):return subprocess.check_output(['git',*map(str,args)],cwd=cwd,stderr=subprocess.STDOUT,text=True).strip()
        remote=self.p/'remote.git';source=self.p/'source';tree=self.p/'state';tree2=self.p/'state2'
        git(self.p,'init','--bare',remote);git(self.p,'clone',remote,source)
        git(source,'config','user.name','fixture');git(source,'config','user.email','fixture@example.invalid');git(source,'switch','-c','main');(source/'README').write_text('source');git(source,'add','README');git(source,'commit','-m','source');main=git(source,'rev-parse','HEAD');git(source,'push','origin','main')
        git(source,'worktree','add','--detach',tree,'HEAD');git(tree,'switch','--orphan','whisper-preleague-state');self.assertFalse((tree/'README').exists())
        s=m.poll(tree,self.fetch('a'*40));git(tree,'add','-A');git(tree,'commit','-m','checkpoint');git(tree,'push','origin','HEAD:refs/heads/whisper-preleague-state');git(source,'worktree','remove',tree)
        git(source,'fetch','--no-tags','--depth=1','origin','refs/heads/whisper-preleague-state:refs/remotes/origin/whisper-preleague-state');git(source,'worktree','add','--detach',tree2,'refs/remotes/origin/whisper-preleague-state')
        r=m.poll(tree2,self.fetch('a'*40));self.assertEqual(r['status'],'unchanged');self.assertEqual(s['ready_sha256'],r['ready_sha256']);self.assertEqual(git(source,'rev-parse','HEAD'),main)
        r=m.poll(tree2,self.fetch('b'*40,False));self.assertEqual(r['status'],'blocked_preserved');git(tree2,'add','-A');git(tree2,'commit','-m','failure checkpoint');git(tree2,'push','origin','HEAD:refs/heads/whisper-preleague-state');self.assertEqual(git(source,'rev-parse','HEAD'),main)
