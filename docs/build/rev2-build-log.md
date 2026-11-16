# Rev 2.0 build log

The record of the one real build. The order and the gates come from
[order-plan.md](order-plan.md); shop messages and part numbers from
[ordering.md](ordering.md). A gate must pass before money goes to the next
step. Bench measurements go into the tables in
[rev2-bringup.md](../rev2-bringup.md), not here; its "Accepting" step commits
them.

Budget: **990,500 VND** planned (range 665,400–1,574,500, `tools/he_model/budget.py`).

## 1. WeAct AT32F405CCT7 Core Boards (2–3)

- [ ] Ordered
- [ ] Received

| Shop | Link | Price paid (VND) | Ordered | Received |
|---|---|---|---|---|
| | | | | |

Before desoldering anything:

1. Read the crystal marking next to the MCU: ________ MHz.
2. **If it reads 12.000:** hold BOOT, plug in, flash `firmware.bin` (the
   CCT7 image, `atelier-he.bin`) by DFU, then replug. `lsusb -t` must show
   the device at **480M**. The floating ADC pins don't matter for this.
3. **If it reads anything else:** libhmk only builds for a 12 MHz crystal
   (`_Static_assert` in `hardware/at32f405xx/at32f402_405_conf.h:25`), so
   the 480M check moves to the real PCB (bring-up §2). This step then only
   proves the chip is genuine: the Artery DFU device enumerates, and the
   flashing tool reads an AT32F405 ID.

**Gate:** 480M, or (non-12 MHz crystal) a genuine AT32F405 → Pass / Fail: ____

Keep one board whole until the other has passed this gate.

Notes:

## 2. Gateron Magnetic Jade (4) + keycaps

- [ ] Ordered
- [ ] Received

| Shop | Link | Price paid (VND) | Ordered | Received |
|---|---|---|---|---|
| | | | | |

Check the switch bottom while it is in hand: no centre post (the board under
the switch is bare).

**Gate:** compass on the switch bottom, the north pole faces down
(bring-up §0) → Pass / Fail: ____

Notes:

## 3. Agency chip order (passives, DRV5056A4, SK6812MINI-E, USB-C, …)

- [ ] Ordered
- [ ] Received

| Agency | Link | Price paid (VND) | Ordered | Received |
|---|---|---|---|---|
| | | | | |

MCU that came with this order, if any: CCT7 / CBT7 / none (from WeAct).

| Chip on the board | Flash this |
|---|---|
| AT32F405CCT7 (256 KB) | `atelier-he.bin` (Release `firmware.bin`) |
| AT32F405CBT7 (128 KB) | `atelier-he-cbt7.bin` (Release `firmware-cbt7.bin`, or `firmware/he/build.sh --chip cbt7`) |

**Gate:** every line of `bom-jlcpcb.csv` is in the parcel, counted → Pass / Fail: ____

Notes:

## 4. PCB, 2 layers, **1.2 mm**, 5 pcs (CXT or SmartPCB88)

- [ ] Quote received
- [ ] Ordered
- [ ] Received

| Shop | Link | Price paid (VND) | Ordered | Received |
|---|---|---|---|---|
| | | | | |

Upload `gerbers.zip` from the `rev2.0-package` (one flat archive of Gerbers
and drill files). Keep a screenshot of the quote.

**Gate:** the quote says **1.2 mm** before paying → Pass / Fail: ____
Measured board thickness on arrival (calipers): ____ mm

Notes:

## 5. Acrylic case (5 layers) + 1.5 mm silicone pad

- [ ] Ordered
- [ ] Received

| Shop | Link | Price paid (VND) | Ordered | Received |
|---|---|---|---|---|
| | | | | |

**Gate:** the 50 mm scale bar on the shop's printout or preview measures
50 mm → Pass / Fail: ____

Notes:

## 6. Assembly and acceptance

Stages from [rev2-bringup.md §1](../rev2-bringup.md#1-assemble-in-stages):

- [ ] MCU moved from the WeAct board by hot air (date: ____)
- [ ] Stage 1, power: current under 5 mA, +3V3 = ____ V
- [ ] Stage 2, MCU: idle current ____ mA (under 60 mA)
- [ ] Stage 3, sensors: analog rail ____ V
- [ ] Stage 4, LEDs and buttons
- [ ] Flashed (bring-up §2): `lsusb -t` shows 480M
- [ ] Raw readings, noise, rapid trigger, case: tables in
      [rev2-bringup.md §3–§5](../rev2-bringup.md#3-raw-readings-against-the-model) filled in and passing
- [ ] Accepted (bring-up "Accepting")

## Total

| Step | 1 | 2 | 3 | 4 | 5 | Total | Planned |
|---|---|---|---|---|---|---|---|
| VND | | | | | | | 990,500 |
