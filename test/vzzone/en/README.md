# test/vzzone — VZ zones, shared columns, outlets, rainfall handling, restart and baseflow

> English mirror of test/vzzone/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test checks the zones of vertical unsaturated flow (VZ) runoff (groups of cells that read the same column), shared
columns and outlets (distribution to receiving cells and outflow out of the system) on a small domain of 7 × 8 cells. The
depths of the receiving cells, the total surface water and S_total of the Log are compared with values built from the zone
transfers and the rain; a shared column is compared with a duplicated one, and the area average of a rainfall map, save and
restart, and zone baseflow are compared with their analytical values or with control runs. The method is described in the
chapter [Vertical unsaturated flow (VZ) runoff](../../../docs/en/users_guide/vz.md).

The depths of the receiving cells follow the distribution ratios within the rounding of the printed probe digits (1e-5 m), the
total surface water agrees to a relative 3.8e-14 and the S_total ledger to 2.2e-11 m. The shared and duplicated columns, and the
restarted and continuous runs, agree in all digits, and the cumulative baseflow agrees with the exact integral of the piecewise
linear series to a relative 2.0e-14.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: zones, receiving cells and outlets, the Kosugi model of the 2 columns, rainfall, rainfall map, baseflow](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The VZ cells of columns 1–5 are split into 3 zones (colours), and rows 1, 3 and 5 of column 7 are
the receiving cells O_a, O_b and O_c. The receiving cells are surrounded by outside cells (grey), so their surface water does not
move. The arrows show where the zone drainage goes and the distribution ratios: zone 1 sends 0.6 to O_a and 0.4 to O_b, zone 2
sends 1.0 to O_a (the same receiving cell as zone 1), and zone 3 sends its drainage out of the system. O_c receives only rain
(control). (b) Hydraulic conductivity of the Kosugi model for the 2 columns. The dots are the uniform initial $`\psi_0`$
($`K(\psi_0) = q_0`$). (c) Rainfall, uniform over all cells. (d) Rainfall map of configuration avg (`prmap.txt`, in mm/day;
24 mm/day corresponds to a multiplier of 1 on the time series). It varies from row to row within a zone, but every zone mean and
every column mean is 24 mm/day. (e) Zone baseflow of configuration bflow. The dots are the given points of the series, and the
end values are held outside their range.

| Item | Value |
|---|---|
| Domain | 70 m × 80 m (7 × 8 cells, Δx = Δy = 10 m). 43 cells inside the domain (40 VZ + 3 receiving). Ground level 0, roughness 0.05 |
| Zones | rows 1–3 of columns 1–5 are zone 1, rows 4–5 zone 2 and rows 6–8 zone 3 (1500, 1000 and 1500 m²) |
| Soil depth | zone 1: 0.3–2.0 m (mean 1.007 m), zone 2: 1.0 m, zone 3: 0.4–2.2 m (mean 1.300 m) (`data_vzzone/sd.txt`) |
| Column 1 | shared by zones 1 and 3. $`K_s`$ = 100 mm/h, θs = 0.5, θr = 0.1, ψm = −0.5 m, σ = 1.5, $`q_0`$ = 1 mm/h ($`\psi_0`$ = −0.324 m) |
| Column 2 | read by zone 2. $`K_s`$ = 50 mm/h, θs = 0.45, θr = 0.05, ψm = −0.3 m, σ = 1.0, $`q_0`$ = 0.5 mm/h ($`\psi_0`$ = −0.352 m) |
| Column depth | 3 m for both, 2.5 cm layers (120 layers), free drainage at the bottom. The Kosugi parameters are example values for the test |
| Outlets | zone 1: O_a 0.6, O_b 0.4; zone 2: O_a 1.0 (`vz_out_kind = 1`). Zone 3: out of the system (`vz_out_kind = 2`) |
| Initial state | no surface water |
| Rainfall | the same as test/vzcol: 1 mm/h for 0–60 min, 50 mm/h for 61–180 min and 0 from 181 min, uniform over all cells. Total 101.0 mm |
| Time | dt = 5 s, column synchronisation dt_vz = 60 s, 12 h |
| Output | zone CSV (`vz_zone.csv`), column CSV (`vz_column.csv`, depths 0.5 and 1.0 m) and receiving-cell probes every 10 min; Log every 30 min |

There are 8 configurations. For all but the base run, only the differences from the base run are listed.

| Configuration | Difference from the base run | Items |
|---|---|---|
| base (`param.txt`) | — | 1, 2 |
| dup (`param_dup.txt`) | zone 3 reads a duplicate of column 1 (column 3, with the same values as column 1) | 3 |
| avg (`param_avg.txt`) | rainfall given as a map (`prtype = 2`; `prmap.txt` × the multiplier series) and `f_vz_rain = 1` (area average over the cells that read a column) | 4 |
| strictfail (`param_strictfail.txt`) | the rain of avg with `f_vz_rain = 0` (strict mode) | 5 (must stop) |
| save, restart (`param_save.txt`, `param_restart.txt`) | the state is saved at 6 h (a synchronisation time), then restarted and run to 12 h | 6 |
| bflow (`param_bflow.txt`) | zone 1 has a namelist baseflow (0 up to 30.5 min, a step from 2 to 4 mm/h at 90 min, 1 mm/h at 300.25 min, held afterwards); zone 3 has the baseflow of `data_vzzone/base3.txt` (0.5 mm/h up to 10 min, 1.5 mm/h at 360 min, held afterwards); zone 2 has none | 7, 2 |
| save and restart of bflow | `Run.sh` rewrites tt, dir_result, f_state_save and f_state_restore of `param_bflow.txt` with sed | 6 |
| reversed bflow | the time of the 4th point of zone 1 is set to 20 min (a series whose times decrease) | 8 (must stop) |

## Theory

**Transfer to the receiving cells.** The drainage $`V_{D,z}`$ of zone z is the cumulative flux of the column read at the soil
depth of each cell and summed with the cell areas as weights (the read-out formulas are in the theory of
[test/vzcol](../../vzcol/en/README.md)). The zone drainage is passed to the outlets at every synchronisation interval (dt_vz).
A zone with `vz_out_kind = 1` adds it to the depth of receiving cell c with the distribution ratio $`w_{z,c}`$ (summing to 1),
and a zone with `vz_out_kind = 2` sends it out of the system. The travel delay to the outlet is not solved (an instantaneous
direct drainage). The receiving cells of this test are surrounded by outside cells and their surface water does not move, so
their depth is exactly the rain plus the transfers. $`V_{\mathrm{sf},z}`$ is the cumulative volume passed from zone z to surface
cells.

```math
h_c(t) = R(t) + \frac{1}{A}\sum_{z} w_{z,c}\,V_{\mathrm{sf},z}(t)
\quad\Longrightarrow\quad
h_{O_a} = R + \frac{0.6\,V_{\mathrm{sf},1} + V_{\mathrm{sf},2}}{A}, \qquad h_{O_b} = R + \frac{0.4\,V_{\mathrm{sf},1}}{A}, \qquad h_{O_c} = R
```

**Total surface water.** The rain that falls on VZ cells is collected by the column within the same step, so only the water of
the receiving cells stays on the surface. Even though two zones pass water to the same O_a, it is added only once. $`S_{\mathrm{surf}}`$
of the Log is the mean depth over the N = 43 cells inside the domain, so the following holds.

```math
S_{\mathrm{surf}}\,N A = 3\,R A + V_{\mathrm{sf},1} + V_{\mathrm{sf},2}
```

**Ledger.** S_total of the Log includes the surface water and the VZ storage (the zone sums $`\sum_i A_i S_i`$ divided by the
number of cells, as a column equivalent). Rain enters every cell, and only the volume of zone 3 leaves the system. Baseflow is an
externally given volume: the part of zones that pass water to surface cells, $`V_{b,\mathrm{in}}`$, is an input to the system,
and the part of zones with outflow out of the system, $`V_{b,\mathrm{ext}}`$, goes from outside to outside and does not appear in
S_total (both are 0 in configurations without baseflow).

```math
S_{\mathrm{total}}(t) = S_{\mathrm{total}}(0) + R(t) + \frac{V_{b,\mathrm{in}}(t) - \left[V_{\mathrm{ext}}(t) - V_{b,\mathrm{ext}}(t)\right]}{N A}
```

**Shared column.** A reference column is "the solution per unit area that represents its zones", and differences in soil depth
are expressed by the depth at which the same solution is read. Column 1 of zones 1 and 3 is driven by the same rain, so solving a
duplicate of column 1 (column 3) separately should give the same solution. Sharing only reduces the computation and does not change
the results.

**Rainfall handling.** The top flux of a column is the ground rainfall of the cells that read it. Strict mode (`f_vz_rain = 0`,
the default) checks every time that the rain of those cells is the same and uses it, and stops if it differs. Area-average mode
(`f_vz_rain = 1`) uses the area average over all those cells. The total rain is conserved over the column, but this is an
approximation: the response to the mean rain does not in general equal the mean of the responses of the cells. The rain of avg is
the multiplier $`m_i`$ of cell i (the value in `prmap.txt` / 24) × the time series; with R the accumulation of the series, the
zone input and the ledger are as follows. $`\bar m_c`$ is the mean over the $`n_c`$ cells that read column c (30 cells of zones 1
and 3 for column 1, the 10 cells of zone 2 for column 2), and the multiplier of the receiving cells is 1.

```math
V_{\mathrm{in},z} = A_z\,\bar m_{c(z)}\,R, \qquad \bar m_c = \frac{1}{n_c}\sum_{i \in c} m_i, \qquad
S_{\mathrm{total}}(t) = S_{\mathrm{total}}(0) + \frac{R}{N}\Bigl(\sum_{i \in \mathrm{VZ}} m_i + 3\Bigr) - \frac{V_{\mathrm{ext}}}{N A}
```

**Save and restart.** At a synchronisation time (6 h) the column states, the cumulative zone volumes (including the baseflow) and
the surface water are saved, and the restarted run performs the same operations in the same order as the continuous run, so the
output after the restart should agree with the continuous run in all digits.

**Baseflow.** The baseflow $`b_z(t)`$ of zone z (mm/h per zone area) is piecewise linear between the given points, the end values
are held outside their range, and two points at the same time make a step. At every synchronisation interval the exact integral
over the interval × the zone area is added to the drainage and passed to the outlets. This brings in, as an external supply per
zone, the treatment of Tani[^tani2023], who added the baseflow separated from observations to the computed runoff rate. The VZ
storage, drainage and balance residual of the columns and zones do not change.

```math
V_{b,z}(t) = \frac{A_z}{3.6\times10^{6}}\int_0^{t} b_z(s)\,ds, \qquad
V_{\mathrm{sf},z} = V_{D,z} + V_{b,z}\ \ (z = 1, 2), \qquad V_{\mathrm{ext},3} = V_{D,3} + V_{b,3}
```

The Kosugi model (Figure 1 (b)) follows Kosugi[^kosugi1996]; it is checked together with the column solver in
[test/vzcol](../../vzcol/en/README.md).

| Symbol | Meaning | Unit |
|---|---|---|
| R | accumulated ground rainfall (accumulated with the rule that updates the rain table every 60 s; 0.1010 m at 12 h) | m |
| A, N | cell area (100) and number of cells inside the domain (43) | m², — |
| $`A_z`$ | area of zone z | m² |
| $`h_c`$ | depth of receiving cell c | m |
| $`w_{z,c}`$ | distribution ratio from zone z to receiving cell c | — |
| $`V_{D,z}`$, $`V_{\mathrm{in},z}`$ | cumulative drainage and top input of a zone (vdrain and vin of `vz_zone.csv`) | m³ |
| $`V_{\mathrm{sf},z}`$, $`V_{\mathrm{ext},z}`$ | cumulative transfer to surface cells and outflow out of the system (vsurface, vexternal) | m³ |
| $`V_{b,z}`$ | cumulative baseflow (vbase) | m³ |
| $`b_z`$ | zone baseflow | mm/h |
| $`S_{\mathrm{surf}}`$, $`S_{\mathrm{total}}`$ | surface water and total storage of the Log (mean depth over all cells) | m |
| $`m_i`$, $`\bar m_c`$ | rain multiplier of a cell in avg and its column mean | — |
| $`r_{\mathrm{mb}}`$ | budget of the nonlinear residual, vz_mb_rate (1e-11) | m/s |

## Pass criteria

`Run.sh` performs the following 8 items in order, and the test passes when all are met. $`t_k`$ are the record times of the CSV
files (every 600 s) and $`t_{\mathrm{end}}`$ = 43200 s is the last record.

**1. Agreement with the reference** (`../Scripts/Run_case.sh`, `Compare_ref.sh`). Each number in `Log.txt`, `vz_zone.csv` and
`vz_column.csv` of `result/` is compared with the number at the same position in the same file of `reference/`. All columns are
compared, including column 6 of `Log.txt` (Runge) and the budget residual `residual` of `vz_zone.csv`. $`a`$ is the
computed value, $`b`$ the reference value and $`\delta`$ the last printed digit of that number; with `ULP=0` and `RTOL=0`, every
number must agree in all digits. If `param.txt` differs from `reference/param.txt`, the comparison is reported as impossible and
stops.

```math
\mathrm{round}\!\left(\frac{|a - b|}{\delta}\right) \le 0
```

The contents of `vz_zone.csv` and `vz_column.csv` are also checked by items 2–7.

**2. Analytical properties of the base run** (`Check_vzzone.py base`; the same check is applied to the result of bflow). (a) At
the last record, the outflow out of the system of zones 1 and 2 and the transfer to the surface of zone 3 are exactly 0, and the
outflow out of the system of zone 3 is positive. The depths of the receiving cells (probes, printed with 5 decimals) agree with
$`h_c^{\mathrm{exp}}`$, the theory formula evaluated with $`V_{\mathrm{sf},z}`$ of the last record and $`R(t_{\mathrm{end}})`$.

```math
\left| h_c(t_{\mathrm{end}}) - h_c^{\mathrm{exp}} \right| < 1.5\times10^{-5}\ \mathrm{m} \qquad (c = O_a,\ O_b,\ O_c)
```

(b) The total surface water of the Log at the last record agrees with the rain on the receiving cells plus the transfers.

```math
\frac{\left| S_{\mathrm{surf}}\,N A - \left(3 R A + V_{\mathrm{sf},1} + V_{\mathrm{sf},2}\right) \right|}{3 R A + V_{\mathrm{sf},1} + V_{\mathrm{sf},2}} < 10^{-12}
```

(c) At the Log rows (every 30 min, except t = 0), S_total agrees with the value $`S_{\mathrm{total}}^{\mathrm{exp}}`$ of the
ledger formula.

```math
\max_k \left| S_{\mathrm{total}}(t_k) - S_{\mathrm{total}}^{\mathrm{exp}}(t_k) \right| < 10^{-12} + r_{\mathrm{mb}} \times 43200\ \mathrm{s}
```

(d) At all records and zones, the balance residual (residual of `vz_zone.csv`) stays within the budget.

```math
\max_{k,\,z} \frac{\left| \mathrm{res}_z(t_k) \right|}{r_{\mathrm{mb}}\,t_k\,A_z + 10^{-9}\,V_{\mathrm{in},z}(t_k)} \le 1
```

**3. Shared and duplicated columns** (dup, `Check_vzzone.py dup`). `vz_zone.csv` has the same number of rows, every field except
the column number (column 3) agrees as a string at all records, and `Log.txt` is byte-identical.

**4. Area-average mode** (avg, `Check_vzzone.py avg`). At the last record, the input of each zone and S_total agree with the
theory formulas.

```math
\frac{\left| V_{\mathrm{in},z} - A_z\,\bar m_{c(z)}\,R \right|}{A_z\,\bar m_{c(z)}\,R} < 10^{-12}, \qquad
\left| S_{\mathrm{total}}(t_{\mathrm{end}}) - S_{\mathrm{total}}(0) - \frac{R}{N}\Bigl(\sum_{i \in \mathrm{VZ}} m_i + 3\Bigr) + \frac{V_{\mathrm{ext},3}}{N A} \right| < 10^{-12} + r_{\mathrm{mb}} \times 43200\ \mathrm{s}
```

**5. Strict mode stops** (strictfail). `encflow` stops with a non-zero exit code, and the screen shows
`rainfall differs within column`.

**6. Save and restart** (`Check_vzzone.py restart`; base and bflow). Every row of `vz_zone.csv` and `vz_column.csv` of the
restarted run agrees as a string with the same number of last rows of the continuous run, and S_surf, S_grnd and S_total of the
rows of `Log.txt` after the restart time agree.

**7. Baseflow** (`Check_vzzone.py bflow`, compared with the result of the base run). (e) The vbase column exists only in
`vz_zone.csv` of bflow and is appended last. At all records and zones, the cumulative baseflow agrees with the exact integral of the
piecewise linear series $`V_{b,z}^{\mathrm{exact}}`$ computed with Python fractions (rows whose expected value is 0 compare
$`\lvert V_{b,z} \rvert`$ with the same threshold).

```math
\max_{k,\,z} \frac{\left| V_{b,z}(t_k) - V_{b,z}^{\mathrm{exact}}(t_k) \right|}{V_{b,z}^{\mathrm{exact}}(t_k)} < 10^{-12}
```

(f) The 9 columns of `vz_zone.csv` (time, zone, column, area, vin, vstore, vdrain, vcorr, residual) agree with the base run as
strings, and `vz_column.csv` is byte-identical. (g) At all records and zones, the outlet volume $`V_{\mathrm{out},z}`$ (vsurface for
zones 1 and 2, vexternal for zone 3) agrees with the drainage plus the baseflow, and the other column $`V_{\mathrm{other},z}`$ is 0.

```math
\max_{k,\,z} \max\!\left( \frac{\left| V_{\mathrm{out},z} - \left(V_{D,z} + V_{b,z}\right) \right|}{V_{D,z} + V_{b,z}},\ \left| V_{\mathrm{other},z} \right| \right) < 10^{-13}
```

**8. Baseflow with decreasing times stops** (reversed bflow). `encflow` stops with a non-zero exit code, and the screen shows
`baseflow times of zone 1 must not decrease`.

`Run_MPI.sh N` compares `Log.txt` and the two CSV files of the base run on N ranks (default 2; N ≤ 4 because there are 8 rows)
with the serial reference under the same conditions (ULP = 0), evaluates item 2, also compares the two CSV files byte for byte
with a 1-rank run of the same binary, and runs avg, strictfail (all ranks must stop together), save and restart, and bflow with
MPI to evaluate items 2 and 4–8 (dup is not run with MPI).

## Results

![Results: receiving-cell depths, zone drainage, cumulative baseflow, receiving-cell depth minus expected](figs/result.webp)

**Figure 2** (a) Depths of the receiving cells (base run). The white dots are the rain plus the transfers by the distribution
ratios (every 30 min). (b) Zone drainage rates (10-min differences of the cumulative drainage). The rain is 50 mm/h, off the axis.
(c) Cumulative baseflow of bflow divided by the zone area, and the exact integral. (d) Receiving-cell depth minus the expected
value (all records every 10 min; base and bflow). The grey band is the tolerance of item 2(a), which checks only the last record.

![Check values: values divided by the tolerances](figs/result_checks.webp)

**Figure 3** The values checked by `Check_vzzone.py` divided by their tolerances (log scale). The grey band is the pass range.
For the budget-ratio item (2(d)) the value itself is a ratio. The depth differences of the receiving cells (2(a)) are computed from
the result files with the same formula, because the check prints only the 5-decimal values. The identity items (1, 3, 6, 7(f)) and
the stop items (5, 8) are not shown.

| Item | Check value | Tolerance |
|---|---|---|
| 1. reference (Log.txt, 2 CSV files) | all numbers agree (identical) | ULP = 0 |
| 2(a) receiving-cell depths O_a, O_b, O_c | differences 1.9e-6, 3.2e-6, 4.7e-6 m (0.88957, 0.49113, 0.10102 m) | 1.5e-5 m |
| 2(b) total surface water | relative 3.8e-14 (148.171 m³) | 1e-12 |
| 2(c) S_total ledger | 2.19e-11 m | 4.3e-7 m |
| 2(d) zone balance residual | budget ratio 3.12e-4 | 1 |
| 3. dup | zone responses and `Log.txt` agree | identical |
| 4. avg inputs (zones 1, 2, 3), S_total | relative 2.9e-14, 2.7e-14, 2.9e-14; 1.24e-11 m | 1e-12, 4.3e-7 m |
| 5. strictfail | stops with the reason | stop |
| 6. save and restart (base, bflow) | 108 rows of `vz_zone.csv`, 72 rows of `vz_column.csv` and 12 rows of `Log.txt` agree | identical |
| 7(e) cumulative baseflow | relative 2.0e-14 (216 rows) | 1e-12 |
| 7(f) 9 VZ-side columns, `vz_column.csv` | identical | identical |
| 7(g) outlet = drainage + baseflow | relative 4.1e-15 | 1e-13 |
| 2(a)–(d) of bflow | differences 6.6e-7, 4.3e-6, 4.7e-6 m (1.04030, 0.59161, 0.10102 m); relative 8.5e-14 (173.293 m³); 2.19e-11 m; budget ratio 3.12e-4 | as in 2 |
| 8. baseflow with decreasing times | stops with the reason | stop |

- By 12 h, zone 1 has drained 65.0 mm and zone 3 49.2 mm (the rain is 101.0 mm). Zone 3 drains less although it reads the same
  column 1, because its soil is deeper (mean 1.30 m against 1.01 m). Both peak in the 10 minutes from 3.0 to 3.17 h, just after the
  rain stops, at 13.8 mm/h and 10.4 mm/h (Figure 2 (b)).
- The drainage of zone 2, which reads column 2 (soil depth 1.0 m, $`K_s`$ = 50 mm/h), rises after 7 h, peaks at 4.97 mm/h around
  11.3 h and is still 4.91 mm/h at 12 h. It has drained 20.3 mm by 12 h, and most of the rain is still in the column.
- At 12 h the receiving-cell depths are 0.890 m at O_a, 0.491 m at O_b and 0.101 m at O_c (rain only). Over all 72 records every
  10 min, the difference from the expected value is at most 4.9e-6 m, within the rounding of the printed probe values (5e-6 m)
  (Figure 2 (d)). Only the last record is checked. The distribution ratios of O_a and O_b (0.6 and 0.4) are confirmed at this
  resolution of 1e-5 m (relative 1e-5 of the depth).
- The ledger difference of S_total, 2.2e-11 m, is the size of the zone balance residuals (their sum at 12 h, −5.4e-8 m³, divided by
  the total area is −1.2e-11 m).
- The cumulative baseflow of bflow at 12 h is 16.75 mm in zone 1 and 14.92 mm in zone 3 (the exact integrals are 1004.875 and
  895 mm/h·min). The baseflow of zone 1 raises the depths of O_a and O_b by 0.151 m and 0.100 m, and that of zone 3 only increases
  the outflow out of the system (Figure 2 (c)).
- In the rainfall map of item 4, every zone mean and every column mean is 24 mm/day (multiplier 1), so the zone inputs equal those
  of uniform rain. Using zone means or the value of a single cell instead of the area average would not be distinguished by this
  check. Strict-mode stopping (item 5) only confirms that a difference of rain within a column is detected.

## Limitations

- The column solver (the Richards equation, the Kosugi model, steady solutions, time convergence) is checked in
  [test/vzcol](../../vzcol/en/README.md). This test looks only at zones, outlets, the ledger and the switching of configurations.
- The receiving cells are surrounded by outside cells, so surface flow beyond the outlets (propagation into channels) is not part
  of this test. The model does not solve the travel delay from a zone to its outlet (instantaneous direct drainage).
- The receiving-cell depths are compared only with a tolerance of 1.5e-5 m, because of the printed probe digits. The total surface
  water (item 2(b)) is compared to a relative 1e-12, but it does not see how the water is split between O_a and O_b.
- As the last item of the results says, the check of area-average mode does not distinguish the column mean from zone means or
  from uniform rain. It also does not compare the mean of the cell responses with the response to the mean rain (the size of the
  area-average approximation).
- Save and restart is checked only once, at a synchronisation time (6 h).
- The regression compares `Log.txt`, `vz_zone.csv` and `vz_column.csv`. The contents of the CSV files are also checked by the
  analytical items (2–7) and by the byte comparison with 1 rank in `Run_MPI.sh`. The reference holds values computed with
  glibc 2.39 (Ubuntu 24.04). With glibc 2.43 (Ubuntu 26.04), where the last bit of the `erfc` of the columns differs, 4 values
  of `Log.txt` differ by 1 quantum (relative 3.6e-13 or less) and the values of the CSV files by relative 7.5e-14 or less (the
  budget residual `residual`, which is close to 0, by 2.1e-12 m³ or less in absolute terms, changing sign at 4 places), and
  the comparison of `Run.sh` FAILs. With `FILES=Log.txt ULP=1 ./Run.sh`, which limits the comparison to `Log.txt` and allows
  1 quantum, the comparison and all checks pass (the CSV files do not pass even with tolerances; limitations of
  [test/vzcol](../../vzcol/en/README.md)).
- The check tolerances assume double precision. In a single-precision build, the rounding of input values and the printed digits
  of the Log make the checks fail (this is not a defect of the model; developer.md §87.3).

## How to run

```
make
./Run.sh            # serial (10 runs and the checks in under 10 s). Compares Log.txt and the 2 CSV files with the reference (ULP = 0) and evaluates items 2–8
./Run_MPI.sh 2      # MPI (N ranks; N ≤ 4 because there are 8 rows)
python3 Fig.py      # draws Figures 1–3 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

The reference is remade with `./Run.sh -u` only after a person has checked the results (absolute rule 1 of CLAUDE.md). The CI on
every push (`ci.yml`) runs it serially and with MPI on 2 ranks, and the nightly CI (`nightly.yml`) runs it serially, with MPI on 1,
2 and 4 ranks and in a `-fcheck=all` build.

| File | Contents |
|---|---|
| `param.txt` | parameters of the base run (items 1, 2) |
| `param_dup.txt`, `param_avg.txt`, `param_strictfail.txt`, `param_save.txt`, `param_restart.txt`, `param_bflow.txt` | parameters of each configuration |
| `data_vzzone/` | domain (`mask.txt`), zone numbers (`zone.txt`), soil depth (`sd.txt`), rainfall map (`prmap.txt`) and the baseflow of zone 3 (`base3.txt`) |
| `Run.sh`, `Run_MPI.sh` | running, comparison with the reference (item 1) and items 2–8 |
| `Check_vzzone.py` | items 2, 3, 4, 6 and 7 (standard library only) |
| `reference/` | `Log.txt`, `vz_zone.csv`, `vz_column.csv` and `param.txt` to compare with, and the build record (`env/`) |
| `Fig.py` | Figures 1–3 (Figure 3 runs the functions of `Check_vzzone.py` to collect the values) |
| `result/`, `result_<configuration>/` | results (`Log.txt`, `vz_zone.csv`, `vz_column.csv` and the receiving-cell probes `probes/`) |
| `Screen_<configuration>.log` | screen output of each configuration (read by items 5 and 8) |

## Related documents

- [Vertical unsaturated flow (VZ) runoff](../../../docs/en/users_guide/vz.md) — zones, outlets, rainfall handling, baseflow, the ledger and the output
- developer.md §87.2 (implementation), §87.3 (verification), §87.9 (zone baseflow), §172.8 (the comparison range of the reference)
- [test/vzcol](../../vzcol/en/README.md) — gravity drainage, conservation, the Kosugi model and steady solutions in one column
- [examples/vz_tani2023](../../../examples/vz_tani2023/en/README.md) — reproduction of the cases of Tani (2023) (uses shared columns and baseflow)

## References

[^tani2023]: Tani, M. (2023): Reevaluating the runoff mechanisms of small mountainous catchments by applying a new storm-runoff model based on the vertical unsaturated flow (in Japanese with English abstract). *Journal of Japan Society of Hydrology and Water Resources*, 36(1), 20–51. doi:10.3178/jjshwr.36.1741 (the VZ runoff model; the baseflow separated from observations is added to the computed runoff rate for comparison)
[^kosugi1996]: Kosugi, K. (1996): Lognormal distribution model for unsaturated soil hydraulic properties. *Water Resources Research*, 32(9), 2697–2703. doi:10.1029/96WR01776 (equations (7), (14) and (20))
