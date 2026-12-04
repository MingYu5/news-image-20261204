# news-image-20261204

One image summing up the world news of Friday, 4 December 2026.

`main.py` (Python 3.13 standard library only, no network) draws a 1024x1024
PNG poster — header naming the day, six of the day's biggest stories with
hand-drawn pictograms, and a footer strip with three more stories — and
writes it to `$MAKEFUN_OUTPUT_DIR/entry.png` (default `/output/entry.png`).
The program is fully deterministic: two runs produce byte-identical output.

Run locally:

```
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

Entry for the make.fun `news-image-20261204` bounty.
