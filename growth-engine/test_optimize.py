import unittest, tempfile, subprocess, shutil
from pathlib import Path
import optimize
class Tests(unittest.TestCase):
    def test_add_and_restore(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); original=optimize.ROOT
            try:
                optimize.ROOT=root
                subprocess.run(["git","init","-q"],cwd=root,check=True)
                (root/"index.html").write_text('<link rel="canonical" href="'+optimize.BASE+'">')
                (root/"new.html").write_text('<link rel="canonical" href="'+optimize.BASE+'new.html">')
                subprocess.run(["git","add","."],cwd=root,check=True)
                p=root/"sitemap.xml"; old=('<urlset xmlns="'+optimize.NS+'"><url><loc>'+optimize.BASE+'</loc></url></urlset>').encode(); p.write_bytes(old)
                (root/"growth-engine").mkdir()
                v=root/"growth-engine/validate.py"; v.write_text("raise SystemExit(1)")
                with self.assertRaises(subprocess.CalledProcessError): optimize.main()
                self.assertEqual(p.read_bytes(),old)
                v.write_text("print('fixture valid')")
                optimize.main()
                self.assertIn(b"new.html",p.read_bytes())
                saved=p.read_bytes(); optimize.main(); self.assertEqual(saved,p.read_bytes())
            finally: optimize.ROOT=original
if __name__=="__main__": unittest.main()
