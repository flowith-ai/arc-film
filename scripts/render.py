#!/usr/bin/env python3
"""One-command arc-film renderer: shot manifest + music -> beat-locked H.264 MP4.

Three rules make the cut feel steady:
  * One camera for the whole film. Every shot sits under the same very slow push, anchored on the motif, so the arc
    never jumps, pumps or slides at a cut. Shots do not get their own zooms or pans.
  * Every cut lands on the score's beat grid (half-beats in the rush), and the final card lands on the score's hit.
  * Neighbouring shots are levelled toward each other in brightness and colour, so fast cuts do not strobe.
"""
from __future__ import annotations
import argparse, hashlib, json, math, os, shutil, subprocess, sys
from pathlib import Path
from typing import Any
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arc_guide import geometry  # noqa: E402  one source of truth for the motif

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'public' / '.arc-film-cache'
FPS_DEFAULT = 30
SR = 22050
# The onset curve peaks this much before the audible attack (window length and smoothing); measured on clicks.
ONSET_LATENCY = .028
IMAGE_EXT = ('.jpg', '.jpeg', '.png', '.webp')

def run(cmd: list[str], *, capture: bool = False) -> bytes | str:
    p = subprocess.run(cmd, check=True, stdout=subprocess.PIPE if capture else None, stderr=subprocess.PIPE if capture else None)
    return p.stdout if capture else ''

def decoded_audio(path: Path, sr: int = SR) -> np.ndarray:
    raw = run(['ffmpeg','-v','error','-i',str(path),'-vn','-ac','1','-ar',str(sr),'-f','f32le','pipe:1'], capture=True)
    audio = np.frombuffer(raw, dtype='<f4').astype(np.float32)
    if len(audio) < sr * 2:
        raise ValueError('Music must contain at least two seconds of decodable audio.')
    return audio

def onset_curve(audio: np.ndarray, sr: int = SR, win: int = 1024, hop: int = 256) -> tuple[np.ndarray,float,float,float,float]:
    if len(audio) < win:
        audio = np.pad(audio, (0,win-len(audio)))
    frames = np.lib.stride_tricks.sliding_window_view(audio, win)[::hop]
    mag = np.abs(np.fft.rfft(frames * np.hanning(win).astype(np.float32), axis=1))
    logmag = np.log1p(mag)
    diff = np.maximum(0, np.diff(logmag, axis=0))
    # Bass and low-mid transients matter most for edit accents; high bins retain clicks.
    weights = np.ones(diff.shape[1], dtype=np.float32)
    weights[:max(2, int(150/(sr/win)))] *= 1.35
    env = np.sum(diff * weights[None,:], axis=1)
    env = np.convolve(env, np.ones(5,dtype=np.float32)/5, mode='same')
    env -= np.percentile(env, 25)
    env = np.maximum(env, 0)
    peak = float(np.percentile(env, 99.5))
    if peak > 1e-8:
        env = np.clip(env/peak,0,1)
    else:
        env[:] = 0
    dt = hop/sr
    # Estimate the strongest pulse periodicity in a music-tempo range (60–180 BPM).
    centered = env - env.mean()
    size = 1 << (len(centered)*2 - 1).bit_length()
    spec = np.fft.rfft(centered, n=size)
    ac = np.fft.irfft(spec * np.conj(spec))[:len(centered)]
    lo,hi = max(1,round(.333/dt)),min(len(ac)-1,round(1.0/dt))
    if hi <= lo or np.max(ac[lo:hi+1]) <= 0:
        period = .5
    else:
        lags = np.arange(lo,hi+1)
        vals = ac[lags] / np.maximum(ac[0],1e-9)
        vals *= np.where(lags*dt < .39, .95, 1.0)
        # Log-normal tempo prior around 120 BPM: a bar-level or half-time pulse must be much
        # stronger than the beat to win, so 4-on-the-floor scores read as 120, not 60.
        vals *= np.exp(-.5*(np.log2((60/(lags*dt))/120)/1.0)**2)
        lag = int(lags[np.argmax(vals)])
        period = lag*dt
        # Backbeats (snare on 2 and 4) make the half-time lag strongest; below ~80 BPM a
        # clearly present half-period is taken as the beat.
        half = lag//2
        if half >= lo and ac[half] > ac[lag]*(.45 if lag*dt > .75 else .78):
            period = half*dt
    # Choose the beat phase that lands most often on audible transients.
    candidates = max(2, round(period/dt))
    phase_scores=[]
    for phase in range(candidates):
        ids=np.arange(phase,len(env),candidates)
        phase_scores.append(float(env[ids].mean()) if len(ids) else 0)
    phase=int(np.argmax(phase_scores))*dt
    # The lag search is one hop (~12 ms) coarse: over 30 s that drifts by more than a frame. Fit period and phase
    # to the onset peaks found near each predicted beat (sub-hop peak positions, weighted by strength).
    at=np.arange(len(env))*dt
    ks,ts,ws=[],[],[]
    for k in range(int(at[-1]/period)+1):
        c=phase+k*period
        lo_i,hi_i=max(1,int((c-.07)/dt)),min(len(env)-2,int((c+.07)/dt))
        if hi_i<=lo_i:continue
        i=lo_i+int(np.argmax(env[lo_i:hi_i+1]))
        if env[i]<.25:continue
        a_,b_,c_=env[i-1],env[i],env[i+1];den=a_-2*b_+c_
        off=.5*(a_-c_)/den if abs(den)>1e-9 else 0
        ks.append(k);ts.append((i+float(np.clip(off,-.5,.5)))*dt);ws.append(float(env[i]))
    if len(ks)>=8:
        W=np.sqrt(np.array(ws));A=np.vstack([ks,np.ones(len(ks))]).T
        (p_fit,ph_fit),*_=np.linalg.lstsq(A*W[:,None],np.array(ts)*W,rcond=None)
        if abs(p_fit-period)<.02*period:period,phase=float(p_fit),float(ph_fit)
    phase=(phase+ONSET_LATENCY)%period
    bpm=60/period if period else 120
    return env,dt,period,phase,bpm

# ---------------------------------------------------------------- cuts

def beat_grid(total_frames: int, fps: int, env: np.ndarray, dt: float, period: float, phase: float):
    """Frames of the half-beat grid (the beat grid above 150 BPM) inside the film, whether each is on a beat, and
    how strong the score is there."""
    per = 2 if period > .40 else 1
    step = period / per
    ks = np.arange(math.ceil(-phase / step), math.floor((total_frames / fps - phase) / step) + 1)
    times = phase + ks * step
    frames = np.round(times * fps).astype(int)
    keep = (frames >= 1) & (frames <= total_frames - 1)
    ks, times, frames = ks[keep], times[keep], frames[keep]
    frames, first = np.unique(frames, return_index=True)
    ks, times = ks[first], times[first]
    at = np.arange(len(env)) * dt + ONSET_LATENCY
    strength = np.array([float(env[(at >= t - .04) & (at <= t + .04)].max(initial=0)) for t in times])
    return frames, (ks % per == 0), strength, step * fps

def find_hit(audio: np.ndarray, env: np.ndarray, dt: float, total_frames: int, fps: int, sr: int = SR) -> int | None:
    """The score's drop: the first strong step up in loudness after a quieter stretch (riser, breath, hit), where
    the final card belongs (1.4–3.6 s before the end). Loudness, not spectral flux: a noise riser has plenty of
    flux but no weight. Returns the frame where the hit's attack starts, or None when there is no clear hit."""
    T = total_frames / fps
    hop = int(sr * .01)
    step = hop / sr  # ~10 ms
    n = len(audio) // hop
    if n < 100:
        return None
    rms = np.sqrt((audio[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)
    loud = float(np.percentile(rms, 90)) or 1e-6
    cands = []
    for j in range(max(70, int((T - 3.6) / step)), min(n - 30, int((T - 1.4) / step) + 1)):
        if rms[j] < 1.6 * rms[j - 1] and rms[j] < 1.6 * rms[j - 2]:
            continue  # only where the level steps up
        before, after = float(rms[j - 70:j - 4].mean()), float(rms[j:j + 30].mean())
        peak = float(rms[j:j + 12].max())
        if after >= .3 * loud and after / (before + .01 * loud) >= 3:
            cands.append((j, peak))
    if not cands:
        return None
    top = max(p for _, p in cands)
    j, peak = next(c for c in cands if c[1] >= .6 * top)  # the first strong one, not the loudest tail after it
    while j > 1 and rms[j - 1] > .35 * peak:  # back to where the attack starts
        j -= 1
    return int(round(j * step * fps))

def _dp_segment(targets, weights, start, end, gf, on, strength, beat_f, step_f, min_gap):
    """Choose len(targets)-1 cuts on grid frames inside (start, end)."""
    K = len(targets)
    if K == 1:
        return []
    sel = (gf > start + min_gap - 1) & (gf < end - min_gap + 1)
    g, o, s = gf[sel].astype(float), on[sel], strength[sel]
    M = len(g)
    if M < K - 1:
        return None
    INF = 1e12
    def dur(i, d):
        t = targets[i]
        return weights[i] * ((d - t) / max(t, step_f)) ** 2
    def point(i):
        off = (~o) & (targets[i] > .75 * beat_f)  # a cut on the "and" only in the rush
        return .6 * off - .5 * s
    prev = dur(0, g - start) + point(0)
    prev[g - start < min_gap] = INF
    D = g[None, :] - g[:, None]
    bad = D < min_gap
    backs = []
    for i in range(1, K - 1):
        c = prev[:, None] + dur(i, D)
        c[bad] = INF
        arg = np.argmin(c, axis=0)
        prev = c[arg, np.arange(M)] + point(i)
        backs.append(arg)
    last = prev + dur(K - 1, end - g)
    last[end - g < min_gap] = INF
    j = int(np.argmin(last))
    if last[j] >= INF / 2:
        return None
    idx = [j]
    for arg in reversed(backs):
        j = int(arg[j]); idx.append(j)
    return [int(g[k]) for k in reversed(idx)]

# The rhythm, in seconds where it is a hold and in beats where it is a pulse (docs/STYLE.md section 1).
# `dip`: the one soft transition. The climax sinks to black over its last `dip` seconds and the bridge rises out of
# black (a little faster), so the peak burns out instead of being cut off. Two pictures are never on screen at once:
# a cross-dissolve of two arcs of different sizes reads as a double exposure. The name lands on the hit, a hard cut.
RHYTHM = {'opener': 1.75, 'climax': 2.4, 'bridge': 1.4, 'final': 2.6, 'dip': .5}
# A generated clip may be enlarged this much about the motif to fill the frame once it sits on its still; a clip
# that needs more was reframed by the video model, and the shot uses its still instead (never the two pasted together).
CLIP_ZOOM_LIMIT = 1.08

def _rhythm_targets(count: int, frames: float, beat_f: float, fps: int) -> list[float]:
    """Opener, then build shots of 2 beats, body shots of 1 beat and rush shots of half a beat, in that order,
    filling `frames`. The counts come from the time available, so every film keeps the same shape."""
    opener = float(np.clip(round(RHYTHM['opener'] * fps / beat_f), 3, 4)) * beat_f
    if count == 1:
        return [frames]
    M = count - 1
    A = (frames - opener) / beat_f                     # beats left after the opener
    z = int(min(M, 2 * np.clip(round(M * .09), 2, 4)))  # rush: 4, 6 or 8 flashes (even: it starts on a beat)
    x = A - .5 * z - (M - z)                            # 2-beat build shots
    if x < 0:                                           # more shots than time: more of them become flashes
        x, z = 0, int(min(M, max(z, 2 * math.ceil(M - A))))
    x = int(min(round(x), M - z))
    y = M - z - x                                       # 1-beat body shots
    long = 2.0
    if y == 0 and x > 0:                                # few shots: the build shots hold longer
        long = max(2.0, (A - .5 * z) / x)
    return [opener] + [long * beat_f] * x + [beat_f] * y + [.5 * beat_f] * z

def plan_cuts(count: int, total_frames: int, fps: int, env: np.ndarray, dt: float, period: float, phase: float, *,
              hit: int | None = None, beats: list[float | None] | None = None, explicit: list[int] | None = None,
              rhythm: dict[str, float] | None = None) -> list[int]:
    """Shot boundaries [0, …, total_frames]. The last three shots are the climax (the biggest image, held), the
    bridge (in the score's breath) and the final card (on the hit); everything before them accelerates. Every cut
    is on the beat grid; the final card starts on the hit when the score has one."""
    if count < 2 or total_frames < count * 4:
        raise ValueError('Need at least two shots and four frames per shot.')
    R = {**RHYTHM, **(rhythm or {})}
    gf, on, strength, step_f = beat_grid(total_frames, fps, env, dt, period, phase)
    beat_f = period * fps
    min_gap = max(4, min(round(.16 * fps), int(step_f) - 1))
    if explicit:
        if len(explicit) != count + 1 or explicit[0] != 0 or explicit[-1] != total_frames:
            raise ValueError(f'cutFrames must hold {count + 1} frames from 0 to {total_frames}.')
        cuts = [0]
        for c in explicit[1:-1]:
            j = int(np.argmin(np.abs(gf - c))) if len(gf) else -1
            snapped = int(gf[j]) if j >= 0 and abs(gf[j] - c) <= step_f / 2 + .5 else int(c)
            cuts.append(max(snapped, cuts[-1] + 1))
        if any(b <= a for a, b in zip(cuts, cuts[1:] + [total_frames])):
            raise ValueError('cutFrames collide after snapping to the beat grid.')
        return cuts + [total_frames]
    beats = beats or [None] * count

    def pick(target: float, lo: float, hi: float) -> int | None:
        """The grid point nearest `target` in [lo, hi]: on the beat, on a strong accent when one is near."""
        cand = np.where((gf >= lo) & (gf <= hi))[0]
        if not len(cand):
            return None
        c = ((gf[cand] - target) / (.5 * beat_f)) ** 2 + .6 * (~on[cand]) - .5 * strength[cand]
        return int(gf[cand[int(np.argmin(c))]])

    def hold(i: int, seconds: float) -> float:
        return float(beats[i]) * beat_f if beats[i] else seconds * fps

    tail: list[int] = []   # starts of the closing shots, earliest first
    if count >= 4:
        if hit is not None and fps * 1.2 <= total_frames - hit and hit >= (count - 1) * 5:
            final = hit
        else:
            want = total_frames - hold(count - 1, R['final'])
            final = pick(want, want - .6 * fps, want + .6 * fps)
        if final is not None:
            want = final - hold(count - 2, R['bridge'])
            bridge = pick(want, final - 1.9 * fps, final - .9 * fps)
            if bridge is not None:
                tail = [bridge, final]
                if count >= 7 and R['climax'] > 0:
                    want = bridge - hold(count - 3, R['climax'])
                    climax = pick(want, want - .5 * fps, want + .5 * fps)
                    if climax is not None and climax > (count - 3) * 5:
                        tail = [climax, bridge, final]
    rest = count - len(tail)
    end = tail[0] if tail else total_frames
    t = _rhythm_targets(rest, end, beat_f, fps)
    # The opener carries the title: keep it readable. The rush flashes stay flashes, so it runs straight into the
    # climax; spare time goes to the longer shots instead.
    w = [4.0] + [3.0 if x < .75 * beat_f else 1.0 for x in t[1:]]
    for i in range(rest):
        if beats[i]:
            t[i] = float(beats[i]) * beat_f; w[i] = 25.0
    cuts = _dp_segment(t, w, 0, end, gf, on, strength, beat_f, step_f, min_gap)
    if cuts is None:
        # More shots than grid points: even spacing, still monotonic.
        cuts = [round(x) for x in np.linspace(0, end, rest + 1)[1:-1]]
    return [0, *cuts, *tail, total_frames]

def assign_cut_frames(count: int, total_frames: int, fps: int, env: np.ndarray, dt: float, period: float, phase: float) -> list[int]:
    """Backward-compatible name for plan_cuts without a hit."""
    return plan_cuts(count, total_frames, fps, env, dt, period, phase)

# ---------------------------------------------------------------- pictures

def image_brightness(image: Image.Image, area: list[float] | None = None) -> float:
    image=image.convert('RGB')
    w,h=image.size
    x,y,cw,ch=area or [.22,.10,.56,.23]
    crop=image.crop((int(x*w),int(y*h),int((x+cw)*w),int((y+ch)*h))).convert('RGB').resize((40,24))
    arr=np.asarray(crop,dtype=np.float32)/255
    lum=.2126*arr[:,:,0]+.7152*arr[:,:,1]+.0722*arr[:,:,2]
    return float(np.percentile(lum,82))

def scrim_opacity(brightness: float) -> float:
    """Map a bright title-zone reading to a stronger dark title scrim."""
    return float(np.clip(.20 + (brightness-.28)*.90, .18, .86))

def materialize(src: Path, public_cache: Path, crop: list[float] | None, output_size: tuple[int,int], superres: str | None) -> tuple[str, int, int]:
    digest=hashlib.sha1((str(src.resolve())+str(src.stat().st_mtime_ns)+str(crop)+str(output_size)+str(superres)+'v2').encode()).hexdigest()[:12]
    ext=src.suffix.lower() or '.bin'
    if ext in IMAGE_EXT and not crop and not superres:
        with Image.open(src) as im:return str(src.resolve()),im.width,im.height
    target=public_cache/f'{digest}{ext}'
    if target.exists():
        if ext in IMAGE_EXT:
            with Image.open(target) as im:return str(target.resolve()),im.width,im.height
        return str(target.resolve()),0,0
    if ext in IMAGE_EXT:
        with Image.open(src) as original:
            im=original.convert('RGB')
            if crop:
                if len(crop)!=4 or any(v<0 or v>1 for v in crop) or crop[0]+crop[2]>1 or crop[1]+crop[3]>1:
                    raise ValueError(f'Invalid normalized crop for {src}: {crop}')
                w,h=im.size;x,y,cw,ch=crop
                im=im.crop((round(x*w),round(y*h),round((x+cw)*w),round((y+ch)*h)))
                tw,th=output_size
                if superres:
                    tmp=public_cache/f'{digest}.crop.png';im.save(tmp)
                    up=public_cache/f'{digest}.sr.png'
                    subprocess.run([superres,'-i',str(tmp),'-o',str(up),'-n','realesrgan-x4plus','-s','2'],check=True)
                    im=Image.open(up).convert('RGB')
                else:
                    scale=min(2.0,max(1.0,min(tw/im.width,th/im.height)))
                    if scale>1.01:
                        im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS)
                        im=im.filter(ImageFilter.UnsharpMask(radius=1.15,percent=115,threshold=3))
            target.parent.mkdir(parents=True,exist_ok=True)
            im.save(target,quality=96,subsampling=0,optimize=True)
        with Image.open(target) as im:return str(target.resolve()),im.width,im.height
    return str(src.resolve()),0,0

def placement(sw: int, sh: int, width: int, height: int, motif: tuple[float,float,float], arc: dict | None) -> np.ndarray:
    """3x3 matrix from source pixels to frame pixels. With an `arc` the source's own round thing is laid onto the
    film's motif; without one the source fills the frame (it was composed on the guide)."""
    if arc:
        cx, by, R = motif
        s = R / (float(arc['r']) * sw)
        return np.array([[s, 0, cx - s * float(arc['x']) * sw], [0, s, by - s * float(arc['y']) * sh], [0, 0, 1]])
    s = max(width / sw, height / sh)
    return np.array([[s, 0, (width - s * sw) / 2], [0, s, (height - s * sh) / 2], [0, 0, 1]])

def covers(P: np.ndarray, sw: int, sh: int, width: int, height: int) -> bool:
    inv = np.linalg.inv(P)
    corners = np.array([[0, 0, 1], [width, 0, 1], [0, height, 1], [width, height, 1]], dtype=float).T
    x, y = (inv @ corners)[:2]
    return bool(x.min() >= -.5 and y.min() >= -.5 and x.max() <= sw + .5 and y.max() <= sh + .5)

def camera(frame: int, total: int, motif: tuple[float,float,float], push: float, overscan: float) -> np.ndarray:
    """The film's one camera: a constant-speed push anchored on the motif's centre, shared by every shot."""
    c = 1 + overscan + push * frame / max(1, total - 1)
    cx, by, _ = motif
    return np.array([[c, 0, cx * (1 - c)], [0, c, by * (1 - c)], [0, 0, 1]])

def read_video(path: str, start_s: float, n: int) -> list[np.ndarray]:
    import cv2
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise RuntimeError(f'Could not decode video source {path}')
    cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, start_s) * 1000)
    frames = []
    while len(frames) < n:
        ok, bgr = cap.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    cap.release()
    if not frames:
        raise RuntimeError(f'Video source {path} has no frames after {start_s:.2f}s.')
    while len(frames) < n:  # hold the last frame when the clip is shorter than the shot
        frames.append(frames[-1])
    return frames

def align_to_still(frame: np.ndarray, still: np.ndarray) -> np.ndarray | None:
    """Similarity (3x3) from a clip's first frame to the still it was made from. Video models often hand back a
    slightly tighter or shifted shot; this puts the clip back on the still, and so on the motif."""
    import cv2
    def gray(a):
        k = 960 / a.shape[1]
        return cv2.cvtColor(cv2.resize(a, (960, round(a.shape[0] * k)), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY), k
    g1, k1 = gray(frame); g2, k2 = gray(still)
    orb = cv2.ORB_create(3000)
    a, da = orb.detectAndCompute(g1, None); b, db = orb.detectAndCompute(g2, None)
    if da is None or db is None or len(a) < 30 or len(b) < 30:
        return None
    m = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(da, db)
    if len(m) < 30:
        return None
    p1 = np.float32([a[x.queryIdx].pt for x in m]) / k1
    p2 = np.float32([b[x.trainIdx].pt for x in m]) / k2
    A, inl = cv2.estimateAffinePartial2D(p1, p2, method=cv2.RANSAC, ransacReprojThreshold=4.0, maxIters=4000)
    if A is None or int(inl.sum()) < 25:
        return None
    s = math.hypot(A[0, 0], A[1, 0])
    if not .5 < s < 2.0:
        return None
    return np.vstack([A, [0, 0, 1]])

def stabilizer(frames: list[np.ndarray], keep_out: tuple[float,float,float] | None) -> list[np.ndarray]:
    """Per-frame 3x3 corrections that cancel a clip's camera drift and wobble (translation and scale), so the motif
    stays put while the things in it move. Features on the motif itself are ignored: a spinning wheel or a reaching
    hand is the action, not the camera."""
    import cv2
    n = len(frames)
    eye = [np.eye(3) for _ in range(n)]
    if n < 3:
        return eye
    h, w = frames[0].shape[:2]
    k = 640 / w
    small = [cv2.cvtColor(cv2.resize(f, (640, round(h * k)), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY) for f in frames]
    mask = np.full(small[0].shape, 255, np.uint8)
    if keep_out:
        cx, cy, r = keep_out
        cv2.circle(mask, (round(cx * k), round(cy * k)), round(r * k * 1.15), 0, -1)
    track = [np.eye(3)]
    for i in range(1, n):
        prev, cur = small[i - 1], small[i]
        pts = cv2.goodFeaturesToTrack(prev, 400, .01, 8, mask=mask)
        step = np.eye(3)
        if pts is not None and len(pts) >= 20:
            nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, cur, pts, None)
            good = st.reshape(-1) == 1
            if good.sum() >= 20:
                A, inl = cv2.estimateAffinePartial2D(nxt[good], pts[good], method=cv2.RANSAC, ransacReprojThreshold=2.0)
                if A is not None and int(inl.sum()) >= 15:
                    s = math.hypot(A[0, 0], A[1, 0])
                    if .97 < s < 1.03:
                        step = np.array([[s, 0, A[0, 2] / k], [0, s, A[1, 2] / k], [0, 0, 1]])
        track.append(track[-1] @ step)   # frame i -> frame 0
    return track

def grade_luts(samples: list[np.ndarray], level: float, unify: float) -> list[np.ndarray | None]:
    """Per-shot, per-channel tone curves (gammas, so black and white stay put) that pull each shot's brightness and
    colour toward its neighbours'. level/unify are 0..1 shares of the way to the local average."""
    if not samples or (level <= 0 and unify <= 0):
        return [None] * len(samples)
    m = np.array([s.reshape(-1, 3).mean(0) / 255 for s in samples]).clip(.02, .98)
    lw = np.array([.2126, .7152, .0722])
    L = m @ lw
    n = len(m)
    out = []
    for i, s in enumerate(samples):
        lo, hi = max(0, i - 2), min(n, i + 3)
        T = m[lo:hi].mean(0); TL = float(T @ lw)
        Ld = L[i] ** (1 - level) * TL ** level
        chroma = (m[i] / L[i]) ** (1 - unify) * (T / TL) ** unify
        want = np.clip(Ld * chroma, .02, .98)
        x = s.reshape(-1, 3).astype(np.float32) / 255
        lut = np.empty((256, 3), np.uint8)
        for c in range(3):
            a, b = .6, 1.6  # mean(x^g) falls as g rises: bisect for the gamma that hits the wanted mean
            for _ in range(22):
                g = (a + b) / 2
                if float((x[:, c] ** g).mean()) > want[c]: a = g
                else: b = g
            g = float(np.clip((a + b) / 2, .7, 1.45))
            lut[:, c] = np.clip(255 * (np.arange(256) / 255) ** g + .5, 0, 255).astype(np.uint8)
        out.append(lut)
    return out

def apply_lut(frame: np.ndarray, lut: np.ndarray | None) -> np.ndarray:
    if lut is None:
        return frame
    import cv2
    return cv2.merge([cv2.LUT(frame[:, :, c], lut[:, c]) for c in range(3)])

# ---------------------------------------------------------------- titles

def locate_font(family: str, fallback: str) -> str:
    # 1) explicit override, 2) a font dropped into fonts/, 3) fontconfig, 4) common system paths.
    cjk=family.startswith('Noto')
    override=os.environ.get('ARC_FILM_CJK_FONT' if cjk else 'ARC_FILM_LATIN_FONT')
    if override:
        if Path(override).is_file():return override
        raise FileNotFoundError(f'Font override not found: {override}')
    keys=('serif','cjk','sc','song','ming') if cjk else ('inter','sans','helvetica','arial')
    for f in sorted((ROOT/'fonts').glob('*')):
        if f.suffix.lower() in ('.ttf','.otf','.ttc','.otc') and any(k in f.name.lower() for k in keys):
            return str(f)
    if shutil.which('fc-match'):
        try:
            found=subprocess.check_output(['fc-match','-f','%{file}',family],text=True).strip()
            if found and Path(found).is_file():return found
        except subprocess.CalledProcessError:
            pass
    candidates=[fallback]
    if family.startswith('Noto'):
        candidates += [
            '/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc',
            '/usr/share/fonts/noto-cjk/NotoSerifCJK-Regular.ttc',
            '/System/Library/Fonts/Supplemental/Songti.ttc',
            '/Library/Fonts/NotoSerifCJK-Regular.ttc',
            'C:/Windows/Fonts/NotoSerifCJK-Regular.ttc',
            'C:/Windows/Fonts/simsun.ttc',
        ]
    else:
        candidates += [
            '/usr/share/fonts/truetype/inter/Inter-Medium.ttf',
            '/Library/Fonts/Inter.ttc',
            '/Library/Fonts/Inter-Regular.otf',
            '/System/Library/Fonts/Helvetica.ttc',
            '/System/Library/Fonts/Supplemental/Arial.ttf',
            '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
            'C:/Windows/Fonts/Inter-Regular.otf',
            'C:/Windows/Fonts/arial.ttf',
        ]
    for candidate in candidates:
        if Path(candidate).is_file():return candidate
    raise FileNotFoundError(f'Could not find a font for {family}. Install Noto Serif CJK and Inter, put the files in fonts/, '
                            'or set ARC_FILM_CJK_FONT / ARC_FILM_LATIN_FONT.')

def font_for(path: str, size: int, cjk: bool, weight: int = 500) -> ImageFont.FreeTypeFont:
    if cjk and path.lower().endswith(('.ttc','.otc')):
        try:font=ImageFont.truetype(path,size,index=2)
        except OSError:font=ImageFont.truetype(path,size,index=0)
    else:
        font=ImageFont.truetype(path,size)
    # Variable fonts open at their default instance, often ExtraLight: pin a readable weight.
    try:
        axes=font.get_variation_axes()
        values=[]
        for ax in axes:
            name=ax.get('name',b'');name=name.decode('latin-1') if isinstance(name,bytes) else str(name)
            lo,hi=ax.get('minimum',0),ax.get('maximum',0)
            values.append(max(lo,min(hi,weight)) if 'weight' in name.lower() else ax.get('default',lo))
        if values:font.set_variation_by_axes(values)
    except (OSError,AttributeError,KeyError):
        pass
    return font

def title_overlay(shot: dict[str,Any], language: str, width: int, height: int) -> Image.Image | None:
    """Title block above the motif: a small amber rule, the main line, and in `both` a small English line under the
    Chinese. Drawn at 2x with letter spacing and a soft shadow (no hard outline), then downsampled."""
    zh,en=shot['titleZh'],shot['titleEn']
    if not (zh or en):
        return None
    portrait=height>width;final=shot['outro'];k=2
    top=(.185 if final else .155) if portrait else (.19 if final else .205)
    if language=='en':lines=[(en or zh,not en,'main')]
    elif language=='zh':lines=[(zh or en,bool(zh),'main')]
    else:lines=[(zh or en,bool(zh),'main')]+([(en,False,'sub')] if zh and en else [])
    size={('main',True):(88 if final else 72),('main',False):(93 if final else 69),('sub',False):(43 if final else 38),('sub',True):38}
    if portrait:size={key:round(v*.9) for key,v in size.items()}
    cjk_path=locate_font('Noto Serif CJK SC','/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc')
    latin_path=locate_font('Inter','/usr/share/fonts/opentype/inter/Inter-Medium.otf')
    canvas=Image.new('RGBA',(width*k,height*k),(0,0,0,0));d=ImageDraw.Draw(canvas)
    cx=width*k/2;y=top*height*k
    rule=(250,207,143,235);half=(110 if final else 86)*k/2
    d.line((cx-half,y-30*k,cx-15,y-30*k),fill=rule,width=2*k);d.line((cx+15,y-30*k,cx+half,y-30*k),fill=rule,width=2*k)
    d.ellipse((cx-3.5*k,y-33.5*k,cx+3.5*k,y-26.5*k),fill=rule)
    for text,cjk,role in lines:
        font=font_for(cjk_path if cjk else latin_path,size[(role,cjk)]*k,cjk,weight=600 if cjk else 500)
        track=(5 if cjk else 1.2)*k*(1.3 if final else 1)
        adv=[font.getlength(ch) for ch in text];w=sum(adv)+track*(len(text)-1);x=cx-w/2
        asc=font.getbbox(text,anchor='ls')[1]
        base=y-asc
        colour=(255,249,233,255) if role=='main' else (255,241,214,245)
        for ch,a in zip(text,adv):
            d.text((x,base),ch,font=font,fill=colour,anchor='ls');x+=a+track
        y=base+font.getbbox(text,anchor='ls')[3]+(14 if role=='main' else 8)*k
    alpha=canvas.getchannel('A')
    shadow=Image.new('RGBA',canvas.size,(4,7,12,0));shadow.putalpha(alpha.filter(ImageFilter.GaussianBlur(9*k)).point(lambda v:round(v*.75)))
    out=Image.new('RGBA',canvas.size,(0,0,0,0));out.alpha_composite(shadow,(0,3*k));out.alpha_composite(canvas)
    return out.resize((width,height),Image.Resampling.LANCZOS)

# ---------------------------------------------------------------- plan

def render_plan(manifest_path: Path,args: argparse.Namespace) -> dict[str,Any]:
    data=json.loads(manifest_path.read_text(encoding='utf-8'))
    shots=data.get('shots',[])
    if len(shots)<2: raise ValueError('The shot list needs at least two shots.')
    if len(shots)>120: raise ValueError('Maximum 120 shots per film.')
    audio_src=(manifest_path.parent/data['music']).resolve()
    if not audio_src.is_file(): raise FileNotFoundError(f'Music not found: {audio_src}')
    audio=decoded_audio(audio_src)
    env,delt,period,phase,bpm=onset_curve(audio)
    duration=float(getattr(args,'duration',None) or data.get('durationSeconds',20))
    if not 20<=duration<=30: raise ValueError('Film duration must be between 20 and 30 seconds.')
    fps=getattr(args,'fps',0) or int(data.get('fps',FPS_DEFAULT));total=round(duration*fps)
    aspect=getattr(args,'aspect','16:9')
    width,height=(1920,1080) if aspect=='16:9' else (1080,1920)
    motif=geometry(width,height,data.get('motif') or 'medium')  # one size per film: docs/STYLE.md section 2
    cam=data.get('camera') or {}
    push=float(cam.get('push',.04));overscan=float(cam.get('overscan',.02))
    grade=data.get('grade') or {}
    level=float(grade.get('level',.6));unify=float(grade.get('unify',.3))
    # "hit": seconds pins the final card; false turns it off; absent finds the score's drop.
    hit_spec=data.get('hit',True)
    if hit_spec is False:hit=None
    elif isinstance(hit_spec,(int,float)) and not isinstance(hit_spec,bool):hit=int(round(float(hit_spec)*fps))
    else:hit=find_hit(audio,env,delt,total,fps)
    explicit=data.get('cutFrames')
    boundaries=plan_cuts(len(shots),total,fps,env,delt,period,phase,hit=hit,beats=[s.get('beats') for s in shots],explicit=explicit,
                         rhythm=data.get('rhythm'))
    plan=[];undersized=[];soft=[]
    for i,s in enumerate(shots):
        srcinfo=s.get('source',{})
        if isinstance(srcinfo,str):srcinfo={'type':'image','src':srcinfo}
        name=srcinfo.get('src') or srcinfo.get('source')
        vertical=srcinfo.get('sourceVertical') or s.get('sourceVertical')
        if aspect=='9:16' and vertical:name=vertical
        source_path=(manifest_path.parent/name).resolve()
        if not source_path.is_file():raise FileNotFoundError(f"Shot {s.get('id',i+1)} source not found: {source_path}")
        source_type=srcinfo.get('type') or ('image' if source_path.suffix.lower() in IMAGE_EXT else 'video')
        crop=srcinfo.get('crop') if name==srcinfo.get('src') else None
        asset,w0,h0=materialize(source_path,CACHE,crop,(width,height),getattr(args,'superres',None))
        arc=srcinfo.get('arc') or s.get('arc')
        still=s.get('still') if source_type=='video' else None
        if still and not (manifest_path.parent/still).is_file():still=None
        start,end=boundaries[i],boundaries[i+1]
        title=s.get('title',{})
        if isinstance(title,str):title={'zh':title,'en':title}
        if source_type=='image' and w0 and h0:
            if not arc and (w0<width*.70 or h0<height*.70):undersized.append(f"{s.get('id',i+1)} ({w0}×{h0})")
            if arc:
                scale=motif[2]/(float(arc['r'])*w0)*(1+overscan+push)
                if scale>1.6:soft.append(f"{s.get('id',i+1)} (×{scale:.1f})")
        plan.append({'id':str(s.get('id',i+1)),'from':start,'duration':end-start,'sourceType':source_type,
          'asset':asset,'videoFrom':float(srcinfo.get('from',0)),'still':str((manifest_path.parent/still).resolve()) if still else None,
          'arc':arc,'stabilize':srcinfo.get('stabilize',True),'titleZh':title.get('zh',''),'titleEn':title.get('en',''),
          'titleArea':s.get('title_area'),'outro':bool(s.get('outro',False))})
    if undersized:
        short=', '.join(undersized[:8]) + ('…' if len(undersized)>8 else '')
        print(f"Warning: {len(undersized)} still source(s) are small for {aspect}: {short}. Generate native-ratio stills or use --superres.",file=sys.stderr)
    if soft:
        print(f"Warning: {len(soft)} found picture(s) are enlarged a lot to meet the motif and may look soft: {', '.join(soft[:8])}.",file=sys.stderr)
    R=({**RHYTHM,**(data.get('rhythm') or {})})
    dip=float(R.get('dip',R.get('dissolve',0)) or 0)
    fades={}   # shot index -> (frames out at its end, frames in at its start)
    if dip>0 and len(plan)>=7 and float(R['climax'])>0:
        c,b=len(plan)-3,len(plan)-2
        out=min(round(dip*fps),int(plan[c]['duration']*.4));inn=min(round(.6*dip*fps),int(plan[b]['duration']*.3))
        if out>=3 and inn>=2:fades={c:(out,0),b:(0,inn)}
    on=beat_grid(total,fps,env,delt,period,phase)[0]
    off=[c for c in boundaries[1:-1] if c!=hit and not np.any(np.abs(on-c)<=0)]
    return {'shots':plan,'audio':str(audio_src),'width':width,'height':height,'fps':fps,'frames':total,
            'motif':motif,'camera':{'push':push,'overscan':overscan},'grade':{'level':level,'unify':unify},'fades':fades,
            'analysis':{'estimatedBpm':round(bpm,2),'beatPeriodSeconds':round(period,4),'phaseSeconds':round(phase,4),
                        'hitFrame':hit,'cutFrames':boundaries,'cutsOffGrid':len(off),
                        'dipFrames':{plan[k]['id']:{'out':o,'in':i} for k,(o,i) in fades.items()},
                        'motif':{'cx':round(motif[0],1),'baseline':round(motif[1],1),'radius':round(motif[2],1)}}}

# ---------------------------------------------------------------- render

def zoom_about(z: float, anchor: tuple[float,float]) -> np.ndarray:
    ax, ay = anchor
    return np.array([[z, 0, ax * (1 - z)], [0, z, ay * (1 - z)], [0, 0, 1]])

def cover_zoom(M: np.ndarray, sw: int, sh: int, width: int, height: int, anchor: tuple[float,float], limit: float = 4.0) -> float:
    """Smallest enlargement about `anchor` (frame pixels) after which the picture placed by M fills the frame;
    inf when even `limit` is not enough."""
    if covers(M, sw, sh, width, height):
        return 1.0
    if not covers(zoom_about(limit, anchor) @ M, sw, sh, width, height):
        return math.inf
    lo, hi = 1.0, limit
    for _ in range(32):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if covers(zoom_about(mid, anchor) @ M, sw, sh, width, height) else (mid, hi)
    return hi

def _still_prep(path: str, arc: dict | None, plan: dict[str,Any]) -> tuple[list[np.ndarray], np.ndarray]:
    import cv2
    W,H=plan['width'],plan['height']
    with Image.open(path) as im:src=np.asarray(im.convert('RGB'))
    P=placement(src.shape[1],src.shape[0],W,H,plan['motif'],arc)
    # Pre-shrink big stills once (area filter) so the per-frame warp never minifies: no shimmer on fine texture.
    s=P[0,0]*(1+plan['camera']['overscan'])
    if s<.98:
        src=cv2.resize(src,(round(src.shape[1]*s),round(src.shape[0]*s)),interpolation=cv2.INTER_AREA)
        P=P@np.diag([1/s,1/s,1])
    return [src],P

def prepare_shot(shot: dict[str,Any], plan: dict[str,Any]) -> dict[str,Any]:
    """Source pixels, the matrix that puts them on the motif, and stabilisation for clips. One source per frame,
    always: a clip is never laid over its still (the seam shows: half the picture moves, half is frozen)."""
    import cv2
    W,H=plan['width'],plan['height'];motif=plan['motif']
    n=shot['duration'];anchor=(motif[0],motif[1]);used='still'
    C0=camera(shot['from'],plan['frames'],motif,plan['camera']['push'],plan['camera']['overscan'])
    report=plan.setdefault('sourceReport',{});say=shot['id'] not in report   # prepared twice (grade sample, render): warn once
    if shot['sourceType']=='image':
        frames,P=_still_prep(shot['asset'],shot['arc'],plan);stab=[np.eye(3)];z=1.0
    else:
        frames=read_video(shot['asset'],shot['videoFrom'],n)
        fh,fw=frames[0].shape[:2];why=None
        if shot['arc']:
            P=placement(fw,fh,W,H,motif,shot['arc'])
        elif shot['still']:
            with Image.open(shot['still']) as im:st=np.asarray(im.convert('RGB'))
            A=align_to_still(frames[0],st)
            P=placement(st.shape[1],st.shape[0],W,H,motif,None)@A if A is not None else None
            if A is None:why='its first frame does not match the still'
        else:
            P=placement(fw,fh,W,H,motif,None)
        stab=[np.eye(3)]*n;z=math.inf
        if P is not None:
            if shot['stabilize']:
                inv=np.linalg.inv(P);cx,by,R=motif
                c=inv@np.array([cx,by,1.0]);keep=(c[0],c[1],R/P[0,0])
                stab=stabilizer(frames,keep)
            z=max(cover_zoom(C0@P@S,fw,fh,W,H,anchor) for S in stab)
            if z>CLIP_ZOOM_LIMIT and not shot['still'] and not shot['arc'] and shot['stabilize']:
                # No still to fall back on: keep the clip's own (small) drift rather than shrink it.
                stab=[np.eye(3)]*n;z=cover_zoom(C0@P,fw,fh,W,H,anchor)
            if z>CLIP_ZOOM_LIMIT and why is None:
                why=(f'it would need ×{z:.2f} to fill the frame on the motif (limit ×{CLIP_ZOOM_LIMIT})' if math.isfinite(z)
                     else 'it is much tighter than, or shifted from, its still')
        if z<=CLIP_ZOOM_LIMIT:
            used='clip'
            if z>1:P=zoom_about(z,anchor)@P
        elif shot['still'] and not shot['arc']:
            if say:print(f"Warning: shot {shot['id']}: the clip was reframed by the video model ({why}); the shot uses its still. "
                  "Regenerate the clip with the locked-camera prompt (SKILL.md) for motion here.",file=sys.stderr)
            frames,P=_still_prep(shot['still'],None,plan);stab=[np.eye(3)];z=1.0
        elif P is None:
            raise RuntimeError(f"shot {shot['id']}: clip could not be placed")
    fh,fw=frames[0].shape[:2]
    report[shot['id']]={'source':shot['sourceType'] if used=='clip' or shot['sourceType']=='image' else 'still (clip dropped)',
                        'zoom':round(float(z),3) if math.isfinite(z) else None}
    fill=None
    if not all(covers(C0@P@S,fw,fh,W,H) for S in stab[::max(1,len(stab)//8)]):
        # A found picture smaller than the frame once its circle is on the motif: a soft, darkened copy fills the edges.
        Pc=placement(fw,fh,W,H,motif,None)
        bg=cv2.warpAffine(frames[0],Pc[:2],(W,H),flags=cv2.INTER_AREA)
        fill=('flat',(cv2.GaussianBlur(bg,(0,0),W/40)*.55).astype(np.uint8),None)
        if say:print(f"Warning: shot {shot['id']}: the found picture does not fill the frame once its circle is on the motif; "
              "the edges are a soft copy. Use a wider photo or extend it (canvas expand), then fit again.",file=sys.stderr)
    return {'frames':frames,'P':P,'stab':stab,'fill':fill}

def frame_at(prep: dict[str,Any], local: int, global_frame: int, plan: dict[str,Any]) -> np.ndarray:
    import cv2
    W,H=plan['width'],plan['height']
    src=prep['frames'][min(local,len(prep['frames'])-1)]
    S=prep['stab'][min(local,len(prep['stab'])-1)]
    M=camera(global_frame,plan['frames'],plan['motif'],plan['camera']['push'],plan['camera']['overscan'])@prep['P']@S
    if prep['fill'] is None:
        return cv2.warpAffine(src,M[:2],(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT_101)
    under=prep['fill'][1]
    out=cv2.warpAffine(src,M[:2],(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT)
    mask=cv2.warpAffine(np.full(src.shape[:2],255,np.uint8),M[:2],(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
    m=cv2.GaussianBlur(cv2.erode(mask,np.ones((9,9),np.uint8)),(0,0),6.0)
    m=m.astype(np.float32)[...,None]/255
    m=np.clip((m-.02)/.98,0,1)
    return (out*m+under*(1-m)+.5).astype(np.uint8)

def output_paths(base: Path, languages: list[str]) -> dict[str,Path]:
    if len(languages)==1:return {languages[0]:base}
    return {lang:base.with_name(f'{base.stem}-{lang}{base.suffix}') for lang in languages}

def render_mp4(plan: dict[str,Any], output: Path | dict[str,Path], crf: int=18, poster: Path | None=None) -> dict[str,Any]:
    try:import cv2
    except ImportError as exc:raise RuntimeError('Install project requirements with: python3 -m pip install -r requirements.txt') from exc
    width,height,fps=plan['width'],plan['height'],plan['fps']
    total=plan['frames'];duration=total/fps
    outputs=output if isinstance(output,dict) else {plan['language']:output}
    encoders={}
    for lang,path in outputs.items():
        cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{height}','-r',str(fps),'-i','pipe:0',
             '-i',plan['audio'],'-map','0:v:0','-map','1:a:0','-frames:v',str(total),'-t',f'{duration:.6f}',
             '-c:v','libx264','-preset','medium','-crf',str(crf),'-pix_fmt','yuv420p',
             '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
             '-c:a','aac','-b:a','192k','-movflags','+faststart',str(path)]
        encoders[lang]=(subprocess.Popen(cmd,stdin=subprocess.PIPE),cmd)
    yy,xx=np.mgrid[0:height,0:width].astype(np.float32)
    radius=np.sqrt(((xx-width/2)/(width*.72))**2+((yy-height/2)/(height*.78))**2)
    vignette=np.clip(1-.22*np.clip((radius-.42)/.75,0,1)**2, .76,1)
    y=np.arange(height,dtype=np.float32)/height
    a,b=(.20,.50) if height>width else (.24,.60)
    ramp=np.clip((y-a)/(b-a),0,1);fade=1-ramp*ramp*(3-2*ramp)
    del yy,xx,radius
    # Grade: sample every shot once (middle frame, after placement) and level each toward its neighbours.
    samples=[]
    for shot in plan['shots']:
        prep=prepare_shot(shot,plan)
        mid=shot['duration']//2
        f=frame_at(prep,mid,shot['from']+mid,plan)
        samples.append(cv2.resize(f,(320,round(320*height/width)),interpolation=cv2.INTER_AREA))
        del prep
    luts=grade_luts(samples,plan['grade']['level'],plan['grade']['unify'])
    first={}  # a bookend (the final card reusing the opener) keeps the opener's grade exactly
    for k,shot in enumerate(plan['shots']):
        key=(shot['asset'],shot['videoFrom'])
        if key in first:luts[k]=luts[first[key]]
        else:first[key]=k
    steps_before=[];steps_after=[];prev=None;prev_after=None
    lw=np.array([.2126,.7152,.0722])
    for s,l in zip(samples,luts):
        m0=float(s.reshape(-1,3).mean(0)@lw);m1=float(apply_lut(s,l).reshape(-1,3).mean(0)@lw)
        if prev is not None:steps_before.append(abs(m0-prev));steps_after.append(abs(m1-prev_after))
        prev,prev_after=m0,m1
    poster_frame=None
    try:
        cache={}
        def assets(k):
            # A shot's pixels, its title overlays and its darkening; made once.
            if k in cache:return cache[k]
            shot=plan['shots'][k];prep=prepare_shot(shot,plan)
            scrim=scrim_opacity(image_brightness(Image.fromarray(apply_lut(samples[k],luts[k])),shot['titleArea']))
            overlays={}
            for lang in outputs:
                ov=title_overlay(shot,lang,width,height)
                if ov is None:overlays[lang]=None;continue
                arr=np.asarray(ov,dtype=np.float32);ys,xs=np.nonzero(arr[:,:,3])
                y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
                overlays[lang]=(slice(y0,y1),slice(x0,x1),arr[y0:y1,x0:x1,:3],arr[y0:y1,x0:x1,3:4]/255)
            has_title=any(v is not None for v in overlays.values())
            mult=(vignette*(1-(scrim*fade)[:,None]*(1 if has_title else 0)))[...,None].astype(np.float32)
            cache[k]=(prep,overlays,mult);return cache[k]
        fades=plan.get('fades',{})
        for k,shot in enumerate(plan['shots']):
            prep,overlays,mult=assets(k)
            Do,Di=fades.get(k,(0,0));n=shot['duration']
            for local in range(n):
                g=shot['from']+local
                base=apply_lut(frame_at(prep,local,g,plan),luts[k]).astype(np.float32)*mult
                # The dip: picture and title sink to black together at the climax's end and rise in the bridge.
                level=1.0
                if Do and local>=n-Do:a=(local-(n-Do)+1)/Do;level=1-a*a*(3-2*a)
                if Di and local<Di:a=(local+1)/(Di+1);level=a*a*(3-2*a)
                for lang,(enc,_) in encoders.items():
                    o=overlays[lang]
                    if o is None:pic=base
                    else:
                        pic=base.copy();sy,sx,rgb,al=o
                        pic[sy,sx]=pic[sy,sx]*(1-al)+rgb*al
                    if level<1:pic=pic*level
                    out=np.clip(pic+.5,0,255).astype(np.uint8)
                    enc.stdin.write(out.tobytes())
                    if poster and poster_frame is None and shot['outro'] and local>=shot['duration']//2:poster_frame=out
            cache.pop(k,None)
            print(f"Rendered shot {shot['id']} ({shot['from']+shot['duration']}/{total} frames)",flush=True)
        for enc,cmd in encoders.values():
            enc.stdin.close()
            code=enc.wait()
            if code:raise subprocess.CalledProcessError(code,cmd)
    except BaseException:
        for enc,_ in encoders.values():
            try:enc.stdin.close()
            except Exception:pass
            enc.kill();enc.wait()
        raise
    if poster and poster_frame is not None:
        Image.fromarray(poster_frame).save(poster,quality=95)
    return {'sources':plan.get('sourceReport',{}),'lumaStepAtCuts':{'before':{'mean':round(float(np.mean(steps_before)),1) if steps_before else 0,'max':round(float(np.max(steps_before)),1) if steps_before else 0},
                              'after':{'mean':round(float(np.mean(steps_after)),1) if steps_after else 0,'max':round(float(np.max(steps_after)),1) if steps_after else 0}}}

def main() -> int:
    p=argparse.ArgumentParser(description='Beat-lock, grade and render an arc-motif film.')
    p.add_argument('--shots',default=str(ROOT/'examples'/'demo'/'shots.json'),help='Path to a shot-list JSON file (default: the code-generated demo; run scripts/make_demo.py first).')
    p.add_argument('--aspect',choices=['16:9','9:16'],default='16:9')
    p.add_argument('--language',default='zh',help='zh, en or both; several at once as a list, e.g. both,en (one MP4 each).')
    p.add_argument('--duration',type=float,help='20–30 seconds; defaults to the manifest.')
    p.add_argument('--fps',type=int,default=0)
    p.add_argument('--out',help='Output MP4 path (with several languages, -<language> is added before .mp4).')
    p.add_argument('--poster',help='Also save a JPEG of the final card.')
    p.add_argument('--superres',help='Optional realesrgan-ncnn-vulkan executable; crops contact sheets before upscaling.')
    p.add_argument('--crf',type=int,default=18,help='H.264 CRF; lower is larger/higher quality (default 18).')
    p.add_argument('--dry-run',action='store_true',help='Analyze beats and validate all sources without rendering.')
    args=p.parse_args()
    languages=[x.strip() for x in args.language.split(',') if x.strip()]
    if not languages or any(x not in ('zh','en','both') for x in languages):
        p.error('--language takes zh, en, both, or a comma list of them')
    manifest=Path(args.shots).expanduser().resolve()
    try:
        plan=render_plan(manifest,args);plan['language']=languages[0]
        a=plan['analysis']
        print(f"Audio grid ≈ {a['estimatedBpm']:.1f} BPM; {len(a['cutFrames'])-2} cuts, {a['cutsOffGrid']} off the beat grid; "
              f"hit at frame {a['hitFrame']}; {plan['frames']/plan['fps']:.2f}s; {args.aspect}; {', '.join(languages)}.")
        timing=manifest.parent/'timing.json'
        if args.dry_run:
            timing.write_text(json.dumps(a,indent=2),encoding='utf-8');return 0
        if args.out:
            outputs=output_paths(Path(args.out).expanduser().resolve(),languages)
        else:
            stem=f"{manifest.parent.name}-{args.aspect.replace(':','x')}"
            outputs={lang:(manifest.parent/'outputs'/f'{stem}-{lang}.mp4').resolve() for lang in languages}
        for path in outputs.values():path.parent.mkdir(parents=True,exist_ok=True)
        print('Rendering:',', '.join(str(x) for x in outputs.values()))
        stats=render_mp4(plan,outputs,args.crf,Path(args.poster).expanduser().resolve() if args.poster else None)
        a.update(stats)
        timing.write_text(json.dumps(a,indent=2),encoding='utf-8')
        dropped=[k for k,v in stats['sources'].items() if v['source'].startswith('still (')]
        if dropped:print(f"Clips dropped for their stills (reframed by the video model): {', '.join(dropped)}.")
        print(f"Brightness step at cuts: mean {stats['lumaStepAtCuts']['before']['mean']} → {stats['lumaStepAtCuts']['after']['mean']}, "
              f"max {stats['lumaStepAtCuts']['before']['max']} → {stats['lumaStepAtCuts']['after']['max']} (0–255).")
        return 0
    except (ValueError,FileNotFoundError,subprocess.CalledProcessError,KeyError,RuntimeError) as e:
        print(f'arc-film: {e}',file=sys.stderr)
        if isinstance(e,FileNotFoundError) and manifest.parent==(ROOT/'examples'/'demo').resolve():
            print('arc-film: the demo frames and score are generated locally; run  python3 scripts/make_demo.py  first.',file=sys.stderr)
        return 2

if __name__=='__main__':
    raise SystemExit(main())
