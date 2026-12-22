# test/gwdefault — Identity test of the groundwater defaults

> English mirror of test/gwdefault/README.md. The Japanese file is the master copy.

[日本語](../README.md)

In four configurations, a minimal input that omits the physical and calibration values of the groundwater module
(`&list_gwflow` and its groups) and an input that writes all of those values are run side by side. The test checks
that every file of the saved state (save) and Log.txt are byte-identical, and that the mark "(default)", printed
when a default is adopted, appears on 18 lines as expected. How to write the minimal input is in the chapter
[Groundwater](../../../docs/en/users_guide/gwflow.md#just-try-it-minimal-input), and the basis of the defaults is in
[Groundwater models](../../../docs/en/users_guide/gwflow_models.md#10-parameters-and-the-basis-of-their-defaults) §10.

All four configurations are identical and 18 lines are printed. In the cells that stay ponded, the groundwater storage
matches the value computed from the defaults to the output digits (in the conduit configuration it is up to 0.1 mm below
the theoretical upper bound). However, the three values used only as capacity
limits (`gw_capacity`, `gw2_depth`, `gw2_sy`) are never reached in 900 s, and the test still passes if their defaults
change.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, long section, and the layers and values of the 4 configurations](figs/setup.webp)

**Figure 1** Setup. (a) Plan. Every cell of a closed uniform slope starts with 5 cm of water. (b) Long section. Every row
is the same; configurations b, c and d have a soil layer of thickness sd0 below the ground. (c) The layers and values of
each configuration. Yellow boxes are defaults omitted from the minimal input, italics are explicit values of 0 that have
a meaning and no default, and plain text is given in both inputs.

| Item | Value |
|---|---|
| Domain | 40 m × 20 m (40 × 20 cells, Δx = Δy = 1 m) |
| Terrain | uniform slope from 3.9 m (west) to 0 m (east), slope 0.1 (`data_gwdefault/z.txt`; every row is the same) |
| Boundaries | closed walls on all 4 sides |
| Initial state | 0.05 m of water in every cell; the subsurface is empty |
| Roughness | n = 0.03 |
| Specific yield | sy0 = 0.2 (configurations b, c, d; written in both inputs) |
| Time step | Δt = 0.2 s (also for every groundwater model; the lateral conduit flow splits each step into 25 substeps) |
| Run time | 900 s; Log.txt every 300 s, fields and save at 900 s |
| Output | Log.txt (`f_disp_debug = 1` prints the storage columns with all digits), H and Hg (Hg2, Ff, Hgc depending on the configuration), save/ |

There are 4 configurations, and each runs twice: the minimal input `param_<tag>.txt` and the input with explicit
defaults `param_<tag>x.txt`.

| Configuration | Models enabled | Defaults omitted from the minimal input ("(default)" lines) | Explicit 0 | Given |
|---|---|---|---|---|
| a | bucket (`f_gwvertical = 1`) | gw_infil_mmh = 10 mm/h, gw_capacity = 0.2 m (2 lines) | — | — |
| b | Green-Ampt + lateral flow + weathered bedrock (`f_gwvertical = 2`, `f_gwlateral = 1`, `f_gwlayer2 = 1`) | sd0 = 1 m, gw_ksv_mmh = 10 mm/h, gw_ksh_mmh = 360 mm/h, gw2_depth = 3 m, gw2_sy = 0.05, gw2_infil_mmh = 1 mm/h (6 lines) | gw_psif, gw2_ksh_mmh, gw2_sat0 | sy0 |
| c | Green-Ampt + frozen soil (`f_gwfrost = 1`, `fn_meteo`) | sd0, gw_ksv_mmh, fro_fifull = 20 °C·day (3 lines) | gw_psif, fro_fmin | sy0, temp0 = −8.64 °C |
| d | Green-Ampt + conduit continuum layer (`f_gwconduit = 1`) | sd0, gw_ksv_mmh, gwc_cap = 0.01 m, gwc_depth = 3 m, gwc_sy = 0.05, gwc_slot_sy = 0.001, gwc_leak_mmh = 10 mm/h (7 lines) | gw_psif | sy0, gwc_inlet = 0.01 /m², gwc_cnd_m2s = 0.002 m²/s, gwc_leak_layer = 1 |

In configuration d, `gwc_inlet` (inlet density), `gwc_cnd_m2s` (conductance density) and `gwc_leak_layer` (exchange
partner) have no defaults, because 0 is an explicit statement of "no surface exchange", "no lateral flow" and
"no exchange".

## Theory

**Adopting a default.** The initialisation of each groundwater model passes the physical and calibration values
through `param_default` (`src/m_util.f90`). If the namelist value $`x`$ is still the initial value 0 (not given), the
default $`x_{\mathrm{def}}`$ is adopted and the value is printed on one line with "(default)" (developer.md §64.1).

```math
x_{\mathrm{eff}} =
\begin{cases}
x_{\mathrm{def}} & (x = 0:\ \text{not given; printed with "(default)"})\\
x & (x \ne 0:\ \text{explicit; only the value is printed})
\end{cases}
```

Values for which 0 has an explicit meaning (`gw_psif` = 0 for a constant infiltration capacity, `gw2_ksh_mmh` = 0 for no
lateral flow in layer 2, `gw2_sat0` = 0 for an empty layer 2, `fro_fmin` = 0 and so on) have no default. The default of
`gwc_slot_sy` is 1/50 of `gwc_sy`, and the default soil depth sd0 of 1 m applies only when groundwater needs a soil
depth.

**Why the runs are identical.** If a default is the same binary value as the value written in `param_<tag>x.txt`, the
two runs perform the same floating-point operations in the same order, and every file of save and Log.txt is
byte-identical. If a default is off, some byte differs, as long as the value affects the 900 s computation. The count of
printed lines checks the number of values that adopted a default (18 in the 4 configurations).

**Equations the defaults enter.** The equations of each model are in
[Groundwater models](../../../docs/en/users_guide/gwflow_models.md) §2–§8. The bucket, Green-Ampt[^green11], layer 2
and lateral flow[^boussinesq04] are ($`\Delta\theta = s_y`$):

```math
\begin{aligned}
&\text{bucket:} && \Delta h_g = \min\left(K\,\Delta t_s,\ h,\ c - h_g\right)\\
&\text{Green-Ampt:} && \Delta h_g = \min\left(f_{ac}\,f_v\,\Delta t_s,\ h,\ s_d\,s_y - h_g\right),
\quad f_v = K_{sv}\left(1 + \frac{\psi_f\,s_y}{F_{\mathrm{eff}}}\right)\\
&\text{layer 2:} && \Delta h_{g2} = \min\left(K_{v2}\,\Delta t_s,\ h_g,\ d_2\,s_{y2} - h_{g2}\right)\\
&\text{lateral flow:} && q_k = K_{sh}\,h_e\,\frac{H_c - H_n}{\Delta s_k}\,L_k,
\quad H = (z - s_d) + \frac{h_g}{s_y}
\end{aligned}
```

With $`\psi_f = 0`$, $`f_v = K_{sv}`$ is a constant infiltration capacity. The frost reduction factor $`f_{ac}`$
accumulates the freezing index $`FI`$ while the air temperature $`T_a`$ is below the freezing point $`T_f`$, and
multiplies the infiltration capacity (no snow; $`f_{ac} = 1`$ in the configurations without frozen soil).

```math
FI(t) = \int_0^t \left(T_f - T_a\right) dt',
\qquad
f_{ac} = \max\left(f_{\min},\ 1 - \frac{FI}{FI_{\mathrm{full}}}\right)
```

The head of the conduit layer rises with the storage coefficient $`s_{yc}`$ until the conduits are full, and with the
pseudo-slot storage coefficient $`s_{\mathrm{slot}}`$[^cunge64] after that. The exchange with the soil layer runs from the
higher head to the lower, limited by the exchange capacity $`k_{\mathrm{leak}}`$.

```math
H_c =
\begin{cases}
z - d_c + h_{gc}/s_{yc} & (h_{gc} \le c_c)\\
z - d_c + c_c/s_{yc} + (h_{gc} - c_c)/s_{\mathrm{slot}} & (h_{gc} > c_c)
\end{cases}
\qquad
\Delta h_g =
\begin{cases}
-\min\left(k_{\mathrm{leak}}\Delta t_s,\ h_g\right) & (H_s > H_c)\\
+\min\left(k_{\mathrm{leak}}\Delta t_s,\ h_{gc},\ s_d s_y - h_g\right) & (H_c > H_s)
\end{cases}
```

$`H_s = (z - s_d) + h_g/s_y`$ is the head of the soil layer.

**Cells that stay ponded.** The cells by the downstream wall stay ponded for the whole 900 s, and their storage stays
far below the capacities, so the $`\min`$ above picks the rate term at every step. After the run time $`T`$ = 900 s the
storage is as follows (in configuration b, without the exchange by lateral flow).

```math
h_g^{(a)} = K\,T = 2.50\ \mathrm{mm},
\qquad
h_g^{(b)} = \left(K_{sv} - K_{v2}\right) T = 2.25\ \mathrm{mm},
\qquad
h_{g2}^{(b)} = K_{v2}\,T = 0.25\ \mathrm{mm}
```

```math
FI(T) = (T_f - T_a)\,T = 0.09\ \mathrm{{}^\circ C\cdot day},
\qquad
f_{ac}(T) = 1 - \frac{0.09}{20} = 0.9955,
\qquad
h_g^{(c)} = K_{sv}\,T \left(1 - \frac{FI(T)}{2\,FI_{\mathrm{full}}}\right) = 2.49\ \mathrm{mm}
```

```math
h_g^{(d)} \le \left(K_{sv} + k_{\mathrm{leak}}\right) T = 5.0\ \mathrm{mm}
```

Equality holds in configuration d when the conduit head stays above the soil head for the whole 900 s. Different
defaults would change these values.

| Symbol | Meaning | Unit |
|---|---|---|
| $`x`$, $`x_{\mathrm{def}}`$, $`x_{\mathrm{eff}}`$ | namelist value, default, adopted value | — |
| $`h`$ | surface water depth | m |
| $`h_g`$, $`h_{g2}`$, $`h_{gc}`$ | storage of the soil layer (bucket), layer 2 and the conduit layer (column-equivalent depth) | m |
| $`K`$, $`c`$ | infiltration capacity (gw_infil_mmh) and capacity (gw_capacity) of the bucket | mm/h, m |
| $`K_{sv}`$, $`\psi_f`$, $`F_{\mathrm{eff}}`$ | vertical saturated conductivity (gw_ksv_mmh), wetting-front capillary head (gw_psif = 0), regularised cumulative infiltration | mm/h, m, m |
| $`s_d`$, $`s_y`$ | soil depth (sd0), specific yield (sy0 = 0.2) | m, — |
| $`K_{v2}`$, $`d_2`$, $`s_{y2}`$ | infiltration capacity (gw2_infil_mmh), thickness (gw2_depth) and specific yield (gw2_sy) of layer 2 | mm/h, m, — |
| $`K_{sh}`$ | lateral saturated conductivity (gw_ksh_mmh) | mm/h |
| $`q_k`$, $`h_e`$, $`L_k`$, $`\Delta s_k`$ | edge discharge, saturated thickness at the interface, passage width, distance between centres | m³/s, m, m, m |
| $`H`$, $`H_s`$, $`H_c`$ | total head of the lateral flow, head of the soil layer, head of the conduit layer | m |
| $`FI`$, $`FI_{\mathrm{full}}`$ | freezing index, freezing index at which the reduction factor reaches 0 (fro_fifull) | °C·day |
| $`f_{ac}`$, $`f_{\min}`$ | frost reduction factor and its lower limit (fro_fmin = 0) | — |
| $`T_a`$, $`T_f`$ | air temperature (−8.64), freezing point (fro_tf = 0) | °C |
| $`c_c`$, $`d_c`$ | capacity of the conduit layer (gwc_cap), depth of the conduit bottom (gwc_depth) | m |
| $`s_{yc}`$, $`s_{\mathrm{slot}}`$ | storage coefficient of the conduit layer (gwc_sy), pseudo-slot storage coefficient (gwc_slot_sy) | — |
| $`k_{\mathrm{leak}}`$ | exchange capacity between the conduit layer and the soil layer (gwc_leak_mmh) | mm/h |
| $`\Delta t_s`$, $`T`$ | groundwater time step (= Δt = 0.2 s), run time (900 s) | s |

## Pass criteria

`Run.sh` uses no reference (the run with explicit defaults is the control). It judges item 1 for each configuration
X = a, b, c, d and item 2 for the whole set; failing either is a FAIL.

**1. Byte identity of save and Log.txt** (each configuration). $`N_{\mathrm{diff}}`$ is the number of differing bytes.
save/ is compared with `diff -r` over every file (including the set of files), skipping only the first line of
`save_info.txt` (the save time, starting with `! ENCflow restart save`). Log.txt is compared with `cmp`.

```math
N_{\mathrm{diff}}\left(\texttt{save\_X},\ \texttt{save\_Xx}\right) = 0,
\qquad
N_{\mathrm{diff}}\left(\texttt{result\_X/Log.txt},\ \texttt{result\_Xx/Log.txt}\right) = 0
```

**2. Number of default lines** (whole set). The lines containing "(default)" are counted in the screen record
`Screen.log` of the 8 runs. The expected 18 is 2 + 6 + 3 + 7 from the minimal runs; the explicit runs print 0 lines.
The breakdown by configuration and the printed values are not judged.

```math
N_{\texttt{(default)}} = 18
```

## Results

![Results: number of default lines, and the long profile of groundwater storage at 900 s](figs/result.webp)

**Figure 2** (a) Number of "(default)" lines in `Screen.log`. Blue is the minimal-input run, orange the run with explicit
defaults (0 lines), and the black vertical lines are the number of non-zero values written in `param_<tag>x.txt`
(expected). Fig.py checks the printed values against the explicit values; this is not part of pass or fail.
(b) Long profile of the groundwater storage Hg (layer 1) at 900 s (row mean; every row is the same). Lines are the
minimal input and open markers the explicit run; they all coincide. The yellow range is the columns ponded at 900 s,
the dashed lines are the theory for cells ponded throughout, and the grey bands are the output rounding (4 digits).

| Configuration | "(default)" lines | Files compared | Identical | S_grnd at 900 s (m) | Hg of the ponded columns (m) |
|---|---:|---|---|---|---|
| a | 2 | state.dat, swflow_enc.dat, save_info.txt, Log.txt | yes | 0.00105991465427 | 0.0025 |
| b | 6 | as a + gwflow_layer2.dat | yes | 0.00105991465427 | 0.0022–0.0023 (Hg2 is 0.0002 in every cell) |
| c | 3 | as a + gwflow_frost.dat | yes | 0.00105896800104 | 0.0025 (Ff is 0.9955 in every cell) |
| d | 7 | as a + gwflow_conduit.dat | yes | 0.01144978207337 | 0.0049–0.0050 |
| total | 18 (expected 18) | | pass | | |

S_grnd is the domain mean of the subsurface storage in Log.txt; it includes layer 2 in configuration b and the conduit
layer in configuration d.

- In all 4 configurations, every file of save (4 or 5 files) and Log.txt are byte-identical, and the "(default)" lines
  number 2, 6, 3 and 7 in the minimal runs and 0 in the explicit runs, 18 in total. The 18 printed values equal the
  explicit values in `param_<tag>x.txt` (Figure 2 (a)).
- In the 6 downstream columns that stay ponded (x = 34–40 m), Hg matches the theory to the output digits. a and c give
  0.0025 m (theory 2.50 mm and 2.49 mm), and b gives 0.0022–0.0023 m (theory 2.25 mm). Hg2 of layer 2 is 0.0002 m in
  every cell (theory 0.25 mm), and the frost reduction factor Ff is 0.9955 in every cell (theory 1 − 0.09/20).
- The ponded columns of configuration d hold 0.0049–0.0050 m, up to 0.1 mm below the theoretical upper bound of 5.0 mm.
  The conduits start empty, so no leakage from the conduits into the soil occurs until the conduit head exceeds the soil
  head.
- In the upstream columns infiltration stops once the water has run off, so Hg is below the theory. In configuration d,
  all the soil water in the columns at x < 25 m moves into the conduits (Hg = 0). The direction of the exchange is set by
  comparing the conduit head with the soil head $`H_s = (z - s_d) + h_g/s_y`$, so the default of sd0 affects where this
  boundary lies.
- S_grnd and the surface storage S_surf of a and b agree to 14 digits. Green-Ampt with $`\psi_f = 0`$ has the same
  constant infiltration capacity as the bucket (10 mm/h), and infiltration into layer 2 and lateral flow do not change
  the total subsurface storage.
- The unfavourable point: `gw_capacity` (a) and `gw2_depth` and `gw2_sy` (b) are used only as capacities, and the
  storage after 900 s (at most 2.5 mm and 0.25 mm) stays far below the capacities (0.2 m and 0.15 m), so they do not
  affect the results. If these three defaults change, the two runs still agree, the count stays at 18, and the test
  passes.
- In every configuration the sum of surface and subsurface storage S_total stays at the initial 0.05 m of water
  (Log.txt every 300 s).

## Limitations

- The defaults of the values used only as capacities (the three above) are not checked. Checking them would need a
  configuration that runs until the capacities are reached.
- Item 2 counts lines only. The breakdown by configuration and the check of the printed values appear only in
  Figure 2 (a) and are not part of pass or fail.
- The physical validity of the defaults (against soil textures and observations) is outside this test. Their basis is
  in [Groundwater models](../../../docs/en/users_guide/gwflow_models.md#10-parameters-and-the-basis-of-their-defaults) §10
  and developer.md §64.2. The model equations are checked by [test/frost](../../frost/en/README.md) (frozen soil),
  [test/conduit](../../conduit/en/README.md) (conduit layer), [test/gwlateral](../../gwlateral/en/README.md) (lateral
  flow), [test/gwseep](../../gwseep/en/README.md) (the ledger from infiltration to exfiltration) and others.
- The numerical and scheme defaults held as namelist initial values (`gw_eps`, `gw_diagratio`, `f_gw_opening`, `gwc_cw`,
  `gwc_co`, `gwc_eps_h`, `gwc_nsubmax`, `fro_tf`, `fro_ct`) are written in neither input and are not compared.
- Well pumping, lateral flow in layer 2, exchange between the conduit layer and layer 2 (`gwc_leak_layer = 2`) and
  values given as maps (`fn_gw_ksv` and so on; a scalar with a map has no default) are not covered.

## How to run

```
make
./Run.sh            # serial (8 runs, about 1 minute or less)
./Run_MPI.sh 2      # MPI (N ranks; default 2)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English labels: python3 Fig.py en, into en/figs/)
```

There is no comparison with a reference. `Run.sh` judges pass or fail with items 1 and 2. `Run_MPI.sh` runs the same
4 pairs on N ranks with the same criteria, and also compares with the serial save that `Run.sh` leaves
(`save_<tag>_serial/`; in the default build a difference fails the run; in a `make OPT=fast` build it only warns,
because optimisation can cause it; developer.md §172.2). `Run_MPI.sh` overwrites `save_<tag>/` and `result_<tag>/`.
Fig.py reads the `Screen.log` of `Run.sh` and the results.
The nightly CI (rest-serial in `nightly.yml`) runs `Run.sh` (not `Run_MPI.sh`).

| File | Contents |
|---|---|
| `param_a.txt`–`param_d.txt` | minimal inputs (defaults omitted) |
| `param_ax.txt`–`param_dx.txt` | controls with every default written |
| `data_gwdefault/z.txt` | terrain (uniform slope of 0.1) |
| `Run.sh`, `Run_MPI.sh` | run the 8 runs and judge (items 1 and 2) |
| `Fig.py` | Figures 1 and 2 |
| `Screen.log` | screen record of the 8 runs (item 2 counts "(default)" in it) |
| `result_<tag>/`, `result_<tag>x/` | Log.txt and fields such as H and Hg (0 s and 900 s) |
| `save_<tag>/`, `save_<tag>x/` | saved state at 900 s (compared by item 1); `save_<tag>_serial/` is a copy for the comparison by `Run_MPI.sh` |

## Related documents

- [Groundwater](../../../docs/en/users_guide/gwflow.md#just-try-it-minimal-input) — the minimal input and the default of
  each parameter
- [Groundwater models](../../../docs/en/users_guide/gwflow_models.md#10-parameters-and-the-basis-of-their-defaults) — the
  equations of each model (§2–§8) and the basis of the defaults (§10)
- developer.md §62 (policy on defaults), §64.1 (mechanism), §64.2 (values and basis), §64.3 (this test)
- Tests of the same type: [test/icevap](../../icevap/en/README.md), [test/lava](../../lava/en/README.md) configuration 3,
  [test/glacier](../../glacier/en/README.md) configuration 3, [test/tide](../../tide/en/README.md) configuration 2,
  configurations 4 and 5 of [test/driftwood](../../driftwood/en/README.md) and [test/bldgdebris](../../bldgdebris/en/README.md)

## References

[^green11]: Green, W. H. and Ampt, G. A. (1911): Studies on soil physics, 1. The flow of air and water through soils. *J. Agric. Sci.*, 4, 1–24.
[^boussinesq04]: Boussinesq, J. (1904): Recherches théoriques sur l'écoulement des nappes d'eau infiltrées dans le sol et sur le débit des sources. *J. Math. Pures Appl.*, 10, 5–78.
[^cunge64]: Cunge, J. A. and Wegner, M. (1964): Intégration numérique des équations d'écoulement de Barré de Saint-Venant par un schéma implicite de différences finies. *La Houille Blanche*, 1, 33–39. (Preissmann slot)
