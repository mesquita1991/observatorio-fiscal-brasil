import base64, hashlib, tempfile, unittest
from pathlib import Path
import recover_vercel as r
class RecoveryTests(unittest.TestCase):
    def test_base64(self):
        self.assertEqual(r.decode_payload({"data":"YWJj"}),b"abc")
        for bad in [{"truncated":True,"data":"YWJj"},{"data":"YWJj..."},{"error":"403"}]:
            with self.assertRaises(ValueError):r.decode_payload(bad)
    def test_hash(self):
        self.assertEqual(r.verify_source(b"abc",hashlib.sha1(b"abc").hexdigest()),hashlib.sha256(b"abc").hexdigest())
        with self.assertRaises(ValueError):r.verify_source(b"abc","0"*40)
    def test_path(self):
        for p in ["../secret","/etc/passwd","src/a/../b","C:/data"]:
            with self.assertRaises(ValueError):r.safe_path(p)
    def test_recovery(self):
        uid=hashlib.sha1(b"abc").hexdigest()
        inv={"project":"test","team_id":"team_test","deployments":[{"id":"dpl_test","files":[{"uid":uid,"path":"src/index.html"},{"uid":uid,"path":"src/copy.html"},{"uid":"opaque","path":"out/api/dados"}]}]}
        calls=[]
        def fake(*args):
            calls.append(args[-1]);return b"abc"
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"new"
            a=r.recover(inv,dest,"dummy",fake)
            self.assertTrue(a["source_complete"])
            self.assertTrue(a["compiled_retrieved"])
            self.assertFalse(a["compiled_complete"])
            self.assertEqual(len(calls),2)
            self.assertEqual((dest/"dpl_test/src/index.html").read_bytes(),b"abc")
    def test_failure(self):
        inv={"project":"test","team_id":"team_test","deployments":[{"id":"dpl_test","files":[{"uid":"0"*40,"path":"src/index.html"}]}]}
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"new"
            a=r.recover(inv,dest,"dummy",lambda *args:b"bad")
            self.assertFalse(a["source_complete"])
            self.assertTrue((dest/"recovery-manifest.json").exists())
            self.assertFalse((dest/"dpl_test/src/index.html").exists())
if __name__=="__main__":unittest.main()
