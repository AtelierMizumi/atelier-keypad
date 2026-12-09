# PCB art and easter eggs

## Four tones instead of one

Rev 0's drawing is a black-and-white trace of a character, printed in
silkscreen only: one tone (white) on one background. A PCB can show four:

| Tone | What the fab makes | Looks like (dark mask, ENIG) |
|---|---|---|
| 0 | Solder mask over bare laminate | the darkest |
| 1 | Solder mask over copper | a lighter sheen of the mask colour |
| 2 | Copper with the mask opened | gold (silver with HASL) |
| 3 | Silkscreen | white |

`tools/pcb_art/art.py` posterises a grayscale image into these four tones and
writes a KiCad footprint (8 tests):

```sh
cd tools/pcb_art
uv run --no-project --with pillow python art.py IN.png OUT.kicad_mod \
    --width 60 --side B --preview preview.png --mask blue --finish enig
```

It keeps every feature at least two pixels (0.3 mm) wide so the fab can print
it, merges pixels into rectangles so the file stays small, and mirrors
bottom-side art so it reads correctly through the clear base. Art copper has
no net: give its area a zone keep-out so the ground pour does not swallow it.
ENIG costs extra at JLCPCB; with HASL the bare-copper tone is silver.

## One look per revision

Each revision gets its own mark, so a photo tells them apart at a glance:

| | Rev 0 (2022) | Rev 1 (2026) | Rev 2 (HE) |
|---|---|---|---|
| Theme | The person who started it | A board written as code | Eyes under the night sky |
| Art | Your ATRI trace, unchanged | Proposed: the router's own grid: the A* search pattern of one net, printed in tone 1 under the switches | An anime eye cut-in with a crescent moon and PCB traces (below) |
| Where | Top, beside the buttons | Top, between the keys | Top, in the palm area under the clear cover, lit by the underglow |
| Tones | 1 (silkscreen) | 2 (copper under mask + silkscreen) | 4 |
| Mask | Green | Black | Black, ENIG |

![Rev 2 art, preview on black mask with ENIG](images/rev2-art-preview.png)

The rev 2 art is an original character (an OC, not from any game): a close
crop of her eyes under windswept hair, with a crescent moon, stars and three
PCB traces running behind the hair. It was generated from a text prompt
alone, with no existing artwork as a reference, then cut down to four flat
tones. The source is `hardware/he/art/eyes-night.png`, 600 × 160 px at
0.1 mm a pixel, whose four gray levels map straight onto the tones:

```sh
cd tools/pcb_art
uv run --no-project --with pillow python art.py ../../hardware/he/art/eyes-night.png \
    ../../hardware/he/art/ART_eyes_night_F.kicad_mod --width 60 --pixel 0.1 \
    --name ART_eyes_night_F --preview ../../docs/images/rev2-art-preview.png --mask black --finish enig
```

At 0.15 mm a pixel the catchlights and the thin gold strands of hair
disappear; 0.1 mm keeps them, and its 0.2 mm minimum feature is still above
JLCPCB's limits (silkscreen 0.15 mm, copper 0.127 mm).

The art is drawn for **black mask with ENIG**: copper under black mask barely
shows, so the hair reads as dark, the pupils and strands as gold, the face
as white silkscreen. On another mask colour the tones keep their places but
the picture changes; with HASL the gold turns silver. The board file carries
the stackup (black mask, white silk, ENIG), and the renders and the 3D model
use it.

The earlier design, a moon over the sea with the three magnets' field lines,
is still drawn in code by `tools/pcb_art/motif_rev2.py`
(`hardware/he/art/ART_moon_sea_F.kicad_mod`): switch `ART_FOOTPRINT` in
`hardware/he/gen_pcb.py` to use it.

## About character art

The ATRI picture on rev 0 is a trace of official game art, which belongs to
its publisher. On a board you built for yourself that is your call. In a
public repository licensed CERN-OHL, it is redistribution of someone else's
artwork, and I could not find a fan-content policy for ATRI that allows it.
So:

- **Rev 0 keeps its art as it was.** It is history; it stays.
- **For new boards, character art from games stays private.** Put your own edited image
  in `hardware/he/art/private/` (ignored by git) and run `art.py` on it
  locally. The footprint goes on your unit; the repository keeps only the tool
  and the original art above.
- **If you want a character in the public files**, the clean ways are art
  you draw yourself, a commission whose licence allows open hardware, or
  a work under CC0/CC BY.

For good results from a photo-like source: crop tight, raise contrast until
the face reads in four flat levels, and check the preview at 100 %; anything
thinner than 0.3 mm disappears.

## Easter eggs on rev 2

| Where | What | How you find it |
|---|---|---|
| Under the middle keycap's rim | `00:00` in small slanted digits: the hour that should not exist | Pull the keycap |
| Palm area, under the cover | The eye cut-in art, gold under the cyan underglow | Rest your hand on it |
| Inside the wall layer (to engrave) | The model's field curve, laser-engraved: "6.1 mm → 2.1 mm, 9 → 82 mT" | Open the case |
| Bottom, at the wrist edge | `26.05.2022`, rev 0's first commit | Open the case |
| Firmware | Hold Esc and retry for 3 s: the underglow sweeps like a tide | Try it |
| Firmware | Tap faster than 15 presses per second for 2 s and the underglow turns from blue to white until you stop | Stream |

All of these are original; none uses a game's names, logos or artwork.
