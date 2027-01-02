# test/fricstep — one step of the friction term (start of a flow, thin flow, long time steps)

> English mirror of test/fricstep/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A uniform flow on a slope is the same everywhere, so it depends only on the acceleration by gravity and the loss by friction,
and an exact solution exists for the velocity at every time. This test checks that the friction formula of
`f_adaptive_runge = 0` (the default) follows the exact solution from any start, be it from rest, from a flow up the slope or from a
flow that is too fast, and that a thin flow neither overshoots nor stops when the time step is much longer than the time in which
friction settles the flow. It then compares the outflow from a steep slope under rain, and the water that collects at the foot of a
slope with steps, with the amount of rain, the formula of uniform flow and runs with short time steps.

In this run all of checks 1–4 pass. The velocity differs from the exact solution by 0.9–1.1 % of the uniform-flow velocity when the
flow starts from rest, by 1.0–1.3 % from three times the velocity, and by 9.5–9.6 % from a flow up the slope (just before it turns).
A thin flow 4 mm deep agrees with the uniform flow within 0.2 % from the third step on, even when the time step is 495 times the
settling time. The outflow from the slope under rain agrees with the amount of rain within 0.04 %. With `f_adaptive_runge = 1`, which
recomputes places where the discharge changes rapidly in four stages, some of the cases stay at rest with the same time step.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: sections of the uniform slope, the slope under rain and the slope with steps](figs/setup.svg)

**Figure 1** Setup (sketches of the sections). (a) Uniform slope. The arrows and the dot are the four initial velocities of `st`.
(b) Slope under rain. (c) Slope with steps.

| Item | `st` (start of a flow) | `th` (thin flow) | `rn` (slope under rain) | `tr` (slope with steps) |
|---|---|---|---|---|
| Cells | 41 × 41, Δx = 50 m | 41 × 41, Δx = 100 m | 40 × 8, Δx = 100 m | 8 × 8, Δx = 100 m |
| Terrain | Uniform slope of 0.01; downslope direction 0°, 22.5° and 45° from the x axis | Slope 0.5; same directions as `st` | Slope 0.5 and 0.2, down to the east | Four flat steps at 1400, 1000, 600 and 200 m |
| Roughness n | 0.1 | 0.03 | 0.03 | 0.03 |
| Start | Depth 1 m, uniform velocity | Depth 4 mm, at rest | Dry slope | Dry slope |
| Water supply | None | None | Continuous rain, 2 and 10 mm/h | Rain of 4 mm/h for 6 hours |
| Boundaries | Walls (the run ends before they affect the centre) | Same | Free outflow in the east, walls elsewhere | Walls |
| Time step | 5 s | 10 s and 60 s | 60 s and 10 s | 30 s and 2 s |
| Duration | 50 s | 8 steps | 12 hours | 12 hours |

The initial velocities of `st` are 0 (at rest), −2 (twice the velocity, up the slope), 0.5 and 3 times the uniform-flow velocity
U = 1 m/s. The time T in which friction settles the flow (next section) is 10.2 s, so the time step is 0.49 times T. For `th`,
U = 0.59 m/s and T = 0.12 s, and the time steps are 82 and 495 times T.

`st` and `th` turn off the steep-slope correction (`f_gravity_correction = 0`) so that the formula compared is the classical,
horizontally projected Manning formula. `rn` and `tr` use the default (2, the along-slope formula). The other settings are the
defaults. The same runs are also made with `f_adaptive_runge = 1` (names ending in `_ad`; only the direction 22.5° for `st` and
`th`).

## Theory

**Flow on a uniform slope.** When the depth $`h`$ is the same everywhere, the advection term and the gradient of the water surface
along the slope vanish, and the velocity $`u`$ along the slope depends only on gravity and friction ($`S`$ is the slope and $`n`$
the Manning roughness).

```math
\frac{du}{dt} = G - K\,\lvert u\rvert\,u,
\qquad
G = g S,
\qquad
K = \frac{g\,n^2}{h^{4/3}}
```

The velocity in balance, $`U`$ (uniform flow, the velocity of the Manning formula), and the time scale $`T`$ in which the flow
approaches it are

```math
U = \sqrt{\frac{G}{K}} = \frac{h^{2/3}\sqrt{S}}{n},
\qquad
T = \frac{1}{\sqrt{G K}} = \frac{U}{g S}
```

and $`T`$ is shorter for thinner water and for steeper slopes. With the initial velocity $`u_0`$, the solution is as follows.

```math
\frac{u(t)}{U} =
\begin{cases}
\tanh\!\left(\mathrm{artanh}\,\dfrac{u_0}{U} + \dfrac{t}{T}\right) & 0 \le u_0 < U \\[2ex]
\coth\!\left(\mathrm{arcoth}\,\dfrac{u_0}{U} + \dfrac{t}{T}\right) & u_0 > U \\[2ex]
\tan\!\left(\arctan\dfrac{u_0}{U} + \dfrac{t}{T}\right) & u_0 < 0\ (\text{until it stops; then the solution from rest})
\end{cases}
```

**The formula of one step.** `f_adaptive_runge = 0` of ENCflow uses the exact solution of one step of a friction proportional to the
square of the speed, rewritten into a formula that needs only a square root (original to ENCflow;
[the ENC grid](../../../docs/en/users_guide/encgrid.md) §6.1). Even when the time step is much longer than $`T`$, one step takes the
flow close to the uniform flow and no overshoot remains. The velocity in balance is the value of the Manning formula for any time
step.

Each face is solved as a flow in one direction, so at the oblique faces the velocity exceeds the uniform flow slightly in the first
step from rest. When a face is turned by an angle $`\theta`$ from the direction of the flow, the force that drives it is
$`G\cos\theta`$, and the velocity after a long step from rest is $`U\sqrt{\cos\theta}`$ (the value in balance is $`U\cos\theta`$).
The velocity of the cell, which combines the faces in eight directions, is $`1.09\,U`$ for the direction 0°.

**Slope under rain.** When the rain continues and the flow becomes steady, the discharge per unit width at the distance $`x`$ from
the top is $`q = r x`$, the rain intensity $`r`$ times the distance. The gradient of the depth is small compared with the slope, so
the depth follows from the formula of uniform flow for that discharge ($`\theta`$ is the angle of the slope; the formula evaluates
the friction with the speed along the slope and the depth normal to the bed, [test/slopefric](../../slopefric/en/README.md)).

```math
h\cos\theta = \left(\frac{n^2 q^2}{\sin\theta}\right)^{3/10}
```

The water that passes a face is carried with the depth of the upstream cell, so the depth of a cell is compared with the discharge
at its downstream face.

## Pass criteria

`Run.sh` passes when all of the following hold.

**1. Start of the flow** (`st`). The velocity $`u`$ along the slope in the centre cell agrees with the exact solution
$`u_{\mathrm{ex}}`$ at all times, and the velocity $`w`$ across the slope is small. The tolerance $`\varepsilon`$ is 0.015 from rest
and from three times the velocity, 0.006 from half the velocity and 0.11 from the flow up the slope.

```math
\max_t \frac{\lvert u - u_{\mathrm{ex}}\rvert}{U} \le \varepsilon,
\qquad
\max_t \frac{\lvert w\rvert}{U} \le 0.005
```

**2. Thin flow with long time steps** (`th`). With $`u_m`$ the velocity after step $`m`$,

```math
1 \le \frac{u_1}{U} \le 1.12,
\qquad
\max_{m \ge 3}\left|\frac{u_m}{U} - 1\right| \le 0.003
```

**3. Slope under rain** (`rn`). In the last hour, the discharge $`Q`$ through the east face of cell 39 and the rain $`R`$ that falls
upstream of it, the depth $`h`$ of cell 38 and the depth $`h_{\mathrm{u}}`$ of the formula of uniform flow, and the maximum, minimum
and mean of the velocity satisfy

```math
\left|\frac{Q}{R} - 1\right| \le 0.005,
\qquad
\left|\frac{h}{h_{\mathrm{u}}} - 1\right| \le 0.005,
\qquad
\frac{u_{\max} - u_{\min}}{\bar u} \le 0.01
```

**4. Slope with steps** (`tr`). The depth $`h_4`$ on the lowest step after 12 hours, and the largest velocity $`v_{\max}`$ at the edge
of the step at 1400 m, are the same with time steps of 30 s and 2 s.

```math
\left|\frac{h_4(30\ \mathrm{s})}{h_4(2\ \mathrm{s})} - 1\right| \le 0.01,
\qquad
\left|\frac{v_{\max}(30\ \mathrm{s})}{v_{\max}(2\ \mathrm{s})} - 1\right| \le 0.01
```

**The default and the warning.** The results of a settings file without the line `f_adaptive_runge` are byte-identical to those of
the file that writes 0. With a file that gives only the threshold of the recomputation, `p_adprunge_thresh`, one line on the screen
says that it is not used with 0.

`Run_MPI.sh N` makes checks 1–4 on N ranks (2 by default, up to 4), and confirms that the fields and time series of `st_22_u`,
`th_22_60`, `rn_b_60` and `tr_30` are byte-identical between N ranks and 1 rank of the same executable.

The values of `f_adaptive_runge = 1` are only listed and not judged.

## Results

![Results: start of the flow, thin flow, outflow from the slope under rain and depth on the slope with steps](figs/result.svg)

**Figure 2** Blue is `f_adaptive_runge = 0` (the default) and orange is 1. (a) Velocity at the start of the flow. The dots are the
computed values of each step. (b) Velocity of the thin flow. For 0, the lines of 10 s and 60 s coincide. (c) Outflow from the slope
under rain. Black is the kinematic-wave solution (a flow without inertia and without the gradient of the depth). (d) Depth on the
lowest step of the slope with steps. For 0, the lines of 30 s and 2 s coincide.

### Start of the flow

Largest difference from the exact solution (% of the uniform-flow velocity U).

| Initial velocity | Direction 0° | 22.5° | 45° | `f_adaptive_runge = 1` (22.5°) |
|---|---:|---:|---:|---:|
| At rest | 0.9 | 0.9 | 1.1 | 3.0 |
| Twice, up the slope | 9.5 | 9.6 | 9.6 | 18.4 |
| Half | 0.3 | 0.4 | 0.4 | 2.1 |
| Three times | 1.0 | 1.1 | 1.3 | 19.4 |

The velocity across the slope is at most 0.2 %.

### Thin flow with long time steps

Ratio of the velocity to the uniform-flow velocity after steps 1, 2 and 3.

| Direction | Δt = 10 s | Δt = 60 s |
|---|---|---|
| 0° | 1.090, 0.994, 1.000 | 1.090, 0.994, 1.000 |
| 22.5° | 1.103, 0.987, 0.998 | 1.103, 0.987, 0.998 |
| 45° | 1.059, 0.996, 0.999 | 1.059, 0.996, 0.999 |
| 22.5° (`f_adaptive_runge = 1`) | 0.096, 0.211, 0.384 (swings between 0.9 and 1.1 until step 8) | 0.000, 0.000, 0.000 (stays at rest) |

### Slope under rain

| Slope, rain | Δt | Outflow / rain | Depth / formula of uniform flow | Swing of the velocity | Outflow / rain of `f_adaptive_runge = 1` |
|---|---:|---:|---:|---:|---:|
| 0.5, 2 mm/h | 60 s | 0.9996 | 0.9998 | 0.3 % | 1.0001 |
| | 10 s | 1.0001 | 1.0005 | 0.1 % | 1.0000 |
| 0.5, 10 mm/h | 60 s | 1.0000 | 1.0004 | 0.0 % | **0.0000** (the flow stops and the depth grows tenfold) |
| | 10 s | 1.0000 | 1.0004 | 0.0 % | 1.0000 |
| 0.2, 10 mm/h | 60 s | 1.0000 | 1.0002 | 0.0 % | 0.9999 (the velocity swings by 2 %) |
| | 10 s | 1.0000 | 1.0002 | 0.0 % | 1.0000 |

### Slope with steps

| `f_adaptive_runge` | Δt | Depth on the lowest step | Largest velocity at the edge of the step |
|---|---:|---:|---:|
| 0 (default) | 30 s | 53.42 mm | 0.472 m/s |
| | 2 s | 53.51 mm | 0.472 m/s |
| 1 | 30 s | 24.09 mm | 0.032 m/s |
| | 2 s | 58.22 mm | 0.296 m/s |

With a time step of 0.5 s or less, both settings settle at 53.51 mm and 0.472 m/s (computed separately). With 1 and 30 s, the water
stays on the steps, and the lowest step holds only the rain that fell on it.

## Limitations

- The difference when the flow starts up the slope (9.6 %) appears around the time when the flow turns. In the steps before it turns,
  the friction is evaluated with the velocity at the start of the step. The difference decreases with the square of the time step.
- In the first step of a thin flow from rest, the oblique faces overshoot, so the velocity exceeds the uniform flow by 6–10 %. The
  excess is gone by the third step.
- The comparisons cover flows with a uniform or gently varying depth, and flat steps. In bores and waves the velocity changes through
  the gradient of the water surface and the advection, not through friction, so they are outside this test
  ([test/borefront](../../borefront/en/README.md), [test/dambreak](../../dambreak/en/README.md)).
- Long time steps are possible only as far as the friction term is concerned. The limit on the Courant number
  ([explanation](../../../docs/en/users_guide/courant.md)) has to be met separately. The largest Courant number of `rn` with 60 s is
  0.77.
- Flows with a yield stress (such as debris flows) and runs coupled with waves are not checked here.

## How to run

```sh
./Run.sh              # serial: 42 runs and the checks (a little under a minute)
./Run_MPI.sh 4        # 4 ranks
python3 Fig.py        # figures (after Run.sh; python3 Fig.py en for the English ones)
```

There is no reference.

## Related documents

- [The ENC grid](../../../docs/en/users_guide/encgrid.md) §6 — how a step advances, and the four-stage recomputation
- [Shallow-water flow](../../../docs/en/users_guide/swflow.md) — `f_adaptive_runge`
- [test/slopefric](../../slopefric/en/README.md) — depth of uniform flow on steep slopes (the along-slope formula)
- developer.md [§283](../../../docs/developer/283.md) (Japanese)
