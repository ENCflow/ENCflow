# test/wetbank — rain-wetted banks and the depth of an oblique raster channel

> English mirror of test/wetbank/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case wets the banks of a one-cell-wide channel running obliquely to the grid (a staircase on the raster) with
rain, and checks that the channel depth changes only by the rain inflow. When the slow velocity of the thin film on
the banks enters the flux of the deep channel as an upwind value of the advection term, the channel is braked
artificially and becomes deeper ([One-cell channels and the upwind donor of the advection term](../../../docs/en/users_guide/advection_donor.md),
[Advection schemes](../../../docs/en/users_guide/advection.md) §4.4).

The extra depth E beyond the rain inflow (theoretical value 0) is −0.4 to 3.7 % with the combination of the old values
(3, 1, 1, 3) and 0.2 to 2.0 % with the four-value combination (4, 2, 2, 4; the default), within the 5 % of the check in
all nine geometries. The configurations with `f_advection_donor = 0`, which has no measure for the upwind donor, make
the oblique channels 10 to 51 % deeper.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, sketch of a step, cross-section](figs/setup.webp)

**Figure 1** Setup (the 22.5°, Δx = 50 m, one-cell geometry). (a) Plan. Water enters by segment inflow at the western
channel cell, and the east end is a free outflow. Yellow marks the banks of the measured reach. (b) Sketch of one step
of the staircase. In the control volume (dashed) of edge e (Q → R), ① at the flow-direction face c, the velocity of the
upstream link B → Q on line k is applied to all water entering Q; ② at the lateral face, the water entering across it
from P takes the velocity of the parallel link P → S. B and S are bank cells, and when rain wets them these links are
films that carry almost no flow. (c) Cross-section sketch. The banks are high enough not to be overtopped and slope
toward the channel.

| Item | Value |
|---|---|
| Channel | From the west edge: an eastward entry reach (length l_in = 300 m; 400 m for Δx = 100 m) → a straight oblique reach at angle θ to the grid (length L = 4 km) → an eastward exit reach → free outflow at the east edge |
| Channel cells | Cells whose perpendicular distance from the centreline lies within a band of thickness ω = N Δx (cos θ + sin θ) (river mask). N = 1 is the four-connected one-cell staircase (the same type as the river mask of tutorials/chichibu) |
| Bed | 100 − 0.0044 s m at distance s along the centreline (slope 0.0044) |
| Banks | A 250 m strip on each side of the channel. The ground is bed + 6 m and rises at 2 % away from the channel edge (rainwater drains to the channel at once). Outside the strip is outside the domain |
| Roughness | n = 0.035 (channel and banks) |
| Upstream end | Segment inflow Q₀ = 6 m²/s × N Δx (about 2 m deep in a grid-aligned one-cell channel) |
| Rain | None in the dry-bank cases; 20 mm/h over the whole domain in the rain cases |
| Initial state, time step | Zero depth; Δt = Δx / 25 (2 s for Δx = 50 m) |
| Duration, output | 3 hours; depth every 30 minutes (steadiness is checked with the last two outputs) |
| Measured reach | Channel cells in the central half of the oblique reach (s = l_in + L/4 to l_in + 3L/4) |

![Setup: close-ups of the nine geometries](figs/setup_shapes.webp)

**Figure 2** Close-ups of the middle of the oblique reach for the nine geometries (each 900 m × 520 m). In a one-cell
staircase, a smaller Δx gives more steps per kilometre. Resolving the 100 m wide channel with 2 or 4 cells gives a band
with staircase edges.

| Geometry | Orientation θ | Δx | Cells across N | Thickness ω | Q₀ |
|---|---|---|---|---|---|
| `a0_dx50_n1` | 0° | 50 m | 1 | 50 m | 300 m³/s |
| `a10_dx50_n1` | 10° | 50 m | 1 | 58 m | 300 m³/s |
| `a22p5_dx50_n1` | 22.5° | 50 m | 1 | 65 m | 300 m³/s |
| `a30_dx50_n1` | 30° | 50 m | 1 | 68 m | 300 m³/s |
| `a45_dx50_n1` | 45° | 50 m | 1 | 71 m | 300 m³/s |
| `a22p5_dx100_n1` | 22.5° | 100 m | 1 | 131 m | 600 m³/s |
| `a22p5_dx25_n1` | 22.5° | 25 m | 1 | 33 m | 150 m³/s |
| `a22p5_dx50_n2` | 22.5° | 50 m | 2 | 131 m | 600 m³/s |
| `a22p5_dx25_n4` | 22.5° | 25 m | 4 | 131 m | 600 m³/s |

The cases are 9 geometries × 2 bank states (dry banks, rain 20 mm/h) × 6 configurations of the advection term = 108.
Names read like `a22p5_dx50_n1_r20_o3` (22.5°, Δx 50 m, one cell, rain 20 mm/h, o3). Every configuration states all
four switches (none depends on the defaults).

| Configuration | Group | `f_advection_donor`, `f_advection_bend`, `f_advection_lateral`, `f_dry_head_cap` | Role |
|---|---|---|---|
| `o0` | old group | 0, 1, 0, 3 | no measure for the upwind donor (donor-0 configuration) |
| `o3l0` | old group | 3, 1, 0, 3 | measure on the flow-direction faces only (lateral-0 configuration) |
| `o3` | old group | 3, 1, 1, 3 | combination of the old values |
| `o0n` | new group | 0, 2, 0, 4 | donor-0 configuration |
| `o4l0` | new group | 4, 2, 0, 4 | lateral-0 configuration |
| `o4` | new group | 4, 2, 2, 4 | four-value combination (the default) |

With `f_advection_donor = 0`, the values 1 and 2 of `f_advection_lateral` are treated like 0.

## Theory

**Depth increase from the rain inflow.** Rain on the banks drains into the channel at once along the cross slope. By
steady mass conservation, the discharge at distance s along the centreline is the upstream discharge plus the rain on
the area $`A(s)`$ of the domain up to s. Friction in the two-dimensional shallow-water equations acts only on the bed,
so the uniform depth is proportional to the 3/5 power of the discharge[^chow59].

```math
Q(s) = Q_0 + R\,A(s),
\qquad
h \propto Q^{3/5}
\quad\Longrightarrow\quad
\frac{h_{\mathrm{rain}}}{h_{\mathrm{dry}}} = \left(\frac{Q}{Q_0}\right)^{3/5} \approx 1 + 0.6\left(\frac{Q}{Q_0} - 1\right)
```

The change in depth beyond the rain inflow, caused by wetting the banks, is the extra depth E. Its theoretical value is
0. $`Q`$ is taken at the middle of the measured reach, $`s_{\mathrm{mid}} = l_{\mathrm{in}} + L/2`$. The linearisation
error is about $`0.12\,x^2`$ (at most 0.03 % for $`x = Q/Q_0 - 1 \le 0.046`$), two orders smaller than the tolerances.

```math
E = \frac{h_{\mathrm{rain}}}{h_{\mathrm{dry}}} - 1 - 0.6\left(\frac{Q(s_{\mathrm{mid}})}{Q_0} - 1\right)
```

**Artificial brake.** The momentum-conservative advection term counts the momentum carried by water through the faces
of a control volume around edge e ([Advection schemes](../../../docs/en/users_guide/advection.md) §4.2; the conservative
approach follows Stelling and Duinmeijer[^sd03]).

```math
A_e = -\,\frac{\ell_m}{\bar h_e}\left[
\frac{q_n\,(\bar u_n - u_e) - q_c\,(\bar u_c - u_e)}{L_k}
+ \frac{q_{t+}\,(\bar u_{t+} - u_e) + q_{t-}\,(\bar u_{t-} - u_e)}{W_k}
\right]
```

The flux $`q_c`$ at the flow-direction face c is all the water entering the face cell Q, and its upwind value
$`\bar u_c`$ is taken from the upstream link B → Q on line k. The upwind values $`\bar u_{t\pm}`$ at the lateral faces are
those of the parallel links beyond the faces (P → S; Figure 1 (b)). At a step of the staircase, B and S are bank cells;
when rain wets them, these links take the slow velocity of a film that carries almost no water ($`\bar u \approx 0`$).
Then $`q_c\,u_e`$ remains inside the brackets, and e is decelerated at a rate $`\ell_m q_c u_e / (\bar h_e L_k) \approx u_e^2 / L_k`$.
Almost no water comes from B or S, so the deceleration exists only in the computation. With dry banks (depth below the
threshold depth dd), walls and dry cells supply no momentum, and the brake does not occur.

**Rules.** The two groups treat these two places as follows. All of these rules are ENCflow's own
([Advection schemes](../../../docs/en/users_guide/advection.md) §4.4, developer.md §102, §110.25 and §113).
`f_advection_bend` (1, 2) and `f_dry_head_cap` (3, 4) are rules for bends and for edges climbing to higher ground that act
with dry banks too; they are kept the same within each group.

| Switch | Value | Treatment |
|---|---|---|
| `f_advection_donor` | 0 | flow-direction face: use the value of the wet upstream cell on line k as it is |
| | 3 | flow-direction face: if the actual flow of the donor on line k is below ε times the largest inflow link of the face cell and its depth is also below ε times that of the face cell, move the upwind value to $`u_e`$ (treat it as neutral; ε = 0.1) |
| | 4 | in addition to 3, split the face flux into the flows of the incoming links and apply the velocity of the donor on line k only to the part of the flow its link represents |
| `f_advection_lateral` | 0 | lateral face: use the value of the parallel link as it is |
| | 1 | lateral face: a parallel link that is a film thinner than ε times the entering water does not represent it; the momentum deficit $`(1 - \cos\theta)\,u_e`$ of water entering from another direction is counted |
| | 2 | in addition to 1, when the unit-width flow of the parallel link exceeds twice that of the source cell, reduce the use of the parallel link by that ratio |

| Symbol | Meaning | Unit |
|---|---|---|
| $`h_{\mathrm{rain}}`$, $`h_{\mathrm{dry}}`$ | mean depth of the channel cells of the measured reach (rain 20 mm/h and dry-bank cases of the same configuration) | m |
| $`Q_0`$, $`Q(s)`$ | discharge at the upstream end and at distance s along the centreline | m³/s |
| $`R`$ | rain intensity (20 mm/h) | m/s |
| $`A(s)`$ | area of the domain cells whose distance along the centreline is 0 to s | m² |
| $`l_{\mathrm{in}}`$, $`L`$ | lengths of the entry reach and the oblique reach | m |
| $`E`$ | extra depth (shown as a percentage) | — |
| $`A_e`$ | advection term of edge e | m/s² |
| $`u_e`$ | velocity of edge e | m/s |
| $`q_c`$, $`q_n`$, $`q_{t\pm}`$ | unit-width flows at the flow-direction faces c, n and the lateral faces (outflow positive at lateral faces) | m²/s |
| $`\bar u_c`$, $`\bar u_n`$, $`\bar u_{t\pm}`$ | upwind values at the faces | m/s |
| $`\bar h_e`$ | depth of the control volume | m |
| $`L_k`$, $`W_k`$ | length and width of the control volume | m |
| $`\ell_m`$ | effective inertia coefficient | — |
| $`h_n`$ | Manning uniform depth of a rectangular section of width ω (hydraulic radius = area / wetted perimeter; a reference value used for the ratio h/h_n in the results) | m |

## Pass criteria

`Check_wetbank.py` averages the depth of the last output (3 hours) over the channel cells of the measured reach to form
$`h`$, and judges the following inequalities. Items 3, 5, 6 and 7 are judged per group (in the new group, read o0, o3l0
and o3 as o0n, o4l0 and o4).

**1. Steady** (108 cases). The difference of the mean depth of the channel cells of the measured reach between the last
two outputs (2.5 and 3 hours).

```math
\left|\bar h^{(3\,\mathrm{h})} - \bar h^{(2.5\,\mathrm{h})}\right| < 0.001\ \mathrm{m}
```

**2. Confined to the channel** (108 cases). The largest depth on the bank cells of the measured reach (no overtopping is
an assumption of the check).

```math
\max_{\mathrm{bank}} h < 0.1\ \mathrm{m}
```

**3. With dry banks, `f_advection_donor = 3` does not change the flow** (old group; nine geometries). Every cell agrees.
In the new group this is not judged; the largest difference in a cell between o0n and o4l0 is recorded (the flow
weights of `f_advection_donor = 4` also change the weights of deep donors, so the property does not hold).

```math
\max_{\mathrm{cells}} \left| h_{\mathrm{o0}} - h_{\mathrm{o3l0}} \right| = 0
```

**4. No extra depth in the grid-aligned channel** (θ = 0°; six configurations).

```math
\left|E\right| \le 1\ \%
```

**5. Not worse than donor 0** (nine geometries).

```math
E_{\mathrm{o3l0}} \le E_{\mathrm{o0}} + 0.5\ \%,
\qquad
E_{\mathrm{o3}} \le E_{\mathrm{o0}} + 0.5\ \%
```

**6. The lateral-face rule does not change the flow with dry banks** (nine geometries). The reach-mean depths with dry
banks are compared between o3 and o0 in the old group and between o4 and o4l0 in the new group.

```math
\left|\frac{h_{\mathrm{dry,o3}}}{h_{\mathrm{dry,o0}}} - 1\right| \le 0.1\ \%,
\qquad
\left|\frac{h_{\mathrm{dry,o4}}}{h_{\mathrm{dry,o4l0}}} - 1\right| \le 0.1\ \%
```

**7. The combinations themselves leave a small extra depth** (o3, o4; nine geometries).

```math
\left|E_{\mathrm{o3}}\right| \le 5\ \%,
\qquad
\left|E_{\mathrm{o4}}\right| \le 5\ \%
```

The size of E with o0, o3l0, o0n and o4l0 is shown as a limitation and not used for pass or fail. The 0.1 % of item 6 and
the 5 % of item 7 are regression bounds with a margin above the present values, not values derived from theory (the
theoretical value is 0). There is no comparison with a reference.

## Results

![Results: extra depth E and dry-bank depth](figs/result.webp)

**Figure 3** Extra depth E per geometry for (a) the old group and (b) the new group. The grey band is the tolerance of
item 7 (|E| ≤ 5 %), and the darker band on the 0° row that of item 4 (|E| ≤ 1 %). (c) Ratio of the dry-bank depth to the
uniform depth h_n of a rectangular section of width ω (not judged).

| Orientation θ | Δx | N | Increase from rain inflow | h / h_n (old group) | E(o0) | E(o3l0) | E(o3) | h / h_n (new group) | E(o0n) | E(o4l0) | E(o4) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0° | 50 m | 1 | 1.5 % | 0.969 | 0.2 % | 0.2 % | 0.2 % | 0.969 | 0.2 % | 0.2 % | 0.2 % |
| 10° | 50 m | 1 | 1.4 % | 1.186 | 12.5 % | 7.4 % | −0.2 % | 1.201 | 11.1 % | 2.0 % | 0.7 % |
| 22.5° | 50 m | 1 | 1.4 % | 1.166 | 32.7 % | 10.2 % | 1.4 % | 1.174 | 31.8 % | 9.1 % | 0.5 % |
| 30° | 50 m | 1 | 1.4 % | 1.018 | 38.9 % | 17.2 % | 3.7 % | 1.091 | 29.5 % | 10.9 % | 0.6 % |
| 45° | 50 m | 1 | 1.4 % | 0.941 | 9.6 % | 8.6 % | 2.4 % | 0.941 | 9.6 % | 8.6 % | 2.0 % |
| 22.5° | 100 m | 1 | 0.8 % | 1.078 | 23.9 % | 10.3 % | 2.3 % | 1.114 | 19.9 % | 6.2 % | 0.7 % |
| 22.5° | 25 m | 1 | 2.7 % | 1.369 | 39.6 % | 4.3 % | −0.4 % | 1.269 | 50.9 % | 13.3 % | 0.7 % |
| 22.5° | 50 m | 2 | 0.8 % | 1.051 | 18.9 % | 8.4 % | 1.4 % | 1.066 | 17.3 % | 8.6 % | 1.0 % |
| 22.5° | 25 m | 4 | 0.8 % | 1.021 | 12.3 % | 6.6 % | 0.8 % | 1.029 | 11.3 % | 6.9 % | 0.6 % |

h is the reach mean of o0 and o0n with dry banks. All seven items pass.

- **In the grid-aligned one-cell channel, wetting the banks changes the depth only by the rain inflow** (E = 0.2 % with
  every configuration).
- **In the oblique channels, `f_advection_donor = 0` makes the channel 10 to 51 % too deep.** The amount depends on the
  orientation (largest around 30°) and grows when the grid is refined with the channel kept one cell wide (at 22.5°,
  Δx = 100, 50 and 25 m give 24, 33 and 40 % with o0 and 20, 32 and 51 % with o0n), because the number of steps per
  kilometre grows inversely with Δx and the whole discharge passes every step. Resolving the same 100 m wide channel
  with 2 and 4 cells reduces it slowly, to 19 and 12 % (o0).
- **The lateral-0 configurations, which act on the flow-direction faces only, still leave 4 to 17 % (o3l0) and 2 to 13 % (o4l0).**
  The main remaining cause is the lateral faces: when the parallel link is a bank film (at or above dd), its slow
  velocity becomes the inflow value of the lateral face.
- **The combinations themselves give −0.4 to 3.7 % (o3) and 0.2 to 2.0 % (o4).** The smallest margin to the 5 % of item 7
  is the 3.7 % of o3 at 30°. The smallest margin of item 5 is at 45°, where E(o3l0) and E(o4l0) are only 1.0 % below
  E(o0) and E(o0n) (45° is the geometry where the measure on the flow-direction faces does little).
- **With dry banks, the lateral-face rule does not change the reach-mean depth.** o3 and o0 differ by less than 0.001 %,
  o4 and o4l0 by at most 0.006 %. Individual cells differ by up to 0.052, 0.030 and 0.018 m between o3 and o0, and
  0.056, 0.031 and 0.024 m between o4 and o4l0, in the 45° staircase and the channels 2 and 4 cells wide (because the
  lateral-face rule also acts on the lateral faces between channel cells). In the other six geometries every cell
  agrees to the printed digits.
- In the new group, o0n and o4l0 do not agree in every cell even with dry banks (the record of item 3; the largest is
  0.150 m at 22.5° and Δx 25 m, and 0.039 m at 10°).
- The flow is steady. The reach-mean difference between the last two outputs is at most 0.09 mm (o0 with rain at 22.5°
  and Δx 25 m), and at most 0.2 mm cell by cell. The largest bank depth is 0.016 m, and the rain film on the measured
  reach is 6 mm on average and 11 mm at most.

![Results: depth along the channel](figs/result_profile.webp)

**Figure 4** Depth of the channel cells in the 22.5°, Δx = 50 m, one-cell geometry (running mean over four step periods
along the centreline distance s). (a) o0 and o3 of the old group; (b) o0n and o4 of the new group. Dashed lines are dry
banks, solid lines rain 20 mm/h, and the thin black line is the dry-bank depth of o3 or o4 multiplied by the rain-inflow
factor $`(Q/Q_0)^{3/5}`$. With rain, o0 and o0n deepen from 2.0 m to about 2.7 m, while o3 and o4 almost follow the thin
black line.

In computations outside the configurations of this case, grid-aligned channels 2 and 4 cells wide (Δx 50 and 25 m)
give E of +7.5, +4.6 and +1.8 % and of +9.9, +4.7 and +1.3 % for o0, o3l0 and o3 in this order (developer.md §110.32).
The rain intensity hardly matters. Once the banks are wet above dd, rain of 2 mm/h (bank film 2 mm on average and 4 mm
at most) gives almost the same E as 20 mm/h (at 22.5° and Δx 50 m: 32.5 / 32.7 % with o0, 8.3 / 10.2 % with o3l0, and
0.5 / 1.4 % with o3; the 2 mm/h run is not part of Run.sh).

## Limitations

- Even with dry banks, the depth of an oblique one-cell staircase differs from that of a grid-aligned channel
  (h / h_n = 0.94 to 1.37 in the old group and 0.94 to 1.27 in the new group; at 22.5° it becomes deeper when the grid is
  refined with the channel kept one cell wide). This is a difference in the conveyance of the raster staircase itself and
  outside the scope of this case. h_n is the value of a rectangular section including sidewall friction, so the 0.969 of
  the grid-aligned channel means agreement with the uniform depth $`(n q / \sqrt{S})^{3/5}`$ = 1.997 m of the
  two-dimensional shallow-water equations (bed friction only).
- Rain falls uniformly over the whole domain, and the rainwater on the banks drains to the channel at once. The momentum
  exchange when the banks carry flow as a floodplain (an inundated valley floor) is not covered.
- The effect of the value of dd is not examined. With dd = 0.1 mm, o0 and o3l0 give the same values (the films are thicker
  than dd; developer.md §102).
- Only steady flow is covered. The jumps on the recession limb of the hydrograph when bank films fall below dd are
  described in [One-cell channels and the upwind donor of the advection term](../../../docs/en/users_guide/advection_donor.md) §3 and §5.
- The bounds of items 6 and 7 are regression bounds and do not guarantee the correctness of the depth of an oblique
  channel itself.

## How to run

```
make
./Run.sh            # serial (about 26 minutes for the 108 cases)
python3 Fig.py      # draws Figures 1–4 into figs/ (python3 Fig.py en draws the English versions into en/figs/)
```

There is no comparison with a reference. `Check_wetbank.py` decides pass or fail (the exit code of `Run.sh`).

| File | Contents |
|---|---|
| `make_init.py` | Writes the terrain `d_<geometry>/` (z, domain mask, river mask, distance s along the centreline, info) and the settings `p_<case>.txt` of all cases (the argument `list` prints the case names) |
| `Run.sh` | Generates the inputs, runs the 108 cases and checks them |
| `Check_wetbank.py` | Pass criteria (items 1–7). The argument `table` also prints the table of results |
| `Fig.py` | Figures 1–4 |
| `d_<geometry>/` | Terrain (made by `Run.sh`) |
| `result_<case>/` | Results. The checks use the last two outputs (H0005, H0006) |

## Related documents

- [One-cell channels and the upwind donor of the advection term](../../../docs/en/users_guide/advection_donor.md) — the mechanism of the artificial brake and where this case fits (§2, §6, §7)
- [Advection schemes](../../../docs/en/users_guide/advection.md) §4.2 and §4.4 — control volume and rules
- developer.md §102 (formulation of `f_advection_donor` and this case), §110.25 (formulation of `f_advection_lateral`), §110.32 (values for grid-aligned channels 2 and 4 cells wide), §113 (the four-value combination)
- [test/tjunction](../../tjunction/en/README.md) (junction loss), [test/stairbank](../../stairbank/en/README.md) (shelf and corner cells), [test/bendloss](../../bendloss/en/README.md) (bends and lateral inflow)

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Manning uniform flow)
[^sd03]: Stelling, G. S. and Duinmeijer, S. P. A. (2003): A staggered conservative scheme for every Froude number in rapidly varied shallow water flows. *Int. J. Numer. Meth. Fluids*, 43, 1329–1354. (momentum-conservative advection)
