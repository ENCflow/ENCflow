# test/bmi_drift — The sample for drifting rectangular bodies, compared with theory

> English mirror of test/bmi_drift/README.md. The Japanese file is the master copy.

[日本語](../README.md)

[bmi/python/drift_bodies.py](../../../bmi/python/drift_bodies.py) is a sample that moves rectangular bodies such as boxes and
debris, one by one, in the flow of ENCflow
([bmi/README.en.md, "Sample for drifting bodies"](../../../bmi/README.en.md#sample-for-drifting-bodies)). This case checks that
computation on problems whose answers are known. The first half (A) gives the flow by formula and checks only the side of the
bodies; the second half (B) checks runs coupled with ENCflow through BMI.

All checks pass. The lag behind a steady flow agrees with theory to within 0.4 %. In a run coupled through BMI, with the flow
at an angle to the grid, the lag is again within 0.4 % and the sideways drift is less than 1 mm. When the drag on the bodies is
returned to the flow (`--reaction`), the momentum lost by the water is 92–100 % of the impulse of the drag. The ratio is
smallest for a body that is only two cells wide.

What is checked is only whether the equations are solved correctly. Whether the drag coefficient and the other values suit real
debris is the subject of [examples/tsunami_debris](../../../examples/tsunami_debris/en/README.md), which compares with an
experiment.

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

## Theory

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

| Symbol | Meaning | Unit |
|---|---|---|
| $`m`$, $`m_w`$ | Mass of the body, mass of the water it displaces | kg |
| $`a`$, $`L`$, $`B`$, $`\ell`$ | Side of a box, length and width of a body, length along the flow | m |
| $`D`$ | Draft $`m/(\rho a^2)`$ | m |
| $`\rho`$, $`g`$ | Density of water 1000 kg/m³, gravitational acceleration 9.8 m/s² | — |
| $`\eta`$, $`z`$ | Level of the water surface, level of the ground | m |

## Pass criteria

Run.sh checks that the build is serial, builds the shared library with `make -s -C ../../bmi`, runs `./encflow param.txt`
without BMI, and then runs `Check_bmi_drift.py`. The case passes if all of the following hold. There is no comparison with a
reference (Compare_ref.sh).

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

## Results

![Lag behind the flow, velocity that starts the motion, spin in a shear flow and balance of the reaction, compared with theory](figs/result.svg)

**Figure 2** (a) Lag behind the flow. Circles are runs with the flow given by formula, crosses the run coupled through BMI.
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

## Limitations

- What is checked is only that the equations are solved correctly. This test cannot check the values of the drag, inertia and
  friction coefficients, nor the assumptions on the shelter and on the friction between bodies.
- The reaction covers the drag only. The reactions of the water-surface slope and of the added mass, and the volume occupied by
  the bodies, are not in the sample. The balance in B3 also compares the drag only.
- The flow in the A checks does not change in time. The motion in a rapidly changing flow, such as when a bore passes, is not
  checked here. [examples/tsunami_debris](../../../examples/tsunami_debris/en/README.md) has a comparison with a wave-basin
  experiment.
- The pool and the bodies have the size of a wave-basin experiment. Ships and vehicles of real size differ in shape, coefficients and
  conditions such as mooring, and are outside the scope of this test.
- Nested grids, grids with geographic coordinates and the STG grid are not checked. The reaction works only on the ENC grid.
- Serial only (the shared library read by Python is a serial build).

## How to run

```
make                # make the link to encflow (Check_mode.sh in Run.sh also makes it)
./Run.sh            # serial only: build bmi/, a run without BMI, Check_bmi_drift.py. About 30 s
python3 Fig.py en   # draw Figures 1 and 2 into en/figs/ (python3 Fig.py draws the Japanese ones into figs/)
```

The CI run on every push (ci.yml) does not include this case; the nightly CI (the bmi job of nightly.yml) runs `./Run.sh`.

| File | Contents |
|---|---|
| `Run.sh` | Build, runs and checks in one go |
| `param.txt` | Settings of the pool |
| `Check_bmi_drift.py` | The checks (A1–A9, B1–B6) |
| `Fig.py` | Figures 1 and 2 |
| `result/`, `Screen_encflow.log` | Results and screen output of the run without BMI |
| `wrk_param_*.txt`, `result_oneway/`, `result_work/` | Settings of the B checks (only `dir_result` differs) and their results |
| `wrk_bodies.csv`, `wrk_fixed.csv`, `wrk_drift.csv` | Bodies, fixed rectangle and output of check B4 |
| `wrk_check.npz`, `Screen_check.log` | Values for Figure 2, and the screen output of the checks |

## Related documents

- [bmi/README.en.md](../../../bmi/README.en.md#sample-for-drifting-bodies), "Sample for drifting bodies" (input and usage)
- [examples/tsunami_debris](../../../examples/tsunami_debris/en/README.md) (the same sample moves the boxes of a wave-basin experiment)
- [Explanation of the debris model](../../../docs/en/users_guide/bldgdebris_models.md#6-how-fast-debris-is-carried-and-its-lag-behind-the-water)
  (formula and rough figures for the lag behind the water)
- [test/bmi_vars](../../bmi_vars/en/README.md) (get and set of BMI variables),
  [test/bmi_dam](../../bmi_dam/en/README.md) (another sample of coupling)
- developer.md §258 (design of the drift sample)
