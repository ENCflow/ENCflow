# test/gvsed — In cells with a building porosity (fn_gv), the sediment exchange and the surface–subsurface water exchange conserve the total solids and water

> English mirror of test/gvsed/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case checks that, in cells with a building porosity `fn_gv`, the sediment exchange between the flow and the bed
(suspended load, slope erosion, debris flow, bed load, mixed grain sizes) and the water exchange between the surface and
the subsurface (infiltration, exfiltration, lateral flow, evapotranspiration, pore water of debris flow) conserve the
total solids and water of a closed domain. The conversion rules are in "Cells with a building porosity (fn_gv)" in §1 of
[the sediment transport supplement](../../../docs/en/users_guide/sediment.md) and in "Combination with a building
porosity (fn_gv)" in [Groundwater](../../../docs/en/users_guide/gwflow.md).

The residual of the total solids is 4.3e-14 to 8.6e-13 m·cell in the 5 of the 6 configurations whose terrain moves
(tolerance 1e-9), and the residual of the total water is 1.2e-13 in db and 1.5e-12 m·cell in dbgw (tolerance 1e-9) and
3.9e-7 m·cell in gw (tolerance 1e-5). The sums without the building-porosity weight are off by 0.0001 to 1.4 m·cell, so
the checks detect a missing porosity conversion.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan of the building porosity and long section of the slope with a slope break](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The horizontal axis is the distance from the north edge, and the flow runs down to the
right (south). There are scattered house cells (porosity 0.5) and a contiguous house block on the flat part (0.3); the
dashed frame is the collapse zone that is fluidised at the start of the run in db, mix and dbgw. (b) Long section. For
y < 40 m the ground is a slope of 0.4, downstream of it the ground is flat, and a 0.3 m soil layer covers the whole
domain. All 4 edges are walls.

| Item | Value |
|---|---|
| Domain | 20 m × 60 m (20 × 60 cells, Δx = 1 m; the cell area is 1 m², so 1 m·cell = 1 m³) |
| Terrain | transposed slope with a slope break (the same as [test/dbmix](../../dbmix/en/README.md)): tanθ = 0.4 for y < 40 m, flat (z = 0) downstream; the flow runs in the j direction and crosses the interfaces of the MPI bands |
| Soil | 0.3 m thick (uniform; soil thickness = movable-layer thickness), porosity λ = 0.4, specific yield sy0 = 0.2 |
| Building porosity | 224 scattered house cells (gv = 0.5; 1 in 5 cells) and a house block of 81 cells on the flat part (9 × 9 cells, gv = 0.3); 305 of the 1200 cells |
| Boundaries, initial state | closed domain (walls on all 4 edges); dry at the start (h = 0) |
| Rain | uniform 200 mm/h |
| Time | Δt = 0.02 s (gw 0.05 s), terrain updated every step; 30 s (gw 600 s) |
| Input | `make_init.py` writes `z_slope.txt`, `gv.txt` and `dbinit.txt` (collapse depth 0.3 m in the collapse zone) |

There are 6 configurations. `db` refers to `param_db.txt`, `result_db/` and `save_db/`.

| Configuration | Processes | Checks |
|---|---|---|
| su | suspended load (`f_suspend`) + slope erosion (`f_wash`; rain-splash and sheet erosion) + bed load (`f_fluvial`; Ashida–Michiue formula[^ashida72], single size 2 mm) | 1–3 |
| db | debris flow (`f_debris`; Takahashi–Nakagawa laws[^tn91] `f_dbed = 3`, `f_dbres = 3`) + pore-water entrainment (`f_dbwet = 1`, bed saturation s_b = 1) + low-speed coagulation + bed load; the soil of the collapse zone (12 × 12 cells, including house cells) is fluidised at the start of the run (`fn_dbinit`, saturation of the collapsed mass `db_relsat = 1`) | 1–4 |
| mix | db without pore-water entrainment, with mixed grain sizes (`f_bedmix`; 0.5, 2 and 8 mm, exchange layer 0.2, 0.5, 0.3, substrate 0.5, 0.3, 0.2, exchange-layer thickness 4 mm) | 1–3, 5, 6 |
| msu | mixed-size (0.3, 2 and 8 mm; 0.3, 0.4, 0.3) bed load + suspended load (class 1) | 1–3, 5, 6 |
| gw | no terrain change; groundwater (Green–Ampt infiltration[^green11] Ks = 100 mm/h + lateral flow Ks = 3600 mm/h, initial saturation 0.5) and a constant evapotranspiration of 400 mm/h (larger than the rain, so that cells whose surface water is gone draw from the subsurface); 600 s | 7 |
| dbgw | db with the pore-water exchange combined with groundwater (`f_dbwet = 3`; drainable part sy0·Δz and retained water (λ − sy0)·Δz); groundwater settings as in gw, no evapotranspiration | 1–3, 8 |

## Theory

**Void columns and a cell-mean ground.** The surface water depth $`h`$ and the thickness of the sediment in the flow
$`h_s`$ are columns in the voids between the houses (thickness per unit void area), and their cell volumes are
$`h\,g_v A`$ and $`h_s\,g_v A`$. The ground elevation $`z`$ and the soil thickness $`s_d`$ are cell means. When an
exchange between the flow and the bed increases the flow column by $`\Delta h_s`$, the moved solids $`\Delta h_s\,g_v A`$
are spread over the whole cell, including the part under the houses, and the ground and the soil thickness move by the
same amount (developer.md §148.4; a simplification of ENCflow in which the ground under the houses erodes and deposits
at the same height; this case uses morfac = 1).

```math
\Delta z = \Delta s_d = -\frac{\mathrm{morfac}\,g_v\,\Delta h_s}{1 - \lambda}
```

The bed-load flux of an edge is multiplied by the same edge passage ratio as the water (the harmonic mean of the
porosities of the two cells). An edge flux is taken from one cell and added to the other, so it does not change the sum
of the bed heights whatever the passage ratio is. Soil that enters the flow by collapse or instantaneous fluidisation
becomes a column $`1/g_v`$ times its cell-mean thickness. In a closed domain where $`h_s`$ starts at 0, the total solids
are conserved.

```math
\sum h_s\,g_v + (1 - \lambda) \sum (z - z_0) = 0
```

**Pore-water entrainment (db).** When the bed erodes by $`\Delta z`$, its pore water $`\lambda s_b \lvert\Delta z\rvert`$
is added to the surface water; deposition takes it from the surface. The pore water of the collapsed mass is
$`\lambda\,r_s D`$ ($`r_s`$ is the saturation of the collapsed mass `db_relsat` and $`D`$ the collapse depth), and since
$`r_s = s_b = 1`$ both combine into one equation. $`R`$ is the total rain (1200 cells × 200 mm/h × 30 s = 2.0 m·cell).

```math
\sum h\,g_v + \lambda\,s_b \sum (z - z_0) = R
```

**Surface–subsurface exchange (gw).** The subsurface storage $`h_g`$ is a depth per unit cell area (volume $`h_g A`$);
there is groundwater in the soil under the houses too, and it flows laterally. Infiltration divides the lost surface
volume $`\Delta h\,g_v A`$ by the cell area and adds it to $`h_g`$, and exfiltration adds $`1/g_v`$ times the decrease of
$`h_g`$ to the surface water depth. Evapotranspiration takes place only from the ground between the houses; its
subsurface stage multiplies the demand per unit void area by $`g_v`$ and takes it from $`h_g`$ (developer.md §148.7).
$`E`$ is the total evapotranspiration (`ev_total_m3` in `result_gw/evap.csv`), $`H_{g0}`$ the initial subsurface
storage (0.5 × 0.2 × 0.3 m × 1200 cells = 36 m·cell), and $`R_{gw}`$ the total rain of 600 s (40 m·cell).

```math
\sum h\,g_v + \sum h_g + E = R_{gw} + H_{g0}
```

**Pore water combined with groundwater (dbgw).** With `f_dbwet = 3`, the drainable part of the soil $`s_{y0}\Delta z`$
is exchanged with the subsurface storage, and the retained water that moves with the soil $`w_r \Delta z`$
($`w_r = \lambda - s_{y0}`$ = 0.2) with the surface water. The shortfall of retained water $`S`$ when deposition finds too
little surface water is printed on the screen at the end.

```math
\sum h\,g_v + \sum h_g + w_r \sum (z - z_0) = R + H_{g0} + S
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$, $`h_s`$ | surface water depth, thickness of the sediment in the flow (void columns) | m |
| $`g_v`$ | building porosity (1 means no houses) | — |
| $`z`$, $`z_0`$, $`s_d`$ | ground elevation, initial ground elevation, soil thickness (cell means) | m |
| $`\lambda`$, $`s_b`$, $`s_{y0}`$, $`w_r`$ | porosity (0.4), bed saturation (1), specific yield (0.2), retained-water ratio (0.2) | — |
| $`A`$ | cell area (1 m²) | m² |
| $`h_g`$, $`H_{g0}`$ | subsurface storage (per unit cell area), its initial total | m, m·cell |
| $`R`$, $`R_{gw}`$, $`E`$, $`S`$ | total rain (30 s, 600 s), total evapotranspiration, retained-water shortfall | m·cell |
| $`r_s`$, $`D`$ | saturation of the collapsed mass (1), collapse depth (0.3) | —, m |

## Pass criteria

`Check_gvsed.py <configuration>` judges from `save_<configuration>/state.dat` and the inputs (`z_slope.txt`, `gv.txt`).
The sums run over all 1200 cells, in m·cell.

**1. Total solids** (su, db, mix, msu, dbgw). The sum without the gv weight $`\sum h_s + (1 - \lambda)\sum(z - z_0)`$ is
printed for reference.

```math
\left|\sum h_s\,g_v + (1 - \lambda) \sum (z - z_0)\right| < 10^{-9}
```

**2. Ground elevation and soil thickness move together** (the same 5 configurations; also in the collapse zone).
$`s_{d0}`$ = 0.3 m.

```math
\max \left|(s_d - s_{d0}) - (z - z_0)\right| < 10^{-10}\ \mathrm{m}
```

**3. Exchange in the house cells** (the same 5 configurations). The bed moves in the house cells ($`g_v < 1`$).

```math
\max_{g_v < 1} \left|z - z_0\right| > 10^{-4}\ \mathrm{m}
```

**4. Total water** (db).

```math
\left|\sum h\,g_v + \lambda\,s_b \sum (z - z_0) - R\right| < 10^{-9}
```

**5. Ledgers per grain-size class** (mix, msu). The end-of-run ledgers on the screen (3 lines for the bed classes and the
flow ledgers: 3 debris-flow columns in mix, 1 suspended load in msu) are found and all residuals are small.

```math
\max \left|\text{residual}\right| < 10^{-9}\ \mathrm{m^3}
```

**6. The two counts of the exchange agree** (mix, msu). The exchange counted on the bed side $`X_b`$ (to the debris flow
in mix, to the suspended load in msu) and on the flow side $`X_f`$ agree to a relative 1e-9 for every class that has
both, and $`X_f \ne 0`$.

```math
\frac{\lvert X_b - X_f\rvert}{\lvert X_f\rvert} < 10^{-9}
```

**7. Total surface and subsurface water** (gw). `evap.csv` prints 8 significant digits, so the tolerance is wider. In
addition, the subsurface storage of the house cells moves by at least 1e-3 m from its initial value, and the
evapotranspiration from groundwater (`ev_gw_m3`) is larger than 0.

```math
\left|\sum h\,g_v + \sum h_g + E - R_{gw} - H_{g0}\right| < 10^{-5},
\qquad
\max_{g_v < 1} \left|h_g - h_{g0}\right| > 10^{-3}\ \mathrm{m}
```

**8. Total water including the pore-water exchange** (dbgw). The screen output has the line of the retained-water
shortfall, and

```math
\left|\sum h\,g_v + \sum h_g + w_r \sum (z - z_0) - R - H_{g0} - S\right| < 10^{-9}
```

## Results

![Results: residuals of the total solids and water, and the exchange per class](figs/result_budget.webp)

**Figure 2** (a) Residual of the total solids (check 1). (b) Residual of the total water (checks 4, 7 and 8; the dashed
segments are the tolerance of each configuration). Both use a log scale; orange is the reference sum (without the
building-porosity weight). (c) Exchange per class counted on the bed side and on the flow side (check 6).

![Results: bed change of each configuration and change of the subsurface storage](figs/result_maps.webp)

**Figure 3** Bed change at the end of the run (a–e) and change of the subsurface storage in gw (f). Dots are the
scattered house cells, the solid frame is the house block, and the dashed frame is the collapse zone. The colour scale
differs between configurations (mm for su and msu).

| Configuration | Check 1 residual (m·cell) | Check 2 (m) | Check 3 largest change in house cells | Residual of the total water (m·cell) | Checks 5 and 6 | Result |
|---|---|---|---|---|---|---|
| su | −8.6e-13 | 2.2e-13 | 1.67 mm | — | — | pass |
| db | −9.4e-14 | 4.7e-14 | 0.493 m | −1.2e-13 | — | pass |
| mix | −4.3e-14 | 6.5e-14 | 0.438 m | — | residuals 3.8e-13 m³; exchanges 4.432, 2.737 and 1.818 m³ agree to all digits | pass |
| msu | −3.9e-13 | 6.5e-14 | 0.68 mm | — | residuals 4.3e-13 m³; exchange 8.756e-4 m³ agrees to all digits | pass |
| gw | — | — | — | 3.9e-7 (tolerance 1e-5); change of the subsurface storage in house cells 20.6 mm, evapotranspiration from groundwater 45.27 m³ | — | pass |
| dbgw | −1.6e-13 | 7.6e-14 | 0.507 m | −1.5e-12 | — | pass |

- The sums without the building-porosity weight (orange in Figure 2) are 2.8e-3 (su), 1.0 (db), 1.4 (mix), 1.1e-4 (msu)
  and 0.82 (dbgw) m·cell for the solids, and 1.4 (db), 0.83 (dbgw) and 0.25 (gw) m·cell for the total water with the
  surface water counted as $`h`$. The difference from the checked sums is the flow sediment and surface water left in the
  house cells at the end, counted as if the houses were not there: $`\sum h_s (1 - g_v)`$ and $`\sum h (1 - g_v)`$.
- A calculation outside Run.sh (developer.md §148.4, §148.7): with the executable before the conversions were fixed, the
  residual of the total solids was −6.6e-3 (su), +5.3 (db), +5.2 (mix) and −2.4e-4 (msu) m·cell, the residual of the total
  water of db was +3.6 m·cell, the bed-side exchange per class in mix was 0.42 times the flow-side one, and the residuals
  of the total water of gw and dbgw were +1.0 and −0.094 m·cell, all failing the checks.
- The evapotranspiration of gw is 67.97 m³, of which 45.27 m³ comes from groundwater (rain 40 m³, initial subsurface
  storage 36 m³). The subsurface storage runs out in 651 of the 895 cells without houses. Because evapotranspiration
  takes place only from the ground between the houses, the house cells lose less subsurface storage (at most 20.6 mm in
  the gv = 0.5 cells), and in the house block it changes by −1.1 to +5.0 mm (Figure 3 (f)).
- The retained-water shortfall of dbgw is 0, so the $`S`$ term of check 8 is not exercised in this run.
- The largest change of the terrain in su and msu is the deposition just above the slope break (y = 39.5 m), 2.1 and
  1.0 mm. In db, mix and dbgw the whole 0.3 m soil of the collapse zone flows away and deposits of up to 0.63, 0.52 and
  0.64 m form downstream of the slope break (y = 40–43 m).
- Warnings on the screen: in db and dbgw the bed-load supply limiter (soil thickness) acts in 30,707 and 9,758
  cell-updates; in mix the exchange-layer thickness of 4 mm is thinner than the largest grain size of 8 mm, and the
  exchange-layer supply limiter acts in 437,226 cell-class updates. The limiters reduce the amounts moved, but all the
  budget checks pass.

## Limitations

- The ground under the houses erodes and deposits at the same height as the void part (cell-mean ground). Burial or
  scour of houses and the damage are not represented. The soil under the houses also holds groundwater, which flows
  laterally (evapotranspiration only from the ground between the houses).
- This case looks at the conservation of the totals; it does not compare how much sediment or water moves where (the
  rates). The edge passage ratio of bed load changes only the size of the fluxes, and the totals are conserved whatever
  the passage ratio is, so its value is not checked (the hydraulics of flow among houses is checked by
  [test/bldgdrag](../../bldgdrag/en/README.md)).
- Only a closed domain: ledgers with inflow and outflow through open boundaries are not examined. There is only one
  terrain.
- The gw tolerance of 1e-5 is set by the 8 significant digits printed in `evap.csv`.
- The retained-water shortfall of dbgw is 0, so the budget when a shortfall occurs is not checked.
- MPI: `Run_MPI.sh N` runs the same 6 configurations on N ranks with the same checks and confirms that `state.dat` is
  byte-identical to the serial run. A calculation outside Run.sh (developer.md §148.4, §148.7): with np = 1, 2 and 4,
  all 6 configurations were bit-identical to the serial run.

## How to run

```
make
./Run.sh            # serial (the 6 configurations in turn, each checked; about 1 minute or less on 1 thread)
./Run_MPI.sh 2      # MPI (the same checks and a byte comparison with the serial save; run ./Run.sh first)
python3 Fig.py      # draws Figures 1–3 into figs/ (python3 Fig.py en draws the English version into en/figs/)
```

There is no comparison with a reference. `Check_gvsed.py` decides pass or fail.
The nightly CI (rest-serial in `nightly.yml`) runs `Run.sh` (not `Run_MPI.sh`).

| File | Contents |
|---|---|
| `make_init.py` | generates the terrain, the building porosity and the collapse depth (constants maintained together with `Check_gvsed.py` and `param_*.txt`) |
| `param_<configuration>.txt` | parameters of each configuration (6) |
| `Run.sh`, `Run_MPI.sh` | input generation, the 6 runs, checks (copies to `save_<configuration>_serial/` and the byte comparison with the MPI save) |
| `Check_gvsed.py` | checks 1–8 |
| `Fig.py` | Figures 1–3 (uses the constants and reader functions of `Check_gvsed.py`) |
| `screen_<configuration>.log` | screen output (mixed-size ledgers, retained-water shortfall, warnings) |
| `result_<configuration>/`, `save_<configuration>/` | results and the end save (`result_gw/evap.csv` holds the total evapotranspiration) |

## Related documents

- [The sediment transport supplement](../../../docs/en/users_guide/sediment.md) §1 — the exchange conversion in cells with a building porosity and the passage ratio of bed load
- [Groundwater](../../../docs/en/users_guide/gwflow.md) — combination with a building porosity (area basis of the subsurface storage and conversion of the exchange)
- [Debris flow, slope failure and moving bed layer](../../../docs/en/users_guide/massflow.md) — Takahashi–Nakagawa laws, pore-water entrainment, instantaneous fluidisation
- [ENC grid and time integration](../../../docs/en/users_guide/encgrid.md) §3 — continuity equation with building porosity
- developer.md §148.4 (conversion of the sediment exchange), §148.7 (area basis of the subsurface storage)
- [test/dbmix](../../dbmix/en/README.md) (mixed-size debris flow on the same terrain), [test/bldgdrag](../../bldgdrag/en/README.md) (uniform flow in a channel with houses)

## References

[^ashida72]: Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59
[^tn91]: Takahashi, T. and Nakagawa, H. (1991): Prediction of stony debris flow induced by severe rainfall. *J. Jpn. Soc. Erosion Control Eng.*, 44(3), 12–19 (in Japanese). (erosion and deposition rate formulas, resistance laws)
[^green11]: Green, W. H. and Ampt, G. A. (1911): Studies on soil physics, 1. The flow of air and water through soils. *J. Agric. Sci.*, 4, 1–24.
