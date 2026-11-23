"""
PsychoSculpt – Cinematic Logo Reveal (15 s, 1080p → 4K via FFmpeg)
==================================================================
Renders each frame as a composite of RGBA layers using PIL + NumPy.
Encodes with FFmpeg (upscaled to 3840×2160 via Lanczos).

Output: psychosculpt_reveal.mp4  (project folder)
"""

import os, sys, math, random, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ── constants ──────────────────────────────────────────────────────────────
RW, RH  = 1920, 1080        # render resolution
FPS     = 24
TOTAL   = 15 * FPS          # 360 frames

LOGO_SRC = os.path.join(os.path.dirname(__file__),
                        "PsychoSculpt Emblem in Crimson and Ivory.png")
OUT_DIR  = os.path.join(os.path.dirname(__file__), "_frames")
OUT_VID  = os.path.join(os.path.dirname(__file__), "psychosculpt_reveal.mp4")
WAV_PATH = os.path.join(os.path.dirname(__file__), "_audio.wav")

# Color palette  (pure RGB tuples)
CR  = (155, 10, 20)      # deep crimson
IVR = (240, 232, 210)    # ivory
BLK = (10,  8,   8)      # near-black

os.makedirs(OUT_DIR, exist_ok=True)

# ── load & resize reference logo ───────────────────────────────────────────
logo_img = Image.open(LOGO_SRC).convert("RGB").resize((RW, RH), Image.LANCZOS)
logo_arr = np.array(logo_img, dtype=np.float32)   # shape (H, W, 3)

# ── easing / math helpers ─────────────────────────────────────────────────

def lerp(a, b, t):
    return a + (b - a) * t

def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))

def smoothstep(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)

def ease_out(t, exp=3):
    return 1 - (1 - clamp(t)) ** exp

def ease_in(t, exp=3):
    return clamp(t) ** exp

def phase(t_abs, start, end):
    """Return 0→1 progress within [start, end] seconds."""
    return clamp((t_abs - start) / max(end - start, 1e-9))

# ── compositing helper ─────────────────────────────────────────────────────

def composite(base_arr, overlay_arr, mask=None):
    """
    Alpha-composite overlay_arr (H,W,4 float32) onto base_arr (H,W,3 float32).
    Returns updated base_arr.
    """
    alpha = overlay_arr[..., 3:4] / 255.0
    if mask is not None:
        alpha *= mask[..., None]
    base_arr[:] = base_arr * (1 - alpha) + overlay_arr[..., :3] * alpha
    return base_arr

def new_layer():
    """Blank transparent RGBA layer (float32)."""
    return np.zeros((RH, RW, 4), dtype=np.float32)

def draw_to_layer(fn):
    """Create a PIL RGBA image, run fn(draw, img), return float32 array."""
    img = Image.new("RGBA", (RW, RH), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    fn(draw, img)
    return np.array(img, dtype=np.float32)

# ── fonts ──────────────────────────────────────────────────────────────────

def serif_font(size):
    for path in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSerif.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def serif_bold_font(size):
    for path in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

# ── background ────────────────────────────────────────────────────────────

def make_bg(frame_idx):
    """Dark textured base (H,W,3 float32)."""
    rng = np.random.RandomState(frame_idx % 7919)
    base = np.full((RH, RW, 3), BLK, dtype=np.float32)
    noise = rng.randint(-8, 12, (RH, RW, 3)).astype(np.float32)
    return np.clip(base + noise, 0, 255)

# ── corner panels ─────────────────────────────────────────────────────────

def corner_panels_layer(alpha=1.0, flash=0.0):
    """Crimson corner panels as RGBA layer."""
    def _draw(d, img):
        a = int(255 * alpha)
        r, g, b = CR
        pts_tl = [(0, 0), (int(RW * 0.30), 0), (0, int(RH * 0.36))]
        pts_br = [(RW, RH), (int(RW * 0.70), RH), (RW, int(RH * 0.64))]
        d.polygon(pts_tl, fill=(r, g, b, a))
        d.polygon(pts_br, fill=(r, g, b, a))
        # inner edge shadow for depth
        edge_a = int(180 * alpha)
        d.line([(int(RW*0.30), 0), (0, int(RH*0.36))],
               fill=(r//3, 0, 0, edge_a), width=max(2, int(RH*0.005)))
        d.line([(int(RW*0.70), RH), (RW, int(RH*0.64))],
               fill=(r//3, 0, 0, edge_a), width=max(2, int(RH*0.005)))
        if flash > 0:
            fa = int(220 * flash)
            d.polygon(pts_tl, fill=(255, 230, 200, fa))
            d.polygon(pts_br, fill=(255, 230, 200, fa))
    return draw_to_layer(_draw)

# ── crimson streak ────────────────────────────────────────────────────────

def streak_layer(t):
    """Light streak sweeping L→R (t=0 left edge, t=1 right edge)."""
    def _draw(d, img):
        x = int(lerp(-100, RW + 100, ease_out(t, 2)))
        r, g, b = CR
        for w, a in [(50, 50), (22, 100), (8, 160)]:
            d.line([(x - w//2, 0), (x + w//2, RH)], fill=(r, g, b, a), width=w)
        # ivory hot core
        d.line([(x - 1, 0), (x + 1, RH)], fill=(255, 245, 235, 255), width=3)
    return draw_to_layer(_draw)

# ── volumetric light ──────────────────────────────────────────────────────

def vol_light_arr(cx, cy, strength=0.3, spread=0.4):
    """Crimson volumetric cone (additive) → (H,W,3) float32 delta."""
    ys = np.arange(RH, dtype=np.float32)
    xs = np.arange(RW, dtype=np.float32)
    yy, xx = np.meshgrid(ys, xs, indexing='ij')
    dx = xx - cx; dy = yy - cy
    dist = np.sqrt(dx**2 + dy**2) + 1
    # directional cone downward from point
    cone = np.clip(1 - dist / (max(RW, RH) * 0.6), 0, 1) ** 1.5
    light = cone * strength
    out = np.zeros((RH, RW, 3), dtype=np.float32)
    out[..., 0] = light * CR[0]
    out[..., 1] = light * CR[1] * 0.4
    out[..., 2] = light * CR[2] * 0.4
    return out

# ── anamorphic flare ──────────────────────────────────────────────────────

def flare_layer(cy, intensity=1.0):
    def _draw(d, img):
        a_max = int(clamp(intensity) * 180)
        cx = RW // 2
        for w, a in [(2, a_max), (6, a_max//2), (14, a_max//4), (30, a_max//8)]:
            d.line([(0, cy), (RW, cy)], fill=(IVR[0], IVR[1], IVR[2], a), width=w)
        r = max(4, int(28 * intensity))
        d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(255, 255, 255, int(200*intensity)))
    return draw_to_layer(_draw)

# ── embers ────────────────────────────────────────────────────────────────

def embers_layer(count=80, seed=0):
    rng = random.Random(seed)
    def _draw(d, img):
        for _ in range(count):
            x = rng.randint(0, RW); y = rng.randint(0, RH)
            s = rng.randint(1, 6)
            a = rng.randint(50, 190)
            col = CR if rng.random() > 0.4 else IVR
            d.ellipse([x-s, y-s, x+s, y+s], fill=col + (a,))
    return draw_to_layer(_draw)

# ── page particles (Phase 1) ───────────────────────────────────────────────

def particles_layer(t, seed=0):
    """Fragments flying toward camera."""
    rng = random.Random(seed)
    def _draw(d, img):
        cx, cy = RW/2, RH/2
        for _ in range(100):
            ox = rng.uniform(-300, RW+300)
            oy = rng.uniform(-300, RH+300)
            spd = rng.uniform(0.5, 2.5)
            ddx, ddy = cx - ox, cy - oy
            px = ox + ddx * t * spd * 0.5
            py = oy + ddy * t * spd * 0.5
            sz = rng.uniform(6, 50) * (1 + t * 1.5)
            ang = rng.uniform(0, 360)
            col = IVR if rng.random() > 0.4 else CR
            a = int(rng.uniform(80, 200) * (1 - t * 0.4))
            rad = math.radians(ang)
            co, si = math.cos(rad), math.sin(rad)
            pts = []
            for dx2, dy2 in [(-sz, -sz*.4),(sz, -sz*.4),(sz, sz*.4),(-sz, sz*.4)]:
                pts.append((px + dx2*co - dy2*si, py + dx2*si + dy2*co))
            try: d.polygon(pts, fill=col + (max(0,min(255,a)),))
            except: pass
    return draw_to_layer(_draw)

# ── kinetic word tunnel (Phase 2) ─────────────────────────────────────────

TUNNEL_WORDS = ["MIND", "FEAR", "READ", "SCULPT"] * 4

def tunnel_layer(t2):
    """Kinetic words flying through tunnel."""
    img = Image.new("RGBA", (RW, RH), (0,0,0,0))
    d   = ImageDraw.Draw(img)
    for i, word in enumerate(TUNNEL_WORDS[:12]):
        phase_i = (t2 * 1.8 + i * 0.22) % 1.0
        z       = 1.0 - phase_i
        scale   = ease_out(1 - z, 2.5)
        alpha   = int(255 * min(phase_i*4, (1-phase_i)*2.5, 1.0))
        if alpha < 10: continue
        col = CR if i % 2 == 0 else IVR
        fs  = max(20, int(lerp(18, 340, scale)))
        try:   fw = serif_bold_font(fs)
        except: fw = ImageFont.load_default()
        ang = i * 137.5 + t2 * 70
        rad = math.radians(ang)
        cx  = RW//2 + int(math.cos(rad) * lerp(0, 220, 1-z))
        cy  = RH//2 + int(math.sin(rad) * lerp(0, 150, 1-z))
        bbox = d.textbbox((0,0), word, font=fw)
        tw, th = bbox[2]-bbox[0], bbox[3]-bbox[1]
        # motion blur stack
        mb_len = int(lerp(0, 60, (1-z)**2))
        for mb in range(0, mb_len, 6):
            a2 = int(alpha * (1 - mb/(mb_len+1)) * 0.4)
            d.text((cx - tw//2, cy - th//2 - mb), word, font=fw, fill=col+(a2,))
        d.text((cx - tw//2, cy - th//2), word, font=fw, fill=col+(alpha,))
    return np.array(img, dtype=np.float32)

# ── emblem assembly (Phase 3) ──────────────────────────────────────────────

def assembly_layer(t3):
    """Progressive emblem build-up."""
    # Emblem center matches the reference image proportionally
    cx, cy = int(RW * 0.715), int(RH * 0.455)
    R  = int(RH * 0.265)

    def _draw(d, img):
        # 1. OPEN BOOK (t3 0→0.45)
        bt = ease_out(clamp((t3-0.0)/0.45))
        if bt > 0:
            bw = int(R * 1.3 * bt); bh_top = int(R * 0.15 * bt)
            # left page ivory
            lp = [(cx, cy + R*0.12), (cx - bw, cy + R*0.42),
                  (cx - bw*0.55, cy + R*0.68), (cx, cy + R*0.56)]
            d.polygon(lp, fill=IVR + (int(230*bt),))
            d.line(lp[:-1], fill=(180,160,130, int(200*bt)), width=2)
            # right page crimson
            rp = [(cx, cy + R*0.12), (cx + bw, cy + R*0.42),
                  (cx + bw*0.55, cy + R*0.68), (cx, cy + R*0.56)]
            d.polygon(rp, fill=CR  + (int(220*bt),))

        # 2. BRAIN HEMISPHERES (t3 0.3→0.72)
        ht = ease_out(clamp((t3-0.3)/0.42))
        if ht > 0:
            br = int(R * 0.72 * ht)
            # ivory left half
            d.pieslice([cx - br, cy - br, cx + br, cy + br*0.65],
                       start=180, end=360, fill=IVR + (int(245*ht),))
            d.arc([cx - br, cy - br, cx + br, cy + br*0.65],
                  start=180, end=360, fill=(160,140,110,int(200*ht)), width=3)
            # crimson right half
            d.pieslice([cx - br, cy - br, cx + br, cy + br*0.65],
                       start=0, end=180, fill=CR + (int(245*ht),))
            # dividing line
            d.line([(cx, cy - br), (cx, cy + br*0.65)],
                   fill=(30,10,10, int(220*ht)), width=4)

        # 3. RING draws itself (t3 0.52→0.88)
        rt = ease_out(clamp((t3-0.52)/0.36))
        if rt > 0:
            arc_deg = int(360 * rt)
            for width, color in [
                (16, CR+(200,)), (8, (200,20,30,230)), (3, (255,80,80,255))]:
                d.arc([cx-R, cy-R, cx+R, cy+R],
                      start=-90, end=-90+arc_deg, fill=color, width=width)

        # 4. STAR SPIKES + SHOCKWAVE (t3 0.86→1.0)
        st = ease_out(clamp((t3-0.86)/0.14))
        if st > 0:
            sp = int(R * 0.42 * st)
            # top spike
            d.polygon([(cx, cy-R-sp), (cx-10, cy-R+5), (cx+10, cy-R+5)],
                      fill=CR+(255,))
            d.polygon([(cx-4, cy-R-sp+8), (cx, cy-R-sp-16), (cx+4, cy-R-sp+8)],
                      fill=IVR+(200,))
            # bottom spike
            d.polygon([(cx, cy+R+sp), (cx-10, cy+R-5), (cx+10, cy+R-5)],
                      fill=CR+(255,))
            # shockwave expanding ring
            sw = int(R * 1.5 * st)
            a_sw = int(255*(1-st))
            d.arc([cx-sw, cy-sw, cx+sw, cy+sw], 0, 360,
                  fill=(255,80,80,a_sw), width=5)
            # inner glow
            ig = int(R * 0.3 * st)
            d.ellipse([cx-ig, cy-ig, cx+ig, cy+ig],
                      fill=(255,160,160, int(80*(1-st))))

    return draw_to_layer(_draw)

# ── text slam (Phase 4) ────────────────────────────────────────────────────

def text_slam_layer(t4):
    """Letter-by-letter PsychoSculpt slam."""
    word1, word2 = "Psycho", "Sculpt"
    full  = word1 + word2
    img   = Image.new("RGBA", (RW, RH), (0,0,0,0))
    d     = ImageDraw.Draw(img)

    fs = int(RH * 0.185)
    fn = serif_font(fs)

    # Measure full string to left-align at x=7% of width
    start_x = int(RW * 0.072)
    text_y   = int(RH * 0.335)

    chars_visible = t4 * (len(full) + 3)
    cur_x = start_x

    for i, ch in enumerate(full):
        bbox = d.textbbox((0,0), ch, font=fn)
        cw   = bbox[2] - bbox[0]
        prog = clamp(chars_visible - i)
        if prog <= 0:
            cur_x += cw
            continue
        col = IVR if i < len(word1) else CR
        # slam: letter drops from above with overshoot
        slam_offset = int(RH * 0.28 * (1 - ease_out(prog, 5)))
        alpha = int(255 * min(prog * 4, 1.0))
        # shadow
        d.text((cur_x+3, text_y - slam_offset + 4), ch, font=fn,
               fill=(0,0,0, alpha//2))
        d.text((cur_x, text_y - slam_offset), ch, font=fn,
               fill=col + (alpha,))
        cur_x += cw
    return np.array(img, dtype=np.float32)

# ── light sweep ───────────────────────────────────────────────────────────

def sweep_layer(t, x0=0, x1=None):
    """Glint sweep across the frame."""
    if x1 is None: x1 = RW
    sx = int(lerp(x0, x1, ease_out(t)))
    def _draw(d, img):
        for w, a in [(100,25), (40,50), (12,90)]:
            d.rectangle([sx - w//2, 0, sx + w//2, RH],
                        fill=(255,255,255,a))
    return draw_to_layer(_draw)

# ── film grain + vignette ─────────────────────────────────────────────────

def apply_grain(arr, strength=10, seed=0):
    rng = np.random.RandomState(seed)
    noise = rng.randint(-strength, strength, arr.shape).astype(np.float32)
    return np.clip(arr + noise, 0, 255)

def apply_vignette(arr, strength=0.6):
    ys = np.linspace(-1, 1, RH, dtype=np.float32)
    xs = np.linspace(-1, 1, RW, dtype=np.float32)
    yy, xx = np.meshgrid(ys, xs, indexing='ij')
    dist = np.sqrt(yy**2 + xx**2)
    vig  = np.clip(1 - dist * strength, 0, 1)[..., None]
    return arr * vig

# ══════════════════════════════════════════════════════════════════════════
# MAIN RENDER LOOP
# ══════════════════════════════════════════════════════════════════════════

print(f"Rendering {TOTAL} frames @ {RW}×{RH} → 4K output …")

for f in range(TOTAL):
    t = f / FPS     # absolute seconds 0.0 … 15.0

    # -- Start with dark textured background (H,W,3 float32)
    bg = make_bg(f)

    # ── PHASE 1  0–3s  Darkness → streak → panels → particles ─────────
    if t < 3.0:
        # corner panels ignite
        p_alpha = ease_out(phase(t, 0.8, 2.6))
        cp = corner_panels_layer(alpha=p_alpha)
        composite(bg, cp)

        # crimson streak
        if t > 0.3:
            sl = streak_layer(phase(t, 0.3, 1.8))
            composite(bg, sl)

        # volumetric light from top-left corner
        if p_alpha > 0:
            vl = vol_light_arr(0, 0, strength=p_alpha * 0.25)
            bg = np.clip(bg + vl, 0, 255)

        # page particles
        if t > 1.0:
            pl = particles_layer(phase(t, 1.0, 3.0), seed=f)
            composite(bg, pl)

        # embers
        if t > 1.5:
            el = embers_layer(count=50, seed=f * 7)
            composite(bg, el)

    # ── PHASE 2  3–7s  Kinetic word tunnel ────────────────────────────
    elif t < 7.0:
        t2 = phase(t, 3.0, 7.0)

        # corner panels (full)
        cp = corner_panels_layer(alpha=1.0)
        composite(bg, cp)

        # embers
        el = embers_layer(count=35, seed=f * 7)
        composite(bg, el)

        # ambient crimson
        vl = vol_light_arr(RW//2, RH//2, strength=0.18)
        bg = np.clip(bg + vl, 0, 255)

        # tunnel words
        tl = tunnel_layer(t2)
        composite(bg, tl)

        # anamorphic flare pulses
        flare_i = abs(math.sin(t2 * math.pi * 2.5)) * 0.6
        if flare_i > 0.05:
            fl = flare_layer(RH//2, intensity=flare_i)
            composite(bg, fl)

    # ── PHASE 3  7–10s  Emblem assembly ───────────────────────────────
    elif t < 10.0:
        t3 = phase(t, 7.0, 10.0)

        cp = corner_panels_layer(alpha=1.0)
        composite(bg, cp)

        el = embers_layer(count=25, seed=f * 7)
        composite(bg, el)

        # emblem build
        al = assembly_layer(t3)
        composite(bg, al)

        # emblem backlight
        vl = vol_light_arr(int(RW*0.715), int(RH*0.455), strength=0.3)
        bg = np.clip(bg + vl, 0, 255)

        # impact flash (t3 ≈ 0.90)
        flash = clamp((t3 - 0.87)/0.07) * clamp(1-(t3-0.93)/0.07)
        if flash > 0:
            fl_arr = new_layer()
            fl_arr[:] = [255, 220, 200, flash * 220]
            composite(bg, fl_arr)
            cp2 = corner_panels_layer(alpha=1.0, flash=flash)
            composite(bg, cp2)

        # begin blending logo in (t3 0.72→1.0 → 50%)
        logo_blend = clamp((t3 - 0.72)/0.28) * 0.52
        if logo_blend > 0:
            bg = bg * (1 - logo_blend) + logo_arr * logo_blend

    # ── PHASE 4  10–13s  Text slam ────────────────────────────────────
    elif t < 13.0:
        t4 = phase(t, 10.0, 13.0)

        # fade logo in fully
        logo_blend = clamp(0.52 + t4 * 0.48)
        bg = bg * (1 - logo_blend) + logo_arr * logo_blend

        # text slam
        tsl = text_slam_layer(t4)
        composite(bg, tsl)

        # light sweep at t4=0.55
        if t4 > 0.52:
            swl = sweep_layer(phase(t, 11.56, 12.8), x0=int(RW*0.03), x1=int(RW*0.97))
            composite(bg, swl)

        # embers fade
        el = embers_layer(count=int(12 * (1-t4)), seed=f*7)
        composite(bg, el)

    # ── PHASE 5  13–15s  Lock to reference ────────────────────────────
    else:
        t5 = phase(t, 13.0, 15.0)
        # already fully on the logo, fade any residual effects
        bg = logo_arr.copy()
        # subtle final embers fading out
        fade_e = clamp(1 - t5 * 2)
        if fade_e > 0:
            el = embers_layer(count=int(8 * fade_e), seed=f*7)
            composite(bg, el)

    # ── global post-process ────────────────────────────────────────────
    bg = apply_grain(bg, strength=9, seed=f * 31)
    bg = apply_vignette(bg, strength=0.55)
    bg = np.clip(bg, 0, 255)

    # ── save frame ─────────────────────────────────────────────────────
    out_path = os.path.join(OUT_DIR, f"frame_{f:04d}.png")
    Image.fromarray(bg.astype(np.uint8), "RGB").save(out_path)

    if f % 24 == 0:
        print(f"  frame {f:03d}/{TOTAL}  t={t:.2f}s", flush=True)

print("All frames rendered. Generating audio …")

# ══════════════════════════════════════════════════════════════════════════
# AUDIO SYNTHESIS
# ══════════════════════════════════════════════════════════════════════════

SR = 44100
N  = SR * 15
ta = np.linspace(0, 15, N, dtype=np.float64)
rng_a = np.random.RandomState(77)

def envelope(ta, t0, attack=0.05, sustain=0.3, decay=0.6):
    env = np.zeros_like(ta)
    mask = ta >= t0
    local = (ta - t0) * mask
    env = np.where(local < attack, local / attack,
          np.where(local < attack+sustain, 1.0,
          np.where(local < attack+sustain+decay,
                   1 - (local-attack-sustain)/decay, 0.0)))
    return np.clip(env, 0, 1)

# Sub-bass rumble throughout
sub = np.sin(2*np.pi*38*ta) * 0.28

# Cinematic riser (60Hz → 500Hz over 10s)
riser_f = 60 * (500/60) ** np.clip(ta/10, 0, 1)
riser   = np.sin(2*np.pi * np.cumsum(riser_f)/SR) * 0.22

# Harmonic texture
harm = (np.sin(2*np.pi*120*ta)*0.1 + np.sin(2*np.pi*180*ta)*0.07) * np.clip(ta/8, 0, 1)

# Noise whooshes at key transitions
def whoosh(t0, length=0.5, pitch=800):
    env   = envelope(ta, t0, attack=0.08, sustain=0.1, decay=length)
    noise = rng_a.randn(N) * env * 0.35
    tone  = np.sin(2*np.pi*pitch*ta) * env * 0.1
    return noise + tone

# Sub impacts (thud)
def thud(t0, freq=55, length=0.5):
    env = envelope(ta, t0, attack=0.01, sustain=0.0, decay=length)
    return np.sin(2*np.pi*freq*ta) * env * 0.55

audio = (sub + riser + harm
         + whoosh(0.3, 0.8, 600) + whoosh(3.0, 0.6, 700)
         + whoosh(7.0, 0.5, 900) + whoosh(9.8, 0.4, 1000)
         + thud(3.0, 55, 0.6) + thud(7.0, 50, 0.5)
         + thud(9.9, 45, 0.7) + thud(10.0, 60, 0.4)
         + thud(13.0, 40, 0.8))

# Fade out last 2s
fade = np.where(ta < 13, 1.0, np.clip(1 - (ta-13)/2, 0, 1))
audio *= fade

# Normalize
audio = np.clip(audio / (np.max(np.abs(audio)) + 1e-9), -1, 1)
audio16 = (audio * 32767).astype(np.int16)

with wave.open(WAV_PATH, 'w') as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
    wf.writeframes(audio16.tobytes())
print("Audio OK.")

# ══════════════════════════════════════════════════════════════════════════
# FFMPEG ENCODE  (1080p frames → 4K UHD output)
# ══════════════════════════════════════════════════════════════════════════

cmd = [
    "ffmpeg", "-y",
    "-framerate", str(FPS),
    "-i", os.path.join(OUT_DIR, "frame_%04d.png"),
    "-i", WAV_PATH,
    "-vf", "scale=3840:2160:flags=lanczos",
    "-c:v", "libx264",
    "-preset", "slow",
    "-crf", "16",
    "-pix_fmt", "yuv420p",
    "-c:a", "aac",
    "-b:a", "192k",
    "-shortest",
    "-movflags", "+faststart",
    OUT_VID,
]
print("Encoding …", flush=True)
res = subprocess.run(cmd, capture_output=True, text=True)
if res.returncode == 0:
    size = os.path.getsize(OUT_VID) // (1024*1024)
    print(f"\n✅  Done!  {OUT_VID}  ({size} MB)")
else:
    print("FFmpeg STDERR:", res.stderr[-3000:])
    sys.exit(1)
