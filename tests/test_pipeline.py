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

    def test_every_cut_sits_on_the_beat_grid_and_the_final_card_on_the_hit(self):
        fps=30;total=900;period=.5;phase=.1;dt=.01
        env=np.zeros(3200,dtype=np.float32)
        for t in np.arange(phase,32,period):env[int(t/dt)]=1
        hit=826
        bounds=arc.plan_cuts(37,total,fps,env,dt,period,phase,hit=hit)
        self.assertEqual(len(bounds),38)
        self.assertEqual(bounds[-2],hit)
        grid={round((phase+k*period/2)*fps) for k in range(0,130)}
        self.assertTrue(all(c in grid for c in bounds[1:-2]),bounds)
        lengths=[b-a for a,b in zip(bounds,bounds[1:])]
        self.assertGreaterEqual(lengths[0],45)            # the opener holds its title
        self.assertTrue(30<=lengths[-2]<=60)               # the bridge sits in the breath
        self.assertTrue(60<=lengths[-3]<=85)               # the climax holds about 2.4 seconds
        self.assertGreater(lengths[-3],max(lengths[1:-3]))  # and is the longest shot after the opener
        rush=lengths[-9:-3]
        self.assertTrue(all(6<=x<=9 for x in rush),rush)    # half-beat flashes run into it
        self.assertGreater(sum(lengths[1:8]),sum(lengths[-10:-3]))  # it speeds up

    def test_without_a_hit_the_closing_shots_still_hold(self):
        fps=30;total=900;period=.5;phase=0;dt=.01
        env=np.zeros(3200,dtype=np.float32)
        for t in np.arange(phase,32,period):env[int(t/dt)]=1
        L=[b-a for a,b in zip(*(lambda c:(c,c[1:]))(arc.plan_cuts(36,total,fps,env,dt,period,phase)))]
        self.assertTrue(70<=L[-1]<=90 and 30<=L[-2]<=60 and 60<=L[-3]<=85,L[-3:])

    def test_the_rhythm_counts_fill_the_time(self):
        t=arc._rhythm_targets(34,729,15,30)
        self.assertEqual(len(t),34)
        self.assertAlmostEqual(sum(t),729,delta=15)
        self.assertEqual(t[1:],sorted(t[1:],reverse=True))   # build, then body, then rush

    def test_hand_cut_frames_snap_to_the_grid(self):
        env=np.zeros(3000,dtype=np.float32)
        cuts=arc.plan_cuts(4,600,30,env,.01,.5,0,explicit=[0,44,97,200,600])
        self.assertEqual(cuts,[0,45,98,202,600])  # half-beats at 7.5-frame steps, nearest one

    def test_the_hit_is_the_first_strong_step_after_a_breath(self):
        sr=22050;T=30
        audio=np.zeros(sr*31,dtype=np.float32)
        rng=np.random.default_rng(1)
        for t in np.arange(0,25.5,.5):
            i=int(t*sr);audio[i:i+2000]+=.6*np.hanning(4000)[2000:]   # drums until 25.5 s
        audio[int(25.6*sr):int(27.6*sr)]+=.02*rng.normal(0,1,int(2.0*sr)).astype(np.float32)  # quiet breath
        i=int(27.7*sr);audio[i:i+sr]+=.9*np.exp(-np.arange(sr)/sr*3).astype(np.float32)*np.sin(np.arange(sr)*.05)
        env,dt,period,phase,bpm=arc.onset_curve(audio,sr=sr)
        hit=arc.find_hit(audio,env,dt,T*30,30,sr)
        self.assertIsNotNone(hit)
        self.assertLessEqual(abs(hit-round(27.7*30)),1)

    def test_levelling_pulls_neighbours_together_without_clipping(self):
        dark=np.full((18,32,3),40,np.uint8);bright=np.full((18,32,3),200,np.uint8)
        samples=[dark,bright,dark,bright,dark]
        luts=arc.grade_luts(samples,.6,.3)
        means=[float(arc.apply_lut(s,l).mean()) for s,l in zip(samples,luts)]
        self.assertLess(max(abs(a-b) for a,b in zip(means,means[1:])),160-40)
        for l in luts:
            self.assertEqual((int(l[0,0]),int(l[255,0])),(0,255))   # black and white stay put

    def test_a_found_photo_is_laid_on_the_motif_by_its_own_circle(self):
        motif=(960.0,928.8,451.2)
        P=arc.placement(2000,1500,1920,1080,motif,{'x':.5,'y':.6,'r':.2})
        cx,cy,_=P@np.array([1000,900,1])
        self.assertAlmostEqual(cx,960,places=3);self.assertAlmostEqual(cy,928.8,places=3)
        self.assertAlmostEqual(P[0,0]*.2*2000,451.2,places=3)

    def test_one_camera_keeps_the_motif_point_still(self):
        motif=(960.0,928.8,451.2)
        for f in (0,450,899):
            C=arc.camera(f,900,motif,.04,.02)
            x,y,_=C@np.array([960,928.8,1])
            self.assertAlmostEqual(x,960,places=6);self.assertAlmostEqual(y,928.8,places=6)
        self.assertLess(arc.camera(899,900,motif,.04,.02)[0,0]-arc.camera(0,900,motif,.04,.02)[0,0],.041)

    def test_cover_zoom_is_the_least_enlargement_that_fills_the_frame(self):
        anchor=(960.0,928.8)
        self.assertEqual(arc.cover_zoom(np.diag([1.0,1.0,1.0]),1920,1080,1920,1080,anchor),1.0)
        shrunk=arc.zoom_about(1/1.5,anchor)
        z=arc.cover_zoom(shrunk,1920,1080,1920,1080,anchor)
        self.assertAlmostEqual(z,1.5,delta=.002)
        self.assertEqual(arc.cover_zoom(arc.zoom_about(.1,anchor),1920,1080,1920,1080,anchor),float('inf'))

    def test_a_reframed_clip_is_dropped_for_its_still_never_pasted_over_it(self):
        import cv2
        rng=np.random.default_rng(3)
        still=np.full((1080,1920,3),40,np.uint8)
        for _ in range(260):
            c=tuple(int(x) for x in rng.integers(0,255,3));x,y=int(rng.integers(0,1920)),int(rng.integers(0,1080))
            if rng.random()<.5:cv2.rectangle(still,(x,y),(x+int(rng.integers(20,160)),y+int(rng.integers(20,160))),c,-1)
            else:cv2.circle(still,(x,y),int(rng.integers(10,90)),c,-1)
        with tempfile.TemporaryDirectory() as d:
            sp=str(Path(d)/'still.png');cv2.imwrite(sp,cv2.cvtColor(still,cv2.COLOR_RGB2BGR))
            def clip(name,zoom):
                w,h=1280,720;M=np.array([[zoom*w/1920,0,0],[0,zoom*h/1080,0]],dtype=np.float64)
                M[0,2]=w/2-zoom*w/1920*960;M[1,2]=h/2-zoom*h/1080*540
                path=str(Path(d)/name);vw=cv2.VideoWriter(path,cv2.VideoWriter_fourcc(*'mp4v'),30,(w,h))
                for i in range(12):vw.write(cv2.cvtColor(cv2.warpAffine(still,M,(w,h),flags=cv2.INTER_AREA),cv2.COLOR_RGB2BGR))
                vw.release();return path
            plan={'width':1920,'height':1080,'motif':(960.0,928.8,451.2),'camera':{'push':.04,'overscan':.02},'frames':300}
            base={'from':0,'duration':10,'sourceType':'video','videoFrom':0.0,'still':sp,'arc':None,'stabilize':True}
            same=arc.prepare_shot({**base,'id':'same','asset':clip('same.mp4',1.0)},plan)
            tight=arc.prepare_shot({**base,'id':'tight','asset':clip('tight.mp4',1.5)},plan)
        self.assertEqual(plan['sourceReport']['same']['source'],'video')
        self.assertLessEqual(plan['sourceReport']['same']['zoom'],arc.CLIP_ZOOM_LIMIT)
        self.assertEqual(len(same['frames']),10)
        self.assertEqual(plan['sourceReport']['tight']['source'],'still (clip dropped)')
        self.assertEqual(len(tight['frames']),1)
        self.assertIsNone(tight['fill']);self.assertIsNone(same['fill'])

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
        n=len(self.manifest['shots'])
        # The climax sinks to black and the bridge rises out of it; every other change is a hard cut.
        self.assertEqual(sorted(plan['fades']),[n-3,n-2])
        out,_=plan['fades'][n-3];_,inn=plan['fades'][n-2]
        self.assertTrue(3<=out<=lengths[-3]*.4 and 2<=inn<=lengths[-2]*.3 and inn<out)


class ArcGuideTests(unittest.TestCase):
    def test_guide_matches_the_demo_geometry(self):
        spec=importlib.util.spec_from_file_location('arc_guide',ROOT/'scripts/arc_guide.py')
        g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
        self.assertEqual(g.geometry(1920,1080),(960,1080*.86,1920*.235))
        self.assertEqual(g.geometry(1080,1920),(540,1920*.80,1080*.36))
        self.assertEqual(g.geometry(1920,1080,'full'),(960,1080*1.0,1920*.50))
        self.assertEqual(g.geometry(1920,1080,'0.3,0.84'),(960,1080*.84,1920*.3))
        self.assertEqual(g.geometry(1920,1080,{'size':'large','baseline':.9}),(960,1080*.9,1920*.36))
        with self.assertRaises(ValueError):g.geometry(1920,1080,'huge')
        im=g.guide(1920,1080)
        cx,by,r=g.geometry(1920,1080)
        self.assertEqual(im.getpixel((int(cx),int(by-r/2))),(236,236,236))
        self.assertEqual(im.getpixel((int(cx+r+20),int(by-20))),(128,128,128))

if __name__=='__main__':
    unittest.main()
