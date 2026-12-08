Atelier6K rev 1 (RP2040-Zero) - production package

PCB (gerbers/)
  2 layers, FR-4, 1.6 mm thick, 1 oz copper, lead-free HASL, any mask
  colour, white silkscreen. Size 81.28 x 73.66 mm, 5 pcs.
  SMT assembly on both sides: C7,C8,C9,C10,D7,D8,D9,D10 on top, every other SMD part on the bottom.
  The board has a notch under the MCU module; it is part of Edge.Cuts.

Switch plate (plate-gerbers/)
  A separate board: 1.6 mm FR-4, no copper, no assembly, same size, 5 pcs.
  Mask on both sides is optional. The MX switches clip into it. The copper
  layers and the drill file are empty on purpose; write "no copper, outline only"
  in the order remark. All holes and cut-outs are milled from Edge.Cuts.

Files
  gerbers/          Gerber X2 + Excellon drill (PTH and NPTH separate)
  plate-gerbers/    switch plate: Edge.Cuts outline with the cut-outs, mask layers
  bom-jlcpcb.csv    Comment, Designator, Footprint, LCSC (SMD parts the fab places)
  cpl-jlcpcb.csv    Designator, Mid X, Mid Y, Layer, Rotation (KiCad origin, Y up)
  hand-parts.csv    parts you buy and solder yourself
  case-dxf/         laser-cut acrylic: top frame 3 mm, bottom frame 5 mm, base 3 mm
  firmware.uf2      QMK build, if one was in firmware/build/

Hand-soldered parts
  U1 RP2040-Zero module (flush, by its castellated edge), MX1-MX6 Kailh hot-swap
  sockets, SW1-SW3 6x6 mm tact switches. See hand-parts.csv.

Check before ordering (docs/rev1-board.md, "Before ordering")
  [ ] Module notch: 11.2 mm wide comes from the pad geometry; measure a real
      RP2040-Zero or check Waveshare's STEP file.
  [ ] LED pinout: compare the SK6812MINI-E footprint with the top-view drawing
      in the datasheet of the exact part bought (LCSC C5149201). D1-D6 are
      mounted from the bottom.
  [ ] Module pinout and size come from Waveshare's drawings; clones can differ.
  [ ] Bottom-side rotations: check every bottom part in JLCPCB's placement preview.
