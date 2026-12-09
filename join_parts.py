#!/usr/bin/env python3
"""Join the 20 rendered part mp4s into the full 10-min video.
Run locally after downloading the 20 GitHub artifacts into artifacts/:
  part-01/part01.mp4 ... part-20/part20.mp4  (or flat part01.mp4 ...)
Output: ../../files/full_10min_algorithm_v1.mp4
1280x720, 24fps, H.264 + AAC, loudnorm -16 LUFS.
Parts were cut at silence gaps at sentence boundaries, so a straight
concat (re-encode, same codec/size/fps) is seamless; no crossfade is
applied here — the narration join already used 0.15s crossfades.
Usage: python3 join_parts.py --artifacts artifacts --out <path>
"""
import argparse, glob, os, subprocess, sys
ap = argparse.ArgumentParser()
ap.add_argument("--artifacts", default="artifacts")
ap.add_argument("--out", default="../../files/full_10min_algorithm_v1.mp4")
a = ap.parse_args()
files = []
for i in range(1, 21):
    cands = [os.path.join(a.artifacts, f"part-{i:02d}", f"part{i:02d}.mp4"),
             os.path.join(a.artifacts, f"part{i:02d}.mp4")]
    hit = next((c for c in cands if os.path.exists(c)), None)
    if not hit:
        sys.exit(f"MISSING part {i:02d}: looked for {cands}")
    files.append(hit)
    # verify each part before joining
    r = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
                        "-of","default=noprint_wrappers=1:nokey=1",hit],
                       capture_output=True, text=True, check=True)
    print(f"part{i:02d} {hit} {float(r.stdout.strip()):.2f}s")
with open("/tmp/join_list.txt","w") as f:
    for p in files:
        f.write(f"file '{os.path.abspath(p)}'\n")
subprocess.run(["ffmpeg","-y","-v","error","-f","concat","-safe","0",
                "-i","/tmp/join_list.txt","-vf","fps=24,format=yuv420p",
                "-af","loudnorm=I=-16:TP=-1.5:LRA=11",
                "-c:v","libx264","-preset","veryfast","-crf","20",
                "-c:a","aac","-b:a","128k",a.out], check=True)
r = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration,size",
                    "-of","default=noprint_wrappers=1",a.out],
                   capture_output=True, text=True, check=True)
print("JOINED:", a.out)
print(r.stdout)
