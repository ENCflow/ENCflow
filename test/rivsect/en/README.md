# test/rivsect — Discharge of uniform flow in a river with sloping banks that is only a few cells wide

> English mirror of test/rivsect/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test computes uniform flow in a straight river on a grid with 4 to 5 cells across, and compares the discharge with the
Manning formula applied to the same depths. The shape of the section (flat bed, trapezoid, V shape) and the direction of the
river relative to the grid (0°, 26.6°, 45°) are varied.

**The flat-bed section agrees; the sections with sloping banks carry too little water.** With the default settings, the ratio to the
Manning formula is 0.94–1.02 for the flat bed, 0.75–0.92 for the trapezoid and 0.67–0.82 for the V shape. To carry the same
discharge, the depth must be 8–16 % larger in the V shape and 5–17 % larger in the trapezoid. In a computation of a real river, the
water level comes out too high by this amount.

**Two settings make the shortfall smaller.** With `f_hcap_upwind = 3` and `f_dry_head_cap = 5` of `&list_enc` used together, the
ratio becomes 0.82–0.99 for the trapezoid and 0.79–0.93 for the V shape, and the extra depth shrinks to 1–11 % in the trapezoid and
3–9 % in the V shape. The discharge of the flat bed does not change.

**A pass does not mean agreement with the Manning formula.** The test measures this error of the present version and watches that
it does not grow. The causes are given in [Results](#results), and the points to note in use in [Limitations](#limitations).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan of the three directions, the three sections, and the long section](figs/setup.svg)

**Figure 1** Setup. (a)–(c) Plan around the measured section. The depth of blue is the depth of the cells of the V-shaped section,
brown is the dry bank, the blue lines are the waterlines and the arrow is the flow direction. (d)–(f) Cross-sections. Each cell has
a flat bed, so the banks become steps (the dashed lines are the original shapes). (g) Long section. Both ends are walls.

| Item | Value |
|---|---|
| River | Slope S = 0.003, Manning roughness n = 0.035, length 2500 m |
| Section | Flat bed (width 25 m, depth 1.75 m, vertical walls), trapezoid (surface width 23 m, depth 1.75 m, banks 1:2), V shape (surface width 23 m, depth 2.3 m) |
| Direction | 0°, 26.6° (2 cells east, 1 cell north) and 45° from the x axis of the grid |
| Grid | Δx = 5 m (the surface width of 23 m is 4.6 cells), Δt = 0.25 s |
| Initial | Water at the depth of uniform flow is placed at rest over the whole length |
| Duration | 240 s. The flow becomes almost uniform, and the influence of the two ends has not reached the middle |
| Boundaries | Walls at both ends |
| Output | Depth every 60 s |

The nine combinations of section and direction are computed with the following three settings, 24 configurations in all.

| Configuration | Settings | Runs |
|---|---|---|
| Default (`def`) | All defaults | 9 |
| Matched edge depth (`edge`) | `f_hcap_upwind = 3`, `f_dry_head_cap = 5` | 9 |
| No advection term (`noadv`) | `f_govequation = 1` | 6 (trapezoid and V shape) |

The edge depth is the thickness of the water that flows between two neighbouring cells.

## Theory

**Velocity of each strip.** In the middle of the river, before the influence of the ends arrives, the flow is uniform along the river
and the depth does not change. If the river is divided into narrow strips that exert no force on each other, the velocity $`u`$ of
each strip is set by its own depth $`h`$ alone.

```math
\frac{du}{dt} = g S - \frac{g\,n^2 u^2}{h^{4/3}}
\quad\Rightarrow\quad
u = u_n \tanh\!\left(\frac{g S t}{u_n}\right),\qquad u_n = \frac{1}{n}\,h^{2/3} S^{1/2}
```

$`u_n`$ is the uniform-flow velocity of the Manning formula[^chow59]. In the middle strip ($`h`$ = 2.3 m) it is 2.73 m/s, and the
velocity after 240 s is 99 % of it.

**Discharge ratio.** The computed discharge is taken from the increase, over the last 60 s, of the volume of water $`V`$ downstream of
the measured section (s = 0). The discharge ratio $`R`$ is this increase divided by the theoretical discharge integrated over the same
time.

```math
R = \frac{V(t_2) - V(t_1)}{\displaystyle\int_{t_1}^{t_2} \sum_i h_i\,u_i(t)\,b_i\,dt},\qquad t_1 = 180\ \mathrm{s},\quad t_2 = 240\ \mathrm{s}
```

$`h_i`$ and $`b_i`$ are the depth of the cells with the same depth and their width per 1 m of river length. They are counted from the
cells on the grid, so the change of the section caused by representing an oblique river with steps does not enter $`R`$.

**Conversion to depth.** When the discharge ratio is $`R`$, carrying the original uniform-flow discharge needs a depth at which the
conveyance of the section is $`1/R`$ times larger. This increase of the depth is computed with $`R`$ taken as independent of the depth.

**Mixing between strips.** In a real river, turbulence mixes momentum between the strips, so the discharge is slightly smaller than the
sum above. Solving the uniform-flow equation with a transverse eddy viscosity of $`0.15\,u_* h`$ to $`0.6\,u_* h`$[^fischer79] gives
0.99–0.97 times the sum for the V shape and 0.99–0.98 times for the trapezoid at these dimensions (our estimate).

| Symbol | Meaning | Unit |
|---|---|---|
| $`S`$, $`n`$ | Slope of the river, Manning roughness coefficient | —, s/m^(1/3) |
| $`h`$, $`u`$ | Depth of a strip and velocity along the river | m, m/s |
| $`u_n`$ | Uniform-flow velocity of the Manning formula | m/s |
| $`u_*`$ | Friction velocity $`\sqrt{g h S}`$ | m/s |
| $`V`$ | Volume of water downstream of the measured section | m³ |
| $`R`$ | Discharge ratio (computed ÷ theory) | — |
| $`g`$ | Gravitational acceleration (9.8) | m/s² |

## Pass criteria

`Check_rivsect.py` checks the following, and the test passes when all are satisfied.

**(1) Measurement.** The mean depth over the 100 m upstream and the 100 m downstream of the measured section stays within 5 mm of the
initial depth (the influence of the ends has not arrived).

**(2) Flat bed (0°, 45°).** The result agrees with the theory.

```math
\left|R - 1\right| \le 0.03
```

**(3) Flat bed at 26.6°, and the sections with sloping banks (19 runs).** The discharge ratio is at least the lower limit in the
table and at most 1.05.

```math
R_{lo} \le R \le 1.05
```

| Section | Configuration | 0° | 26.6° | 45° |
|---|---|---|---|---|
| Flat bed | Default | Judged by (2) | 0.92 | Judged by (2) |
| Trapezoid | Default | 0.88 | 0.72 | 0.88 |
| Trapezoid | Matched edge depth | 0.96 | 0.79 | 0.93 |
| Trapezoid | No advection term | 0.94 | 0.94 | 0.97 |
| V shape | Default | 0.80 | 0.64 | 0.79 |
| V shape | Matched edge depth | 0.90 | 0.76 | 0.86 |
| V shape | No advection term | 0.84 | 0.82 | 0.88 |

The values are $`R_{lo}`$: the results of the present version minus 0.02–0.03. They are not derived from theory.

**(4) Flat bed with the matched edge depth (3 runs).** The discharge ratio does not change from the default settings.

```math
\left|R_{\mathrm{edge}} - R_{\mathrm{def}}\right| \le 0.005
```

`Run_MPI.sh N` applies the same criteria and also checks that the depth output is byte-identical to the serial result. There is no
reference.

## Results

![Results: discharge ratio for each section and direction](figs/rivsect.svg)

**Figure 2** Discharge ratio. The black line is the Manning formula, and the grey bands are the accepted ranges.

| Section | Direction | Manning discharge | Ratio: default | Ratio: matched edge depth | Ratio: no advection term | Extra depth for the same discharge: default | Same: matched edge depth |
|---|---|---|---|---|---|---|---|
| Flat bed | 0° | 99.4 m³/s | 1.000 | 1.000 | — | 0.00 m (0 %) | 0.00 m (0 %) |
| Flat bed | 26.6° | 97.8 m³/s | 0.936 | 0.937 | — | +0.07 m (4 %) | +0.07 m (4 %) |
| Flat bed | 45° | 98.4 m³/s | 1.022 | 1.022 | — | −0.02 m (−1 %) | −0.02 m (−1 %) |
| Trapezoid | 0° | 69.3 m³/s | 0.915 | 0.985 | 0.967 | +0.08 m (5 %) | +0.01 m (1 %) |
| Trapezoid | 26.6° | 73.1 m³/s | 0.747 | 0.819 | 0.964 | +0.30 m (17 %) | +0.20 m (11 %) |
| Trapezoid | 45° | 73.2 m³/s | 0.899 | 0.953 | 1.003 | +0.10 m (6 %) | +0.05 m (3 %) |
| V shape | 0° | 57.7 m³/s | 0.819 | 0.929 | 0.862 | +0.18 m (8 %) | +0.07 m (3 %) |
| V shape | 26.6° | 54.8 m³/s | 0.672 | 0.789 | 0.845 | +0.37 m (16 %) | +0.21 m (9 %) |
| V shape | 45° | 55.9 m³/s | 0.807 | 0.883 | 0.909 | +0.19 m (8 %) | +0.11 m (5 %) |

`Check_rivsect.py` prints `== rivsect (uniform flow in a river with sloping banks, a few cells wide) check: PASS ==`, and the test
passes.

**Mixing in a real river does not explain the shortfall.** Mixing between the strips takes away 1–3 %, while the computation with the
default settings is short by 8–33 %.

**There are two causes.** Both concern the water that moves between the bank and the middle through the diagonal links.

![Causes: different depths on the way in and out, and momentum lost at the bank](figs/cause.svg)

**Figure 3** Why the discharge is too small. (a), (b) Two neighbouring cells of the V-shaped section. Orange is the thickness of the
water that flows between them (the edge depth, with the default settings), and the dashed line is the mean of the two depths. (c) Plan
of the river. The orange arrows are the flow along the diagonal links.

1. **The thickness of the flowing water differs between the two directions.** Even with a level surface, water going from the bank to the
   middle flows with the depth of the shallow side, and water going from the middle to the bank flows with the harmonic mean of the two
   depths. The cap that keeps the flowing water from being thicker than the depth upstream (`f_hcap_upwind = 1`) and the cap that keeps water
   from climbing onto high ground (`f_dry_head_cap = 4`) also act on the deep water over a sloping bank. The thickness is smaller than the mean of the two depths,
   so less water passes, and the difference between the two directions turns into a circulation that does not exist in reality: it returns
   to the middle through the transverse links. This is most of the shortfall that remains without the advection term.
2. **The momentum of the water that reaches the bank is lost.** Water that reaches the bank through a diagonal link turns and goes back to
   the middle through another link. When the way straight ahead is blocked by the dry bank, the advection term does not hand the momentum of
   the arriving water to the link by which it leaves. The leaving water has to speed up again from a slow state every time, and the whole
   river slows down by that amount. The shortfall of the flat bed at 26.6° is also this effect, at its stepped banks.

**The matched edge depth removes cause 1.** On a deep slope under a nearly level surface, water flows with the mean of the two depths in
both directions (the dashed line in Figure 3; at most twice the depth of the shallow side). The flowing water becomes thicker, and the
circulation that does not exist in reality disappears. The formulas are in
[The cap on the edge depth toward higher ground §4.2](../../../docs/en/users_guide/dry_head_cap.md). The shortfall of 20 % that remains
at 26.6° is taken to be the part of cause 2 and the part by which the computation evens out the velocity differences between the strips
when the flow is oblique to the grid (developer.md §221; in Japanese).

## Limitations

- **In a river 4 to 5 cells wide, the water level comes out too high.** When a river with sloping banks is computed with the defaults,
  use this table as a guide to the error, and adjust the roughness against observed levels or a one-dimensional steady-flow calculation.
  The error depends on the direction of the river, so in a winding river a single roughness cannot match everywhere.
- **Even with the matched edge depth, a shortfall of 10 to 30 % remains in a river oblique to the grid.** Adjust the roughness after
  choosing this setting. Oscillations of the water surface take longer to settle
  ([The cap on the edge depth toward higher ground §4.2](../../../docs/en/users_guide/dry_head_cap.md)).
- **The shortfall is larger in a river with a gentle slope that is deep for its width.** In a trial with a river 92 m wide, 7 to
  9 m deep, with a slope of 1.2×10⁻⁴ and a roughness of 0.028 on a 20 m grid (4.6 cells across), the discharge ratio with the
  default settings was 0.56 to 0.87 for a trapezoid and 0.56 to 0.81 for a V shape. The depth needed to carry the same discharge was 8
  to 38 % larger. With the matched edge depth the ratio is 0.77 to 0.92 for the V shape and 0.77 to 0.96 for the trapezoid, but for a
  trapezoid with shallow bank cells that runs along the grid (0°) it stays at 0.77 (developer.md §221).
- **Halving the grid spacing does not reduce the error much.** With the V-shaped section on a 2.5 m grid (9.2 cells) and the default
  settings, the discharge ratio is 0.88, 0.75 and 0.80 (0°, 26.6° and 45°; 0.82, 0.67 and 0.81 on the 5 m grid; `./Run.sh fine`).
- **In a river with a given bank crest height, leaving out the advection term of the channel cells is another way.** This is
  `f_channel_advection = 0` ([River channels](../../../docs/en/users_guide/channel.md#limits-on-coarse-grids); example
  [ea_2d_benchmark/test7](../../../examples/ea_2d_benchmark/test7/en/README.md#advection-term-in-the-river)). It removes the part
  of cause 2. Even then, a shortfall of 9–16 % remains in the V-shaped section (the part of cause 1).
- **Do not use depth × velocity to obtain a discharge from the output.** In the V-shaped section, the product of the outputs of depth `H`
  and velocity `u`, `v` is 5–12 % larger than the discharge that actually flows. The velocity output is the mean velocity of the links in
  eight directions, and the different thickness of the water in each link does not enter it. Use the output of the discharge per unit width
  `m`, `n`, or the discharge of a [flux transect](../../../docs/en/users_guide/record.md#flux-transects-time-series-of-crossing-discharge).
- Only uniform flow in a straight river is checked. Bends, confluences, changes of width, and flow over the flood plain are not covered.

## How to run

```
make
./Run.sh          # generate the input → 24 runs → Check_rivsect.py (about 5 minutes, serial)
./Run.sh fine     # 3 runs of the V-shaped section on a 2.5 m grid (optional, about 30 minutes on one core; prints values only)
./Run_MPI.sh 2    # MPI (2 ranks). Applies the criteria and compares the depth output with the serial result
python3 Fig.py    # draw Figures 1–3 in figs/ (python3 Fig.py en for the English version in en/figs/)
```

`Check_rivsect.py` decides pass or fail. The nightly CI runs this test.

| File | Content |
|---|---|
| `param.txt` | Template of the settings (V shape, 0°, default) |
| `make_init.py` | Writes the input `data_<section>_<direction>/` and the settings of each configuration, `p_<section>_<direction>_<mode>.txt` |
| `Check_rivsect.py` | Theoretical discharge and criteria (standard library only) |
| `Run.sh`, `Run_MPI.sh` | Run and judge (a copy of the serial output is kept in `result_*_serial/`) |
| `Fig.py` | Figures 1–3 |
| `result_<section>_<direction>_<mode>/` | Results (depth `H` every 60 s) |

## Related documents

- [Advection term §4.4.5](../../../docs/en/users_guide/advection.md#445-limits-of-the-default-rules) — limits of the default rules
- [The ENC grid §3](../../../docs/en/users_guide/encgrid.md) — links in eight directions and the edge depth
- [The cap on the edge depth toward higher ground §3 and §4](../../../docs/en/users_guide/dry_head_cap.md) — edge depth of a climbing edge, its limits,
  and the formulas of the matched edge depth
- [test/uniflow](../../uniflow/en/README.md) (uniform flow in channels with a flat bed), [test/vchannel](../../vchannel/en/README.md) (flow in a steep V-shaped valley)
- developer.md §221 (separation of the causes, and the design of the matched edge depth; in Japanese)

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill.
[^fischer79]: Fischer, H. B., List, E. J., Koh, R. C. Y., Imberger, J. and Brooks, N. H. (1979): *Mixing in Inland and Coastal Waters*. Academic Press.
