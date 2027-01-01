# test/wave_river — The river-mouth rule wave_vmax keeps the channel out of wave-driven longshore transport

> English mirror of test/wave_river/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Wave-driven longshore transport (`fn_wave`) treats every wet cell deeper than the surf zone as a wave source. A channel
whose flow depth exceeds the breaking depth becomes a source, the shallow parts inside it (riffles, bars) are classified
as surf zone, and longshore transport acts inside the channel. The river-mouth rule `wave_vmax` makes cells whose speed
exceeds a threshold neither a source nor surf zone. This test compares the bed of three configurations (no waves, waves
without the rule, waves with the rule) and checks that without the rule the channel bed is moved by waves, while with the
rule the channel matches the run without waves and waves still act on the sea side. The mechanism is in the chapter on
[wave-driven longshore transport](../../../docs/en/users_guide/geomorph.md#wave-driven-longshore-transport-fn_wave).

After 5 hours of morphological time, the bed of the channel with the rule (15 m or more upstream of the mouth) differs from
the run without waves by at most 0.0097 m, 0.004 times the difference of 2.17 m without the rule. On the sea side, the
total bed difference from the run without waves (sum of the absolute erosion and deposition) is 13.0 m³, 1.3 times the
lower limit of 10 m³.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, channel long section and beach profile](figs/setup.webp)

**Figure 1** Setup. (a) Plan (north up). A channel 10 m wide crosses the land in the west and enters the sea in the east.
Yellow is the riffle, the dotted box is the reach judged in (1) and (2), the dashed line is where the beach depth equals
the breaking depth $`h_b = H_b/\gamma`$ (x = 133 m), and the orange arrows show the wave direction. (b) Long section on
the channel axis. The pool depth of 1.2 m exceeds $`h_b`$ = 0.86 m and the riffle depth of 0.5 m is shallower. The
channel is also cut into the sea floor up to x = 150 m. (c) Beach profile away from the channel. The surf zone extends
from the shoreline to x = 133 m.

| Item | Value |
|---|---|
| Domain | 300 m × 200 m (120 × 80 cells, Δx = 2.5 m) |
| Land | x < 100 m. Elevation +1.5 m, no soil (non-erodible) |
| Channel | Rows j = 39–42 (10 m wide). Bed −1.2 m, 1 m of soil. In the sea it is cut where the bed is higher than −1.2 m (up to x = 150 m) |
| Riffle | x = 40–60 m in the channel. Bed −0.5 m |
| Sea | Depth 0.2 m at the shoreline (x = 100 m), beach slope 0.02, 2 m deep offshore. No soil (deposition is possible) |
| Boundaries | Inflow of 10 m³/s through the 4 channel cells at the west edge. Long-wave radiation at the east edge, walls elsewhere |
| Initial state | Still water at level 0 (`f_htype = 2`) |
| Hydraulics | Roughness n = 0.025. dt = 0.15 s. Passage-width reassignment `f_opening_dynamic = 2` |
| Bed load | Ashida–Michiue formula (`f_qbform = 1`). d = 0.5 mm, τ*c = 0.05, λ = 0.4, s = 1.65, `fluv_dzmax` = 0.05 m, slope correction (`fluv_slope = 1`), capacity feed (`fluv_bcfeed = 1`; the inlet bed is fixed) |
| Morphological time | `dt_geomorph` = 1 s, `morfac` = 10. Hydraulic 1800 s = morphological 5 h |
| Waves | Offshore H₀ = 0.5 m, T = 5 s, direction 150° (counter-clockwise from the x axis). K₂ = 0.34, γ = 0.78 (defaults) |
| Output | Z, H, V and Sd at 0, 900 and 1800 s (4 decimals; Z to 0.1 mm) |

| Configuration | Waves | `wave_vmax` | Role | Criteria |
|---|---|---|---|---|
| nowave | none (no `fn_wave`) | — | Bed change by the river alone; reference for the differences | reference for 1–3 |
| novmax | yes | off (default) | Reproduces the problem | 1 (denominator of the ratio), 2 |
| vmax | yes | 0.5 m/s | Effect of the rule | 1, 3 |

## Theory

**Breaking depth.** The breaker height is obtained from the offshore wave height $`H_0`$ and period $`T`$ [^kg72] and
divided by the breaker index $`\gamma`$ to give the breaking depth.

```math
H_b = 0.39\,g^{1/5}\left(T H_0^2\right)^{2/5} = 0.673\ \mathrm{m},
\qquad
h_b = \frac{H_b}{\gamma} = 0.863\ \mathrm{m}
```

On the beach the depth is $`0.2 + 0.02\,(x - 100)`$, so the surf zone is x = 100–133 m. The channel depth is 1.2 m in the
pools and 0.5 m on the riffle.

**Wave sources and exposure.** The waves are not solved; whether waves reach a cell is expressed by the exposure $`E`$.
Wet cells deeper than the surf zone are sources ($`E = 1`$), and a shallow cell takes the previous value of its upwind
neighbour (one cell per morphological update). Dry cells cut it off.

```math
E_{i,j} \leftarrow
\begin{cases}
1 & h_{i,j} > h_b \\
E_{i+u_i,\ j+u_j} & d_d < h_{i,j} \le h_b \\
0 & h_{i,j} \le d_d
\end{cases}
```

$`(u_i, u_j)`$ is the reverse of the wave direction rounded to one of 8 directions; in this test (150°) it is (1, 1),
that is east and south (row j increases southward). $`d_d`$ is the threshold depth. Shallow cells with $`E \ge 0.5`$ form
the surf zone (flat cells and cells where the waves point away from the shore are excluded). Without the rule the channel
pool (depth 1.2 m) is a source, and the downstream end of the riffle (depth 0.5 m) receives $`E = 1`$ from the pool to its
south-east and becomes surf zone.

**River-mouth rule (ENCflow's own).** A cell whose speed $`\lvert\mathbf V\rvert`$ exceeds `wave_vmax` is neither a source
nor surf zone (exposure 0 = shadow). With a threshold between the channel speed and the speed in the nearshore zone, only
the channel is excluded (the values of this test are in the results section). The user sets the value after looking at
the velocity output. Hysteresis and flow direction are not considered (developer.md §84.15).

**Longshore flux.** In surf-zone cells, the alongshore transport of the CERC formula written with deep-water waves
[^am06] is divided by the surf-zone width to give a shore-parallel flux.

```math
Q_s = K_2\,H_0^{12/5}\,T^{1/5}\cos^{6/5}\alpha\,\sin\alpha,
\qquad
q = \frac{(1-\lambda)\,Q_s}{W_b},
\qquad
W_b = \max\left(\frac{h_b}{\lVert\nabla h_s\rVert},\ \Delta x\right)
```

The onshore normal points against the gradient of the smoothed depth $`h_s`$, and $`\alpha`$ is its angle to the wave
direction. On the beach away from the channel $`\alpha`$ = 30°, $`Q_s`$ = 0.037 m³/s (bulk), $`W_b`$ = 43 m, and the flux
points north. The beach and sea floor have no soil, so the waves can only move sediment that the river has carried to the
mouth (supply limit).

**Bed change.** The bed changes by the balance of the edge fluxes of bed load (Ashida–Michiue formula [^ashida72]) and
longshore transport.

```math
(1-\lambda)\,\frac{\partial z}{\partial t_m} = -\nabla\cdot\left(\mathbf q_b + \mathbf q_w\right),
\qquad
t_m = \texttt{morfac}\;t
```

This test has no analytic solution. It compares the bed of three configurations with the same river flow that differ
only in the waves.

| Symbol | Meaning | Unit |
|---|---|---|
| $`H_0`$, $`T`$ | Offshore significant wave height (0.5) and period (5) | m, s |
| $`H_b`$, $`h_b`$ | Breaker height and breaking depth | m |
| $`\gamma`$ | Breaker index (0.78) | — |
| $`g`$ | Gravitational acceleration (9.8) | m/s² |
| $`E`$ | Exposure (1 = reached by waves, 0 = shadow) | — |
| $`h`$, $`h_s`$ | Depth and smoothed depth | m |
| $`\mathbf V`$ | Velocity (output V is its magnitude) | m/s |
| $`Q_s`$ | Alongshore transport (bulk volume) | m³/s |
| $`K_2`$ | Coefficient of the deep-water CERC formula (0.34) | m^(3/5) s^(−6/5) |
| $`\alpha`$ | Angle between the wave direction and the onshore normal | — |
| $`q`$, $`\mathbf q_w`$, $`\mathbf q_b`$ | Solid flux per unit width of longshore transport and bed load | m²/s |
| $`W_b`$ | Surf-zone width | m |
| $`\lambda`$ | Bed porosity (0.4) | — |
| $`z`$ | Bed elevation (output Z) | m |
| $`t`$, $`t_m`$ | Hydraulic time and morphological time | s |

## Pass criteria

`Check_wave_river.py` compares the bed elevation $`Z`$ of the last output (Z0002 = 1800 s, morphological 5 h) of the three
configurations. $`\Omega_{ch}`$ is the 136 cells of the 4 channel rows (j = 39–42) with cell centres at x < 100 − 15 = 85 m,
and $`\Omega_{sea}`$ is all rows at x ≥ 100 m. The 15 m next to the mouth are excluded (the comment in
`Check_wave_river.py` says that close to the mouth the bed moves by a few cm through hydraulic feedback).

**1. With the rule the channel matches the run without waves** (vmax). The maximum difference is below 0.05 m and below
0.05 times the difference without the rule.

```math
d_1 = \max_{\Omega_{ch}} \left\lvert Z_{\mathrm{vmax}} - Z_{\mathrm{nowave}} \right\rvert < 0.05\ \mathrm{m},
\qquad
d_1 < 0.05\,d_2
```

**2. Without the rule waves move the channel** (novmax). This confirms that the problem is reproduced, that is, that the
rule is needed.

```math
d_2 = \max_{\Omega_{ch}} \left\lvert Z_{\mathrm{novmax}} - Z_{\mathrm{nowave}} \right\rvert > 0.5\ \mathrm{m}
```

**3. With the rule waves still act on the sea side** (vmax). This confirms that the rule does not stop longshore transport
on the sea side.

```math
V_3 = \sum_{\Omega_{sea}} \left\lvert Z_{\mathrm{vmax}} - Z_{\mathrm{nowave}} \right\rvert\,\Delta x^2 > 10\ \mathrm{m}^3
```

There is no comparison with a reference.

## Results

![Results: maps of the bed difference, channel long profile, channel difference and velocity](figs/result.webp)

**Figure 2** Last output (morphological 5 h). (a)–(c) Maps of the bed difference (x < 200 m, y ≤ 150 m; changes outside
are below 2 mm; the colours are linear within ±0.01 m and logarithmic outside). (a) Without the rule minus no waves,
(b) with the rule minus no waves, (c) no waves minus the initial bed (change by the river alone). The dotted line is the
end of the judged reach, x = 85 m. (d) Long profile of the bed averaged over the 4 channel rows. (e) For each x, the
maximum bed difference over the 4 channel rows (log scale). The dashed and dotted lines are the thresholds of criteria 1
and 2, and the grey zone is not judged. Differences below the output digit (0.1 mm) are drawn at the bottom. (f) For each
x, the minimum speed over the 4 channel rows. The dashed line is `wave_vmax`.

| Quantity | Value | Verdict |
|---|---|---|
| 1. $`d_1`$ (vmax) | 0.0097 m (x = 63.75 m, j = 42). $`d_1/d_2`$ = 0.004 | pass (< 0.05 m, < 0.05) |
| 2. $`d_2`$ (novmax) | 2.171 m (x = 1.25 m, j = 41) | pass (> 0.5 m) |
| 3. $`V_3`$ (vmax) | 13.0 m³. Split (derived): north wall (j = 1–10) 2.1, near the mouth (j = 26–55) 10.9 | pass (> 10 m³) |
| Sea side of novmax (derived) | 183.2 m³. North wall 6.4, near the mouth 176.7 | not judged |
| Maximum difference at x = 85–100 m (derived) | vmax 0.0035 m, novmax 1.133 m | not judged |
| Capacity feed (log) | nowave 22.9, novmax 467, vmax 22.9 m³ | not judged |

- The bed moves even without waves. The river erodes the riffle by 0.62–0.75 m (mean of the 4 rows) and deposits a net
  105 m³ on the sea side (up to +0.47 m; Figure 2 (c); derived). The criteria judge differences from this moving bed.
- With the rule, the channel upstream of the riffle (x < 35 m) matches the run without waves within 2e-4 m (the output
  digit is 1e-4 m; derived). The difference is largest on and just below the riffle (x = 40–65 m), 4e-4 to 1e-2 m, and is
  2e-3 to 8e-3 m from there to the mouth, including the reach that is not judged (Figure 2 (e)).
  - In the outputs at 900 s and 1800 s, the speed of all 160 channel cells (x < 100 m) of vmax exceeds 0.5 m/s (minimum
    0.76 and 0.77 m/s; derived). At these two times the rule excludes the channel.
  - The cause of the remaining difference is not isolated. The comment in `Check_wave_river.py` and developer.md §84.15
    regard it as feedback of the changing mouth bar on the riffle erosion through the flow. The initial state is still
    water (speed 0), so until the flow reaches 0.5 m/s the rule does not exclude the channel either.
  - The capacity feed at the inlet differs by only 0.1 % between vmax and nowave.
- Without the rule, the bed change by the waves travels up the channel: it reaches x = 14 m at 900 s and the inlet by
  1800 s. The bed at 1800 s differs from the initial bed by −0.99 to +2.17 m (−0.77 to +0.30 m without waves), and
  upstream of the riffle (x < 40 m) it is 1.36 m higher on average (Figure 2 (d); derived). There the depth becomes
  0.4–0.5 m and the speed 2.5–2.8 m/s (means of the 4 rows; 0.8 m/s without waves), and the capacity feed at the inlet
  grows to 20 times that without waves. The log reports clipping by the bed-load `fluv_dzmax` on 11634 edges.
- The 13.0 m³ on the sea side is 1.3 times the lower limit, a small margin. The sea-side change with the rule is a
  rearrangement of 6.6 m³ of erosion (almost all near the mouth) and 6.4 m³ of deposition (net −0.13 m³; derived).
  Northward longshore transport carries the sediment of the mouth along the beach and deposits it at the north wall
  (up to +0.29 m, x = 103.75 m, j = 2). The sediment moved is what the river has delivered to the sea side.
- The rule also shadows the river jet at the mouth. At 1800 s in vmax, 34 of the 997 wet cells on the sea side
  (x ≥ 100 m) with depth not exceeding $`h_b`$ have speeds above 0.5 m/s, and waves do not act there. Outside the 4 channel
  rows, the 90th percentile of the speed of such cells is 0.051 m/s, far from the channel speed (0.77–1.19 m/s; derived).
- The total longshore transport in the log (vmax 2.37e4 m³, novmax 3.02e4 m³) is the sum of the edge fluxes before the
  supply limit (`m_geomorph_wave.f90`). It also counts fluxes over the beach without soil, so it is much larger than the
  actual bed change.
- Computations not in Run.sh (developer.md §84.15): with the rule disabled, the `state.dat` of the low run of
  test/wave_shore is byte-identical to that from before the rule was added, and enabling the rule in still water (speed 0)
  is also byte-identical. A uniformly deep channel (no surf-zone cells) with head-on waves shows no problem. Divergence
  needs a shallow bar inside a deep channel and oblique incidence.

## Limitations

- There is no analytic solution; the differences between configurations are judged against thresholds. The tolerance
  of 0.05 m in criterion 1 is 5 times the remaining difference of 0.0097 m, and the margin of criterion 3 is 1.3 times.
- The rule looks only at the speed magnitude (no flow direction, no hysteresis). During floods the waves also stop in
  front of the mouth, and they return at low flow. The user chooses the threshold between the channel speed and the
  nearshore speed and checks it with the speed distribution (output V). At a mouth where the two speeds are close, they
  cannot be separated cleanly.
- There is one configuration (one channel shape, wave direction and `morfac`). Flood hydrographs, mixed grain sizes,
  diffraction, cross-shore transport and wave-driven currents are not tested (see also the limitations in the chapter).
- Bed load enters through the capacity feed. In a long computation combining waves with the capacity feed, the waves
  carried away the sand at the mouth and the inlet feed kept increasing (the examples/delta trials in developer.md
  §84.15). In the 5 h of this test the inlet feed differs by only 0.1 % between vmax and nowave.
- The deposit at the north wall results from the north edge being a wall and the beach being short (200 m).
- There are only three outputs (0, 900 and 1800 s); the evolution in between is not judged.
- The linear theory of a straight shoreline and the shadow of submerged bars are in
  [test/wave_shore](../../wave_shore/en/README.md), and the application to a delta is in
  [examples/delta](../../../examples/delta/en/README.md).

## How to run

For every language, work directly in the case directory (`test/wave_river`). `Run.sh` and `Run_MPI.sh` use the master
inputs. The `en/param_*.txt` files translate the comments (the values are identical) and do not replace the official test
inputs. To run one directly, stay in the case directory and use, for example, `./encflow en/param_vmax.txt`. The output
paths are the same as for the master inputs, so consecutive runs in the same working copy overwrite the results.

```
make
./Run.sh            # serial. Inputs -> nowave, novmax, vmax -> checks (about 8 minutes or less on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks, default 2). Compares each state.dat with the serial result kept by Run.sh (cmp)
python3 Fig.py      # draws Figures 1 and 2 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

`Check_wave_river.py` decides pass or fail from the bed differences of the three configurations.

| File | Contents |
|---|---|
| `make_init.py` | Generates the ground (zinit.txt) and soil depth (sdinit.txt). Shares its constants with `Check_wave_river.py` and `Fig.py` |
| `param_nowave.txt`, `param_novmax.txt`, `param_vmax.txt` | Parameters of each configuration |
| `en/param_*.txt` | English translation of the parameter comments (identical values) |
| `Run.sh`, `Run_MPI.sh` | Input generation, the three runs and the checks (`Run_MPI.sh` also compares with the serial result) |
| `Check_wave_river.py` | Checks (criteria 1–3) |
| `Fig.py` | Figures 1 and 2 |
| `result_<configuration>/` | Results. The checks use the last Z output |
| `save_<configuration>/`, `save_<configuration>_serial/` | Final state (state.dat). `_serial` is the serial result copied by Run.sh |

## Related documents

- [Wave-driven longshore transport](../../../docs/en/users_guide/geomorph.md#wave-driven-longshore-transport-fn_wave) — procedure, parameters, limitations
- [Wave-driven longshore transport, explanation](../../../docs/en/users_guide/sediment.md#wave-driven-longshore-transport-fn_wave) — why `wave_vmax` is needed and how to choose it
- developer.md §84.15 (design and verification of longshore transport and the river-mouth rule)
- [test/wave_shore](../../wave_shore/en/README.md), [examples/delta](../../../examples/delta/en/README.md)

## References

[^kg72]: Komar, P. D. & Gaughan, M. K. (1972) Airy wave theory and breaker height prediction. Proc. 13th Coastal Eng. Conf. (breaker height written with deep-water waves)
[^am06]: Ashton, A. D. and Murray, A. B. (2006): High-angle wave instability and emergent shoreline shapes: 1. Modeling of sand waves, flying spits, and capes. *J. Geophys. Res.*, 111, F04011. doi:10.1029/2005JF000422 (the CERC formula written with deep-water waves (eq. (2)) and the linear theory of perturbations of a straight shoreline. developer.md §84.15)
[^ashida72]: Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59
