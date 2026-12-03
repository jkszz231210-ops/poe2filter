import datetime as dt, json, tempfile, unittest
from pathlib import Path
import preleague_monitor as m, season_bootstrap as b, stage

class BuilderAndHeartbeat(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory()
        self.root=Path(self.t.name)
        self.src=(stage.ROOT/'cache/upstream.zip').read_bytes()
        self.calls=[]
        self.now=dt.datetime(2026,12,3,tzinfo=dt.timezone.utc)
    def tearDown(self): self.t.cleanup()
    def fetch(self,url):
        self.calls.append(url)
        if url==b.cloud.UPSTREAM_API: return json.dumps({'sha':'a'*40}).encode()
        return self.src
    def poll(self,minutes,builder='1'*64,fetch=None):
        return m.poll(self.root,fetch or self.fetch,self.now+dt.timedelta(minutes=minutes),builder)
    def test_same_upstream_new_builder_rebuilds(self):
        first=self.poll(0); self.calls.clear()
        new=self.poll(1,'2'*64)
        self.assertEqual(new['status'],'candidate_ready')
        self.assertEqual(new['ready_commit'],first['ready_commit'])
        self.assertEqual(new['ready_builder'],'2'*64)
        self.assertEqual(len(self.calls),2)
        self.assertTrue(m.check_ready(self.root,new).is_file())
    def test_failed_new_builder_preserves_previous(self):
        first=self.poll(0); data=m.check_ready(self.root,first).read_bytes()
        def fail(url):
            if url==b.cloud.UPSTREAM_API: return self.fetch(url)
            raise OSError('fixture')
        new=self.poll(1,'2'*64,fail)
        self.assertEqual(new['status'],'blocked_preserved')
        self.assertEqual(new['ready_builder'],'1'*64)
        self.assertEqual(m.check_ready(self.root,new).read_bytes(),data)
        self.assertEqual(self.poll(2,'2'*64)['status'],'candidate_ready')
    def test_heartbeat_throttle_and_transition(self):
        self.poll(0); self.poll(15)
        p=self.root/'status.json'; before=p.read_bytes()
        self.assertEqual(self.poll(30)['status'],'unchanged')
        self.assertEqual(p.read_bytes(),before)
        self.poll(75)
        self.assertNotEqual(p.read_bytes(),before)
    def test_legacy_state_migrates(self):
        self.poll(0); p=self.root/'status.json'; s=m.read(p)
        s.pop('ready_builder');p.write_text(json.dumps(s))
        self.assertEqual(self.poll(1)['status'],'candidate_ready')
    def test_fingerprint_stable(self):
        self.assertRegex(m.builder_fingerprint(),r'^[a-f0-9]{64}$')
        self.assertEqual(m.builder_fingerprint(),m.builder_fingerprint())
