# Render the full 10-min video to GitHub — in 20 parts

Repo to push this folder to: https://github.com/roland123444/cartoon-sitcom-studio
Push as `github-render-20parts/` (do NOT push Face Kit / AssetSmithy raw
files, downloaded YouTube footage, or any token/secret).

## What this is

- Full narration: `files/narration_10min_v1.wav` — 591.12s, Voice A, 1,707 words, 8 beats
- Full script: `files/test_10min_algorithm_script_v1.md`
- Split into 20 parts, ~29.5s each, sentence boundaries only:
  `parts/part01.txt` … `part20.txt`, `parts/part01.wav` … `part20.wav`
  (see `../parts.json` in the parent prep folder, and the table in BUILD_NOTE.md)
- Renderer: `render_part.py` — CPU-only FFmpeg + Pillow. It reproduces the
  dark illustrated diagram scenes from the proven HyperFrames project in
  `hf_v2/` (gate/funnel, re-upload conveyor, reach chart, cross-out,
  checklist, studio with Martin). HyperFrames itself is NOT run on the
  runner: Ronin cannot run on GitHub Linux runners, and the HyperFrames CLI
  needs Chrome/Playwright per render — the FFmpeg renderer is the
  deterministic, no-browser equivalent. `hf_v2/` is kept here as the design
  source. No Open-Explainer, no MotionForge, no Ronin, no downloaded
  YouTube footage, no copyrighted music.
- Studio shot: part 01, first 5.7s — Martin, our approved cast lead,
  `hf_v2/assets/martin_bust.png`, character left, title right.
- Visual style: diagrams / illustrations in the PRO faceless editing style
  (look/edit only from https://youtu.be/q6pCQFHHapM + Matt Par
  https://youtu.be/fYPhPhtR5ok — NOT their teaching/content/footage/music/
  paid pack). No white-paper caption slides, no stickman floating over text.

## How to run it (once GitHub auth works)

1. Fix GitHub auth first. The stored token AND the fresh token supplied in
   chat both return 401. Test with:
   `python3 ~/workspace/custom-connectors/custom.github/bin/github_api.py get_repo roland123444 cartoon-sitcom-studio`
   It must return repo JSON, not 401, before any push.
2. Push this folder as `github-render-20parts/` to
   roland123444/cartoon-sitcom-studio, including
   `.github/workflows/render-10min-20parts.yml`.
3. In GitHub: Actions → render-10min-20parts → Run workflow.
   20 jobs run in parallel (max-parallel 20, public repo = free minutes).
   Each job renders one part (~30s render + setup) and uploads
   `part-XX` as an artifact (7-day retention).
4. Download all 20 artifacts into `artifacts/`, then:
   `python3 join_parts.py --artifacts artifacts --out ../../files/full_10min_algorithm_v1.mp4`
5. Verify: ffprobe (1280x720, ~591s), frames at t=3/60/180/300/450/580s,
   no text covered, no black bars, no white-paper slides.

## Local test already done

`render_part.py --part 01` was tested on this VM: 28.02s part rendered in
25.6s, 756 KB, 1280x720, 24fps, H.264+AAC. Frames checked at t=3s (Martin
studio, title right, caption pill), t=15s (cross-out scene), t=24s
(checklist scene) — all legible, dark, no white paper.

## Outputs (not yet made — blocked on GitHub auth)

- 20 part mp4s (GitHub artifacts)
- `files/full_10min_algorithm_v1.mp4` — 1280x720, 16:9, 24fps, ~591s
