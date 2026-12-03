import tempfile, unittest, zipfile, json
from pathlib import Path
import season_bootstrap as b, stage, legacy_voice as old, scenario_audit as sim

class Bootstrap(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.p=Path(self.tmp.name); self.src=stage.ROOT/'cache/upstream.zip'
    def tearDown(self):self.tmp.cleanup()
    def fixture(self, change):
        out=self.p/'changed.zip'
        with zipfile.ZipFile(self.src) as a,zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
            for n in a.namelist():
                raw=a.read(n)
                if '/(STYLE) DARKMODE/' in n and n.endswith('.filter'):raw=change(old.readtext(raw)).encode()
                z.writestr(n,raw)
        return out
    def test_pinned_seven_and_protected(self):
        out=self.p/'out.zip'; r=b.build(self.src,out)
        self.assertEqual(len(r['stages']),7)
        with zipfile.ZipFile(out) as z,zipfile.ZipFile(self.src) as a:
            for i,n in enumerate(sorted(n for n in z.namelist() if n.endswith('.filter'))):
                text=z.read(n).decode();rs=stage.rows(text)
                orig=stage.rows(stage.source(a,i))
                self.assertEqual(sum(x['kind']=='Hide' for x in rs),sum(x['kind']=='Hide' for x in orig))
                for name in ('Mirror of Kalandra','Divine Orb',"Hinekora's Lock"):
                    x=sim.match(rs,sim.item('Stackable Currency',name));self.assertEqual(x['kind'],'Show');self.assertIn('CustomAlertSoundOptional',x['props'])
                for item in (sim.item('Quest Items','Fixture New Quest'),sim.item('Instance Local Items','Fixture Key'),sim.item('Boots','Fixture Boots',alwaysshow=True)):
                    self.assertEqual(sim.match(rs,item)['kind'],'Show')
                self.assertEqual(sim.match(rs,sim.item('Stackable Currency','Fixture Unknown'))['kind'],'Show')
                self.assertEqual([b.lines(x) for x in old.blocks(text)[1] if 'Whisper bootstrap ' not in x[0]],[b.lines(x) for x in old.blocks(stage.source(a,i))[1]])
        with self.assertRaises(FileExistsError):b.build(self.src,out)
    def test_new_items_preserve_upstream(self):
        src=self.fixture(lambda t:t.replace('Show # $type->currency $tier->restex !utility_unknownitem','Show # fixture newly added\n\tClass == "Stackable Currency"\n\tBaseType == "Fixture New League Currency"\n\tSetBackgroundColor 12 24 36 255\n\tPlayAlertSound 12 117\n\nShow # $type->currency $tier->restex !utility_unknownitem'))
        out=self.p/'out.zip';b.build(src,out)
        with zipfile.ZipFile(out) as z:
            for n in z.namelist():
                if n.endswith('.filter'):
                    r=sim.match(stage.rows(z.read(n).decode()),sim.item('Stackable Currency','Fixture New League Currency'))
                    self.assertIn('fixture newly added',r['header']);self.assertEqual(r['props']['PlayAlertSound'],['12','117']);self.assertEqual(r['props']['SetBackgroundColor'],['12','24','36','255'])
    def test_unknown_syntax_blocks(self):
        src=self.fixture(lambda t:t.replace('SetFontSize 45','FutureGameCommand 1\n\tSetFontSize 45',1))
        with self.assertRaisesRegex(ValueError,'unsupported upstream command'):b.build(src,self.p/'out.zip')
        self.assertFalse((self.p/'out.zip').exists())
    def test_missing_core_blocks(self):
        src=self.fixture(lambda t:t.replace('"Divine Orb"','"Fixture Renamed Currency"'))
        with self.assertRaisesRegex(ValueError,'core currency'):b.build(src,self.p/'out.zip')
    def test_missing_optional_not_reintroduced(self):
        src=self.fixture(lambda t:t.replace('"Hinekora\'s Lock"','"Fixture Replacement"'))
        r=b.build(src,self.p/'out.zip');self.assertTrue(all(x['optional_missing']==["Hinekora's Lock"] for x in r['stages']))
    def test_white_unreviewed_blocks(self):
        src=self.fixture(lambda t:t.replace('!apex_stier','!fixture_changed'))
        with self.assertRaisesRegex(ValueError,'white background'):b.build(src,self.p/'out.zip')
    def test_terminal_hide_blocks(self):
        src=self.fixture(lambda t:t.replace('Show # $type->anyremaining','Hide # $type->anyremaining').replace('!utility_unknownitem','!fixture_changed'))
        with self.assertRaisesRegex(ValueError,'terminal unconditional Show'):b.build(src,self.p/'out.zip')
    def test_mixed_version_blocks(self):
        src=self.fixture(lambda t:t.replace('0.10.4a','1.0.0'))
        with self.assertRaisesRegex(ValueError,'mixed upstream version'):b.build(src,self.p/'out.zip')
    def test_pinned_fetch_and_changed_version(self):
        from unittest.mock import patch
        src=self.fixture(lambda t:t.replace('0.10.4a','1.0.0').replace('0.10.4','1.0.0'))
        head='b'*40; calls=[]
        def fetch(url):
            calls.append(url)
            if url==b.cloud.UPSTREAM_API:return json.dumps({'sha':head}).encode()
            self.assertTrue(url.endswith('/zip/'+head));return src.read_bytes()
        with patch.object(b.cloud,'fetch',fetch):r=b.fetch_latest(self.p/'candidate.zip')
        self.assertEqual(r['upstream_commit'],head);self.assertEqual(r['versions'],['1.0.0']*7);self.assertEqual(len(calls),2)
    def test_failed_fetch_preserves_existing_file(self):
        from unittest.mock import patch
        out=self.p/'candidate.zip';out.write_bytes(b'previous')
        with patch.object(b.cloud,'fetch',side_effect=OSError('fixture network unavailable')):
            with self.assertRaises(OSError):b.fetch_latest(out)
        self.assertEqual(out.read_bytes(),b'previous')
