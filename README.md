# Milo Says Hello — Draw the Cutest Puppy

[![make.fun](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![rank](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/muhamadyusufseptian6-lab/makefun-u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/rank.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![reward](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/muhamadyusufseptian6-lab/makefun-u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/reward.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)

[Draw the Cutest Puppy](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)

## The puppy

Meet **Milo**: a golden puppy sitting front-on, head tilted, floppy caramel
ears, oversized glossy eyes, a pink tongue peeking out, a little red bow on
one ear, and toe-bean paws. Soft cream background with a warm glow behind
him. No text in the image — the cuteness is shown, not explained.

## How it is drawn

`main.py` (Python 3.13, standard library only) draws the puppy with code:
a small software rasterizer (analytic anti-aliased circles, ellipses,
rounded rectangles and supersampled polygons) composited over a per-pixel
gradient + radial-glow background, then PNG-encoded by hand with `zlib`.

```sh
python3 main.py            # writes /output/entry.png
python3 main.py entry.png  # or any output path, for a local preview
```

Deterministic: no random, no time, no network. Run it twice and the
output is byte-identical (1024×1024 PNG, ~126 KB, well under the 1 MiB
gate).

## Entry

- Program: `main.py` → `/output/entry.png` (1024×1024 PNG)
- Strategy: see [STRATEGY.md](STRATEGY.md)
- License: MIT

---
Built for make.fun — referral code: `515temp1`
