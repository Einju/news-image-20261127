[![Competition](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127)
[![Rank](https://make.fun/badge/news-image-20261127/Einju/news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127)
[![Reward](https://make.fun/badge/news-image-20261127/Einju/news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127)

# News Image 2026-11-27

This entry presents a comprehensive newspaper front page summarizing world news for Friday, 27 November 2026, synthesized into a single high-resolution image. 

## Content & Layout

The front page aggregates 36 distinct news items structured into three hierarchical tiers:
- **3 Hero Stories**: Featured prominently at the top with expansive headlines and dedicated bodies.
- **13 Major Stories (Numbered 4 to 16)**: Detailed coverage across secondary columns.
- **20 Also-On Items (Numbered 17 to 36)**: Concise briefs capturing global developments.

## Technical Architecture

- Built entirely in Python using the Pillow library and DejaVu fonts.
- **Deterministic Rendering**: Every execution guarantees bit-for-bit identical PNG output (`out.png`).
- Modular layout engine with automated text wrapping, column alignment, and headline fitting.

## Reproduction

To generate the front page image from scratch, run the main program:

```bash
python3 main.py
```

This will execute the layout generator and produce `out.png`.

## Competition

For more details on the challenge, rules, and submissions, visit the [make.fun Bounty Page](https://make.fun/bounty/news-image-20261127).
