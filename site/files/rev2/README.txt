Atelier rev 2.0 (Hall effect) - production package

PCB
  2 layers, FR-4, 1.2 mm thick (1.2 mm is required: the Hall sensors
  read the switch magnets through the board), 1 oz copper, ENIG, black solder
  mask, white silkscreen (the palm art is drawn for these: with HASL its gold turns silver). Size 76 x 70 mm, 5 pcs.
  Parts on both sides; 1.75 mm NPTH switch pegs, 3.2 mm NPTH screw holes.

Files
  gerbers/          Gerber X2 + Excellon drill (PTH and NPTH separate)
  bom-jlcpcb.csv    Comment, Designator, Footprint, LCSC
  cpl-jlcpcb.csv    Designator, Mid X, Mid Y, Layer, Rotation (KiCad origin, Y up)
  case-dxf/         one file per layer (thickness and material in the name): five acrylic
                    layers and the 1.5 mm silicone grip pad; each has a 50 mm scale bar
  firmware.bin      libhmk build for the AT32F405CCT7 (256 KB) only, if the firmware job ran
  firmware-cbt7.bin libhmk build for the AT32F405CBT7 (128 KB) only; never swap the two

Ordering and sourcing: docs/build/ordering.md in the repository.
