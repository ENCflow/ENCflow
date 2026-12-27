# test/bmi_drift — The samples for drifting rectangular bodies and ships, compared with theory

> English mirror of test/bmi_drift/README.md. The Japanese file is the master copy.

[日本語](../README.md)

[bmi/python/drift_bodies.py](../../../bmi/python/drift_bodies.py) is a sample that moves rectangular bodies such as boxes and
debris, one by one, in the flow of ENCflow, and [bmi/python/drift_ships.py](../../../bmi/python/drift_ships.py) adds the forces
on ships, mooring lines, wind and runs with many trials to it
([bmi/README.en.md, "Sample for drifting bodies"](../../../bmi/README.en.md#sample-for-drifting-bodies)). This case checks that
computation on problems whose answers are known. There are three sets of checks, for boxes (A and B), for ships (C and D), and for
wind and many trials (E). A, C and E1–E3 give the flow by formula and check only the side of the bodies; B, D and E4 check runs
coupled with ENCflow through BMI.

All checks pass.

- **Boxes**: The lag behind a steady flow agrees with theory to within 0.4 %. In a run coupled through BMI, with the flow at an
  angle to the grid, the lag is again within 0.4 % and the sideways drift is less than 1 mm. When the drag on the bodies is
  returned to the flow (`--reaction`), the momentum lost by the water is 92–100 % of the impulse of the drag. The ratio is
  smallest for a body that is only two cells wide.
- **Ships**: The forces of the flow agree with the worked examples of a design manual to within 0.3 %. The first acceleration of
  a released ship (longitudinal, lateral and turning) is the same as the formulas in all of 13 directions. The periods of a
  moored ship agree with theory to within 0.01 %, and the time at which rising water parts the lines to within two time steps.
- **Wind and many trials**: The shape of the force of a side wind agrees with the values of a figure of the design manual to
  within 0.0005 (with the force of a wind at right angles to the ship as 1). The speed of a ship driven over still water by a side
  wind agrees with theory to within 0.01 %. When 8 trials with different starting points are computed in one run, every ship moves
  as in a run with its trial alone.

What is checked is only whether the equations are solved correctly. Whether the drag coefficient and the other values suit real
bodies is the subject of comparisons with experiments: [examples/tsunami_debris](../../../examples/tsunami_debris/en/README.md)
for boxes, and [examples/moored_ship](../../../examples/moored_ship/en/README.md) (moored) and
[examples/drifting_ships](../../../examples/drifting_ships/en/README.md) (adrift) for ships.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Lines for summing the forces on a body, section of a box at the front of a bore, plan of the pool coupled through BMI](figs/setup.svg)

**Figure 1** (a) Plan. The forces are summed along lines that run in the length direction (blue) and the width direction (green)
of the body. Each line stands for one strip, and all strips have the same width. (b) Section. While the water is shallower than
the draft, the box sits on the bed and feels bed friction. $`m_w`$ is the mass of the water displaced by the box. (c) The pool
of the B checks: flat, frictionless, with walls on all four sides, and with the same initial velocity everywhere. The effect of
the walls does not reach the area inside the broken line before the run ends at 4 s.

| Item | Value |
|---|---|
| Box | A square with sides $`a`$ = 0.6 m and a mass of 14.5 kg (draft 4.0 cm), the same as the boxes of the tsunami debris experiment |
| Coefficients | The defaults of the sample: drag coefficient $`C_d`$ = 1.5, inertia coefficient $`C_m`$ = 1.75, bed friction coefficient $`\mu`$ = 0.3, friction coefficient between bodies $`\mu_b`$ = 0.3 |
| Flow in A | Depth, velocity and ground level given by formula on a grid with a spacing of 0.5 m or 0.1 m (ENCflow is not used) |
| Pool in B | 20 m × 17 m, 0.25 m grid (80 × 68 cells), depth 0.2 m, roughness coefficient 0, walls on all four sides. The initial velocity is 1 m/s, 30 degrees north of east |
| Duration of B | Δt = 0.025 s, 4 s |
| Bodies in B3 | Heavy boxes that do not move (sides of 0.5, 1, 2 and 4 m; the 1 m box is turned by 30 degrees), and four floating 0.6 m boxes in contact. All are placed at the centre of the pool |

![Plan of the axes of a ship and the point where the lateral drag acts, section of a mooring line and an open pier](figs/setup_ships.svg)

**Figure 2** (a) Plan of a ship. The forces are found separately in the direction of the bow (longitudinal) and of the port side
(lateral). The lateral drag acts closer to the end that faces the flow, and turns the ship broadside to the flow. (The figure
draws a pointed bow, but the computation uses a rectangle.) (b) Section. When the level $`z`$ of the bollard and the height
$`b_z`$ of the fairlead above the water are given, the length of the line changes as the water lifts and lowers the ship.

| Item | Value |
|---|---|
| Ship in C | Length $`L`$ = 100 m, width $`B`$ = 16 m, draft $`T`$ = 6 m, block coefficient $`C_b`$ = 0.7 (displacement 6720 t). Water depth $`d`$ = 9 m. C1 alone uses the two ships of the worked examples |
| Flow in C | Uniform depth, velocity and ground level given at 4 × 4 points 200 m apart (ENCflow is not used) |
| Ship in D | A model ship (length 2 m, width 0.4 m, draft 0.1 m, 56 kg) moored by two sets of lines in the pool of B, with a 0.6 m box floating nearby |
| Ship in E1 and E2 | The ship of C, given areas above the water (side 900 m², front 180 m²) and heights of the top of the hull and of the superstructure (5 m and 15 m) |
| Runs of E3 | Two model ships as in D and a 0.6 m box, with starting points, headings and coefficients changed in 8 trials. The flow runs towards an open pier with a speed that varies from place to place, and the wind is steady |
| Runs of E4 | In the pool of B, a model ship on one line, a heavy barge on the bed and a box near the edge, in 12 trials. The wind changes its direction on the way |

## Theory

### Boxes (A and B)

The equation of motion of a body has the following form. $`V`$ is the velocity of the body, $`u`$ the velocity of the water,
and $`d`$ the smaller of the water depth and the draft.

```math
\left(m + (C_m - 1)\,m_w\right)\frac{dV}{dt} =
\underbrace{\tfrac12\rho C_d\int d\,\lvert u - V\rvert\,(u - V)_n\,dl}_{\text{drag}}
\underbrace{{}-C_m\rho g\int d\,\nabla\eta\,dA}_{\text{slope of the water surface}}
\underbrace{{}-(m - m_w)\,g\,\nabla z}_{\text{slope of the ground}}
+ \text{bed friction} + \text{contact}
```

**A1 and B1, lag behind the flow.** When a floating body of length $`\ell`$ is placed at rest in a steady flow of velocity
$`U`$, the drag is the only force. The relative velocity falls as $`U/(1 + X/L_r)`$, and while the water moves a distance
$`X = U t`$ the body falls behind by

```math
X - x = L_r\ln\left(1 + \frac{X}{L_r}\right),\qquad L_r = \frac{2\,C_m\,\ell}{C_d}
```

For the 0.6 m box, $`L_r`$ = 1.4 m.

**A2 and A3, dry bed.** A box with an initial speed $`V_0`$ slides $`V_0^2/(2\mu g)`$ and stops. On a slope $`s`$ it stays
still if $`s \le \mu`$, and accelerates at $`g\,(s - \mu)`$ if $`s > \mu`$.

**A4, velocity that starts the motion.** In water of depth $`h`$, shallower than the draft, a box starts to move when the drag
exceeds the limit of the bed friction.

```math
U_c = \sqrt{\frac{2\,\mu\,g\,(m - \rho a^2 h)}{\rho\,C_d\,h\,a}}
```

**A5, pressure of a step.** When water of depth $`h`$ ends in a vertical front under the box, next to a dry bed, the force with
$`C_d = 0`$ and $`C_m = 1`$ is the resultant of the hydrostatic pressure: $`\tfrac12\rho g h^2 a`$ if $`h`$ is not more than the
draft $`D`$, and $`\rho g a D\,(h - D/2)`$ if it is deeper. It does not depend on where the front is under the box.

**A6, still water.** Still water exerts no force on a box stranded on a beach, nor on a box floating beside a fixed obstacle.

**A7, spin in a shear flow.** For a body of length $`L`$ and width $`B`$ lying along the flow, in a flow whose velocity changes
sideways at a rate $`\Gamma`$, the moment from the water becomes zero when the body spins at $`\Gamma/(1 + (L/B)^2)`$. For a
square this is $`\Gamma/2`$, the same as the rotation of the water itself.

**A8, collision.** A box hits another box of the same mass, which is at rest, at a speed $`V_0`$. The contact does not bounce, so
after a head-on collision both move at $`V_0/2`$. When the centres are offset sideways by $`b`$, the impulse between the faces
and the friction impulse of the sliding faces give

```math
V_1 = (1 - p)\,V_0,\qquad V_2 = p\,V_0,\qquad \omega_1 = \omega_2 = p\,w\,V_0,\qquad
w = \frac{3\,(b - \mu_b\,a)}{a^2},\qquad p = \frac{1}{2 + b\,w}
```

**A9, boxes in contact.** A group of boxes in contact, $`n`$ of them in a row along the flow, lags like a single body of length
$`n a`$. The boxes behind are sheltered by the ones in front, feel no drag, and move because they are pushed.

**B3, reaction.** Seen from the flow, the drag on a body is a force that holds the flow back. The sample returns it by adding to
the roughness of the cells under the body. Before the effect of the body reaches the walls, the momentum lost by the water (the
difference from a run without the reaction) should equal the impulse of the drag on the body.

### Ships (C and D)

Let $`V`$ be the speed of the flow relative to the ship, and $`V_l`$ and $`V_t`$ its longitudinal and lateral components, seen
along the axes of the ship. The formulas for the forces are those of the mooring design manual UFC 4-159-03[^ufc159].
$`\nabla`$ is the displaced volume and $`A_m`$ the area of the midship section.

```math
F_t = \tfrac12\rho V V_t\,L T\left[C_0 + (3.2 - C_0)\left(\frac{T}{d}\right)^{2}\right],\qquad
C_0 = 0.22\sqrt{\frac{L^2 A_m}{B\,\nabla}}
```

```math
F_l = \tfrac12\rho V V_l\left(0.1\,B T + S\,C_f + A_p\right),\qquad
S = 1.7\,T L + \frac{\nabla}{T},\qquad C_f = \frac{0.075}{(\log_{10} Re - 2)^2}
```

$`F_t`$ acts at $`e = (-0.291 + 0.00353\,\theta)\,L`$ from the centre of the ship towards the bow, where $`\theta`$ is the angle
(degrees) between the heading and the direction towards which the water flows. The lateral inertia coefficient $`C_{mt}`$ follows a
formula of UFC 4-152-01[^ufc152]; for the ship of the test it is 2.77 at $`T/d`$ = 0.67. The longitudinal inertia coefficient
$`C_{ml}`$ is 1.05 (an assumption of ENCflow).

**C1, worked examples of the design manual.** The forces are compared with Table 4-6 (the frigate FFG 7 in a flow of 1.5 m/s from
the side, for five water depths) and Table 4-9 (a destroyer in a flow of 1.544 m/s from the bow) of UFC 4-159-03.

**C2, released ship.** The first acceleration of a ship released at rest is $`F_l/(C_{ml}\,m)`$ along the ship,
$`F_t/(C_{mt}\,m)`$ across it and $`F_t\,e/I`$ in rotation, with $`I = C_{mt}\,m\,(L^2 + B^2)/12`$. A ship drifting along the
flow lags by the same formula as in A1. With a constant longitudinal drag coefficient $`C_{dl}`$,
$`L_r = 2\,C_{ml}\,C_b\,L/C_{dl}`$.

**C3, grounded ship.** When the water depth $`h`$ is smaller than the draft, the lateral drag coefficient is 3.2. A flow from the
side starts to move the ship at

```math
U_c = \sqrt{\frac{2\,\mu\,g\,m\,(1 - h/T)}{3.2\,\rho\,h\,L}}
```

**C4, ship held by two lines.** Where the ship comes to rest, the sum of the line tensions and the force of the flow is zero, and
so is the sum of their moments. If the lines are at right angles to the ship, the ratio of the tensions of the bow and stern lines
is $`(a + e)/(a - e)`$, where $`a`$ = 40 m is the distance from the centre to the fairleads.

**C5, periods.** Identical lines (tension = $`k_0`$ × stretch, initial tension $`t_0`$, length $`\ell`$) run straight outwards from
the bow, the stern and the middle of both sides. For a small displacement, the restoring stiffness is
$`2 k_0/\ell_0 + 2 t_0/\ell`$ in surge and sway, and $`2 t_0 \sum r\,(1 + r/\ell)`$ in yaw. $`\ell_0`$ is the unstretched length and
$`r`$ the distance from the centre to the fairlead; the sum is taken over the bow line and the port line. The periods follow from
these and from the mass and the moment of inertia.

**C6, water level and lines.** With lines to bollards at a horizontal distance $`w`$ on both sides, the lateral forces cancel, and
the length of the lines depends only on the water level $`\eta`$. A line parts when its stretch reaches the value at its strength.
When the water falls and the ship touches the bed, the ship goes no lower, so the tension stops changing.

```math
\ell = \sqrt{w^2 + \left(z - b_z - \eta\right)^2}
```

**C7, friction on a pier.** A ship pressed on a pier by an oblique flow stays at rest if $`F_l \le \mu_b F_t`$, and otherwise starts
to slide at $`(F_l - \mu_b F_t)/(C_{ml}\,m)`$.

**C8, collision of two ships.** When a ship moving bow first at a speed $`V_0`$ hits the middle of the side of an identical ship at
rest, there is no bounce, so both move at $`C_{ml}/(C_{ml} + C_{mt})\,V_0`$. The total momentum including the added mass (with a mass
that depends on the direction) and the total angular momentum do not change.

### Wind and many trials (E)

Let $`W`$ be the speed of the wind relative to the ship, and $`\varphi`$ the angle between the heading and the direction towards
which the wind blows (0 = wind from the stern). The lateral force is given by the following formula of section 4-4 of UFC
4-159-03.

```math
F_w = \tfrac12\rho_a W^2\,C_w A'\,\frac{\sin\varphi - 0.05\sin 5\varphi}{0.95},\qquad
A' = \left(\frac{h_s}{10}\right)^{2/7} A_s + \left(\frac{h_h}{10}\right)^{2/7} A_h
```

$`\rho_a`$ is the density of air, 1.221 kg/m³, and $`C_w`$ is 0.92. $`A_h`$ and $`A_s`$ are the areas (m²) of the hull and of the
superstructure seen from the side, and $`h_h`$ and $`h_s`$ their representative heights (m). The wind speed is that at a height of
10 m. The longitudinal force and the turning moment also follow the formulas of that section. Equation 4-3 of the manual is printed
without the 5 of $`5\varphi`$, but it is this form, with the 5, that fits the values of Figure 4-4 in the same section.

**E1, force of the wind.** Wind blows on a moving ship from various directions, and the force is compared with formulas written
separately from the sample. The shape of the lateral force is compared with the values of Figure 4-4, and the correction for height
with the worked example of a destroyer in the same manual.

**E2, ship driven by the wind alone.** When a side wind of speed $`W_0`$ blows on a ship that keeps its heading on still water, the
ship settles at the speed $`U`$ at which the force of the wind and the drag of the water balance. $`C_t`$ is the expression in the
brackets of the formula for $`F_t`$ above (the lateral drag coefficient). The deeper the water, the smaller $`C_t`$, and the faster
the ship drifts.

```math
U = \frac{r}{1 + r}\,W_0,\qquad r = \sqrt{\frac{\rho_a\,C_w A'}{\rho\,C_t\,L T}}
```

**E3, independence of the trials.** A run with many trials (`--trials`) puts the ships of all trials into one run of the flow.
Ships of different trials do not collide with each other, nor do they change the flow, so they should move as in a run with one
trial alone.

**E4, share maps.** A value of a map (`--map`) is the share of the trials in which any part of the ship covered the cell. When the
rectangles of the ships are drawn again from the output of the motion (CSV) and counted, the value should be at least the share for
"cells whose centre is under the ship" and at most the share for "cells touched by the ship at all".

### Symbols

| Symbol | Meaning | Unit |
|---|---|---|
| $`m`$, $`m_w`$ | Mass of the body, mass of the water it displaces | kg |
| $`a`$, $`L`$, $`B`$, $`\ell`$ | Side of a box, length and width of a body, length along the flow (length of a line in C5 and C6) | m |
| $`D`$, $`T`$ | Draft of a box $`m/(\rho a^2)`$, draft of a ship | m |
| $`Re`$ | Reynolds number of the longitudinal velocity and the ship length, $`\lvert V_l\rvert L/\nu`$ ($`\nu`$ = 1.2e-6 m²/s) | — |
| $`\rho`$, $`g`$ | Density of water 1000 kg/m³, gravitational acceleration 9.8 m/s² | — |
| $`W`$, $`W_0`$ | Speed of the wind relative to the ship, speed of the wind relative to the ground | m/s |
| $`\eta`$, $`z`$ | Level of the water surface, level of the ground | m |

## Pass criteria

Run.sh checks that the build is serial, builds the shared library with `make -s -C ../../bmi`, runs `./encflow param.txt`
without BMI, and then runs the checks of the boxes, `Check_bmi_drift.py`, and of the ships, `Check_ships.py`, at the same time. The
case passes if all of the following hold. There is no comparison with a reference (Compare_ref.sh).

| Check | Condition |
|---|---|
| A1 | Drift for 10 s in a 1 m/s flow towards 0, 90, 180, 270 and 30 degrees. Relative error of the lag against theory ≤ 1 %, sideways displacement ≤ 1e-9 m, rotation ≤ 1e-9 degrees |
| A2 | Relative error of the sliding distance from 1 m/s against theory ≤ 1 %, and a speed of 0 after stopping |
| A3 | Displacement on a slope of 0.2 ≤ 1e-12 m. Relative error of the distance slid in 1 s on a slope of 0.5 against theory ≤ 1 % |
| A4 | Relative error of the velocity that starts the motion (found by bisection) against theory ≤ 1e-3, for depths of 0.2, 0.4, 0.6, 0.8 and 0.95 times the draft |
| A5 | Relative error of the force against theory ≤ 1e-9 for a step 0.03 m deep (with the front at two positions) and one 0.2 m deep. The sideways force is also at most 1e-9 times the theoretical force |
| A6 | At three places on a beach with a slope of 1/20 and beside a fixed obstacle, the force left after removing that of the ground slope ≤ 1e-9 N, and the moment ≤ 1e-9 N m |
| A7 | Relative error of the spin at which the moment is zero against theory ≤ 1e-3, for $`L/B`$ = 1, 1.5, 2, 3, 4 and 6 |
| A8 | Difference of the speeds (m/s) and spins (rad/s) from theory ≤ 2e-3, for a head-on collision and one offset by $`b`$ = 0.35 m. Change of the momentum and angular momentum (divided by the mass) ≤ 1e-12, overlap ≤ 0.5 % of the side |
| A9 | Groups of 2 × 2 and 3 × 3 boxes drift for 6 s in a 1 m/s flow. Relative error of the lag against theory ≤ 1 % |
| B1 | Relative error of the lag at 4 s against theory ≤ 2 %, sideways displacement ≤ 0.01 m, rotation ≤ 0.5 degrees |
| B2 | A run without the reaction writes at least 15 `*.bil` files (depth, velocity, mask, ground level), all identical to those of a run without BMI. The roughness stays 0 |
| B3 | Momentum lost by the water in 3 s / impulse of the drag (both the component along the initial flow) is at least 0.90 and at most 1.05 for each of the five sets of bodies |
| B4 | The CSV written by the command has the same number of rows, column names and body names as the result of the function `run()` with the same input, and the values differ by ≤ 1e-6 (the CSV has 6 decimals) |
| B5 | For three inputs (no mass column, a negative mass, a body outside the grid) it stops with exit code 1 and the expected message, and writes no CSV |
| B6 | It stops computing a body pushed out of the pool, and computes the body that stays inside to the end. With the reaction, the roughness returns to its original value after the last body has left |
| C1 | Relative error against the five forces of Table 4-6 and the total force of Table 4-9 ≤ 5e-3 (compared after conversion to the density of sea water, 1026 kg/m³) |
| C2 | Difference of the first acceleration (longitudinal, lateral, turning × length) of a released ship from the formulas ≤ 1e-9 (relative to $`\tfrac12\rho V^2 L T/m`$), with the direction of the flow changed from 0 to 180 degrees in steps of 15. For a ship with $`C_{dl}`$ = 0.2 drifting along the flow, relative error of the lag against theory ≤ 1e-3 after the water has moved 500 m, and sideways displacement ≤ 1e-9 m |
| C3 | Relative error of the velocity that starts the motion (found by bisection) against theory ≤ 1e-3, for depths of 0.5, 0.7, 0.9 and 0.97 times the draft |
| C4 | Sum of the forces, counted again from the position where the ship has come to rest, ≤ 1e-4 × the lateral drag, and sum of the moments ≤ 1e-4 × the lateral drag × $`L`$ |
| C5 | Relative error of the periods in surge, sway and yaw against theory ≤ 1e-3 |
| C6 | Difference of the tension from theory ≤ 1 N while the water rises at 0.05 m/s, difference of the time at which both lines part from theory ≤ 0.2 s, sideways displacement ≤ 1e-9 m. Difference of the tension from theory ≤ 1 N when the water falls (levels 0, −2, −4 and −8 m), and the same tension at the two levels after the ship has touched the bed. Lines to be cast off at 1 s (`release`) have the same tension as lines that are not cast off until 1 s, and 0 after that |
| C7 | Relative error of the sliding acceleration against theory ≤ 1 % for a flow at 10 degrees, and no motion at 20 degrees (acceleration ≤ 1e-9 m/s²). Overlap with the pier at most 2 % of the draft. The drag behind a pier that lets water pass is the same as without a pier, and 0 behind a pier that does not |
| C8 | Difference of the speeds of the two ships after the collision (relative to the speed before it) from theory ≤ 1e-4. Change of the momentum and angular momentum ≤ 1e-10 in a square and an oblique (60 degrees) collision (relative to the momentum before it) |
| C9 | A run of `drift_ships.py` with boxes only is bit-identical to `drift_bodies.py` after 300 steps |
| D1 | The output of the command (`--csv` and `--tension`) for a moored ship and a box has the same number of rows as the result of the function with the same input, and the values differ by ≤ 1e-5 (tensions relative to 100 N). Only the weak stern line parts, and the bow line holds |
| D2 | For 13 wrong inputs it stops with exit code 1 and the expected message, and writes no CSV: no draft, a draft that is too small or a wrong kind of ship; a line with an unknown ship, no file for its curve or no strength; one height for the wind without the other, an unknown place of the superstructure or a wrong form of the wind; `--trials` with the column `group`, a negative range, no free place for a ship, or with `--reaction` |
| E1 | A wind of 20 m/s from 24 directions on a ship moving obliquely, for three places of the superstructure. Difference of the longitudinal and lateral forces and of the moment ÷ length from separately written formulas ≤ 1e-12 (relative to $`\tfrac12\rho_a W_0^2`$ × side area). Difference of the shape of the lateral force from the values of Figure 4-4 (19 points from 0 to 90 degrees) ≤ 6e-4. Difference of the height correction of the destroyer ($`A'`$ ÷ side area) from the worked example ≤ 5e-4 |
| E2 | Relative error of the speed at which a ship that keeps its heading settles in a side wind of 20 m/s against theory ≤ 1e-4 (draft ÷ depth = 0.95, 0.8, 0.67, 0.5 and 0.2). For a ship free to turn, after it has settled, the sums of the forces and of the moments ÷ length, by separately written formulas, ≤ 1e-5 × the lateral force of the wind. For a wind that turns through north from 350 to 10 degrees, difference of the components on the way from theory ≤ 1e-12 m/s |
| E3 | The starting points, headings and coefficients of 4000 trials are uniform random numbers in the circle and in their ranges (means and correlations off by ≤ 4 standard errors, variances by ≤ 10 %). The same seed gives the same values. Difference of the motion of 8 trials computed in one run from runs with one trial alone ≤ 1e-9 m. At the end no bodies of the same trial overlap, and some bodies of different trials do |
| E4 | In every cell of the two maps, the share for "cells whose centre is under the body", counted from the output of the motion, ≤ the value of the map ≤ the share for "cells touched at all". The size and position in the `.hdr` files are those of the grid of the pool. The numbers of ships at rest and of ships that left the grid, printed on the screen, are the same as in the output of the motion. Of two ships at rest in still water, the one afloat does not count as aground, and the one in the shallows does |

## Results

![Lag behind the flow, velocity that starts the motion, spin in a shear flow and balance of the reaction, compared with theory](figs/result.svg)

**Figure 3** Boxes (A and B). (a) Lag behind the flow. Circles are runs with the flow given by formula, crosses the run coupled through BMI.
(b) Velocity at which a box sitting on the bed starts to move. (c) Spin in a shear flow. (d) Ratio of the momentum lost by the
water, because of the reaction, to the impulse of the drag on the bodies.

| Check | Quantity | Computed | Theory |
|---|---|---|---|
| A1 | Lag after the water has moved 10 m (the same for the five directions) | 2.9254 m | 2.9360 m |
| A2 | Distance to stop from 1 m/s | 0.1696 m | 0.1701 m |
| A3 | Distance moved in 1 s on slopes of 0.2 and 0.5 | 0 m, 0.9810 m | 0 m, 0.9800 m |
| A4 | Velocity that starts the motion (depth 0.2, 0.4, 0.6, 0.8, 0.95 times the draft) | 3.067, 1.878, 1.252, 0.767, 0.352 m/s | Same |
| A5 | Force of a step 0.03 and 0.2 m deep | 2.646, 42.597 N | Same (difference 2e-16) |
| A6 | Force from still water | 2e-14 N | 0 |
| A7 | Spin / shear rate ($`L/B`$ = 1, 2, 4) | 0.500, 0.200, 0.059 | Same |
| A8 | Speeds after the collision (head-on; offset) | 0.5000, 0.5000; 0.5993, 0.4007 m/s | Same |
| A9 | Lag after the water has moved 6 m (2 × 2 boxes, 3 × 3 boxes) | 3.1998, 3.7215 m | 3.2064, 3.7267 m |
| B1 | Lag after the water has moved 4 m | 1.8832 m | 1.8899 m |
| B3 | Ratio of the momentum (heavy boxes with sides of 0.5, 1, 2, 4 m) | 0.922, 0.977, 0.987, 0.994 | 1 |
| B3 | Ratio of the momentum (four floating boxes) | 0.998 | 1 |

- **The lags in A1, A9 and B1 are 0.1–0.4 % smaller than theory.** This is the error of solving in time steps. The time step of
  A1 and A9 is 0.01 s, and halving the step halves this difference.
- **In B2 all 21 output files are identical.** Without the reaction, the sample only reads values from ENCflow and changes
  nothing.
- **The ratio in B3 is 0.922 for a body two cells wide, and approaches 1 as the number of cells grows.** The roughness of an
  edge is the mean of the cells on its two sides, so at the rim of a body only part of the added roughness takes effect. The
  sample counts the force that actually acts on each edge and corrects the increment, but an error remains from treating the
  velocity as constant within each cell.

![Force of a flow from the side, acceleration of a released ship, oscillation of a moored ship, and rising water and line tension, compared with theory](figs/result_ships.svg)

**Figure 4** Ships (C). (a) Force of a flow from the side. Crosses are the worked examples of the design manual. (b) First
acceleration of a released ship. The longitudinal one is multiplied by 10, the turning one by the length of the ship. (c)
Oscillation of a moored ship. The times are divided by the theoretical period of each motion. (d) Rising water and tension of a
line.

| Check | Quantity | Computed | Theory or worked example |
|---|---|---|---|
| C1 | Force of a flow from the side (depths of 45.7, 15.2, 7.6, 6.1, 4.6 m) | 548, 658, 1026, 1303, 1900 kN | 547, 658, 1028, 1303, 1899 kN |
| C1 | Force of a flow from the bow | 59.4 kN | 59.4 kN |
| C2 | Lag after the water has moved 500 m | 381.36 m | 381.43 m |
| C3 | Velocity that starts the motion (depth 0.5, 0.7, 0.9, 0.97 times the draft) | 4.537, 2.970, 1.512, 0.798 m/s | Same |
| C4 | Tensions of the bow and stern lines, and their ratio | 285.0, 250.1 kN, 1.140 | 1.143 (lines at right angles to the ship) |
| C5 | Periods in surge, sway and yaw | 14.38, 23.36, 147.96 s | Same |
| C6 | Time at which the lines part | 117.5 s | 117.5 s |
| C6 | Tension when the water falls (levels 0, −2, −4, −8 m) | 20.0, 32.4, 41.8, 41.8 kN | Same |
| C7 | Sliding acceleration (10 degrees) | 1.632e-3 m/s² | 1.634e-3 m/s² |
| C8 | Speeds after the collision (hit by a ship at 1 m/s) | 0.2748, 0.2748 m/s | 0.2748 m/s |

- **The ratio of the tensions in C4 is slightly smaller than for lines at right angles to the ship.** The ship turns a little and
  the lines tilt. At the tilted position, the forces and the moments balance to within 1e-7 of the drag.
- **In C6 the tension first drops to 0 when the water starts to rise.** At first the fairlead is 2 m below the bollard, and the
  rising water brings it closer, so the line goes slack. The line tightens again when the fairlead is 1.7 m above the bollard.

![Force of the wind, speed of a ship driven by a side wind, and tracks of the ships of many trials computed in one run](figs/result_trials.svg)

**Figure 5** Wind and many trials (E). (a) Force of the wind. Crosses are the values of Figure 4-4 of the design manual. The
longitudinal force and the turning moment are multiplied by 3. (b) Speed of a ship driven over still water by a side wind of
20 m/s. (c) Tracks of the ships of 8 trials computed in one run. Rectangles are the final positions, circles the runs with one
trial alone.

| Check | Quantity | Computed | Theory or design manual |
|---|---|---|---|
| E1 | Height correction of the destroyer ($`A'`$ ÷ side area) | 0.9397 | 0.940 |
| E2 | Speed in a side wind (draft ÷ depth = 0.95, 0.8, 0.67, 0.5, 0.2) | 0.422, 0.480, 0.541, 0.634, 0.821 m/s | Same |
| E3 | Difference between 8 trials in one run and one trial alone | 0 m | 0 m |
| E4 | Number of cells passed by a ship and of cells with a ship at rest (in any of the 12 trials) | 617, 111 | Within the range of the recount |

- **In E2 the ship that is free to turn settles almost broadside to the wind (87 degrees).** Its superstructure is towards the
  stern. At this heading the turning moments of the wind and of the drag of the water balance.
- **At the end of E3, 51 pairs of bodies of different trials overlap.** They do not affect each other, so this is the correct
  motion. There is no overlap within a trial.

## Limitations

- What is checked is only that the equations are solved correctly. This test cannot check the values of the drag, inertia and
  friction coefficients, nor the assumptions on the shelter and on the friction between bodies.
- The reaction covers the drag only. The reactions of the water-surface slope and of the added mass, and the volume occupied by
  the bodies, are not in the sample. The balance in B3 also compares the drag only.
- **For a body that is held still against the water, `--reaction` counts part of the force twice.** The returned drag makes a
  difference of the water level between the two sides of the body, and this difference also acts on the body as the force of the
  surface slope, while a drag coefficient already contains the pressure difference between the two sides. B3 checks only the
  momentum lost by the water and does not show this. For a body that drifts with the water the relative velocity is small, and so is
  this effect.
- The checks of the ships do not show the accuracy outside the range of the force formulas (a flow of 1.5 m/s or less, and wide
  water), nor the influence of what is not in the formulas (a ship that blocks a channel, heel, the reaction of fenders, the weight
  of the lines).
- For the force of the wind, only the agreement with the formulas of the design manual is checked. There is no comparison with
  measurements on ships driven by wind.
- **When one trial of `--trials` is computed alone, the positions change slightly.** The number of parts into which one step of the
  flow is divided is set by the fastest ship and is the same for all ships. For the 2 m ships of E3 the difference is at most
  0.5 mm. Check E3 uses the same number of parts in both runs.
- The flow in the A checks does not change in time. The motion in a rapidly changing flow, such as when a bore passes, is not
  checked here. [examples/tsunami_debris](../../../examples/tsunami_debris/en/README.md) has a comparison with a wave-basin
  experiment.
- The bodies of checks A, B, D, E3 and E4 have the size of a wave-basin experiment. Only the ship of checks C, E1 and E2 has a real
  size. Vehicles are outside the scope of this test.
- Nested grids, grids with geographic coordinates and the STG grid are not checked. The reaction works only on the ENC grid.
- Serial only (the shared library read by Python is a serial build).

## How to run

```
make                # make the link to encflow (Check_mode.sh in Run.sh also makes it)
./Run.sh            # serial only: build bmi/, a run without BMI, the two sets of checks. About 30 s
python3 Fig.py en   # draw Figures 1–5 into en/figs/ (python3 Fig.py draws the Japanese ones into figs/)
```

The CI run on every push (ci.yml) does not include this case; the nightly CI (the bmi job of nightly.yml) runs `./Run.sh`.

| File | Contents |
|---|---|
| `Run.sh` | Build, runs and checks in one go |
| `param.txt` | Settings of the pool |
| `Check_bmi_drift.py` | The checks of the boxes (A1–A9, B1–B6) |
| `Check_ships.py` | The checks of the ships, of wind and of many trials (C1–C9, D1, D2, E1–E4) |
| `Fig.py` | Figures 1–5 |
| `result/`, `Screen_encflow.log` | Results and screen output of the run without BMI |
| `wrk_param_*.txt`, `result_oneway/`, `result_work/`, `result_ships/` | Settings of the B, D and E4 checks (only `dir_result` differs) and their results |
| `wrk_bodies.csv`, `wrk_fixed.csv`, `wrk_drift.csv` | Bodies, fixed rectangle and output of check B4 |
| `wrk_ships.csv`, `wrk_lines.csv`, `wrk_pier.csv`, `wrk_ships_drift.csv`, `wrk_tension.csv` | Ship and box, mooring lines, pier, output of the motion and output of the tensions of check D1 |
| `wrk_fleet.csv`, `wrk_line.csv`, `wrk_wind.csv`, `wrk_fleet_drift.csv`, `wrk_map_*.bil` | Ships and box, line, wind, output of the motion and share maps of check E4 |
| `wrk_check.npz`, `Screen_check.log`, `wrk_ships.npz`, `Screen_ships.log` | Values for Figures 3 to 5, and the screen output of the checks |

## Related documents

- [bmi/README.en.md](../../../bmi/README.en.md#sample-for-drifting-bodies), "Sample for drifting bodies" (input and usage)
- [examples/tsunami_debris](../../../examples/tsunami_debris/en/README.md) (the same sample moves the boxes of a wave-basin experiment)
- [examples/moored_ship](../../../examples/moored_ship/en/README.md) (the ship sample computes an experiment on a model ship moored to a pier)
- [examples/drifting_ships](../../../examples/drifting_ships/en/README.md) (the ship sample computes an experiment on a group of ships in a bay carried away by a tsunami)
- [Explanation of the debris model](../../../docs/en/users_guide/bldgdebris_models.md#6-how-fast-debris-is-carried-and-its-lag-behind-the-water)
  (formula and rough figures for the lag behind the water)
- [test/bmi_vars](../../bmi_vars/en/README.md) (get and set of BMI variables),
  [test/bmi_dam](../../bmi_dam/en/README.md) (another sample of coupling)
- developer.md §258 (design of the drift sample), §260 (ships, mooring lines, wind and many trials)

[^ufc159]: U.S. Department of Defense (2020): *Design: Moorings*. Unified Facilities Criteria UFC 4-159-03, 12 March 2020 (superseded by a later edition). <https://www.wbdg.org/FFC/DOD/UFC/ufc_4_159_03_2020.pdf>
[^ufc152]: U.S. Department of Defense (2017): *Design: Piers and Wharves*. Unified Facilities Criteria UFC 4-152-01, 24 January 2017, Change 1, 28 August 2024 (superseded by a later edition). <https://wbdg.org/FFC/DOD/UFC/ufc_4_152_01_2017_c1.pdf>
