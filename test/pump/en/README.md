# test/pump — Mass budget of the well-pumping sink (f_gwpump)

> English mirror of test/pump/README.md. The Japanese file is the master copy.

[日本語](../README.md)

With [well pumping / groundwater abstraction](../../../docs/en/users_guide/gwflow.md#well-pumping--groundwater-abstraction-f_gwpump1-list_gwflow_pump)
(`f_gwpump = 1`, `&list_gwflow_pump`), two wells pump from the subsurface storage of a flat closed domain. This
analytical test checks that the total water decreases linearly as the analytical value $`h_0 - Q\,t/A`$, that the
distribution of the subsurface storage fits the withdrawal of each well, and that the demand and the actual withdrawal
of each well agree. The formulas are in
[groundwater models explained](../../../docs/en/users_guide/gwflow_models.md#7-well-pumping-f_gwpump--1) §7.

The total water matches the analytical value at every row of Log.txt to a relative $`4.5 \times 10^{-13}`$ (the last
printed digit), and the surface water matches the infiltration solution exactly. The subsurface storage at 3600 s
matches the analytical value to the 4 printed decimals (only the centre cell is lower, by 0.018 m for well 2), and the
demand and the actual withdrawal agree for both wells at 36 m³ and 0.072 m³. Log.txt must match the reference bit for
bit; `Check_pump.py` judges the comparison with the analytical values.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, cross-section and water path of the flat closed domain](figs/setup.webp)

**Figure 1** Setup. (a) Plan. A flat closed domain of 21 × 21 cells; well 1 shares its rate equally among all 441 cells
(dots), and well 2 pumps from the centre cell (11, 11) (square). (b) Cross-section (row 11). At first there is 0.05 m of
water on the surface and the subsurface is empty. The water enters the soil at a constant infiltration capacity, and
the wells pump from the soil storage (the surface water layer is drawn exaggerated). (c) Water path. The domain is
closed, and only the wells take water out.

| Item | Value |
|---|---|
| Domain | 42 m × 42 m, 21 × 21 cells (Δx = Δy = 2 m, area A = 1764 m²). Flat ground (z = 0), walls on all four sides |
| Soil | 1 m thick, specific yield 0.2 (capacity 0.2 m) |
| Infiltration | Green-Ampt, `gw_ksv_mmh = 360` (1e-4 m/s), `gw_psif = 0` (degenerates to a constant infiltration capacity). No lateral flow |
| Initial state | Surface water $`h_0`$ = 0.05 m, subsurface storage 0 |
| Well 1 | Shared equally among all 441 cells (`data_pump/wells.txt`), constant 0.01 m³/s (`gwp_q0`) |
| Well 2 | Centre cell (11, 11), constant 2e-5 m³/s given as a one-point time series (`gwp_val`) |
| Time | dt = 0.5 s, 3600 s |
| Output | Log.txt every 300 s (the S columns at full precision; `f_disp_debug = 1`), subsurface storage Hg (text, 4 decimals) every 1800 s (`f_out_hg = 1`), a summary of the demand and actual withdrawal of each well on the screen at the end |

## Theory

**Infiltration.** Green-Ampt with `gw_psif = 0` has a constant infiltration capacity $`K_s`$, and the soil capacity
(0.2 m) exceeds the initial water (0.05 m), so it never caps. The surface water decreases linearly and is gone at
$`t_d = h_0/K_s`$ = 500 s.

```math
S_{\mathrm{surf}}(t) = \max\left( h_0 - K_s\,t,\ 0 \right)
```

**Pumping.** The demand $`Q_n`$ of well $`n`$ is shared equally among the $`N_n`$ cells of its cell set and capped by the
storage of each cell ([explained](../../../docs/en/users_guide/gwflow_models.md#7-well-pumping-f_gwpump--1) §7). The
computation order is infiltration → withdrawal, and every cell holds infiltrated water from the first step, so the cap
never acts. The domain is closed, so the total water decreases linearly by the total pumping rate
$`Q = Q_1 + Q_2`$ = 0.01002 m³/s.

```math
\Delta h_g = -\min\!\left( \frac{Q_n\,\Delta t}{N_n\,\Delta x\,\Delta y},\ h_g \right),
\qquad
S_{\mathrm{total}}(t) = h_0 - \frac{(Q_1 + Q_2)\,t}{A}
```

**Distribution of the subsurface storage.** Well 1 is shared equally among all cells ($`N_1\,\Delta x^2 = A`$), so after
the surface dries every cell holds $`h_0 - Q_1 t/A`$. Without lateral flow, only the centre cell is lower, by
$`Q_2 t/\Delta x^2`$ for well 2. The actual withdrawal of each well equals its demand $`Q_n t`$.

```math
h_g(t) = h_0 - \frac{Q_1\,t}{A}\ \ (\text{off the centre}),
\qquad
h_g(t) = h_0 - \frac{Q_1\,t}{A} - \frac{Q_2\,t}{\Delta x^2}\ \ (\text{centre})
\qquad (t \ge t_d)
```

At 3600 s these are 0.029592 m off the centre and 0.011592 m at the centre; the total water is 0.029551020408163 m, and
the actual withdrawal is 36 m³ for well 1 and 0.072 m³ for well 2.

| Symbol | Meaning | Unit |
|---|---|---|
| $`h_0`$ | Initial surface water depth (0.05 m) | m |
| $`K_s`$ | Infiltration capacity (1e-4 m/s) | m/s |
| $`Q_1`$, $`Q_2`$ | Pumping rates of wells 1 and 2 (0.01 and 2e-5 m³/s) | m³/s |
| $`N_n`$ | Number of cells of well $`n`$ (441 for well 1, 1 for well 2) | — |
| $`A`$, $`\Delta x`$ | Domain area (1764 m²), grid spacing (2 m) | m², m |
| $`h_g`$ | Subsurface storage (column-equivalent depth; the Hg map) | m |
| $`S_{\mathrm{surf}}`$, $`S_{\mathrm{total}}`$ | Domain means of the surface water and the total water (columns 3 and 5 of Log.txt) | m |
| $`t_d`$ | Time when the surface dries (500 s) | s |

## Pass criteria

**Regression.** Compare `result/Log.txt` with `reference/` by Compare_ref.sh; every number must match with ULP = 0
(identical to the last printed digit). All columns are compared, including column 6 (Runge).

The criteria of `Check_pump.py` are as follows. It also checks that Log.txt reaches 3600 s.

**1. Total water** (every row of Log.txt).

```math
\max_{t} \frac{\bigl| S_{\mathrm{total}}(t) - (h_0 - (Q_1 + Q_2)\,t/A) \bigr|}{h_0 - (Q_1 + Q_2)\,t/A} < 10^{-9}
```

**2. Surface water** (every row of Log.txt).

```math
\max_{t} \bigl| S_{\mathrm{surf}}(t) - \max(h_0 - K_s\,t,\ 0) \bigr| < 10^{-12}\ \mathrm{m}
```

**3. Subsurface storage off the centre** (`Hg0002.txt` at 3600 s, every cell of the 21 × 21). The tolerance is the
rounding of the 4 printed decimals (half a quantum, 5e-5 m) plus a margin of 1e-9 m.

```math
\max_{\text{off the centre}} \bigl| h_g - (h_0 - Q_1\,t/A) \bigr| \le 5 \times 10^{-5} + 10^{-9}\ \mathrm{m}
```

**4. Subsurface storage at the centre** (the centre cell of the same map).

```math
\bigl| h_g - (h_0 - Q_1\,t/A - Q_2\,t/\Delta x^2) \bigr| \le 5 \times 10^{-5} + 10^{-9}\ \mathrm{m}
```

**5, 6. Withdrawal of each well** (the summary lines `well n: demand … pumped …` on the screen; wells 1 and 2). The
demand $`D_n`$ and the actual withdrawal $`P_n`$ are compared.

```math
\frac{\bigl| D_n - Q_n\,t \bigr|}{Q_n\,t} \le 10^{-4},
\qquad
\frac{\bigl| P_n - D_n \bigr|}{D_n} \le 10^{-4}
```

## Results

![Results: storage time series, analytical values and criterion values](figs/storage.webp)

**Figure 2** Results. (a) Surface water, subsurface storage and total water of Log.txt (dots) and the analytical values
(lines). The surface dries at 500 s, after which the subsurface storage equals the total water. The total water
decreases with the slope $`-Q/A`$ from the start. (b) Criterion values and tolerances (log axis; items with the value 0
sit at the left edge).

![Results: subsurface storage at 3600 s and along row 11](figs/map.webp)

**Figure 3** Subsurface storage Hg. (a) Map at 3600 s. (b) Hg along row 11 at 1800 s and 3600 s (solid) and the
analytical values (dashed). Only the centre cell is lower, by 0.018 m for well 2.

| Criterion | Computed | Analytical | Value | Tolerance |
|---|---|---|---|---|
| Regression (Log.txt) | Identical | — | — | ULP = 0 |
| 1 Total water (3600 s) | 0.02955102040815 m | 0.029551020408163 m | 4.5e-13 (maximum over all rows) | < 1e-9 |
| 2 Surface water | 0.02 m at 300 s, 0 from 600 s on | $`\max(h_0 - K_s t, 0)`$ | 0 | < 1e-12 m |
| 3 Subsurface storage off the centre (3600 s) | 0.0296 m (all 440 cells) | 0.029592 m | 8.2e-6 m | 5e-5 m |
| 4 Subsurface storage at the centre (3600 s) | 0.0116 m | 0.011592 m | 8.2e-6 m | 5e-5 m |
| 5 Well 1 demand / pumped | 36.000 / 36.000 m³ | 36 m³ | 0 | 1e-4 |
| 6 Well 2 demand / pumped | 0.072000 / 0.072000 m³ | 0.072 m³ | 2e-16 | 1e-4 |

- Every criterion passes. The deviation of the total water is $`1.3 \times 10^{-14}`$ m at the last row, the last of the
  14 printed decimals of Log.txt. The surface water equals the analytical value at every row.
- The storage map is written with 4 decimals, so criteria 3 and 4 check only to the printed rounding (the value
  8.2e-6 m is the difference from rounding the analytical 0.029592 m and 0.011592 m to 4 decimals). The total storage
  is checked to a relative 1e-13 by criterion 1.
- The per-well values compare the 5 significant digits printed on the screen. The 2e-16 of well 2 is the floating-point
  rounding of $`Q_2 t`$.
- Every cell keeps some storage (the minimum is 0.0116 m at the centre at 3600 s); this case has no moment where the
  storage caps the withdrawal.

## Limitations

- The cap (supply limitation of a dried-up well) is not exercised. developer.md §16.3 has an example where a demand of
  1 m³/s is capped at the whole initial storage of 88.2 m³ without negative storage (not run by Run.sh).
- Without lateral flow, the drawdown spreading around a well (the radius of influence) is not checked. The example
  [pumping_test](../../../examples/pumping_test/en/README.md) compares it with a theoretical solution and with pumping tests
  in the field. A well is a sink per cell and does not represent borehole hydraulics such as the well radius, skin or partial
  penetration ([groundwater chapter](../../../docs/en/users_guide/gwflow.md#well-pumping--groundwater-abstraction-f_gwpump1-list_gwflow_pump)).
- The rates are constant (the time series has one point); the interpolation of a time-varying series, the time-series
  file (`fn_gwp_val`) and pumping from layer 2 (`gwp_layer = 2`) are not exercised.
- Combined use with the two-layer freshwater–saltwater model (pumping freshwater first) is checked by
  [test/saltledger](../../saltledger/en/README.md), and the removal of water-quality substance (`out_intake_g`) by
  [test/wqstruct](../../wqstruct/en/README.md); both include well pumping. developer.md §16.3 has an example where a row
  of coastal wells draws saltwater in from the sea (a computation derived from test/salt; not run by Run.sh).

## How to run

```bash
make
./Run.sh          # about 1 second on 1 thread
./Run_MPI.sh 2    # 2 ranks (ULP = 0 against the serial reference), then Check_pump.py
python3 Fig.py    # figures (figs/). python3 Fig.py en draws the English figures (en/figs/)
```

`Run.sh` compares Log.txt with the reference (regression) and then compares with the analytical values by
`Check_pump.py`. It stops at the first failure. CI runs the serial (`Run.sh`) and np = 2 (`Run_MPI.sh 2`) on every push,
and np = 1, 2, 4 and a `-fcheck=all` build (bit identity between serial and np = 2) every night.

| File | Contents |
|---|---|
| `Run.sh` | Regression (Log.txt, ULP = 0, all columns) and `Check_pump.py` |
| `Run_MPI.sh` | Runs with MPI and compares with the serial reference (ULP = 0), then `Check_pump.py` |
| `Check_pump.py` | Criteria 1–6 (reads Log.txt, `Hg0002.txt` and the screen output `Screen.log`) |
| `Fig.py` | Figures 1–3 (reads the result files and computes the analytical and criterion values with the same formulas as `Check_pump.py`; the per-well values come from `Screen.log`) |
| `param.txt` | Settings |
| `data_pump/wells.txt` | Cell list of well 1 (all 441 cells) |
| `reference/` | Log.txt (the regression reference) |

## Related documents

- [Groundwater chapter: well pumping / groundwater abstraction](../../../docs/en/users_guide/gwflow.md#well-pumping--groundwater-abstraction-f_gwpump1-list_gwflow_pump),
  [Green-Ampt](../../../docs/en/users_guide/gwflow.md#green-ampt-f_gwvertical2-list_gwflow_greenampt)
- [Groundwater models explained](../../../docs/en/users_guide/gwflow_models.md#7-well-pumping-f_gwpump--1) §7 (the
  well-pumping formula)
- developer.md §16.3 (design and verification of the well-pumping sink)
- [test/saltledger](../../saltledger/en/README.md) (two-layer freshwater–saltwater model and well pumping),
  [test/wqstruct](../../wqstruct/en/README.md) (water quality and well pumping)
