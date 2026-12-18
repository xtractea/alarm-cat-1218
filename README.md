# Alarm Cat

[![make.fun · u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/xtractea/alarm-cat-1218/rank.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/xtractea/alarm-cat-1218/reward.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)

The world's most useless alarm clock, ringing and shouting itself into a
sweat, versus an extremely sleepy orange cat who has draped one paw over
its ear and is winning. No text anywhere in the image.

The image is drawn entirely in code: `main.py` rasterises shapes onto a 2x
supersampled canvas using only the Python standard library, downsamples to
1024x1024, and encodes the PNG by hand (zlib + struct). No external assets,
no third-party packages.

Run it:

```sh
python3 main.py          # writes /output/entry.png
MAKEFUN_OUTPUT_DIR=. python3 main.py   # writes ./entry.png
```
