// Enclosure for HA-Calendar: Raspberry Pi Zero W + Waveshare 7.3" e-Paper HAT (E)
//
// USB-powered only (no battery). Two printed parts, no kickstand:
//   - FRONT BEZEL: frames the display window and traps the panel.
//   - BACK SHELL: thin (the panel only needs a few mm behind it), with a
//     full-width BASE BAR along the bottom that houses the Pi + HAT stack.
//     The base bar's underside is cut at the recline angle, so the case
//     stands on it like a wedge-base picture frame.
// The bezel screws onto the back shell from the front with 4x M3 x 10
// self-tapping screws. The Pi needs no screws: it presses onto 4 printed
// pegs.
//
// The panel's FPC exits its BOTTOM edge (in its normal, upright
// orientation) into a small adapter board. That board folds behind the
// panel's bottom edge, so the base bar leaves `adapter_gap` of space
// between the panel's back and the HAT for it.
//
// SOURCES FOR DIMENSIONS (verify against your own hardware before printing):
//   - Panel outline 170.20 x 111.20 x 0.91mm, active area 160.0 x 96.0mm
//     (Waveshare 7.3inch e-Paper HAT (E) manual)
//   - Driver board 65.0 x 30.5mm, plugs directly onto the Pi's 40-pin header
//     (same manual)
//   - Pi Zero W board 65 x 30mm, M2.5 mounting holes on a 58 x 23mm pattern,
//     holes 3.5mm in from each edge (Raspberry Pi mechanical drawings)
//
// UNVERIFIED ASSUMPTIONS: the adapter board's size and folded thickness
// (about 30 x 22mm, ~4.5mm with connectors) are estimated from photos, not
// measured. The FPC exits roughly centered along the panel's bottom edge,
// and the Pi/HAT stack is centered behind it.
//
// PRINTING (0.4mm nozzle, 3 perimeters, PLA or PETG, no supports):
//   - Front bezel: flat, front face down.
//   - Back shell: standing on the base bar's underside, i.e. in the same
//     reclined pose it stands in on a desk. Every downward-facing surface
//     in that pose is designed to be self-supporting: the base bar's sloped
//     top, a 45-degree fillet under the top wall, and teardrop-shaped
//     screw bosses, standoffs and Pi pegs.
// Set `part` below to "bezel" or "shell" to export one part at a time.
//
// Coordinate frame (both parts, assembled): X across the case, Y up the
// case, Z toward the viewer. The back shell's thin floor exterior is at
// Z=0, its rim (where it meets the bezel) is at Z=shell_rim, and the base
// bar sticks out the back toward -Z.

$fn = 48;

// ---------- Panel ----------
panel_w      = 170.2;
panel_h      = 111.2;
panel_t      = 1.4;      // panel + a little foam/tape margin
active_w     = 160.0;
active_h     = 96.0;

// ---------- Pi Zero W + HAT stack ----------
pi_w         = 65.0;
pi_h         = 30.0;
pi_board_t   = 1.4;
pi_hole_dx   = 58.0;     // mounting hole spacing, long axis (X)
pi_hole_dy   = 23.0;     // mounting hole spacing, short axis (Y)
pi_peg_d     = 2.5;      // peg through the Pi's 2.75mm mounting holes (snug press fit)
pi_peg_len   = 5.0;      // peg length above the standoff (board + ~3.6mm)
stack_height = 11.0;     // Pi board -> header -> HAT board, top to top
hat_parts_h  = 2.5;      // tallest part on the HAT (FPC connector)
adapter_gap  = 5.0;      // extra room between the HAT and the panel for the
                         // folded FPC adapter board (raise if it still binds)
pin_clear    = 3.0;      // space under the Pi for header solder tails
// The Pi's connector edge (micro-USB x2, mini-HDMI) faces UP, toward the
// base bar's sloped top, where a window lets the cables out the back.

// ---------- Case ----------
wall          = 2.4;
bezel         = 7.0;     // frame width around the viewing window
window_margin = 1.5;     // window cut slightly larger than active area
case_w        = panel_w + 2 * bezel;
case_h        = panel_h + 2 * bezel;
lip_depth     = 2.0;     // bezel lip that traps the panel
corner_r      = 4.0;
shell_rim     = 6.0;     // thin shell depth: floor + ~4mm behind the panel

screw_boss_d  = 6.0;
screw_pilot_d = 2.6;     // pilot hole for M3 self-tapper
screw_clear_d = 3.4;     // clearance hole in the bezel
screw_inset   = 4.5;     // screw centers from the case edges (clear of the panel)
screw_len     = 10.0;    // pilot hole depth

// ---------- Base bar / stand ----------
recline       = 13;      // degrees the case leans back from vertical
slope_angle   = 38;      // bar's top slope from horizontal (>= 32 so it prints unsupported when reclined)
base_depth    = 34 + adapter_gap;     // how far the bar's underside reaches behind the thin floor
port_margin   = 5;       // extra width each side of the Pi in the cable window

// ---------- Derived: Pi/HAT stack placement ----------
z_hat_top  = shell_rim - 1 - adapter_gap;                    // HAT's tallest part, behind the adapter board
z_pi_back  = z_hat_top - hat_parts_h - stack_height - pi_board_t; // Pi's underside
// Inner surface of the stand's underside at depth z (rises toward the back).
function y_floor_in(z) = -case_h/2 + (shell_rim - z) * tan(recline) + wall / cos(recline);
y_pi_bot   = y_floor_in(z_pi_back - pin_clear) + 1.5;
y_pi_top   = y_pi_bot + pi_h;
y_pi_c     = (y_pi_bot + y_pi_top) / 2;
// Top of the base bar on the thin floor's exterior: high enough that the
// inner slope clears the Pi's connector edge by 3mm.
y_bar_top  = y_pi_top + 3 + wall / cos(slope_angle) - z_pi_back * tan(slope_angle);
z_bar_back = z_pi_back - pin_clear - wall;                   // where the slope meets the back wall
y_slope_end = y_bar_top + z_bar_back * tan(slope_angle);
y_base_back = -case_h/2 + (shell_rim + base_depth) * tan(recline);

module rounded_rect(w, h, r) {
    hull() {
        for (x = [-w/2 + r, w/2 - r])
            for (y = [-h/2 + r, h/2 - r])
                translate([x, y]) circle(r = r);
    }
}

// Circle with a 45-degree point toward -Y, so a hole or boss running along
// Z prints without support when -Y is (roughly) down.
module teardrop(d) {
    hull() {
        circle(d = d);
        translate([0, -d / 2 * sqrt(2)]) square(0.01, center = true);
    }
}

module screw_positions() {
    for (x = [-(case_w/2 - screw_inset), (case_w/2 - screw_inset)])
        for (y = [-(case_h/2 - screw_inset), (case_h/2 - screw_inset)])
            translate([x, y]) children();
}

module pi_hole_positions() {
    for (x = [-pi_hole_dx/2, pi_hole_dx/2])
        for (y = [-pi_hole_dy/2, pi_hole_dy/2])
            translate([x, y_pi_c + y]) children();
}

// ---------------- Front bezel ----------------
// Modeled front face down (Z=0 is the front face).
module front_bezel() {
    difference() {
        union() {
            linear_extrude(height = wall)
                rounded_rect(case_w, case_h, corner_r);
            translate([0, 0, wall])
                linear_extrude(height = lip_depth)
                    difference() {
                        rounded_rect(case_w, case_h, corner_r);
                        square([panel_w + 0.4, panel_h + 0.4], center = true);
                    }
        }
        translate([0, 0, -0.5])
            linear_extrude(height = wall + lip_depth + 1)
                square([active_w + window_margin, active_h + window_margin], center = true);
        screw_positions()
            translate([0, 0, -0.5])
                cylinder(d = screw_clear_d, h = wall + lip_depth + 1);
    }
}

// ---------------- Back shell ----------------
// Base bar cross-section in the YZ plane, extruded across X. Polygon
// coordinates are (u, y) with u = -z, i.e. u grows toward the back.
module bar_profile() {
    polygon([
        [-(shell_rim + 4), y_bar_top],
        [0,                y_bar_top],
        [-z_bar_back,      y_slope_end],
        [base_depth,       y_base_back],
        [base_depth,       -case_h],
        [-(shell_rim + 4), -case_h]
    ]);
}

module bar_prism(inset) {
    rotate([0, 90, 0])   // local x -> -Z, local z -> X
        linear_extrude(height = 2 * case_w, center = true)
            offset(delta = -inset) bar_profile();
}

// Everything below the stand plane (the table), optionally raised by `off`
// perpendicular to it. The plane pivots on the shell's front-bottom edge
// and rises toward the back at the recline angle.
module below_stand_plane(off = 0) {
    translate([0, -case_h/2, shell_rim])
        rotate([recline, 0, 0])
            translate([-500, -1000 + off, -500]) cube([1000, 1000, 1000]);
}

module shell_outer() {
    difference() {
        intersection() {
            translate([0, 0, -100]) linear_extrude(height = shell_rim + 100)
                rounded_rect(case_w, case_h, corner_r);
            union() {
                translate([-case_w, -case_h, 0]) cube([2 * case_w, 2 * case_h, shell_rim]);
                bar_prism(0);
            }
        }
        below_stand_plane(0);
    }
}

module shell_cavity() {
    difference() {
        intersection() {
            translate([0, 0, -100]) linear_extrude(height = shell_rim + 101)
                rounded_rect(case_w - 2 * wall, case_h - 2 * wall, max(corner_r - wall, 0.5));
            union() {
                translate([-case_w, -case_h, wall]) cube([2 * case_w, 2 * case_h, shell_rim + 1 - wall]);
                bar_prism(wall);
            }
        }
        below_stand_plane(wall);
    }
}

// 45-degree fillet under the top wall, so the top wall isn't a flat
// overhang when the shell prints standing up.
module top_fillet() {
    y_in = case_h/2 - wall;
    f = shell_rim - wall;
    rotate([0, 90, 0])
        linear_extrude(height = case_w - 2 * wall, center = true)
            polygon([[-wall + 0.5, y_in - f], [-shell_rim, y_in + 0.5], [-wall + 0.5, y_in + 0.5]]);
}

module screw_pillars() {
    screw_positions()
        translate([0, 0, shell_rim - (screw_len + 2)])
            linear_extrude(height = screw_len + 2) teardrop(screw_boss_d);
}

module screw_pilots() {
    screw_positions()
        translate([0, 0, shell_rim - screw_len])
            linear_extrude(height = screw_len + 1) teardrop(screw_pilot_d);
}

module pi_standoffs() {
    pi_hole_positions()
        translate([0, 0, -100]) linear_extrude(height = 100 + z_pi_back) teardrop(6);
}

// Press-fit pegs through the Pi's mounting holes, tapered a little toward
// the tip so the board starts on easily and goes tight at the base. The
// profile is a teardrop clipped to the peg's diameter: a small flat on the
// underside instead of a 45-degree point that wouldn't fit the hole.
// Once the bezel is on, the adapter board and panel sit right in front of
// the HAT, so the stack can't walk off the pegs.
module pi_pegs() {
    pi_hole_positions()
        translate([0, 0, z_pi_back - 0.01])
            linear_extrude(height = pi_peg_len, scale = 0.8)
                intersection() {
                    teardrop(pi_peg_d);
                    square(pi_peg_d, center = true);
                }
}

// Window through the base bar's sloped top, over the Pi's connector edge.
module cable_window() {
    translate([-(pi_w/2 + port_margin), y_pi_top - 1, z_pi_back - 1])
        cube([pi_w + 2 * port_margin, (y_bar_top + 5) - (y_pi_top - 1), -1 - (z_pi_back - 1)]);
}

module back_shell() {
    difference() {
        union() {
            difference() { shell_outer(); shell_cavity(); }
            intersection() {
                shell_outer();
                union() { top_fillet(); screw_pillars(); pi_standoffs(); }
            }
            pi_pegs();
        }
        screw_pilots();
        cable_window();
    }
}

// ---------------- Previews ----------------
// Pose that puts the stand plane on Z=0: the shell's print orientation,
// which is also how the case stands on a desk.
module stand_pose() {
    theta = 90 - recline;
    z_pivot = (-case_h/2) * sin(theta) + shell_rim * cos(theta);
    translate([0, 0, -z_pivot]) rotate([theta, 0, 0]) children();
}

// Ghost of the panel, folded FPC adapter board, and Pi/HAT stack, for
// checking clearances.
module hardware_ghost() {
    color("silver", 0.5)
        translate([-panel_w/2, -panel_h/2, shell_rim + lip_depth - panel_t])
            cube([panel_w, panel_h, panel_t]);
    color("royalblue", 0.7)
        translate([-15, -panel_h/2 + 1, shell_rim + lip_depth - panel_t - 4.5])
            cube([30, 22, 4.5]);
    color("green", 0.6)
        translate([-pi_w/2, y_pi_bot, z_pi_back])
            cube([pi_w, pi_h, z_hat_top - z_pi_back]);
}

module assembled() {
    back_shell();
    color("dimgray") translate([0, 0, shell_rim + wall + lip_depth]) mirror([0, 0, 1]) front_bezel();
    hardware_ghost();
}

// ---------------- Output ----------------
// "all"       print layout with both parts (needs a ~400mm bed; export
//             each part on its own for normal printers)
// "bezel"     front bezel only, front face down
// "shell"     back shell only, standing on its base
// "assembled" desk pose with the bezel and ghosted hardware
part = "all";

if (part == "bezel") front_bezel();
else if (part == "shell") stand_pose() back_shell();
else if (part == "assembled") stand_pose() assembled();
else {
    translate([-(case_w/2 + 10), 0, 0]) front_bezel();
    translate([(case_w/2 + 10), 0, 0]) stand_pose() back_shell();
}
