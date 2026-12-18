# test/vchannel — Discharge and cross-channel profile of the flow in a uniform V-shaped channel, compared with the exact solution (flow direction 0°, 22.5°, 45°)

> English mirror of test/vchannel/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test compares the discharge and the cross-channel velocity profile of a flow running down a V-shaped channel on a
uniform slope (snow avalanche, debris flow, steep mountain stream) with the exact solution in which the velocity of
each line of cells is set by its own flow depth alone, and checks that the result does not depend on the orientation
of the valley with respect to the grid (0°, 22.5°, 45°). It covers both water (Manning law) and the Voellmy
law[^voellmy55] of the mass-flow model (the avalanche set-up). The dynamic reassignment of blocked openings is described
in [Passage-width adjustment](../../../docs/en/users_guide/passage_width.md), and the Voellmy law in
[Debris flow, slope failure and moving bed layer](../../../docs/en/users_guide/massflow.md).

All 14 runs satisfy the criteria. The 4-neighbour and frictionless runs agree with the exact solution to 1 %; the
8-neighbour (default) runs give 0.84–0.97 times the exact discharge, and the spread over orientations is largest for
the Voellmy law with the defaults (7.7 %) and smallest for water (2.0 %).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan of the three orientations, cross-section, long section, exact solution at the thalweg](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The thalweg is rotated by 0°, 22.5° and 45° from the x axis of the grid (the coloured
bands are the flow at t = 0). The hatched frames are the windows where the discharge is taken (at 20 s), and the
dotted frames the windows where the frictionless velocity is taken (at 1 s). (b) Cross-section. The flow is placed
with a depth $`\max(5 - z_c, 0)`$ whose surface is level across the channel (evaluated at cell centres, hence the
steps). (c) Long section. The whole 600 m reach starts to move at t = 0. (d) Exact velocity in the thalweg cell
(depth 4.91 m).

| Item | Value |
|---|---|
| Terrain | A V-shaped channel with wall slope 0.6 (rounded bottom) on a uniform slope S = 0.4. Bed elevation $`z = 1000 - S s + z_c(n)`$, $`z_c(n) = 0.6\,(\sqrt{n^2 + 21^2} - 21)`$, where s is the distance along the thalweg (positive downstream) and n the cross-channel distance (m) |
| Initial | Snow (or water) with a depth $`\max(5 - z_c, 0)`$ whose surface is level across the channel (4.91 m in the thalweg cell, 41 m wide = 8 cells) is placed at s = −600 to 0 m and released at t = 0 |
| Grid | 1400 m × 1400 m, Δx = 5 m (280 × 280), Δt = 0.025 s, 20 s (1 s for the frictionless configuration) |
| Boundaries | All edges are walls (the flow never reaches the edges of the domain) |
| Voellmy law | μ = 0.25, ξ = 1750 m/s², no entrainment or stopping, carrier = 10 % of the snow depth (`param_voellmy.txt`; threshold depth 0.1 mm) |
| Water | Manning roughness $`n_m`$ = 0.1 (`param_water.txt`) |
| Steep-slope correction | None (`f_gravity_correction = 0`, because the exact solution is written with a horizontal velocity and a vertical depth) |
| Output | Fields of depth, sediment column and velocity at the last time (single-precision binary) |

`make_init.py` writes the configurations `p_<configuration>_<orientation>.txt` (14 files) from two templates
(`param_voellmy.txt`, `param_water.txt`), replacing only the orientation and the differences in the table below.

| Configuration | Content | Orientations | Criterion |
|---|---|---|---|
| `fr` | Frictionless (μ = 10⁻⁴, ξ = 10⁹), 1 s | 0°, 22.5°, 45° | (1) |
| `vo4` | Voellmy law, 4 neighbours (`p_diagratio = 0`) | 0° | (2) |
| `w4` | Water, 4 neighbours | 0° | (2) |
| `vo` | Voellmy law, default numerical settings | 0°, 22.5°, 45° | (3) |
| `vo0` | Voellmy law, `f_opening_dynamic = 0` (the setting of the example snow_avalanche) | 0°, 22.5°, 45° | (4) |
| `w` | Water, default numerical settings | 0°, 22.5°, 45° | (5) |

## Theory

**Exact solution in the uniform reach.** The middle of the reach (where the rarefaction waves from the two ends have
not arrived) is uniform in the flow direction: the flow depth $`h(n)`$ does not change and there is no cross-channel
flow. With a resistance law that has no cross-channel stress, the along-thalweg velocity $`u`$ (horizontal) of each
line of cells obeys an ordinary differential equation set by its own flow depth alone (derived for ENCflow).

```math
\frac{du}{dt} = g\,(S - \mu) - \frac{g u^2}{\xi h}
\quad\Rightarrow\quad
u = u_t \tanh\!\left(\frac{g\,(S - \mu)\,t}{u_t}\right),\qquad u_t = \sqrt{\xi h\,(S - \mu)}
```

```math
\frac{du}{dt} = g S - \frac{g\, n_m^2 u^2}{h^{4/3}}
\quad\Rightarrow\quad
u = u_n \tanh\!\left(\frac{g S t}{u_n}\right),\qquad u_n = \frac{h^{2/3} S^{1/2}}{n_m}
```

The first is the Voellmy law, the second the Manning law. Without friction ($`\mu \to 0`$, $`\xi \to \infty`$),
$`u = g S t`$. In the thalweg cell ($`h`$ = 4.91 m) the velocity at 20 s is 24.2 m/s with the Voellmy law (terminal
velocity $`u_t`$ = 35.9 m/s) and 18.3 m/s, almost uniform flow, with the Manning law (Figure 1 (d)).

**Discharge ratio.** The measure is the sum, over the cells in the window (Ω: s inside the window and
$`\lvert n \rvert \le`$ 60 m), of the flow depth times the along-thalweg velocity, divided by the same sum for the exact
solution.

```math
R_Q = \frac{\sum_{c \in \Omega} d_c\, u_{s,c}}{\sum_{c \in \Omega} h_0(n_c)\; u^{ex}\!\left(h_0(n_c),\, t\right)},
\qquad
h_0(n) = \max\left(5 - z_c(n),\ 0\right)
```

$`d_c`$ is the computed flow depth (the sum of the water depth and the sediment column for the Voellmy law) and
$`u_{s,c}`$ the along-thalweg component of the computed velocity. The frictionless configuration uses the ratio
$`R_u`$ of the sums of the velocities of the cells near the thalweg ($`\lvert n \rvert <`$ 7.5 m).

| Symbol | Meaning | Unit |
|---|---|---|
| $`s`$, $`n`$ | Distance along the thalweg (positive downstream) and cross-channel distance | m |
| $`S`$ | Slope (0.4) | — |
| $`z_c`$ | Shape of the V-shaped valley (wall slope 0.6, bottom rounding length 21 m) | m |
| $`\mu`$, $`\xi`$ | Apparent friction coefficient (0.25) and turbulence coefficient (1750) of the Voellmy law | —, m/s² |
| $`n_m`$ | Manning roughness coefficient (0.1) | s/m^(1/3) |
| $`h`$, $`d`$ | Flow depth (exact solution, computed) | m |
| $`u`$, $`u_t`$, $`u_n`$ | Along-thalweg velocity and terminal velocity of the Voellmy and Manning laws | m/s |
| $`g`$ | Gravitational acceleration (9.8) | m/s² |

## Pass criteria

`Check_vchannel.py` checks the following on the last field output and passes if all are satisfied.

**(1) Frictionless (`fr`, three orientations).** At 1 s, the velocity ratio near the thalweg in s = −400 to −200 m
satisfies

```math
0.96 \le R_u \le 1.01
```

**(2) 4 neighbours, 0° (`vo4`, `w4`).** At 20 s, the discharge ratio in s = −150 to 100 m satisfies

```math
\left|R_Q - 1\right| \le 0.02
```

**(3)–(5) 8 neighbours (`vo`, `vo0`, `w`, three orientations).** At 20 s, the discharge ratio in s = −150 to 100 m
and its spread over the three orientations satisfy (thresholds in the table)

```math
R_{lo} \le R_Q \le R_{hi},
\qquad
\frac{\max R_Q - \min R_Q}{\overline{R_Q}} \le \delta
```

| Criterion | Configuration | $`R_{lo}`$ | $`R_{hi}`$ | $`\delta`$ (spread over orientations) |
|---|---|---|---|---|
| (3) | `vo` | 0.86 | 1.02 | 0.10 |
| (4) | `vo0` | 0.86 | 1.00 | 0.05 |
| (5) | `w` | 0.80 | 1.00 | 0.04 |

The tolerances are the values of the 5 m grid computation plus a margin of 2–3 % (the note in `Check_vchannel.py`).
The lower side of (1) allows for the one-step lag (0.975). (1) also guards that the blockage ratio of the dynamic
reassignment of blocked openings is measured with the flow depth (the sum of the water depth and the sediment column)
in mass-flow computations (measured with the water depth alone, it becomes 1.12 at 0°; developer.md §130).
`Run_MPI.sh N` applies the same criteria and also checks whether the field outputs are byte-identical to the serial
result (`result_*_serial/`; in the default build a difference fails the run, in a `make OPT=fast` build it only warns;
developer.md §172.2). There is no reference.

## Results

![Results: cross-channel velocity profile at 20 s and the exact solution](figs/vchannel.webp)

**Figure 2** Cross-channel profile of the along-thalweg velocity at 20 s (5 m wide averages weighted by flow depth).
Lines are the exact solution, markers the computation (three orientations; the legend gives the discharge ratio
$`R_Q`$ in brackets). (a) Voellmy law, default. (b) Voellmy
law, `f_opening_dynamic = 0`. (c) Water, default.

![Results: values of the criteria and their tolerances](figs/result.webp)

**Figure 3** Values of the criteria. Grey bands are the tolerances. (1) Frictionless velocity ratio. (2) Discharge
ratio with 4 neighbours at 0°. (3)–(5) Discharge ratios. The rightmost panel is the spread over orientations
(max − min)/mean with its tolerances.

**Judgement.** All 14 runs satisfy the five criteria, and `Check_vchannel.py` prints
`== vchannel (exact solution of a uniform V-shaped channel) check: PASS ==`: the test passes.

| Criterion | Configuration | 0° | 22.5° | 45° | Tolerance |
|---|---|---|---|---|---|
| (1) Velocity ratio $`R_u`$ | `fr` | 0.995 | 0.994 | 0.990 | 0.96–1.01 |
| (2) Discharge ratio $`R_Q`$ | `vo4`, `w4` | 0.990, 0.995 | — | — | 0.98–1.02 |
| (3) Discharge ratio $`R_Q`$ | `vo` | 0.975 | 0.954 | 0.902 | 0.86–1.02 |
| (4) Discharge ratio $`R_Q`$ | `vo0` | 0.925 | 0.914 | 0.893 | 0.86–1.00 |
| (5) Discharge ratio $`R_Q`$ | `w` | 0.842 | 0.844 | 0.860 | 0.80–1.00 |

| Configuration | Spread over orientations (tolerance) | Velocity ratio near the thalweg (0°, 22.5°, 45°; not judged) | Flow width (0°, 22.5°, 45°; not judged) |
|---|---|---|---|
| `vo` | 0.077 (0.10 or less) | 0.985, 0.948, 0.936 | 60, 58, 60 m |
| `vo0` | 0.035 (0.05 or less) | 0.934, 0.912, 0.910 | 60, 55, 53 m |
| `w` | 0.020 (0.04 or less) | 0.870, 0.856, 0.895 | 60, 59, 60 m |

The velocity ratio near the thalweg is the sum of the along-thalweg velocities of the cells with
$`\lvert n \rvert <`$ 7.5 m divided by that of the exact solution, and the flow width is the area of the cells in the
reach with a flow depth above 5 cm divided by the length of the reach (250 m); `Check_vchannel.py` prints both.

**4 neighbours and frictionless.** The 4-neighbour run at 0° (2), which uses no diagonal edges, agrees with the exact
solution to 1 %: 0.990 with the Voellmy law and 0.995 with water. The frictionless acceleration (1) is also within 1 %
of $`g S`$ at every orientation.

**Discharge deficit with 8 neighbours.** The default 8-neighbour runs give 0.84–0.97 times the exact discharge. The
computed flow spreads sideways (the width with a flow depth of 5 cm or more is 53–60 m, while the exact solution keeps
the initial 41 m), the shallow margins flow, and the velocity near the thalweg drops to 0.86–0.99 times the exact value
(Figure 2). Water has the largest deficit (0.84–0.86) and the smallest spread over orientations (2.0 %). The Voellmy law
with the defaults is closest to the exact solution at 0° (0.975) but drops to 0.902 at 45°, giving the largest spread
(7.7 %); with `f_opening_dynamic = 0` the discharge is lower (0.893–0.925) and the spread shrinks to 3.5 %. The
tolerances are the values of the 5 m grid computation plus a margin, so passing (3)–(5) shows that this deficit has not
grown from its present size, not that the computation matches the exact solution.

## Limitations

- In this channel, whose flow is 8 cells wide, the 8-neighbour computation gives a smaller discharge than the exact
  solution (table of results). The error shrinks roughly in proportion to the grid spacing (with Δx = 2.5 m, the
  Voellmy law with `f_opening_dynamic = 0` gives 0.95 and 0.91 (0° and 45°) and water 0.91 and 0.93;
  developer.md §130.2, §130.6).
- The exact solution holds for a resistance law without cross-channel stress, and only in a reach uniform in the flow
  direction. Cross-channel mixing and the rarefaction waves at the ends of the reach are not covered.
- To reduce the dependence on the valley orientation for flows running down V-shaped gullies, use
  `f_opening_dynamic = 0`, whose spread over orientations is small (example
  [snow_avalanche](../../../examples/snow_avalanche/en/README.md)). In valleys with a flat floor and steep walls, 0
  does not restore the passage width of the lines next to the walls, so keep the default 3
  ([Passage-width adjustment](../../../docs/en/users_guide/passage_width.md); comparison for the debris flow of the
  example debris_fan in developer.md §130.11).
- Entrainment, deposition, stopping and the steep-slope correction are not used.

## How to run

```
make
./Run.sh          # generate the inputs -> 14 runs -> Check_vchannel.py (about 4 min serial)
./Run_MPI.sh 2    # MPI (2 ranks): the criteria, plus a comparison of the field outputs with the serial result
python3 Fig.py    # draw Figures 1-3 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

`Check_vchannel.py` decides pass or fail by comparison with the exact solution (there is no comparison with a
reference). The nightly CI runs it serial and with MPI (np = 2).

| File | Content |
|---|---|
| `param_voellmy.txt`, `param_water.txt` | The two templates (Voellmy law, water) |
| `make_init.py` | Writes the inputs `data_<orientation>/` and the configurations `p_<configuration>_<orientation>.txt` |
| `Check_vchannel.py` | Exact solution and criteria (standard library only) |
| `Run.sh`, `Run_MPI.sh` | Run and judge (a copy of the serial output is kept in `result_*_serial/`) |
| `Fig.py` | Figures 1–3 (the setup from the geometry of `make_init.py`, the results from `result_<configuration>_<orientation>/` with the functions of `Check_vchannel.py`) |
| `result_<configuration>_<orientation>/` | Results (fields `H`, `Hs`, `u`, `v` at the last time) |

## Related documents

- [Passage-width adjustment](../../../docs/en/users_guide/passage_width.md) — dynamic reassignment of blocked openings and the blockage ratio
- [Debris flow, slope failure and moving bed layer](../../../docs/en/users_guide/massflow.md) — the Voellmy law
- developer.md §130 (cause of the dependence on the gully orientation, and the form of this test), §68.14, §68.41 (dynamic reassignment)
- [test/vshaped](../../vshaped/en/README.md) (rainfall runoff of a V-shaped catchment at 0° and 45° against the theoretical solution), [test/volcano](../../volcano/en/README.md) (uniform flow of the Voellmy law on a uniform slope)

## References

[^voellmy55]: Voellmy, A. (1955): Über die Zerstörungskraft von Lawinen. *Schweizerische Bauzeitung*, 73, 159–165, 212–217, 246–249, 280–285.
