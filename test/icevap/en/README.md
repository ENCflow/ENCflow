# test/icevap — Equivalence check of the defaults for rainfall interception and evapotranspiration

> English mirror of test/icevap/README.md. The Japanese file is the master copy.

[日本語](../README.md)

For the fixed interception ratio and the initial loss of rainfall interception (`fn_intercept`) and for the constant
evapotranspiration of `fn_evap`, this check runs a minimal input that omits the physical parameters and an input that
writes the same values, and confirms that every file of the saved state (save) and of the output (result) is byte-identical and that
the marker "(default)" of an adopted default is displayed on 3 lines as expected, and that the storage of the closed domain
matches the theory computed from the defaults. The settings and the minimal input are in
the [rainfall and meteorology](../../../docs/en/users_guide/forcing.md#rainfall-interception-list_intercept) chapter, and the
equations and the basis of the defaults are in §1 and §5 of the
[rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md#5-parameters-and-the-basis-of-their-defaults).

What `Run.sh` judges are 4 items, this identity, the number of lines and the comparison with the theory
(`Check_icevap.py`), and all pass. All 3 configurations are identical, and 3 lines are displayed. The storage S of the
closed domain matches $`(1-\alpha)Rt`$ and $`Rt - S_{\max}`$, computed from the defaults, at the 14 digits of the Log in
the two interception configurations, and balances the cumulative evaporation in evap.csv in the evapotranspiration
configuration. In the evapotranspiration configuration, however, cells that the water has drained from (20 cells' worth)
stop evaporating from 300–360 s, so the cumulative evaporation at 900 s is 98.4 % of the value with every cell wet. The
equality of the evaporation rate is checked up to 240 s, before cells start to dry, and after that only the upper-bound
inequality is judged.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, long section, mechanism and values of the 3 configurations](figs/setup.webp)

**Figure 1** Setup. (a) Plan. A closed uniform slope; configurations e and f rain uniformly on every cell, and
configuration g puts water with an initial depth of 5 cm in every cell. (b) Long section. Every row is the same, and the
water runs down the slope and collects at the east wall. (c) Mechanism and values of each configuration. A yellow box is a
default omitted from the minimal input; plain text is a value given in both inputs.

| Item | Value |
|---|---|
| Domain | 40 m × 20 m (40 × 20 cells, Δx = Δy = 1 m) |
| Topography | Uniform slope. Elevation 3.9 m (west) → 0 m (east), slope 0.1 (`data_icevap/z.txt`; every row is the same; the same topography as test/gwdefault) |
| Boundaries | Closed walls on all 4 sides; no groundwater and no outlet |
| Initial state | Configurations e and f: dry ground; configuration g: depth 0.05 m in every cell |
| Forcing | Configurations e and f: uniform rain of 36 mm/h (`prtype = 1`; steady over 0–1440 min, `dt_prupdate` = 60 s). Configuration g: no rain |
| Roughness | n = 0.03 |
| Time step | Δt = 0.2 s |
| Duration | 900 s. Log.txt every 300 s, maps and save at 900 s, evap.csv of configuration g every 60 s (the default of `dt_recrd`) |
| Output | Log.txt (storage S with all digits through `f_disp_debug = 1`), H (depth), evap.csv (configuration g), save/ |

There are 3 configurations, and each runs twice: the minimal input `param_<config>.txt` and the input with the defaults
written out, `param_<config>x.txt`.

| Configuration | Model enabled | Defaults omitted from the minimal input ("(default)" lines) | Forcing and initial state |
|---|---|---|---|
| e | Fixed interception ratio (`f_icmodel = 1`, empty `&list_intercept_fixed`) | ic_alpha = 0.15 (1 line) | Rain 36 mm/h |
| f | Initial loss (`f_icmodel = 2`, empty `&list_intercept_initloss`) | ic_smax_mm = 1.5 mm (1 line) | Rain 36 mm/h |
| g | Constant evapotranspiration (`f_evmodel = 1` only) | evap0 = 3 mm/day (1 line) | Initial depth 0.05 m |

## Theory

**Adopting a default.** The initialization of interception and evapotranspiration passes the physical parameters through
`param_default` (`src/m_util.f90`). If the namelist value $`x`$ is still the unset sentinel $`x_{\mathrm{u}}`$, the default
$`x_{\mathrm{def}}`$ is adopted, and the adopted value is displayed on one line with "(default)" (developer.md §64.1, §66).
The sentinel is −1 for `ic_alpha` and `ic_smax_mm` and −9999 for `evap0` (−9998 or less counts as unset).

```math
x_{\mathrm{eff}} =
\begin{cases}
x_{\mathrm{def}} & (x = x_{\mathrm{u}}:\ \text{unset; displayed with "(default)"})\\
x & (\text{otherwise}:\ \text{explicit; only the value is displayed})
\end{cases}
```

The range is checked after the adoption ($`0 < \alpha < 1`$, $`S_{\max} > 0`$, $`E \ge 0`$), and an explicitly given invalid
value stops the run. Distributed inputs (`fn_icalpha`, `fn_icsmax`) have no default. The defaults are representative
values: $`\alpha`$ = 0.15 and $`S_{\max}`$ = 1.5 mm are typical of broadleaf and mixed forests[^crockford00] ($`S_{\max}`$ is
also about the customary depression storage of urban areas[^rossman15]), and $`E`$ = 3 mm/day is the lower side of the
reference evapotranspiration in the warm season of a humid temperate climate[^allen98].

**Why the runs are identical.** If a default has the same binary value as the value written in `param_<config>x.txt`, the
two runs perform the same floating-point operations in the same order, so every file of save and result is
byte-identical. As the equations below show, each of the 3 defaults acts directly on the surface depth and the storage S,
so a shifted default changes S in Log.txt and the depths in save. The number of displayed lines checks the number of values
adopted from the defaults (3 for the 3 configurations).

**Equations the defaults act in.** The fixed interception ratio removes a constant fraction $`\alpha`$ of the rain as a
loss, and the initial loss stores the first rain in the canopy storage $`S_c`$ up to the maximum storage $`S_{\max}`$ and
then passes all of it (the simplest form of the Rutter–Gash family of storage models[^crockford00]). Evapotranspiration
takes the potential evapotranspiration $`E`$ from the surface water $`h`$ of each cell, up to the water present (the canopy,
pond and groundwater stages are empty in this check). The equations are in §1 of the
[rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md) and in developer.md §27.

```math
\begin{aligned}
&\text{fixed ratio:} && P_{\mathrm{out}} = (1 - \alpha)\,P\\
&\text{initial loss:} && \Delta S_c = \min\left(P\,\Delta t,\ S_{\max} - S_c\right),
\quad P_{\mathrm{out}} = P - \frac{\Delta S_c}{\Delta t}\\
&\text{constant ET:} && \Delta h = -\min\left(h,\ E\,\Delta t\right)\quad (\text{only cells with}\ h > 0)
\end{aligned}
```

**Storage of the closed domain.** The domain is closed and has no groundwater, so the domain mean $`S`$ of the surface water
(S in Log.txt) changes only by the rain reaching the ground and by the evaporation. With a steady rain intensity $`R`$, $`S`$
of configurations e and f is as follows. In configuration f the canopy fills at $`t_f = S_{\max}/R`$ = 150 s, and the rain
passes through from then on.

```math
S_e(t) = (1 - \alpha)\,R\,t,
\qquad
S_f(t) = \max\left(R\,t - S_{\max},\ 0\right)
```

At $`T`$ = 900 s, $`S_e`$ = 0.85 × 9 mm = 7.65 mm and $`S_f`$ = 9 − 1.5 = 7.50 mm. $`S`$ of configuration g decreases by the
evaporated volume $`V_{\mathrm{ev}}`$ (`ev_total_m3` in evap.csv). While every cell is wet, $`V_{\mathrm{ev}} = E A t`$, and
$`ET`$ at $`T`$ = 900 s is 0.03125 mm. A cell that the water has drained from to $`h = 0`$ does not evaporate, so the
equality no longer holds after that.

```math
S_g(t) = h_0 - \frac{V_{\mathrm{ev}}(t)}{A},
\qquad
V_{\mathrm{ev}}(t) \le E\,A\,t \quad (\text{equality while every cell has}\ h > 0)
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`x`$, $`x_{\mathrm{u}}`$, $`x_{\mathrm{def}}`$, $`x_{\mathrm{eff}}`$ | Namelist value, unset sentinel, default, adopted value | — |
| $`P`$, $`P_{\mathrm{out}}`$ | Precipitation intensity before interception, intensity reaching the ground after it | m/s |
| $`R`$ | Uniform rain intensity (36 mm/h) | m/s |
| $`\alpha`$ | Fixed interception ratio (ic_alpha; default 0.15) | — |
| $`S_c`$, $`S_{\max}`$ | Canopy storage, its maximum (ic_smax_mm; default 1.5 mm) | m |
| $`E`$ | Potential evapotranspiration (evap0; default 3 mm/day) | m/s |
| $`h`$, $`h_0`$ | Surface depth, initial depth of configuration g (0.05 m) | m |
| $`S`$ | Domain mean of the surface water (S in Log.txt) | m |
| $`V_{\mathrm{ev}}`$ | Cumulative evaporation (ev_total_m3 in evap.csv) | m³ |
| $`A`$ | Area of the domain (800 m²) | m² |
| $`\Delta t`$, $`t`$, $`t_f`$, $`T`$ | Time step (0.2 s), time, time the canopy fills, duration (900 s) | s |

## Pass criteria

**What Run.sh judges.** `Run.sh` does not use a reference (the run with the explicit defaults is the control). It
judges item 1 for each configuration X = e, f, g, item 2 for the whole run, item 3 for configurations e and f and item 4
for configuration g, and FAILs if any is not met. For items 3 and 4, `Check_icevap.py` reads the results of the minimal
inputs (`result_e`, `result_f`, `result_g`; item 1 makes them the same as those of the explicit runs) and computes the
theoretical values from the defaults and the values of the param files (rain 36 mm/h, initial depth 0.05 m, area 800 m²).

**1. Byte identity of save and result** (per configuration). $`N_{\mathrm{diff}}`$ is the number of differing bytes. save/ is
compared over all files (including the set of files) with `diff -r`, excluding only the first line of `save_info.txt` (the
time of saving, beginning with `! ENCflow restart save`). result/ is also compared over all files with `diff -r` (Log.txt,
H, X, Z, FILENUMBER.csv, and evap.csv of configuration g), excluding only the copied input `param_*.txt` (its name
differs).

```math
N_{\mathrm{diff}}\left(\texttt{save\_X},\ \texttt{save\_Xx}\right) = 0,
\qquad
N_{\mathrm{diff}}\left(\texttt{result\_X},\ \texttt{result\_Xx}\right) = 0
```

**2. Number of displayed defaults** (whole run). The lines containing "(default)" are counted in `Screen.log`, the screen
record of the 6 runs. The expected 3 is 1 + 1 + 1 from the minimal-input runs; the explicit runs give 0 lines. The breakdown
by configuration and the displayed values are not judged.

```math
N_{\texttt{(default)}} = 3
```

**3. The storage of the interception configurations matches the theory** (configurations e and f). Every row of S in
Log.txt (0, 300, 600 and 900 s) is compared with the theoretical $`S_e`$ and $`S_f`$. The tolerance is 100 times the printed
digit of S in Log.txt (10⁻¹⁴ m).

```math
\max_{t} \left\lvert S(t) - S_e(t) \right\rvert \le 10^{-12}\ \mathrm{m},
\qquad
\max_{t} \left\lvert S(t) - S_f(t) \right\rvert \le 10^{-12}\ \mathrm{m}
```

**4. Balance and evaporation rate of the evapotranspiration configuration** (configuration g). It checks (a) that S falls
by exactly the evaporated amount, comparing each row of S in Log.txt (300, 600 and 900 s) with $`V_{\mathrm{ev}}`$ in
evap.csv at the same time, (b) that every cell evaporates at the rate $`E`$ in the records before cells start to dry
(60–240 s), and (c) that in every row of evap.csv (60–900 s) the cumulative evaporation does not exceed the value with
every cell evaporating. The tolerance is 10⁻⁶ relative, looser than the rounding of the printed digits of evap.csv (8
significant digits).

```math
\text{(a)}\ \frac{\left\lvert \left(h_0 - S\right) - V_{\mathrm{ev}}/A \right\rvert}{V_{\mathrm{ev}}/A} \le 10^{-6},
\qquad
\text{(b)}\ \frac{\left\lvert V_{\mathrm{ev}} - E\,A\,t \right\rvert}{E\,A\,t} \le 10^{-6}\ \ (t \le 240\ \mathrm{s}),
\qquad
\text{(c)}\ V_{\mathrm{ev}} \le \left(1 + 10^{-6}\right) E\,A\,t
```

**Manual check (a computation not included in Run.sh).** The breakdown of the "(default)" lines by configuration and the
check of the displayed values against the explicit values are only drawn by `Fig.py` in Figure 2 (d) and do not count
toward pass or fail. Figure 2 (a) and (b) draw the same quantities as items 3 and 4.

## Results

![Results: storage of the interception configurations against the theory, cumulative evaporation of the evapotranspiration configuration, depth at 900 s, number of displayed defaults](figs/result.webp)

**Figure 2** (a) Domain-mean storage S of configurations e and f (Log.txt, every 300 s). Filled markers are the minimal
input and open markers the explicit run; they coincide. The dashed and dash-dotted lines are the theory computed from the
defaults, and the dotted line is $`Rt`$ without interception. (b) Cumulative evaporation of configuration g (ev_total_m3 in
evap.csv divided by the area, as a depth), the balance $`h_0 - S`$ from Log.txt (diamonds) and the theory $`Et`$ with every
cell wet (dashed). The inset converts the evaporation rate of each minute into the number of evaporating cells. (c) Depth at
900 s (row mean of H0001.txt; log axis). Lines are the minimal input and open markers the explicit run; ▼ marks the columns
of cells that are 0 at the output digits (4 digits). (d) Number of "(default)" lines in `Screen.log`. Blue is the
minimal-input run, orange the run with the explicit defaults (0 lines), and the black vertical line the number of defaults
written in `param_<config>x.txt` (expected). Fig.py checks the displayed values against the explicit values; this is not
part of the pass criteria.

| Configuration | "(default)" line | Files compared | Identical | S at 900 s (m) | Theory (m) |
|---|---|---|---|---|---|
| e | `intercept: ic_alpha = 0.1500 (default)` | state.dat, swflow_enc.dat, save_info.txt of save and every file of result | Identical | 0.00765000000000 | 0.00765 |
| f | `intercept: ic_smax_mm = 1.5000 mm (default)` | Same as e + intercept_initloss.dat of save | Identical | 0.00750000000000 | 0.00750 |
| g | `evap: evap0 = 3.0000 mm/day (default)` | Same as e (evap.csv too in result) | Identical | 0.04996925012793 | 0.04996875 (with every cell wet) |
| Total | 3 lines (expected 3) | | Pass | | |

- In all 3 configurations every file of save (3–4 files) and every file of result are byte-identical, and the "(default)" lines are 1 per
  minimal-input run and 0 in the explicit runs, 3 lines in total. The explicit runs display the same values without
  "(default)" (Figure 2 (d)).
- Item 3: S of configurations e and f matches the theory at all of 0, 300, 600 and 900 s to the 14 digits of the Log
  (largest difference 1.7e−18 m; tolerance 1e−12 m). In configuration f the canopy fills at 150 s, and from then on S grows
  exactly at the rain intensity $`R`$ (Figure 2 (a)).
- Item 4: S of configuration g balances the cumulative evaporation in evap.csv as $`h_0 - S = V_{\mathrm{ev}}/A`$ (largest
  relative difference 2.1e−8, 4.3e−13 m as a depth, within the rounding of the 8 digits of evap.csv). The cumulative
  evaporation at 60–240 s matches $`EAt`$ to 2.0e−8 relative, and no row exceeds $`EAt`$ (the largest ratio is 1.00000002 at
  60 s, within the rounding; Figure 2 (b)). The two evap.csv files are the same (item 1).
- Unfavourable point: the evaporation rate of configuration g drops from 800 cells' worth to 780 cells' worth between 300
  and 360 s and stays there (inset of Figure 2 (b)). Surface evaporation is taken only from cells with $`h > 0`$, so cells
  that the water has drained from to $`h = 0`$ (20 cells' worth) do not evaporate. At 900 s, the 40 cells of columns 33–34,
  just above the pond (columns 35–40; water surface at 0.5805 m elevation), are 0 at the output digits (Figure 2 (c)). As a
  result the cumulative evaporation at 900 s is 0.03075 mm, 98.4 % of $`ET`$ = 0.03125 mm with every cell wet, and S is
  5.0e−7 m above the theory. The other columns of the slope keep thin films of 0.3–0.6 mm and go on evaporating.
- In the two interception configurations the rain runs down the slope and collects in the 2 columns at the east wall (water
  surface at 900 s: e 0.1775 m, f 0.1724 m elevation), and films of 0.7–2.9 mm remain on the slope.

## Limitations

- Item 2 counts only the number of lines. The breakdown by configuration and the check of the displayed values are only in
  Figure 2 (d) and are not part of the pass criteria.
- The equality (b) of item 4 is checked only in the records up to 240 s, before cells start to dry; after that only the
  upper-bound inequality (c) is checked. The time at which cells dry and the number of dry cells are not judged (the
  unfavourable point in the Results section). The theoretical values are computed from the defaults and the param values
  written in `Check_icevap.py`, so when a param value changes, `Check_icevap.py` must be changed too.
- The physical validity of the defaults (comparison with forest types and climates) is outside the scope of this
  check. The basis is in §5 of the
  [rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md#5-parameters-and-the-basis-of-their-defaults)
  and in developer.md §66.
- Distributed interception inputs (`fn_icalpha`, `fn_icsmax`), the two-stage interception ratio (`ic_alpha_fill`,
  `ic_alpha_full`; not used and not displayed when not given), evapotranspiration modes 2–5 (the monthly values, latitude,
  normal temperatures and time series are given data with no default), and `evap_kc` and `evap_hglim` are not included.
  Distributed inputs are checked in [test/chichibu_icmap](../../chichibu_icmap/en/README.md), the two-stage ratio in
  [test/sfzone](../../sfzone/en/README.md), and `evap_hglim` in [test/evapdry](../../evapdry/en/README.md).
- The combination of interception and evapotranspiration (the path by which evaporation of the canopy storage restores the
  free capacity) and the combination with snow are not included. Configuration f has no evapotranspiration, so the free
  capacity of the canopy does not recover.
- The save-and-restore round trip of the initial loss (`intercept_initloss.dat`) is not checked here.

## How to run

```
make
./Run.sh            # serial (6 runs, about 1 minute or less)
./Run_MPI.sh 2      # MPI (N ranks; default 2)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English: python3 Fig.py en, into en/figs/)
```

There is no comparison with a reference. `Run.sh` judges pass or fail by items 1 to 4. `Run_MPI.sh` runs the same 3 pairs
with N ranks, applies the same judgement and also compares with the serial save left by `Run.sh` (`save_<config>_serial/`;
in the default build a difference fails the run; in a `make OPT=fast` build it only warns, since optimization can cause
it; developer.md §172.2). `Run_MPI.sh` overwrites
`save_<config>/` and `result_<config>/`. Fig.py reads `Screen.log` and the results of `Run.sh`.
The nightly CI (rest-serial in `nightly.yml`) runs `Run.sh` (not `Run_MPI.sh`).

| File | Contents |
|---|---|
| `param_e.txt`, `param_f.txt`, `param_g.txt` | Minimal inputs (defaults omitted) |
| `param_ex.txt`, `param_fx.txt`, `param_gx.txt` | Controls with the defaults written out |
| `data_icevap/z.txt` | Topography (uniform slope of 0.1) |
| `Run.sh`, `Run_MPI.sh` | Runs the 6 cases and judges (items 1 to 4) |
| `Check_icevap.py` | Comparison with the theory (items 3 and 4) |
| `Fig.py` | Figures 1 and 2 |
| `Screen.log` | Screen record of the 6 runs (item 2 counts "(default)" in it) |
| `result_<config>/`, `result_<config>x/` | Log.txt and maps such as H (0 s, 900 s); evap.csv too for configuration g |
| `save_<config>/`, `save_<config>x/` | Saved state at 900 s (compared in item 1). `save_<config>_serial/` is the copy compared by `Run_MPI.sh` |

## Related documents

- [Rainfall and meteorology](../../../docs/en/users_guide/forcing.md#rainfall-interception-list_intercept) — settings and minimal input for interception and evapotranspiration
- [Rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md#5-parameters-and-the-basis-of-their-defaults) — equations of interception (§1) and basis of the defaults (§5)
- developer.md §27 (evapotranspiration), §62 (policy on defaults), §64.1 (mechanism), §66 (basis of the defaults and this check) (in Japanese)
- Checks of the same type: [test/gwdefault](../../gwdefault/en/README.md), [test/lava](../../lava/en/README.md) configuration 3
- Tutorial on using interception: Step 4 (rainfall interception and subsurface infiltration) of [tutorials/chichibu](../../../tutorials/chichibu/en/README.md#step-4-rainfall-interception-and-subsurface-infiltration)

## References

[^crockford00]: Crockford, R. H. and Richardson, D. P. (2000): Partitioning of rainfall into throughfall, stemflow and interception: effect of forest type, ground cover and climate. *Hydrol. Process.*, 14, 2903–2920.
[^rossman15]: Rossman, L. A. (2015): Storm Water Management Model User's Manual Version 5.1. US EPA, EPA/600/R-14/413b. (customary depression storage)
[^allen98]: Allen, R. G., Pereira, L. S., Raes, D. and Smith, M. (1998): Crop Evapotranspiration: Guidelines for Computing Crop Water Requirements. *FAO Irrigation and Drainage Paper*, 56.
