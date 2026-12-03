# Formats and safe zones

Platform interfaces change. Treat every number here as a working default, re-check against the current platform specs, and prefer the tighter preset when unsure.

## Canvas sizes

| Format | Pixels | Where |
|---|---|---|
| 9:16 | 1080 x 1920 | Reels, Stories, short video feeds |
| 4:5 | 1080 x 1350 | Feed (the largest a feed post shows) |
| 1:1 | 1080 x 1080 | Some feed and right-column slots |

## Presets in `scripts/safe_zone_check.py`

| Preset | Reserved bands | Note |
|---|---|---|
| `reels-9x16` | top 14%, bottom 35%, left 6%, right 6% | Third-party guidance, unverified by the platform |
| `stories-9x16` | top 14%, bottom 20%, left 6%, right 6% | Third-party guidance |
| `tight-9x16` | top 250 px, bottom 420 px, left 40 px, right 120 px | House default: text inside y 250 to 1500, clear of the right-side buttons |
| `feed-4x5` | 4% each side | Breathing room only |
| `crop-4x5-from-9x16` | 285 px top and bottom | What survives if a 9:16 is cropped to 4:5 |
| `crop-1x1-from-9x16` | 420 px top and bottom | What survives a centre square crop |

## Crop maths

A 9:16 frame is 1920 px tall. A 4:5 crop of the same width is 1350 px tall, so 570 px go: 285 px from each end. A square crop is 1080 px tall, so 840 px go: 420 px from each end. Anything you need in every placement lives inside the middle 1080 px.

## Custom zones

`--zone 0.1,0.3,0.05,0.05` (top, bottom, left, right) takes fractions or pixels (`250px,420px,40px,120px`). `--ignore product` skips boxes you placed on purpose near an edge.
