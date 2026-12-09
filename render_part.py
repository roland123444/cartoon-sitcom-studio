#!/usr/bin/env python3
"""Render one part (01-20) of the full 10-min video, CPU-only, FFmpeg + Pillow.
Base: the proven HyperFrames diagrams project hf_v2/ (dark illustrated scenes:
gate/funnel, re-upload conveyor, reach chart, cross-out, checklist, studio
with Martin). This script is the GitHub Actions fallback / per-part renderer:
it reproduces those same scenes deterministically without Chrome, so it runs
on a stock ubuntu-latest runner. No Open-Explainer, no MotionForge, no Ronin
(Ronin cannot run on GitHub Linux runners), no downloaded YouTube footage,
no copyrighted music. SFX are the CC0 Kenney-style pops already in hf_v2
assets — not used here; audio is the Voice A narration only, loudnorm -16 LUFS.
Usage: python3 render_part.py --part 01 --parts-dir parts --out part01.mp4
Frames are drawn at 12 fps and upsampled to 24 fps on encode (held frames).
"""
import argparse, os, re, subprocess, sys, math
from PIL import Image, ImageDraw, ImageFont

W, H, FPS_DRAW = 1280, 720, 12
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def font(sz, bold=True):
    return ImageFont.truetype(FONT_B if bold else FONT_R, sz)
TEAL=(45,212,191); AMBER=(255,176,32); WHITE=(255,255,255); MUTED=(215,227,240)
BG_TOP=(10,31,46); BG_BOT=(18,38,74)

def bg():
    img = Image.new("RGB",(W,H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t=y/H
        d.line([(0,y),(W,y)], fill=tuple(int(BG_TOP[i]+(BG_BOT[i]-BG_TOP[i])*t) for i in range(3)))
    d.rectangle([0,0,W,6], fill=TEAL)
    return img

def wrap(draw, text, f, maxw):
    words=text.split(); lines=[]; cur=""
    for w in words:
        t=(cur+" "+w).strip()
        if draw.textlength(t, font=f)<=maxw: cur=t
        else: lines.append(cur); cur=w
    if cur: lines.append(cur)
    return lines

def headline(d, text, y=46):
    lines=wrap(d, text, font(54), 1100)
    for i,ln in enumerate(lines[:2]):
        d.text((80, y+i*62), ln, font=font(54), fill=WHITE)

def caption_pill(d, words, key_idx):
    # bottom pill, key word amber
    txt=" ".join(words)
    f=font(34)
    tw=d.textlength(txt, font=f)
    x0=(W-tw)//2-24; y0=H-96
    d.rounded_rectangle([x0,y0,x0+tw+48,y0+64], radius=16, fill=(4,18,28), outline=TEAL, width=2)
    x=x0+24
    for j,w in enumerate(words):
        col=AMBER if j==key_idx else WHITE
        d.text((x,y0+12), w, font=f, fill=col)
        x+=d.textlength(w+" ", font=f)

def scene_gate(img, d, p, headline_txt):
    # funnel: orbs fall through, ORIGINAL passes, copy blocked
    d.polygon([(340,180),(940,180),(820,420),(460,420)], outline=TEAL, width=6)
    d.polygon([(460,420),(820,420),(760,560),(520,560)], outline=TEAL, width=6)
    for i,lab in enumerate(["NEW","YOURS","ORIGINAL"]):
        y=200+int(p*180)+i*0
        x=560+i*40
        d.ellipse([x,y,x+70,y+70], fill=TEAL if i<2 else AMBER)
        d.text((x+8,y+22), lab[:2], font=font(20), fill=(0,0,0))
    d.text((520,590), "PUSHED  →  MORE REACH", font=font(36), fill=AMBER)
    headline(d, headline_txt)

def scene_chart(img, d, p, headline_txt):
    # reach bars: ORIGINAL rises, RE-UPLOAD falls
    for i,(lab, col, h0, h1) in enumerate([("ORIGINAL", TEAL, 90, 140), ("RE-UPLOAD", (220,60,60), 120, 60)]):
        x=220+i*420; h=int(h0+(h1-h0)*p)
        y=560-h*2
        d.rectangle([x,y,x+220,560], fill=col)
        d.text((x, y-44), str(h), font=font(36), fill=WHITE)
        d.text((x, 580), lab, font=font(30), fill=WHITE)
    d.text((80,640), "ILLUSTRATIVE REACH · NOT MEASURED DATA", font=font(22,False), fill=MUTED)
    headline(d, headline_txt)

def scene_crossout(img, d, p, headline_txt):
    d.text((120,220), "TALKING OVER A CLIP", font=font(56), fill=(180,180,180))
    if p>0.3:
        d.line([(110,250),(760,250)], fill=(220,60,60), width=10)
    d.text((120,380), "ADD REAL VALUE", font=font(64), fill=AMBER)
    d.text((120,480), "YOUR ANGLE · YOUR COMMENTARY", font=font(32), fill=TEAL)
    headline(d, headline_txt)

def scene_checklist(img, d, p, headline_txt):
    items=["YOUR COMMENTARY","YOUR ANGLE","YOUR STORY","START ORIGINAL"]
    for i,it in enumerate(items):
        y=200+i*90
        shown = p*4 > i
        d.ellipse([120,y,120+56,y+56], outline=TEAL, width=4, fill=TEAL if shown else None)
        if shown: d.text((132,y+8), "✓", font=font(32), fill=(0,0,0))
        d.text((200,y+10), it, font=font(38), fill=WHITE if shown else MUTED)
    headline(d, headline_txt)

def scene_conveyor(img, d, p, headline_txt):
    d.rectangle([80,300,1200,380], fill=(30,50,70))
    for i in range(4):
        x=int(120+i*260 - p*120)
        d.rectangle([x,240,x+180,340], outline=WHITE, width=3)
        d.text((x+30,275), "CLIP", font=font(30), fill=WHITE)
    d.text((120,420), "✕  RE-UPLOAD LOSES REACH", font=font(44), fill=(220,80,80))
    headline(d, headline_txt)

SCENES=[scene_gate, scene_chart, scene_crossout, scene_checklist, scene_conveyor]
HEADLINES=[
 "YouTube just changed the algorithm.",
 "Original first. Copies last.",
 "Who gets pushed — who gets punished.",
 "What 'original' actually means.",
 "Stop doing this.",
 "What to do instead, step by step.",
 "Common mistakes.",
 "Original first. Start with your next video.",
]

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--part", required=True)
    ap.add_argument("--parts-dir", default="parts")
    ap.add_argument("--out", required=True)
    ap.add_argument("--assets", default="hf_v2/assets")
    args=ap.parse_args()
    pn=int(args.part)
    txt=open(os.path.join(args.parts_dir, f"part{pn:02d}.txt")).read().strip()
    wav=os.path.join(args.parts_dir, f"part{pn:02d}.wav")
    r=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
                      "-of","default=noprint_wrappers=1:nokey=1",wav],
                     capture_output=True, text=True, check=True)
    dur=float(r.stdout.strip())
    # phrase groups ~5 words for kinetic captions
    words=txt.split()
    groups=[words[i:i+5] for i in range(0,len(words),5)]
    nframes=int(dur*FPS_DRAW)
    tmp=f"/tmp/part{pn:02d}_frames"
    os.makedirs(tmp, exist_ok=True)
    martin=None
    martin_path=os.path.join(args.assets,"martin_bust.png")
    if pn==1 and os.path.exists(martin_path):
        try: martin=Image.open(martin_path).convert("RGBA").resize((280,504))
        except Exception: martin=None
    for fi in range(nframes):
        t=fi/FPS_DRAW
        img=bg(); d=ImageDraw.Draw(img,"RGBA")
        # scene index: 3 scenes per part
        si=min(2, int(t/dur*3))
        scene_fn=SCENES[(pn+si) % len(SCENES)]
        sp=(t/dur*3)-si  # 0..1 within scene
        if pn==1 and t<5.7:
            # studio cutaway: Martin left, title right
            d.rectangle([0,0,W,H], fill=(10,31,46))
            if martin: img.paste(martin,(90,180),martin)
            d.text((430,120),"FACELESS EXPLAINER",font=font(28),fill=TEAL)
            d.text((430,170),"YOUTUBE\nJUST\nCHANGED.",font=font(96),fill=WHITE)
            d.text((430,500),"The algorithm — what faceless\ncreators need to know.",font=font(30,False),fill=MUTED)
            d.text((90,650),"MARTIN — HOST",font=font(24),fill=TEAL)
        else:
            # headline matches the diagram scene, not the part number
            scene_idx=(pn+si) % len(SCENES)
            hl_by_scene={0:"ORIGINAL FIRST.",1:"RE-UPLOAD LOSES REACH.",
                         2:"ADD REAL VALUE.",3:"YOUR ANGLE.",
                         4:"CLIP CHANNELS LOSE."}
            scene_fn(img, d, min(1.0,sp*1.4), hl_by_scene[scene_idx])
        # kinetic caption pill
        gi=min(len(groups)-1, int(t/dur*len(groups)))
        grp=groups[gi]
        caption_pill(d, grp, key_idx=len(grp)//2)
        img.save(os.path.join(tmp, f"f{fi:04d}.png"))
    subprocess.run(["ffmpeg","-y","-v","error","-framerate",str(FPS_DRAW),
                    "-i",os.path.join(tmp,"f%04d.png"),"-i",wav,
                    "-vf","fps=24,format=yuv420p","-af","loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-c:v","libx264","-preset","veryfast","-crf","20","-c:a","aac","-b:a","128k",
                    "-shortest",args.out], check=True)
    print(f"part{pn:02d} rendered {args.out} dur={dur:.2f}s frames={nframes}")

if __name__=="__main__":
    main()
