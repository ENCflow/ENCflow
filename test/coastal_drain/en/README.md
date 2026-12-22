# test/coastal_drain — a polder below sea level: negative invert, sea outfall and a pump drawing from the conduit

> English mirror of test/coastal_drain/README.md. The Japanese file is the master copy.

[日本語](../README.md)

With a polder at ground level 0.2 m and a sea at a constant tide level of 0.5 m (a zone below sea level), this
regression test uses three features of the conduit continuum layer ([Groundwater](../../../docs/en/users_guide/gwflow.md))
at the same time: a negative invert elevation (`fn_gwc_bot`), an outfall into a sea cell (`fn_gwc_outfall`) and a pump
station drawing directly from the conduit (`f_pump_src = 1`) (developer.md §46.5 (7)(8)). Pass or fail is decided by
the agreement of `Log.txt` with the reference (ULP = 0), by the analytical equilibrium of the conduit and by the
stop at start-up when an outfall is placed on a sea cell.

Since there is no levee, the sea enters the polder, the land water level settles to the tide level of 0.5 m, and the
conduit head also settles to the tide. This final state is determined analytically, and the storage hgc of the 25
conduit cells agrees with the analytical equilibrium of 0.126 m to the four printed digits (criterion 2). A seiche with
a period of 10 minutes remains in the land water level after 2 hours (it is not used in the criteria).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, section along the conduit row, conduit head and storage, pump rule](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The four east columns of a 300 m × 150 m polder are the sea, and walls surround all four
sides. A trunk conduit runs along row j = 8 and discharges into the sea through the outfall at its east end. The pump
draws from the conduit at (20, 8) and releases to the west lowland at (4, 4) (circulation inside the domain). P1–P3 are
probes. (b) Section along the conduit row (t = 0). The conduit lies 2 m below the ground and is empty at the start. A
sea cell has a water surface at the tide level of 0.5 m on top of an apparent water column of `hsea0 = 2.5` m. (c)
Relation between the conduit head H and the storage hgc. Beyond full, the head rises steeply through the pseudo slot,
and the point where the head equals the tide level is the equilibrium. (d) The polyline of the pump rule.

| Item | Value |
|---|---|
| Domain and grid | 300 m × 150 m, 30 × 15 cells (Δx = Δy = 10 m) |
| Terrain and roughness | uniform polder ground z = 0.2 m, Manning n = 0.03 |
| Sea | the four east columns (i ≥ 27, 60 cells; `sw.txt`). Constant tide level 0.5 m (`titype = 2`), `hsea0 = 2.5` m. The sea bed of −2 m in `z.txt` is a record of the data; the sea cells are placed at tide − `hsea0` = −2.0 m |
| Boundaries and initial | walls on all four sides. Initial land depth 0.05 m |
| Conduit | i = 2–26 on j = 8 (25 cells). Capacity c = 0.1 m, invert $`z_b = -1.8`$ m, $`s_y = 0.1`$ (pipe height 1 m), pseudo slot $`s_{slot} = 0.02`$, conductance density 0.05 m²/s (`f_gwc_fluxlaw = 2`), inlets 0.01 per m², empty at the start |
| Outfall | east end of the conduit (26, 8). $`C_d A = 0.15`$ m², discharging into the sea cell (27, 8) |
| Pump | draws from the conduit at (20, 8) and releases to (4, 4). Reference = hgc of the intake cell. Off at hgc ≤ 0.04 m, 0.05 m³/s at 0.05 m or above, linear in between |
| Time | Δt = 0.25 s, 2 hours. `Log.txt` every 5 min, maps of H, E and hgc every 30 min, probes and the pump ledger every 1 min |
| Probes | P1 outfall cell (26, 8), P2 pump intake cell (20, 8), P3 pump outlet (4, 4) |

| Configuration | File | Difference | Criterion |
|---|---|---|---|
| base | `param.txt` | the table above | criteria 1 and 2 |
| stiff variant | `param_stiff.txt` | $`s_{slot} = 0.002`$ (lateral flow in 2 subcycles), output in `result_stiff/` | `Run_stiff.sh` applies criterion 2 only (no reference) |
| stopping setting | `param_stop_sea.txt` | the outfall wrongly placed on the sea cell (27, 8) one column east (`data_cd/outfall_sea.txt`) | stops at start-up (criterion 3) |

## Theory

**Conduit head.** The conduit continuum layer determines the head $`H`$ from the storage $`h_{gc}`$ of each cell (a
water column in m) by a polyline. The pressurised flow beyond full ($`h_{gc} > c`$) is represented by a pseudo slot,
a continuum version of the Preissmann slot[^cunge64].

```math
H = z_b + \frac{h_{gc}}{s_y}\ (h_{gc} \le c),
\qquad
H = z_b + \frac{c}{s_y} + \frac{h_{gc} - c}{s_{slot}}\ (h_{gc} > c)
```

In this case the crown head is $`z_b + c/s_y = -0.8`$ m.

**Equilibrium.** Since there is no levee, sea water enters the polder and the land water level settles to the tide
level $`\eta`$ (land depth 0.3 m). The conduit is connected to the surface through the inlets and takes in water until
its head equals the surface water level. Putting $`H = \eta`$ into the polyline gives the equilibrium storage.

```math
h_{gc}^{\ast} = c + \left(\eta - z_b - \frac{c}{s_y}\right) s_{slot}
= 0.1 + (0.5 - (-0.8)) \times 0.02 = 0.126\ \mathrm{m}
```

For the stiff variant ($`s_{slot} = 0.002`$) it is 0.1026 m. The mean land depth `S_surf` is 0.3 m, and the land mean
of the conduit storage `S_grnd` is $`25 \times 0.126 / 390 = 0.00808`$ m (390 is the number of land cells, sea cells
excluded). Because the conduit head does not fall below the tide level, a gravity outfall alone cannot drain the
water of a conduit below sea level.

**Exchange with the surface.** The single-inlet formulas are multiplied by the inlet density $`N`$. $`h`$ is the
surface depth and $`\Delta H`$ the difference between the surface water level and the conduit head.

```math
q_{in} = N\,c_w\,h^{3/2}\ (\text{free surface}),
\qquad
q_{in} = N\,c_o\sqrt{2g\,\Delta H}\ (\text{full}),
\qquad
q_{out} = N\,c_o\sqrt{2g\,\Delta H}\ (\text{pressurised and } H > z + h)
```

Both inflow and spouting are capped at the amount that equalises the heads. $`c_w = 2.66`$ m^(3/2)/s and
$`c_o = 0.15`$ m² are empirical values ([Groundwater models](../../../docs/en/users_guide/gwflow_models.md) §6).

**Flow in the conduit.** The flux to the eight neighbouring cells has the turbulent form proportional to the square
root of the head difference (a continuum version of the conduit flow of MODFLOW-CFP[^shoemaker08]). $`f_e`$ is the
filling ratio, $`L_k`$ the width of the edge and $`\Delta s_k`$ the distance between the cell centres.

```math
q_k = C_k\,f_e\,\sqrt{\frac{\lvert H_c - H_n\rvert}{\Delta s_k}}\ \mathrm{sign}(H_c - H_n),
\qquad
C_k = \min(c_{nd,c},\,c_{nd,n})\,L_k
```

Below a head difference of `gwc_eps_h` = 0.05 m the law is linearised.

**Sea outfall.** An outfall next to a sea cell discharges by the orifice formula only while the conduit head is above
the tide level (a flap), and the water leaves the system. The discharge of one step is capped at the storage that
brings the conduit head down to the tide level.

```math
Q_{out} = C_d A\,\sqrt{2g\,(H - \eta)}\quad (H > \eta),
\qquad
Q_{out} = 0\quad (H \le \eta)
```

**Pump.** The discharge is a polyline of the reference (hgc of the intake cell), linear between the points and held
at the end values outside them. At every step it is capped at the water available on the intake side
([Hydraulics of structures and boundaries](../../../docs/en/users_guide/hydraulics.md) §3).

```math
Q_p(h_{gc}) = \begin{cases}
0 & (h_{gc} \le 0.04\ \mathrm{m}) \\
0.05\,\dfrac{h_{gc} - 0.04}{0.01} & (0.04 < h_{gc} < 0.05\ \mathrm{m}) \\
0.05\ \mathrm{m^3/s} & (h_{gc} \ge 0.05\ \mathrm{m})
\end{cases}
```

Since the equilibrium $`h_{gc}^{\ast} = 0.126`$ m is above 0.05 m, the pump keeps running at 0.05 m³/s. Because the
outlet is inside the domain, the water circulates: conduit → west lowland → surface → inlets → conduit.

**Seiche.** The following formula estimates the fundamental seiche period of the water body between the west wall (a
closed end) and the sea (an end at a fixed level) (the same formula as the natural period in
[Tide level and sea surface](../../../docs/en/users_guide/tide.md)).

```math
T = \frac{4L}{\sqrt{g\,h}} = \frac{4 \times 260}{\sqrt{9.8 \times 0.3}} = 607\ \mathrm{s} \approx 10.1\ \text{min}
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`h_{gc}`$, $`h_{gc}^{\ast}`$ | conduit storage (water column) and its equilibrium value | m |
| $`H`$ | conduit head | m |
| $`z_b`$ | invert elevation (−1.8) | m |
| $`c`$ | conduit capacity (0.1) | m |
| $`s_y`$, $`s_{slot}`$ | storage coefficient of the free surface (0.1) and of the pseudo slot (0.02) | — |
| $`\eta`$ | tide level (0.5) | m |
| $`N`$ | inlet density (0.01) | per m² |
| $`c_w`$, $`c_o`$ | weir coefficient per inlet (2.66: overflow coefficient 1.77 m^(1/2)/s × inlet perimeter 1.5 m) and orifice coefficient (0.15) | m^(3/2)/s, m² |
| $`h`$, $`z`$ | surface depth and ground level | m |
| $`q_k`$, $`C_k`$ | flux to a neighbouring cell and the conductance of the edge | m³/s, m³/s |
| $`c_{nd}`$ | conductance density (0.05) | m²/s |
| $`f_e`$ | filling ratio | — |
| $`L_k`$, $`\Delta s_k`$ | width of the edge and distance between the cell centres | m |
| $`C_d A`$ | discharge coefficient × area of the outfall (0.15) | m² |
| $`Q_{out}`$, $`Q_p`$ | discharge of the outfall and of the pump | m³/s |
| $`T`$, $`L`$ | seiche period and length from the west wall to the edge of the sea (260) | s, m |
| $`g`$ | gravitational acceleration (9.8) | m/s² |

## Pass criteria

`Run.sh` has three criteria. It FAILs if any of them is not met.

**1. Agreement with the reference** (`../Scripts/Run_case.sh`, `Compare_ref.sh`). Each number of `result/Log.txt` is
compared with the number at the same position in `reference/Log.txt`. $`a`$ is the computed value, $`b`$ the reference
value and $`q`$ the last printed digit of that number ($`10^{-14}`$ m for S_surf, S_grnd and S_total, $`10^{-4}`$ m for
h_max, and so on). The case passes when every number satisfies the following (`ULP=0`: all printed digits agree) and
the non-numeric items such as the time and the numbers of rows and columns agree.

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) = 0
```

When `param.txt` differs from `reference/param.txt`, the comparison stops as impossible.

**2. The conduit settles to the analytical equilibrium** (`Check_coastal_drain.py`). $`h_{gc}^{\ast}`$ of Theory is
computed for each conduit cell from the values in `param.txt` and `data_cd/`, and compared with two outputs from 30 min
on. (a) In the maps of `Hgc` at 30, 60, 90 and 120 min, all 25 conduit cells satisfy the left inequality below, and the
cells without a conduit are 0. (b) In every row of the pump ledger (`structures/pump0001.csv`) at 30–120 min, every
minute, hgc of the intake cell $`h_{gc,\mathrm{in}}`$ (the reference value ref_in, 8 significant digits) satisfies the
right inequality below.

```math
\left\lvert h_{gc} - h_{gc}^{\ast} \right\rvert \le s_{slot}\,\delta_H + \frac{q}{2},
\qquad
\left\lvert h_{gc,\mathrm{in}} - h_{gc}^{\ast} \right\rvert \le s_{slot}\,\delta_H
```

$`\delta_H = 0.01`$ m is the tolerance on the head. It covers the swing of the land water level by the seiche from 30 min
on (−5.5 to +6.4 mm at the western lowland P3) and the change of the head of the intake cell caused by the pump.
Converted to storage with the slot relation it is $`s_{slot}\,\delta_H = 2\times10^{-4}`$ m. $`q = 10^{-4}`$ m is the last
printed digit of `Hgc` (4 decimals). For the stiff variant, `Run_stiff.sh` applies the same criterion with
$`s_{slot} = 0.002`$ of `param_stiff.txt` (tolerances (a) $`7\times10^{-5}`$ m and (b) $`2\times10^{-5}`$ m).

`Run_MPI.sh N` compares a run on N ranks (default 2) with the same serial reference under the same condition (`ULP=0`)
and also applies criterion 2. The seiche period is not part of the criteria (it is seen in Figure 2).

**3. An outfall placed on a sea cell stops the run at start-up** (developer.md §192). `param_stop_sea.txt` places the
outfall on the sea cell (27, 8). The outfall computation looks at land cells only, so a value on a sea cell never
receives any discharge. `Run.sh` runs this setting and checks that it ends with a nonzero exit code and prints the line
`ERROR: gwflow_conduit: outfall on a sea cell` (`Run_MPI.sh` does not run it).

## Results

![Results: time series of the water level and the seiche, conduit storage, pump discharge](figs/coastal_drain.webp)

**Figure 2** (a) Water level at the three probes (every 1 min) and the mean land water level of `Log.txt` (ground
0.2 m + S_surf, every 5 min). (b) Close-up of (a) over 20–120 min. (c) Storage hgc of the 25 cells of the trunk conduit
(output every 30 min) and the analytical equilibrium (criterion 2 (a)). (d) Discharge in the pump ledger.

| Quantity | Computed | Analytical or estimate | Criterion |
|---|---|---|---|
| `Log.txt` and the reference | all numbers agree (difference 0) | — | pass (criterion 1) |
| outfall on a sea cell (`param_stop_sea.txt`) | exit code 1 and the expected message | stop | pass (criterion 3) |
| hgc of the 25 conduit cells (output at 30–120 min) | 0.1260 m | $`h_{gc}^{\ast}`$ = 0.126 m | pass (criterion 2 (a); tolerance ±2.5e−4 m) |
| hgc of the intake cell (pump ledger, every minute at 30–120 min) | 0.1259586–0.1260529 m (−2.1 to +2.6 mm in head) | $`h_{gc}^{\ast}`$ = 0.126 m | pass (criterion 2 (b); head tolerance ±1 cm) |
| hgc of the stiff variant (`Run_stiff.sh`) | 0.1026 m in all 25 cells; head of the intake cell −2.1 to +2.6 mm | $`h_{gc}^{\ast}`$ = 0.1026 m | pass (criterion 2) |
| land water level (output at 120 min) | 0.4986–0.5000 m | tide 0.5 m | none |
| S_surf of `Log.txt` (30–120 min) | 0.2988–0.3012 m | 0.3 m | none |
| period of the oscillation at P3 (20–120 min) | 10.2 min | $`T`$ = 10.1 min | none |
| total water released to the sea by the outfall | 7.19 m³ (`outfall discharge total` on the screen) | — | none |
| cumulative pump volume (120 min) | 357 m³ | 0.05 m³/s × 7200 s = 360 m³ | none |

- **Inflow of the sea.** The water level at the outfall cell P1 comes within 0.01 m of the tide in 1 minute, and P2 and
  P3 in 9 minutes. The mean land depth S_surf grows from 0.05 m to 0.3 m (Figure 2 (a)).
- **Seiche.** The land water level keeps oscillating with a period of 10.2 minutes, the same as
  $`T = 4L/\sqrt{gh}`$ = 10.1 minutes.
  - The swing at the west lowland P3 is 0.4945–0.5064 m over 30–120 min and 0.4984–0.5017 m in the last 20 minutes,
    decaying slowly.
  - The 5-minute S_surf of `Log.txt` picks up this oscillation as alternating high and low values (Figure 2 (b)). The
    regression compares these values as they are.
  - The map of the land water level at 120 min (0.4986–0.5000 m, lower to the west) is one snapshot of the phase of
    this oscillation.
- **Conduit equilibrium.** In the outputs from 30 min on, hgc of all 25 conduit cells is 0.1260 m, agreeing with the
  analytical equilibrium to the four printed digits (Figure 2 (c)). S_grnd of `Log.txt` is 0.0080758 m at 120 min; its
  difference from the analytical 0.0080769 m comes from the pump circulation and the seiche. hgc of the intake cell in
  the pump ledger, every minute, is 0.1259586–0.1260529 m, which is −2.1 to +2.6 mm from the tide in head. In the stiff
  variant (`Run_stiff.sh`) too, all 25 cells are 0.1026 m, and the head of the intake cell is within −2.1 to +2.6 mm.
- **Pump.** hgc of the intake cell is 0.125–0.126 m (> 0.05 m) after 2 min, and the pump keeps running at 0.05 m³/s
  (Figure 2 (d)). The cumulative volume at 120 min is 357 m³, less than a constant 360 m³ by the first 2 minutes of
  start-up. Because the outlet is inside the domain, the water only circulates in the domain and does not drain the
  polder.
- **Outfall.** The water released to the sea totals 7.19 m³ (released while the conduit head was above the tide). At
  equilibrium the head difference is 0, and the flap stays closed with no backflow.

## Limitations

- The equilibrium of the conduit (criterion 2) is checked within 1 cm in head, so a shift of the equilibrium smaller than
  that is not detected. In the stiff variant the print rounding of `Hgc` (5×10⁻⁵ m) corresponds to 2.5 cm in head, and
  the map criterion (a) cannot detect a smaller shift (criterion (b) on the ledger of the intake cell checks within
  1 cm). The seiche period and the outfall discharge are only seen in the figure and not judged. A criterion that
  compares the analytical equilibrium of the conduit to all printed digits is in
  [test/conduit](../../conduit/en/README.md).
- The seiche remains after 2 hours, and the values of `Log.txt` depend on its phase. A change that alters the
  oscillation (surface flow, exchange terms, pump) breaks the regression even when the equilibrium is the same.
- The stiff variant (`param_stiff.txt`) has no reference, and neither `Run.sh` nor the CI runs it. `Run_stiff.sh`
  applies criterion 2 only.
- With no levee and a pump releasing inside the domain, the drainage of the polder (removal of inland water) itself is
  not represented. To represent it, cut the polder off from the sea with a levee and release the pump outside the
  domain (the pump section of [Internal hydraulic structures](../../../docs/en/users_guide/structure.md)). An example
  that computes the flooding of a coastal town with a pump drawing from the conduit and a sea outfall is
  [examples/coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md).
- The tide is constant. Changes of the tide and the opening and closing of the outfall flap do not occur in this case.
  The water-quality coupling with sewers is checked in [test/sewer_wq](../../sewer_wq/en/README.md).

## How to run

```
make
./Run.sh            # serial (about 19 s of CPU on 1 thread). Compares Log.txt with the reference (ULP = 0), checks the conduit equilibrium, then the stop of criterion 3
./Run_MPI.sh 2      # MPI (2 ranks; ./Run_MPI.sh 4 for 4 ranks)
./Run_stiff.sh      # runs the stiff variant and checks the conduit equilibrium (result_stiff/; no reference)
python3 Fig.py      # draws Figures 1 and 2 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

The reference is rebuilt with `./Run.sh -u` only after a person has checked the results (absolute rule 1 of
CLAUDE.md). The per-push CI does not run this case; the nightly CI runs it serially, with MPI (np = 1, 2, 4) and with a
`-fcheck=all` build.

| File | Contents |
|---|---|
| `param.txt` | base configuration (with a reference) |
| `param_stiff.txt` | stiff variant ($`s_{slot} = 0.002`$) |
| `param_stop_sea.txt` | setting that stops at start-up (criterion 3; the outfall wrongly placed on a sea cell) |
| `data_cd/` | maps of the ground, sea mask, conduit capacity, invert, conductance, inlets and outfall, and the wrong outfall of the stopping setting (`outfall_sea.txt`) |
| `gen_data.py` | script that writes `data_cd/` (the data are committed) |
| `Run.sh` | run, comparison with the reference, check of the conduit equilibrium, and the stop of criterion 3 |
| `Run_MPI.sh` | MPI run, comparison with the serial reference and check of the conduit equilibrium |
| `Run_stiff.sh` | run of the stiff variant and the check of the conduit equilibrium |
| `Check_coastal_drain.py` | check of the conduit equilibrium (criterion 2) |
| `reference/` | `Log.txt` and `param.txt` to compare with, and the build record (`env/`) |
| `Fig.py` | Figures 1 and 2 (the setup from `param.txt` and `data_cd/`, the results from `result/`) |
| `result/` | results (`Log.txt`, H, E and Hgc every 30 min, `probes/`, `structures/pump0001.csv`) |

## Related documents

- [Groundwater](../../../docs/en/users_guide/gwflow.md) — the conduit continuum layer (`&list_gwflow_conduit`: cap, cnd,
  bot, outfall, inlet)
- [Groundwater models](../../../docs/en/users_guide/gwflow_models.md) §6 — formulas of the conduit head, flux, surface
  exchange and outfall
- [Internal hydraulic structures](../../../docs/en/users_guide/structure.md) — pumps (`f_pump_src`, `f_pump_ref`,
  `pump_rule`)
- [Hydraulics of structures and boundaries](../../../docs/en/users_guide/hydraulics.md) §3 — the polyline of a pump
- [Tide level and sea surface](../../../docs/en/users_guide/tide.md) — the apparent water column `hsea0` of the sea cells
- developer.md §46.5 (design and records of the extensions (1)–(8) of the conduit continuum layer)
- [test/conduit](../../conduit/en/README.md), [test/tide](../../tide/en/README.md), [test/sewer_wq](../../sewer_wq/en/README.md)

## References

[^cunge64]: Cunge, J. A. and Wegner, M. (1964): Intégration numérique des équations d'écoulement de Barré de Saint-Venant par un schéma implicite de différences finies. *La Houille Blanche*, 1, 33–39. (Preissmann slot)
[^shoemaker08]: Shoemaker, W. B., Kuniansky, E. L., Birk, S., Bauer, S. and Swain, E. D. (2008): Documentation of a Conduit Flow Process (CFP) for MODFLOW-2005. *USGS Techniques and Methods*, 6-A24.
