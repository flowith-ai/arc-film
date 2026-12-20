import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('arc_render',ROOT/'scripts/render.py')
arc=importlib.util.module_from_spec(spec);spec.loader.exec_module(arc)

class ArcPipelineTests(unittest.TestCase):
    def test_cut_plan_is_complete_ordered_and_keeps_an_end_hold(self):
        total=600;hop=.01;period=.5
        env=np.zeros(2200,dtype=np.float32)
        for t in range(10,len(env),50):env[t]=1
        bounds=arc.assign_cut_frames(39,total,30,env,hop,period,0)
        self.assertEqual(len(bounds),40)
        self.assertEqual((bounds[0],bounds[-1]),(0,total))
        self.assertTrue(all(b-a>=5 for a,b in zip(bounds,bounds[1:])))
        self.assertGreaterEqual(bounds[-1]-bounds[-2],30)

    def test_bright_title_zones_receive_more_darkening(self):
        black=arc.scrim_opacity(.05)
        mid=arc.scrim_opacity(.45)
        white=arc.scrim_opacity(.95)
        self.assertLess(black,mid)
        self.assertLess(mid,white)
        self.assertGreaterEqual(black,.18)
        self.assertLessEqual(white,.86)

    def test_score_pulse_estimate_tracks_half_second_grid(self):
        sr=22050;seconds=8
        audio=np.zeros(sr*seconds,dtype=np.float32)
        for t in np.arange(.12,seconds,.5):
            start=round(t*sr);n=min(1500,len(audio)-start)
            if n>0:audio[start:start+n]+=.9*np.hanning(2*n)[:n]
        env,dt,period,phase,bpm=arc.onset_curve(audio,sr=sr)
        self.assertGreater(bpm,105)
        self.assertLess(bpm,135)
        self.assertGreater(len(env),100)

    def test_half_time_backbeat_still_reads_as_120_bpm(self):
        sr=22050;seconds=8
        audio=np.zeros(sr*seconds,dtype=np.float32)
        for i,t in enumerate(np.arange(.1,seconds,.5)):
            start=round(t*sr);n=min(900,len(audio)-start)
            if n>0:audio[start:start+n]+=(.5 if i%2==0 else 1.0)*np.hanning(2*n)[:n]
        bpm=arc.onset_curve(audio,sr=sr)[4]
        self.assertGreater(bpm,105)
        self.assertLess(bpm,135)


@unittest.skipUnless(shutil.which('ffmpeg'),'needs ffmpeg')
class DemoProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.out=Path(cls.tmp.name)/'demo'
        subprocess.run([sys.executable,str(ROOT/'scripts/make_demo.py'),'--out',str(cls.out),'--no-vertical'],check=True,capture_output=True)
        cls.manifest=json.loads((cls.out/'shots.json').read_text(encoding='utf-8'))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_demo_is_self_contained(self):
        shots=self.manifest['shots']
        self.assertGreaterEqual(len(shots),30)
        self.assertEqual(len({s['id'] for s in shots}),len(shots))
        for s in shots:
            self.assertTrue((self.out/s['source']['src']).is_file())
        self.assertTrue(shots[-1].get('outro'))
        self.assertEqual(shots[0]['source']['src'],shots[-1]['source']['src'])

    def test_demo_plan_follows_the_style_curve(self):
        args=argparse.Namespace(duration=None,fps=0,aspect='16:9',language='both',superres=None)
        plan=arc.render_plan(self.out/'shots.json',args)
        a=plan['analysis'];cuts=a['cutFrames'];lengths=[y-x for x,y in zip(cuts,cuts[1:])]
        self.assertAlmostEqual(a['estimatedBpm'],120,delta=4)
        self.assertEqual(len(lengths),len(self.manifest['shots']))
        self.assertGreaterEqual(min(lengths),5)
        self.assertGreater(lengths[-1],max(lengths[1:-2]))
        self.assertGreater(sum(lengths[:6]),sum(lengths[-10:-2]))


class ArcGuideTests(unittest.TestCase):
    def test_guide_matches_the_demo_geometry(self):
        spec=importlib.util.spec_from_file_location('arc_guide',ROOT/'scripts/arc_guide.py')
        g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
        self.assertEqual(g.geometry(1920,1080),(960,1080*.86,1920*.235))
        self.assertEqual(g.geometry(1080,1920),(540,1920*.80,1080*.36))
        im=g.guide(1920,1080)
        cx,by,r=g.geometry(1920,1080)
        self.assertEqual(im.getpixel((int(cx),int(by-r/2))),(236,236,236))
        self.assertEqual(im.getpixel((int(cx+r+20),int(by-20))),(128,128,128))

if __name__=='__main__':
    unittest.main()
