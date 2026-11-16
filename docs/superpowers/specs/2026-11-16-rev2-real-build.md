# Rev 2.0: from order files to a real keypad

Date: 2026-11-16. Status: approved (design), plan next.

## Intent

Rev 2.0 (AT32F405, 3 Hall-effect keys) has checked production files (ERC 0,
DRC 0, CI builds `build/fab/rev2.0/`), but nothing physical exists. The goal is
one working keypad on the desk: ordered, hand-soldered, flashed, passing
[rev2-bringup.md](../../rev2-bringup.md), and tagged `rev2.0`. The README's
"nothing is built yet" becomes "built".

## Goals

- One rev 2.0 board that passes every acceptance step of `rev2-bringup.md`.
- Money is spent one gate at a time (`docs/build/order-plan.md`), so a failed
  gate costs at most one step's purchase.
- Every real-world result (price, date, gate outcome, ADC numbers) is written
  down in the repo, so the model and the docs can be checked against reality.

## Non-goals

- Rev 2.1 (AT32F405RCT7-7, LQFP-64). It stays the fallback only if G1 fails.
- Rev 1. Not ordered in this round; its lines stay out of the shared carts.
- Shop assembly (PCBA). The owner hand-solders everything.

## Anti-goals

- Paying for a PCB whose quote does not say 1.2 mm (the sensors read through
  the board; 1.6 mm shifts every band in the model).
- Desoldering the only WeAct board before the second one has proven USB HS.
- Changing the routed board. It is ERC/DRC clean; any change is rev 2.1.

## Constraints

- Hand assembly: hot-air removal of the LQFP-48 from a WeAct core board,
  drag-soldering it onto the PCB, DRV5056 on the bottom, SK6812MINI-E reverse-mount.
- Budget about 990,500 VND planned (665,400–1,574,500), see `tools/he_model/budget.py`.
- No commit/push/tag without the owner asking; no `*.zip` committed.

## Approaches

1. **Hand-solder, following the gated order plan (chosen).** Uses the files as
   they are. Risk sits in the gates, each checked before the next purchase.
2. Shop assembly (PCBA). Rejected by the owner, and the MCU is not stocked by
   any PCBA house anyway (G1).
3. Plug a WeAct board in as a module (rev 2.1-style). Needs a board redesign and
   puts USB HS through a header, which risks the 480M link. Rejected.

## Design

Two tracks run side by side.

### Track A: repo work (Claude), done before money is spent

1. **CBT7 option.** The build is 31,096 B, so code fits 128 KB, but libhmk puts
   the wear-leveling store at the top of flash (`FLASH_SIZE` from 128 × 2 KB
   sectors in `libhmk/scripts/drivers.py`). A CBT7 build must declare 64
   sectors, or settings writes land past the end of flash. Track A adds a
   CBT7 build variant (with a test that its `FLASH_SIZE` is 128 KB and the WL
   area sits inside it), so an agency CBT7 listing becomes a valid way past G1.
2. **`gerbers.zip`.** `scripts/fab.sh` also writes `build/fab/rev2.0/gerbers.zip`
   (Gerbers + drill, flat), which is what CXT/SmartPCB88 upload forms take.
   `test_fab.py` checks the zip has the same files as `gerbers/`. Not committed.
3. **Build log.** `docs/build/rev2-build-log.md`: one checklist per order step
   (tick box, shop, price paid, date, gate result). Measurements are not
   copied: they are filled into the tables already in `rev2-bringup.md`,
   which its "Accepting" step commits; the log links there.
4. **Early firmware on WeAct.** No new code. libhmk refuses any crystal but
   12 MHz (`_Static_assert` in `hardware/at32f405xx/at32f402_405_conf.h`), and
   WeAct's crystal is not documented. The build log's step 1 says: read the
   crystal marking; if 12.000, flash the normal `firmware.bin` by DFU and check
   `lsusb -t` for 480M (floating ADC pins don't matter for enumeration); if
   not, the 480M gate waits for the real PCB and the step only proves the
   chip is genuine (DFU enumerates, the ID reads AT32F405).

### Track B: physical work (owner), gated

| Step | Action | Gate |
|---|---|---|
| 1 | Buy 2–3 WeAct AT32F405CCT7 Core Boards | One enumerates at 480M |
| 2 | Buy 4 Gateron Magnetic Jade + keycaps | Compass: north pole down |
| 3 | Agency order: passives, DRV5056A4, SK6812MINI-E, USB-C, (CBT7 if listed) | Parts match `bom-jlcpcb.csv` |
| 4 | PCB 2-layer **1.2 mm**, 5 pcs, upload `gerbers.zip` | Quote says 1.2 mm |
| 5 | Acrylic (5 layers) + 1.5 mm silicone pad | 50 mm scale bar measures 50 mm |
| 6 | Staged assembly, flash, measure (`rev2-bringup.md`) | All acceptance steps pass |

Acceptance (owner asks, Claude does): fill numbers into the build log and
`rev2-board.md`, close G4, README → "built", commit, tag `rev2.0`.

## Left to the builder

- Exact name and mechanism of the CBT7 variant (second keyboard dir vs. a
  build flag), as long as the default build stays the CCT7 and both are tested.
- Build log layout, as long as every gate and every bring-up table is in it.
