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

## The panel mounts upside-down

So the panel's FPC ribbon can reach the driver HAT in the base bar, the panel goes in
**upside-down** (ribbon edge at the bottom). Set this in `config/config.yaml` so the
image comes out the right way up:

```yaml
display:
  rotation: 180
```

The rotation applies only when driving real hardware. In mock mode the preview PNG
stays upright.

## Before you print

The model uses real published dimensions for the panel (170.2 x 111.2mm outline,
160 x 96mm active area) and the Pi Zero W (65 x 30mm, 58 x 23mm M2.5 mounting hole
pattern). Not publicly documented: exactly where the panel's FPC exits, and where the
FPC connector sits on the driver HAT. The model centers the Pi/HAT stack behind the
panel's bottom edge.

Before committing to a full print:
1. Open the `.scad` file in OpenSCAD. Set `part = "assembled"` to see the case in its
   desk pose with the panel and Pi/HAT stack ghosted in.
2. Check the FPC ribbon reaches the HAT's connector from the bottom edge of your panel.
3. If you change `recline`, `base_depth`, or the stack dimensions, re-render; the Pi
   position and base bar size are computed from them.

## Printing

0.4mm nozzle, 3 perimeters, PLA or PETG, **no supports**. Export each part on its own
(set `part` at the bottom of the file, then `File > Export > Export as STL`):

| `part` | Orientation | Footprint |
|---|---|---|
| `"bezel"` | Flat, front face down | 184 x 125mm |
| `"shell"` | Standing on the base bar's underside, in its desk pose (~122mm tall) | 184 x ~40mm |

The back shell prints standing up because the base bar sticks out the back, so the
floor isn't flat. Every downward-facing surface in that pose is self-supporting: the
bar's sloped top, a 45° fillet under the top wall, and teardrop-shaped screw bosses,
Pi standoffs and holes.

## Assembly

1. Press the panel into the front bezel's lip, display facing out through the window,
   **with the FPC ribbon at the bottom**.
2. Mount the Pi Zero W on the base bar's standoffs with 4x M2.5 self-tapping screws,
   connector edge (micro-USB/mini-HDMI) facing up toward the cable window, then plug the
   HAT onto the Pi's GPIO header.
3. Connect the panel's FPC to the HAT.
4. Join the bezel to the back shell with 4x M3 x 10 self-tapping screws through the
   bezel's corner holes into the shell's corner bosses.
5. Plug power in through the cable window and set `display.rotation: 180`.
