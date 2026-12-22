# test/dissol — limestone dissolution (f_dissol) against analytical solutions, and restart round trips

> English mirror of test/dissol/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case checks that limestone dissolution in the landform-change module (`f_dissol = 1` in `&list_geomorph`) lowers the
ground in proportion to the water entering the rock, by comparing the final ground elevation of 10 configurations (A–J) in which
the amount of water is known analytically. Dissolution is a linear update in each cell, so apart from configuration E the results
match the analytical values to the rounding of the single-precision output (relative error 5.5e-8 or less; tolerance 1e-6, 1e-3
for configurations I and J). In E the share given to the rock walls drifts as the ponded depth changes during the run, and the relative
error is 1.2e-6 (tolerance 1e-4). The model is described in the chapter
[Sediment and landform change](../../../docs/en/users_guide/geomorph.md#limestone-dissolution-f_dissol) and in the
[notes on sediment transport](../../../docs/en/users_guide/sediment.md#limestone-dissolution-f_dissol).

The case also checks that a restart saved part way through a landform-update interval continues byte-identically to the
straight run (A and F), that the screen record `Log.txt` of configuration A agrees with the reference, and that settings in
which nothing writes the water stop at start-up.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: soluble fraction and sinks of B, pit and rock walls of D and E, list of configurations](figs/setup.webp)

**Figure 1** Setup. (a) Plan of configuration B. Every cell has sinks (inlets) of the conduit continuum layer (dots), and only the
central 5 × 5 cells are soluble (`sol.txt`). (b) Around the pit of configurations D and E. The central 3 × 3 cells form a pit
1 m deep (`zpit.txt`), and the 16 cells around it (darker) are rock walls. The numbers are the contact widths $`L_k/\Delta x`$ of the
walls seen from a corner pit cell. (c) Section along the central row. Of the dissolving capacity W of a pit cell, the share p goes
to the rock walls and 1 − p to the floor. (d) List of configurations. The number in brackets after the water amount is
`dissol_src`.

| Item | Value |
|---|---|
| Domain, grid | 21 × 21 cells (Δx = 2 m, 42 m square). All four edges are impermeable walls (default) |
| Terrain | Flat, z = 0 m. Only in D and E the central 3 × 3 cells form a pit at z = −1 m (`zpit.txt`) |
| Water | A, B, G, H: uniform ponding of 0.1 m. C, F, I, J: uniform rain of 30 mm/h on a dry surface. D: ponding at level −0.5 m in the pit only (0.5 m deep, `f_htype = 2`). E: the ponding of D plus uniform rain of 0.36 mm/h |
| Groundwater | A, D, G, H: bucket infiltration 36 mm/h (capacity 0.05 m; 10 m in D). F: bucket infiltration 10 mm/h (capacity 10 m). B: conduit continuum layer (sinks with an inlet density of 0.01 in every cell; the same as configuration A of [test/conduit](../../conduit/en/README.md)). I: Green-Ampt infiltration 36 mm/h and the conduit continuum layer (soil → conduit exchange 20 mm/h). J: Green-Ampt infiltration 20 mm/h (the remaining 10 mm/h of rain ponds) and the conduit continuum layer (exchange 10 mm/h). C, E: none |
| Dissolution | $`c_{\rm eq}`$ = 100 mg/L and $`\rho_{\rm r}`$ = 2500 kg/m³ give $`k_d`$ = 4e-5. Soluble fraction 1 (B: 0 and 1 from `sol.txt`; H: 2 from `sol2.txt`). Residue fraction 0.25 in A (accumulating on a soil of 1 m), 0 elsewhere. F is bare rock with a soil depth of 1e-3 m; J has a soil depth of 0.5 m with `dissol_sdsurf` = 1 m, a bare-rock fraction of 0.5 |
| Time | A, B, D, E, G, H: Δt = 0.05 s for 100 s (150 s in B). C, F, I, J: Δt = 1 s for 3600 s. Landform-update interval and morfac in the table below |
| Output | Final ground elevation `Z9998.bil` (single precision; also the soil depth `Sd9998.bil` in A and the conduit storage `Hgc0003.bil` in B). `Log.txt` every 10 s in A |

| Configuration | File | Water source (`dissol_src`) | morfac | Update interval | Analytical value | Criteria |
|---|---|---|---|---|---|---|
| A | `param.txt` | Infiltration (1). I = 36 mm/h × 100 s = 1e-3 m | 1e4 | 5 s | Δz = −3e-4 m, $`\Delta s_d`$ = +1e-4 m | 1, 3 |
| B | `param_sink.txt` | Inflow into the sinks × `dissol_fsink` 0.5 (`dissol_sink = 1`). No infiltration | 1e4 | 150 s (once at the end) | Δz = −0.2 hgc in the central 5 × 5, 0 outside | 1 |
| C | `param_rain.txt` | Rainfall at the surface (2). P = 30 mm/h × 1 h = 0.03 m | 1e3 | 60 s | Δz = −1.2e-3 m | 1 |
| D | `param_lat.txt` | Infiltration (1). I = 1e-3 m in the 9 pit cells only. Share to the walls p = 0.4 | 1e4 | 5 s | W = 4e-4 m split between floor and rock walls | 1 |
| E | `param_lata.txt` | Rainfall at the surface (2). P = 1e-5 m in every cell. Share to the walls p = $`p_w`$ (`dissol_lat = −1`) | 1e6 | 5 s | W = 4e-4 m in every cell, split between floor and walls in the pit | 1 |
| F | `param_surf.txt` | Infiltration + runoff from bare rock (3). I = 0.01 m, P = 0.03 m | 1e3 | 60 s | Δz = −6.376e-4 m | 1 |
| G | `param_clip.txt` | The infiltration of A (no residue) with `dissol_dzmax` = 1e-5 m | 1e4 | 5 s | Δz = −20 × 1e-5 = −2e-4 m | 1 |
| H | `param_map2.txt` | The infiltration of A (no residue) with a soluble fraction of 2 (`sol2.txt`) | 1e4 | 5 s | Δz = −8e-4 m | 1 |
| I | `param_rech.txt` | Recharge to the rock (4). R = 20 mm/h × 1 h = 0.02 m | 1e3 | 60 s | Δz = −8e-4 m | 1 |
| J | `param_rechsurf.txt` | Recharge to the rock + runoff from bare rock (5). R = 0.01 m, I = 0.02 m, P = 0.03 m | 1e3 | 60 s | Δz = −4.6e-4 m | 1 |
| Round trip of A | `param_rt1.txt` → `param_rt2.txt` | A is saved at 52 s (inside an update interval), restored and continued to 100 s | 1e4 | 5 s | Byte-identical to the straight run | 2 |
| Round trip of F | `param_surf_rt1.txt` → `param_surf_rt2.txt` | F is saved at 1830 s (inside an update interval), restored and continued to 3600 s | 1e3 | 60 s | Byte-identical to the straight run | 2 |

$`k_d`$ = 4e-5 is written both in `param*.txt` (`dissol_ceq`, `dissol_rho`) and in `Check_analytic.py` (`KD`), and the other values
(water amounts, morfac, shape of the pit) are paired as well. Change them together. The checks read the bil files, so
`f_output_mode = 3` is required.

## Theory

**Dissolved thickness.** Limestone dissolves in proportion to the water entering the rock, and the ground elevation z goes down.
No sediment is produced[^white84][^gabrovsek09].

```math
\frac{dz}{dt} = -\,k_d\, f_{\rm sol}\,(q_{\rm r} + f_{\rm sink}\, q_{\rm sink}),
\qquad k_d = \frac{c_{\rm eq}}{\rho_{\rm r}}
```

One landform update dissolves the thickness w, the water F accumulated over the update interval times morfac, and leaves the
residue fraction $`f_{\rm res}`$ of it in the soil.

```math
w = k_d\, f_{\rm sol}\, F\,\mathrm{morfac},
\qquad
z \leftarrow z - (1 - f_{\rm res})\,w,
\qquad
s_d \leftarrow s_d + f_{\rm res}\,w
```

Since w is proportional to F, the final change depends only on the total water of the run $`F_{\rm tot}`$, however the updates
are split. This gives the analytical values of the checks.

```math
\Delta z = -(1 - f_{\rm res})\,k_d\, f_{\rm sol}\, F_{\rm tot}\,\mathrm{morfac},
\qquad
\Delta s_d = f_{\rm res}\,k_d\, f_{\rm sol}\, F_{\rm tot}\,\mathrm{morfac}
```

In A, $`F_{\rm tot}`$ = 1e-3 m gives w = 4e-5 × 1e-3 × 1e4 = 4e-4 m, so Δz = −0.75 w = −3e-4 m and $`\Delta s_d`$ = 0.25 w = +1e-4 m.

**Water sources.** $`F_{\rm tot}`$ is the water chosen by `dissol_src`, and it follows from the inputs in every configuration.
Infiltration (1) is the bucket infiltration capacity × time (the ponding never runs out), rainfall at the surface (2) is the rain,
and recharge to the rock (4) is the exchange from the soil to the conduit layer (0.02 m = 20 mm/h × 1 h in I, not the infiltrated
rain of 0.03 m). The surface-flow source (3) adds the runoff generated on bare rock to the infiltration I.

```math
F = I + f_{\rm surf}\, f_b\,(P - I),
\qquad
f_b = \max\left(0,\ 1 - \frac{s_d}{s_{\rm surf}}\right)
```

F has I = 0.01 m, P = 0.03 m, $`f_{\rm surf}`$ = 0.3 and $`f_b`$ = 1 − 0.001/0.1 = 0.99, so $`F_{\rm tot}`$ = 0.01594 m and
Δz = −4e-5 × 0.01594 × 1000 = −6.376e-4 m. The pairing of recharge and runoff (5) adds the same runoff to the recharge to the
rock R. The runoff is the rain minus the infiltration I, not minus R.

```math
F = R + f_{\rm surf}\, f_b\,(P - I)
```

J has R = 0.01 m, I = 0.02 m, P = 0.03 m, $`f_{\rm surf}`$ = 0.3 and $`f_b`$ = 1 − 0.5/1 = 0.5, so $`F_{\rm tot}`$ = 0.0115 m and
Δz = −4e-5 × 0.0115 × 1000 = −4.6e-4 m. Taking the runoff as P − R would give −5.2e-4 m, 13 % different, so the check tells the
two apart. The water of the sink term (B) is the total inflow into the inlets of the conduit
continuum layer, which in a closed conduit layer equals the final storage hgc. The safety valve (G) caps the dissolution of one
cell in one update at `dissol_dzmax` and discards the excess, so w = 2e-5 m per update is cut to 1e-5 m, and 20 updates give
Δz = −2e-4 m. The soluble fraction (H) multiplies w.

**Lateral dissolution (D, E).** Of the dissolving capacity $`W_w`$ of a ponded cell w, the share p is given to the 8-neighbour cells
n whose floor is above the water surface of w (the rock walls), in proportion to the contact width $`L_k`$, and the rest 1 − p goes
to the floor. Ponded cells without walls and dry cells put everything on the floor.

```math
\Delta z_n = -\,f_{{\rm sol},n}\, p\, W_w \frac{L_k}{\sum_{m\in{\rm walls}(w)} L_m},
\qquad \Delta z_w = -\,f_{{\rm sol},w}(1-p)\,W_w
```

The contact width is Δx in the axial directions and $`2\Delta x/(2+\sqrt{2})`$ ≈ 0.586Δx on the diagonals. p is a fixed value
(0.4 in D) or, with `dissol_lat = −1`, the ratio of the wetted areas (E).

```math
p_w = \frac{h_w \sum L}{h_w \sum L + \Delta x^2}
```

A corner pit cell has 2 axial and 3 diagonal walls with $`\sum L/\Delta x`$ = 3.757, an edge pit cell has 1 axial and 2 diagonal
walls with 2.172, and the central cell has no walls. With $`h_w`$ = 0.5 m and Δx = 2 m the automatic value is 0.4844 at the corners
and 0.3519 at the edges. D has the dissolving capacity W = 4e-4 m in the 9 pit cells only and E in every cell; as this is a
partition, the total dissolved thickness stays 9W (D) and 441W (E). The partition and the contact widths are ENCflow's own choice
(docs/karst_plan.md §2.5).

**Restart round trip.** The water for dissolution is accumulated part way through the update interval, so a save inside the
interval writes the accumulated water to the private file `geomorph_dissol.dat`. When A is saved at 52 s (2 s after the update at
50 s), without this file the 2 s of infiltration, 2e-5 m, would be lost and z would differ by 0.75 × 4e-5 × 2e-5 × 1e4 = 6e-6 m
(developer.md §86.2). The round trip of F checks that the accumulated rain of the surface-flow source is saved.

| Symbol | Meaning | Unit |
|---|---|---|
| z, $`s_d`$ | Ground elevation, soil depth | m |
| $`k_d`$ | Thickness of rock dissolved by 1 m of water, $`c_{\rm eq}/\rho_{\rm r}`$ (`dissol_ceq`, `dissol_rho`; default 100 mg/L ÷ 2500 kg/m³) | m/m |
| $`f_{\rm sol}`$ | Soluble fraction (`fn_dissol`; 1 when not given) | − |
| $`q_{\rm r}`$, $`q_{\rm sink}`$ | Areal recharge flux and inflow flux into the sinks | m/s |
| $`f_{\rm sink}`$ | Ratio of the dissolving power of the sink inflow (`dissol_fsink`) | − |
| F, $`F_{\rm tot}`$ | Water accumulated over one update and over the whole run | m |
| morfac | Acceleration factor of landform time | − |
| w | Thickness dissolved in one update | m |
| $`f_{\rm res}`$ | Volume fraction of insoluble residue (`dissol_fres`) | − |
| I, P, R | Infiltration, rainfall at the surface, recharge to the rock | m |
| $`f_{\rm surf}`$ | Share of the dissolving power of runoff from bare rock used on the spot (`dissol_fsurf`) | − |
| $`s_{\rm surf}`$, $`f_b`$ | Soil depth below which a cell counts as bare rock (`dissol_sdsurf`), and the bare-rock fraction | m, − |
| $`W_w`$, W | Dissolving capacity of a ponded cell w (all W in D and E) | m |
| p, $`p_w`$ | Share given to the rock walls and its automatic value (`dissol_lat`) | − |
| $`L_k`$, $`h_w`$ | Contact width with a wall, ponded depth | m |
| hgc | Storage of the conduit continuum layer (`Hgc`) | m |

## Pass criteria

`Run.sh` runs 14 computations (10 configurations and 2 round trips) and 3 settings that should stop, judges them with
`Check_analytic.py` (criterion 1), `cmp` (criterion 2), `Compare_ref.sh` (criterion 3) and the exit codes and screen messages
(criterion 4), and prints `=== dissol verification PASS ===` when all pass.

**1. Agreement with the analytical values** (A–J). `Check_analytic.py <configuration> <result directory>` reads the final
`Z9998.bil` (single precision) into double precision and checks in every cell

```math
\left| z - z^{\mathrm{ana}} \right| \le a_{\mathrm{tol}} + r_{\mathrm{tol}} \left| z^{\mathrm{ana}} \right|
```

with $`r_{\mathrm{tol}}`$ = 1e-6 (1e-4 for E, 1e-3 for I and J) and $`a_{\mathrm{tol}}`$ = 0. $`z^{\mathrm{ana}}`$ is the Δz of the theory
(the initial z is 0, or `zpit.txt` in D and E). In A the soil depth `Sd9998.bil` is compared with $`s_d^{\mathrm{ana}}`$ = 1.0001 m by
the same inequality. In B, $`z^{\mathrm{ana}}`$ = −0.2 hgc in the central 5 × 5 cells (hgc from `Hgc0003.bil` of the same run), and
$`z^{\mathrm{ana}}`$ = 0 with $`a_{\mathrm{tol}}`$ = 1e-12 m outside. D and E are compared, in the cells that dissolve, with an
independent implementation of the partition, and the cells of D that do not dissolve have $`z^{\mathrm{ana}}`$ = 0 with
$`a_{\mathrm{tol}}`$ = 1e-12 m. D and E also check the total dissolved thickness (N = 9 for D, 441 for E).

```math
\left| \sum_{i,j} (z_0 - z) - N W \right| \le 10^{-3}\, N W
```

**2. The restart round trips match the straight runs** (A, F). `save_rt/state.dat` and `save_rt/geomorph_dissol.dat` of the continued
run of A are byte-identical under `cmp` to the same files in `save_all/` of the straight run, `result_rt2/Z9998.bil` to
`result/Z9998.bil`, and `result_surf_rt2/Z9998.bil` of the continued run of F to `result_surf/Z9998.bil`.

**3. Regression (Log.txt of A).** `Compare_ref.sh` compares `result/Log.txt` with `reference/Log.txt`. After confirming that
`param.txt` is the same as the `param.txt` of the reference (ignoring comments and white space), it passes identical files; otherwise
each numeric token agrees when all its printed digits are the same (ULP = 0, RTOL = ATOL = 0). `Log.txt` records the water
storage (surface S_surf, subsurface S_grnd) every 10 s and does not contain the ground elevation.

**4. Settings in which nothing writes the water stop at start-up.** The 3 settings below end with a non-zero exit code and
write `ERROR:` followed by the message in the table to their screen records (`Screen_stop_*.log`). The stop comes from the
initialisation of dissolution (`param_stop_src5.txt`) and from the check after the groundwater initialisation (the other two).
`Screen.log` is also searched to confirm that B, which has the same groundwater and uses the sink term, does not stop but
warns that the infiltration term stays 0 (`WARNING: geomorph: dissol_src=1 reads the infiltration`).

| Setting | Contents | Stop message (its start) |
|---|---|---|
| `param_stop_vert.txt` | Infiltration (`dissol_src = 1`) with the groundwater of B (no vertical infiltration), no sink term | `list_geomorph: the dissolution water stays 0: dissol_src=1 reads the infiltration` |
| `param_stop_leak.txt` | Recharge to the rock (`dissol_src = 4`) with the groundwater of B (no layer exchange), no sink term | `list_geomorph: the dissolution water stays 0: dissol_src=4 reads the recharge` |
| `param_stop_src5.txt` | Recharge to the rock + runoff on bare rock (`dissol_src = 5`) without groundwater (no `fn_gwflow`) | `list_geomorph: dissol_src=4/5 requires fn_gwflow` |

## Results

![Results: judged values and tolerances, dissolved thickness in D and E, central row of B](figs/result.webp)

**Figure 2** Results. (a) Judged values. The dots are the largest relative errors against the analytical values,
$`\max \lvert z - z^{\rm ana}\rvert / \lvert z^{\rm ana}\rvert`$ (for the totals of D and E, the relative error of the total); the
grey range is the tolerance and the dashed line its limit. (b) D and (c) E: the dissolved thickness $`z_0 - z`$ along two rows through
the pit (the central row 11 and the northern edge row 10) with the analytical values of the partition (dashed). The shaded band is
the pit. (d) Δz along the central row of B. The shaded band is the 5 soluble cells.

| Configuration | Quantity | Analytical value | Largest error (m) | Largest relative error | Tolerance (relative) |
|---|---|---|---|---|---|
| A | z | −3e-4 m | 1.425e-11 | 4.75e-8 | 1e-6 |
| A | $`s_d`$ | 1.0001 m | 1.659e-8 | 1.66e-8 | 1e-6 |
| B | z (central 5 × 5) | −0.2 hgc = −1.020979e-2 m | 5.588e-10 | 5.47e-8 | 1e-6 |
| B | z (outside) | 0 | 0 | − | 1e-12 m (absolute) |
| C | z | −1.2e-3 m | 5.700e-11 | 4.75e-8 | 1e-6 |
| D | z (25 floor and wall cells) | partition | 5.283e-8 | 5.28e-8 | 1e-6 |
| D | z (cells that do not dissolve) | 0 | 0 | − | 1e-12 m (absolute) |
| D | total dissolved thickness | 9W = 3.6e-3 m | 3.06e-7 | 8.51e-5 | 1e-3 |
| E | z (all cells) | partition | 5.283e-8 | 1.19e-6 | 1e-4 |
| E | total dissolved thickness | 441W = 0.1764 m | 4.1e-8 | 2.34e-7 | 1e-3 |
| F | z | −6.376e-4 m | 2.377e-11 | 3.73e-8 | 1e-6 |
| G | z | −2e-4 m | 5.052e-12 | 2.53e-8 | 1e-6 |
| H | z | −8e-4 m | 2.021e-11 | 2.53e-8 | 1e-6 |
| I | z | −8e-4 m | 2.021e-11 | 2.53e-8 | 1e-3 |
| J | z | −4.6e-4 m | 1.021e-11 | 2.22e-8 | 1e-3 |

The largest errors are those printed by `Check_analytic.py` (for the totals, the difference between the printed totals 3.599694e-3 m
and 0.1764000 m and NW); the largest relative error is the maximum of each cell's error divided by $`\lvert z^{\rm ana}\rvert`$ of the
same cell, as in Figure 2 (a).

- Apart from E, the errors are the single-precision rounding applied when the bil files are written (relative 6e-8 or less). In A,
  C, D, F, G, H, I and J every cell of the bil file equals the analytical value rounded to single precision. In B the hgc used for the
  analytical value is also a single-precision output, so two roundings enter, at most 0.6 single-precision spacings. The
  computation itself runs in double precision.
- The pit floor of D and E is at z ≈ −1 m, so the rounding (at most 5.3e-8 m) amounts to 1.0e-4 to 1.3e-4 of the dissolved floor
  thickness (2.1e-4 to 4e-4 m). The relative error 8.51e-5 of the total of D is this rounding summed over the floor cells.
- The largest relative error of E, 1.19e-6, occurs in rock walls outside the pit (row 9, column 11 and the like). The analytical
  value keeps the ponded depth at $`h_w`$ = 0.5 m, but the computed depth in the pit is 0.49998 to 0.50017 m at the end
  (`H9998.bil`). A depth differing by 5e-6 m changes the analytical value of the walls by about 1e-6 relative, so the error is
  of the same size as a shift of the automatic p, but its cause has not been isolated. This exceeds the default 1e-6, which is
  why the check uses a tolerance of 1e-4 for E.
- Outside the soluble cells of B (soluble fraction 0) and in the cells of D that do not dissolve, z stays 0. hgc in B is
  0.0510489 m in every cell, and the surface depth 0.1 − hgc agrees with the analytical equilibrium 49/1001 = 0.0489510 m of
  configuration A of test/conduit to single precision.
- In G the safety valve acts in every cell at every update (441 × 20 = 8820 times), and at the end
  "dissolution dzmax clip fired in 8820 cell-updates" is written to standard error.
- Both round trips are byte-identical to the straight runs in all 4 files, and the `Log.txt` of A is identical to the reference.
- The 3 settings that should stop all stop at initialisation (exit code 1) with the messages in the table. B writes
  "WARNING: geomorph: dissol_src=1 reads the infiltration, which only a vertical groundwater model writes (…); that part of the
  dissolution water stays 0" at start-up and runs to the end. B sets the diffuse term to 0 to check only the sink term, so the
  warning is as intended.
- The volume of dissolved rock printed at the end, "dissolution removed … m3 of rock", equals the sum of the dissolved thickness
  w × the cell area of 4 m² to the printed digits in every configuration (A 0.70560, B 1.02098, C 2.11680, D 0.01440, E 0.70560,
  F 1.12473, G 0.35280, H 1.41120, I 1.41120, J 0.81144 m³; A includes the part that becomes residue). It is not judged.
- Computations not in Run.sh (records in developer.md §86.2 to §86.6): without `f_dissol`, wave, conduit, chichibu, creep and
  splash are bit-identical to their existing references.

## Limitations

- The chemistry of dissolution (carbonate equilibrium, CO₂ partial pressure, temperature) is not solved but folded into
  $`c_{\rm eq}`$. Water always dissolves its full $`c_{\rm eq}`$, and the decline due to saturation along the flow is not represented.
  This case checks the update formula and the passing of water amounts, not whether $`c_{\rm eq}`$ and the resulting denudation rate
  (literature range 20 to 100 mm/kyr) are realistic.
- Every configuration is a flat surface or a single pit, with the water amount uniform or known analytically. The positive feedback
  in which dissolution changes the terrain, ponding and inflow into the sinks grow, and dissolution speeds up (growth of dolines)
  is seen in [examples/karst](../../../examples/karst/en/README.md).
- The checks read single-precision output, so on the pit floor at z ≈ −1 m errors finer than 6e-8 m are invisible. The tolerance
  is $`r_{\mathrm{tol}} \lvert z^{\mathrm{ana}}\rvert`$, so on the floor it is a ratio to z ≈ −1 m and, relative to the dissolved floor
  thickness, spans 0.25 to 0.42 % in D and 25 to 49 % in E (the total check of E also allows a deviation of up to 1.8e-4 m overall).
- The retreat of rock walls is represented by lowering the wall cells; the collapse of walls is not (collapse is `f_rockfall`).
  Dissolution of talus is checked in [test/rockfall](../../rockfall/en/README.md).
- There is no mechanism that stops dissolution below the water table. The recharge to the rock in I and J also only becomes 0 where
  the conduit head is above the soil-water head.
- The surface-flow source (F, J) is checked only with runoff ponding on a flat surface, at one bare-rock fraction $`f_b`$ each
  (0.99 in F, 0.5 in J). Runoff flowing down a slope (that water arriving from upstream is not counted) is not checked.
- The safety valve (G) discards the excess dissolving capacity, so the dissolving capacity is not conserved. The number of
  activations is shown at the end, but not in which cells.
- Whether a run stops at start-up depends only on whether the settings contain something that writes the water (vertical
  infiltration, layer exchange, inlets). A run in which the water stays 0 because there is no rain or ponding does not stop.
- The reference comparison of `Log.txt` looks only at the water storage, not at the ground elevation.

## How to run

```
make
./Run.sh            # serial (14 computations and 3 settings that stop, about 1 minute or less)
./Run_MPI.sh 2      # MPI (N ranks; default 2)
python3 Fig.py      # draws Figures 1 and 2 in figs/ (English: python3 Fig.py en, in en/figs/)
```

Only the `Log.txt` of A is compared with a reference (criterion 3); the rest is judged by `Check_analytic.py` (criterion 1),
`cmp` (criterion 2) and the exit codes and screen messages (criterion 4). `Run_MPI.sh` runs the 10 configurations other than
the round trips on N ranks, applies the same analytical checks and compares the `Log.txt` of A with the serial reference
(ULP = 0). `Run.sh` also copies the `result*` of the 10 configurations to `result*_serial`, and `Run_MPI.sh` compares the bil
files with them byte by byte (if `Run.sh` has not been run first, it prints a WARNING and does not compare). The pit (rows 10
to 12) straddles a band boundary on both 2 and 4 ranks, so the halo exchange of lateral dissolution is exercised as well.

| File | Contents |
|---|---|
| `param.txt`, `param_sink.txt`, `param_rain.txt`, `param_lat.txt`, `param_lata.txt`, `param_surf.txt`, `param_clip.txt`, `param_map2.txt`, `param_rech.txt`, `param_rechsurf.txt` | Configurations A to J |
| `param_rt1.txt`, `param_rt2.txt` | Round trip of A (0 → 52 s saved, 52 → 100 s continued) |
| `param_surf_rt1.txt`, `param_surf_rt2.txt` | Round trip of F (0 → 1830 s saved, 1830 → 3600 s continued) |
| `param_stop_vert.txt`, `param_stop_leak.txt`, `param_stop_src5.txt` | The 3 settings that should stop at start-up (criterion 4) |
| `data_dissol/sol.txt`, `data_dissol/sol2.txt` | Soluble fraction of B (1 in the central 5 × 5, 0 elsewhere) and of H (2 in every cell) |
| `data_dissol/zpit.txt` | Terrain of D and E (−1 m in the central 3 × 3, 0 elsewhere) |
| `Check_analytic.py` | Criterion 1 (the configuration is chosen by `a` to `j`) |
| `Run.sh`, `Run_MPI.sh` | Runs and checks |
| `Fig.py` | Figures 1 and 2 |
| `result*/Z9998.bil` | Final ground elevation (single precision; read by the checks and the figures). `result/Sd9998.bil` is the soil depth of A, `result_sink/Hgc0003.bil` the conduit storage of B |
| `save_all/`, `save_rt/`, `save_surf_rt/` | Saves of the straight run and round trip of A and of the round trip of F (`state.dat`, `geomorph_dissol.dat`) |
| `result*_serial/` | Copies of the serial results of the 10 configurations left by `Run.sh` (`Run_MPI.sh` compares the bil files) |
| `result/Log.txt`, `reference/Log.txt` | Screen record of A and its reference |
| `Screen.log`, `Screen_stop_*.log` | Screen records of the computations and of the settings that stop (searched by criterion 4) |

## Related documents

- "Limestone dissolution (f_dissol)" in [Sediment and landform change](../../../docs/en/users_guide/geomorph.md#limestone-dissolution-f_dissol)
  — parameter table, choice of the water source, lateral dissolution, output
- "Limestone dissolution (f_dissol)" in the [notes on sediment transport](../../../docs/en/users_guide/sediment.md#limestone-dissolution-f_dissol)
  — equations and typical rates
- The conduit continuum layer in [Groundwater](../../../docs/en/users_guide/gwflow.md#conduit-continuum-layer-f_gwconduit1-list_gwflow_conduit)
  — sinks of B and the layer exchange of I and J
- developer.md §86 (limestone dissolution): §86.3 lateral dissolution, §86.4 surface-flow source, §86.5 safety valve, §86.6
  multiplier of the soluble fraction, §86.8 recharge to the rock, §86.9 the runoff of the pairing of recharge and runoff;
  §177.5 stopping and warning on settings in which nothing writes the water
- [docs/karst_plan.md](../../../docs/karst_plan.md) (in Japanese) §2.5 (lateral dissolution), §2.7 (surface-flow source), §3 (verification)
- [test/conduit](../../conduit/en/README.md) (the conduit continuum layer underlying B), [test/rockfall](../../rockfall/en/README.md)
  (talus dissolution), [examples/karst](../../../examples/karst/en/README.md), [examples/tower_karst](../../../examples/tower_karst/en/README.md),
  [examples/stone_forest](../../../examples/stone_forest/en/README.md) (multiplier of the soluble fraction)

## References

[^white84]: White, W. B. (1984): Rate processes: chemical kinetics and karst landform development. In: La Fleur, R. G. (ed.) *Groundwater as a Geomorphic Agent*, Allen & Unwin, 227–248. (maximum denudation rate D = (P − E) c_eq/ρ)
[^gabrovsek09]: Gabrovšek, F. (2009): On concepts and methods for the estimation of dissolutional denudation rates in karst areas. *Geomorphology*, 106, 9–14.
