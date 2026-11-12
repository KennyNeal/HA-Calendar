# 3D-printed case — Pi Zero W + Waveshare 7.3" e-Paper HAT (E)

`pi_zero_waveshare_7in3_case.scad` is a parametric [OpenSCAD](https://openscad.org/) model
for a two-part desk case:

- **Front bezel**: frames the display window and traps the panel.
- **Back shell**: thin (about 10mm total with the bezel), with a full-width **base bar**
  along the bottom that houses the Pi Zero W + HAT stack. The bar's underside is cut at
  the recline angle (13° by default), so the case stands on it like a wedge-base picture
  frame. There's no separate kickstand.

This is for the USB-powered setup (no battery pack). Cables (power, and HDMI if you need
it) leave through a window in the base bar's sloped top, at the back.

## The FPC adapter board

The panel's FPC exits its bottom edge into a small adapter board, which folds behind
the panel. The base bar leaves `adapter_gap` (5mm by default) between the panel and the
HAT so that board has room. If it still binds, raise `adapter_gap`. The base bar gets
deeper to match.

## Before you print

The model uses real published dimensions for the panel (170.2 x 111.2mm outline,
160 x 96mm active area) and the Pi Zero W (65 x 30mm, 58 x 23mm M2.5 mounting hole
pattern). The FPC adapter board's size and folded thickness (about 30 x 22 x 4.5mm) are
estimated from photos, not measured. The model centers it and the Pi/HAT stack behind
the panel's bottom edge.

Before committing to a full print:
1. Open the `.scad` file in OpenSCAD. Set `part = "assembled"` to see the case in its
   desk pose with the panel, adapter board and Pi/HAT stack ghosted in.
2. Check the folded adapter board clears the HAT, and the flex cable reaches the HAT's connector.
3. If you change `recline`, `adapter_gap`, `base_depth`, or the stack dimensions, re-render; the Pi
   position and base bar size are computed from them.

## Printing

0.4mm nozzle, 3 perimeters, PLA or PETG, **no supports**. Export each part on its own
(set `part` at the bottom of the file, then `File > Export > Export as STL`):

| `part` | Orientation | Footprint |
|---|---|---|
| `"bezel"` | Flat, front face down | 184 x 125mm |
| `"shell"` | Standing on the base bar's underside, in its desk pose (~122mm tall) | 184 x ~46mm |

The back shell prints standing up because the base bar sticks out the back, so the
floor isn't flat. Every downward-facing surface in that pose is self-supporting: the
bar's sloped top, a 45° fillet under the top wall, and teardrop-shaped screw bosses,
Pi standoffs, pegs and holes.

## Assembly

1. Press the panel into the front bezel's lip, display facing out through the window,
   **with the FPC ribbon at the bottom**.
2. Press the Pi Zero W onto the base bar's 4 pegs (no screws), connector edge
   (micro-USB/mini-HDMI) facing up toward the cable window, then plug the HAT onto the
   Pi's GPIO header. Once the bezel is on, the adapter board and panel sit right in
   front of the HAT, so the stack can't come off the pegs. If the pegs are too tight,
   sand them or lower `pi_peg_d`. If they're too loose, raise it in 0.1mm steps.
3. Fold the panel's FPC adapter board behind the panel's bottom edge and connect the
   flex cable to the HAT.
4. Join the bezel to the back shell with 4x M3 x 10 self-tapping screws through the
   bezel's corner holes into the shell's corner bosses.
5. Plug power in through the cable window.
