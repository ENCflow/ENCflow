# test/floors — Floors side by side on one grid and stair weirs: representing underground inundation

> English mirror of test/floors/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A verification of the representation that places the ground and the underground floors side by side on one grid and joins them at
the stairs with internal-structure culverts ("Joining several floors" in [Internal hydraulic structures](../../../docs/en/users_guide/structure.md);
developer.md §156). Water placed on the ground G falls down stair 1 to the first basement B1, and once B1 fills up to the height of
a stop board it falls down stair 2 to the second basement B2. `Check_floors.py` checks that the stair discharges follow the weir
formula, that the total volume is conserved, and that the volume on each floor follows the analytic solution of draining over a weir
and the ordinary differential equation of two weirs; `Log.txt` and the discharge ledgers are compared with the reference.
Configuration 2 (`param_gate.txt`) checks the gate rule that closes a culvert entering the top of a ramp by the water level of a cell
on the floor of the lower storey (`culv_gate_ref = 2`).

The volume on G matches the analytic solution within 0.40 % (tolerance 1 %), and the volume on B2 matches the ODE within 0.55 %
(tolerance 2 %). In configuration 2 the level at the reference cell reaches at most 0.2 mm above the closing height −4.70 m
(tolerance 1.05 mm).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: three floors side by side on one grid and sections of configurations 1 and 2](figs/setup.webp)

**Figure 1** Setup. (a) Plan. On one grid with Δx = 2 m, 30 m × 30 m blocks for the ground G (floor 0 m), the first basement B1
(floor −5 m) and the second basement B2 (floor −10 m) are placed side by side, and the two columns between them are outside the region
mask (hatched). Each block has walls on all four sides, and water passes between floors only through the stairs (arrows). The dashed
arrow and ● are the culvert and the gate reference cell of configuration 2. (b) Section of configuration 1 along j = 8 (t = 0). The
crest at the inlet of stair 1 is a 0.1 m step above the floor of G, and the crest at the inlet of stair 2 is a 0.2 m stop board above
the floor of B1. (c) Section of configuration 2 along j = 3. The 4 western cells of B1 form a ramp (−1 → −4 m), and the culvert enters
the top of the ramp from G.

| Item | Value |
|---|---|
| Domain and grid | 98 m × 30 m, 49 × 15 cells (Δx = 2 m), ENC grid, 675 valid cells |
| Floors | G i = 1–15 (floor 0 m), B1 i = 18–32 (floor −5 m), B2 i = 35–49 (floor −10 m). Each 15 × 15 cells = 900 m². i = 16, 17, 33, 34 are outside the region mask (`data_floors/mask.txt`, `z.txt`) |
| Initial condition | Depth 0.5 m on G, underground dry (`hinit.txt`) |
| Stair 1 | G (15, 8) → B1 (18, 8). Width B = 0.5 m, inlet crest 0.1 m (step), default weir coefficient 0.35 (Honma formula) |
| Stair 2 | B1 (32, 8) → B2 (35, 8). Width B = 0.5 m, inlet crest −4.8 m (0.2 m stop board above the floor of B1), `culv_cw = 0.385` (step-drop formula μ = 0.544) |
| Stair opening and outlet | Opening height D = 2.5 m (the depth never reaches it, so always a free-surface weir). The outlet invert is the floor of the lower storey |
| Roughness | Manning n = 0.015 |
| Time and output | Δt = 0.25 s, 2 hours. `Log.txt` and the discharge ledgers `result/structures/culvert000n.csv` every minute, the depth field H every 10 minutes |

| Configuration | File | Difference | Criteria |
|---|---|---|---|
| 1 | `param.txt` | The table above | Regression, (1)–(5), stop on invalid settings |
| 2 | `param_gate.txt` | The 4 western cells of B1 on j = 3 (i = 18–21) form a ramp (−1 → −4 m; `z_ramp.txt`), and the only culvert is G (15, 3) → top of the ramp (18, 3) (width 0.5 m, inlet crest 0.1 m, outlet invert −1 m). The gate rule refers to the south-east cell (30, 13) of B1 (`culv_gate_ref = 2`). Results in `result_gate/` | (g1)–(g6), stop on invalid settings |
| 2' | `wrk_param_gate_ref1.txt` (made by `Run.sh`) | Configuration 2 with `culv_gate_ref = 1` (the level of the outlet-side representative cell = top of the ramp as reference). Results in `result_gate_ref1/` | (g6) |

## Theory

**Weir formula.** The stairs flow as free-surface weirs (the depth never reaches the opening height D). The formula is Honma's weir
formula[^honma40] with the coefficient replaced by C: the default C = 0.35 for stair 1 and `culv_cw = 0.385` for stair 2. The
coefficient of submerged overflow is C × 0.91/0.35.

```math
Q = C\,B\sqrt{2g}\,h_1^{3/2}\quad\left(\frac{h_2}{h_1} < \frac{2}{3}\right),
\qquad
Q = C\,\frac{0.91}{0.35}\,B\,h_2\sqrt{2g\,(h_1 - h_2)}\quad\left(\frac{h_2}{h_1} \ge \frac{2}{3}\right)
```

$`h_1 = \eta_{in} - z_{in}`$ and $`h_2 = \max(\eta_{out} - z_{in}, 0)`$, where $`\eta_{in}`$ and $`\eta_{out}`$ are the levels of the
representative cells on the inlet and outlet sides. In this case the level of the lower storey stays below the inlet crest, so
$`h_2 = 0`$ and the overflow is always free. C = 0.385 is the step-drop formula $`q = \mu h\sqrt{gh}`$, $`\mu = 0.544`$[^toda04],
rewritten in Honma's form as $`\mu/\sqrt{2}`$.

**Draining a flat pool.** The pools are wide (30 m) compared with the 0.5 m stairs, so each pool rises and falls almost flat. Taking G
as a flat pool of area A, the solution of $`A\,dh_1/dt = -C B\sqrt{2g}\,h_1^{3/2}`$ gives the cumulative volume $`V_1`$ of stair 1
($`h_{10}`$ = 0.5 − 0.1 = 0.4 m).

```math
h_1(t) = \frac{h_{10}}{\left(1 + k\,t\sqrt{h_{10}}/2\right)^2},
\qquad
k = \frac{C_1 B\sqrt{2g}}{A},
\qquad
V_1(t) = A\left(h_{10} - h_1(t)\right)
```

**ODE of two weirs.** B1 receives the analytic discharge $`Q_1(t)`$ from G and spills the part of its level above the stop-board
crest $`z_{in,2}`$ = −4.8 m down stair 2 as free overflow. The equation for the volume $`V_{B1}`$ on B1 is solved with the fourth-order
Runge–Kutta method (1 s step), and the cumulative volume of stair 2 is $`V_2 = V_1 - V_{B1}`$. The volume up to the stop-board height
is 0.2 m × 900 m² = 180 m³.

```math
\frac{dV_{B1}}{dt} = Q_1(t) - C_2 B\sqrt{2g}\,\max\!\left(z_{B1} + \frac{V_{B1}}{A} - z_{in,2},\ 0\right)^{3/2}
```

**Conservation and ledger closure.** The system is closed by walls on all sides, so the mean depth S over all cells does not change.
The volume on each floor follows from the initial volume $`A h_0`$ and the cumulative volumes of the ledgers as $`V_G = A h_0 - V_1`$,
$`V_{B1} = V_1 - V_2`$ and $`V_{B2} = V_2`$.

**Gate rule (configuration 2).** The opening r is a polyline of the level $`\eta_{ref}`$ at the reference cell (linear interpolation,
end values held outside the range) and multiplies the discharge.

```math
r = \begin{cases}
1 & (\eta_{ref} \le -4.75)\\
(-4.70 - \eta_{ref})/0.05 & (-4.75 < \eta_{ref} < -4.70)\\
0 & (\eta_{ref} \ge -4.70)
\end{cases},
\qquad
Q = r\,Q_{weir}
```

As the opening falls the discharge decreases and the level rises more slowly, so the closing is asymptotic (the time constant from the
start of closing is 900 m² × 0.05 m / 0.1 m³/s ≈ 450 s; developer.md §156.7). The top of the ramp never has a level below −1 m even
when dry, so with the outlet-side representative cell as reference (`culv_gate_ref = 1`) r = 0 from the start. Treating the opening as
a linear multiplier of the discharge is a simplification original to ENCflow (developer.md §22).

| Symbol | Meaning | Unit |
|---|---|---|
| $`C`$, $`C_1`$, $`C_2`$ | Weir coefficients (0.35 for stair 1, 0.385 for stair 2) | − |
| $`B`$ | Stair width (0.5) | m |
| $`h_1`$, $`h_2`$ | Depths on the inlet and outlet sides measured from the inlet crest | m |
| $`z_{in}`$ | Inlet crest (0.1 for stair 1, −4.8 for stair 2) | m |
| $`A`$ | Area of each floor (900) | m² |
| $`h_0`$, $`h_{10}`$ | Initial depth on G (0.5) and initial overflow depth (0.4) | m |
| $`V_1`$, $`V_2`$ | Cumulative volumes of stairs 1 and 2 (V of the ledgers) | m³ |
| $`z_{B1}`$ | Floor of B1 (−5) | m |
| $`\eta_{ref}`$, $`r`$ | Level at the gate reference cell and opening | m, − |

## Pass criteria

`Run.sh` passes when all of the following hold (it stops at the first failure).

**Regression (agreement with the reference).** `../Scripts/Run_case.sh` and `Compare_ref.sh` compare the numbers in `Log.txt`,
`structures/culvert0001.csv` and `structures/culvert0002.csv` of `result/` with the numbers at the same positions in `reference/`.
$`a`$ is the computed value, $`b`$ the reference value and $`q`$ the last printed digit of that number (S $`10^{-14}`$ m, the last
of 8 significant digits in the ledgers, and so on). The case passes when every number satisfies the following (`ULP=0`) and the
non-numeric items and the numbers of rows and columns agree. If `param.txt` differs from `reference/param.txt`, the comparison
stops as not comparable.

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) = 0
```

**(1)–(5) (`Check_floors.py result`; independent of the reference).** (1) In every ledger row with t > 0 (stairs 1 and 2), the target
discharge $`Q_T`$ lies in the range of the weir formula $`Q(\eta)`$ from the representative levels ref_in and ref_out of the same row,
bracketed by half a printed digit. $`\delta_\eta`$ and $`\delta_Q`$ are half the last printed digit (8 significant digits) of ref_in
and Qtarget, $`0.5 \times 10^{\lfloor \log_{10}\lvert x \rvert \rfloor - 7}`$. All rows must satisfy it, with at least one flowing row.
(2) The difference between S in every line of `Log.txt` and $`S_0`$ of the first line. (3) The largest difference between the volume
on each floor from the 13 depth fields H every 10 minutes (sum of the cell depths × 4 m²) and the volume from the ledgers. (4) The
relative difference of $`V_1`$ from the analytic solution in every row with t > 0. (5) The relative difference of $`V_2`$ from the ODE
in every row with $`V_2 > 10`$ m³ (at least one row).

```math
Q(\eta_{in} - \delta_\eta) - \delta_Q - 10^{-12} \le Q_T \le Q(\eta_{in} + \delta_\eta) + \delta_Q + 10^{-12}
```

```math
\max_k \lvert S_k - S_0 \rvert < 10^{-12}\ \mathrm{m},
\qquad
\max \lvert V^{H} - V^{\mathrm{ledger}} \rvert < 0.05\ \mathrm{m^3},
\qquad
\frac{\lvert V_1 - V_1^{a} \rvert}{V_1^{a}} < 0.01,
\qquad
\frac{\lvert V_2 - V_2^{ode} \rvert}{V_2^{ode}} < 0.02
```

**Stop on invalid settings.** Settings with `culv_cw` of stair 2 set to 0.0 and to 1.5 must stop at start-up with
`culv_cw of culvert 2 (free-overflow weir coefficient) must be in (0, 1]`.

**(g1)–(g6) (`Check_floors.py --gate result_gate result_gate_ref1`).** (g1) The largest level $`\eta_{ref} = -5 + h`$ at the reference
cell (30, 13) in the depth fields H every 10 minutes is at most −4.70 m + 0.00005 m (half a printed digit) + 0.001 m. (g2) $`\eta_{ref}`$
in the last field is above −4.75 m. (g3) The largest Q of the ledger, $`Q_{max}`$, is positive, and Q in the last row is below
$`0.01\,Q_{max}`$. (g4) The difference between the largest and smallest S in `Log.txt` is below $`10^{-12}`$ m. (g5) The volume on B1
from the last field H (including the ramp cells) differs from the last cumulative volume V of the ledger by less than 0.05 m³. (g6)
The largest $`\lvert V \rvert`$ in the ledger of configuration 2' is 0.

**Stop on invalid settings (configuration 2).** `culv_gate_ref = 3`, a missing reference cell `culv_gate_cell`, a reference cell
outside the region mask (16, 13), and a missing gate rule `culv_gate_rule` must each stop at start-up with its message.

`Run_MPI.sh N` runs configuration 1 on N ranks (default 2), compares it with the same serial reference under the same condition
(`ULP=0`) and checks (1)–(5). Configuration 2 is run on N ranks and on 1 rank, and `Log.txt`, the ledger and the last field `H0012.txt`
of `result_gate/` are compared byte by byte before (g1)–(g5) are checked.

## Results

![Results: one grid and the depth at 60 min, volume on each floor, stair discharge against the weir formula, relative difference from the analytic solution and the ODE](figs/floors.webp)

**Figure 2** Results of configuration 1. (a) One grid and the depth at t = 60 min. (b) Volume on each floor. Dots are the discharge
ledgers (thinned to every 3 minutes) and lines the analytic solution (G) and the ODE (B1, B2). The dotted line is the volume at the
stop-board height, 180 m³. (c) Target discharge of the stairs divided by the discharge of the Honma formula (C = 0.35) at the same
overflow depth (criterion (1)). (d) Relative difference from the analytic solution and the ODE with the tolerances (criteria (4) and
(5)).

![Results: level at the reference cell and culvert discharge of configuration 2](figs/gate.webp)

**Figure 3** Results of configuration 2. (a) Level at the gate reference cell (depth fields H every 10 minutes) and the mean level on
the flat floor of B1 (884 m² without the 4 ramp cells; from V of the ledger). The shaded band is the range of levels over which the
opening changes from 1 to 0. (b) Culvert discharge (Q of the ledger, logarithmic scale).

| Criterion | Value | Tolerance |
|---|---|---|
| Regression | `Log.txt` and the two ledgers agree in all digits | `ULP=0` |
| (1) Weir formula | All 215 flowing rows (120 for stair 1, 95 for stair 2) agree within the printed digits | All rows |
| (2) Volume conservation | $`\max\lvert S - S_0 \rvert`$ = 0 over 121 lines ($`S_0`$ = 0.16666666666667 m) | $`10^{-12}`$ m |
| (3) Ledger closure | At most 0.032 m³ (13 fields) | 0.05 m³ |
| (4) Draining of G | At most 0.40 % (1 minute) | 1 % |
| (5) Volume on B2 | At most 0.55 % (49 minutes; 72 rows) | 2 % |
| (g1) Level at the reference cell | At most −4.6998 m | −4.70 m + 1.05 mm |
| (g2) Level at the end | −4.6998 m | Above −4.75 m |
| (g3) Discharge at the end | 9.55 × 10⁻⁴ m³/s (0.50 % of the maximum 0.190 m³/s) | Below 1 % of the maximum |
| (g4) Volume conservation | Change of S 0 (121 lines) | $`10^{-12}`$ m |
| (g5) Volume on B1 | 263.852 m³; 0.001 m³ from the ledger | 0.05 m³ |
| (g6) Configuration 2' | Cumulative volume 0 | 0 |

- All criteria pass, and the 6 invalid settings (2 in configuration 1, 4 in configuration 2) all stop at start-up.
- The target discharge of the stairs divided by the Honma formula (C = 0.35) is 1.000000 for stair 1 and 1.099985–1.100004 for stair 2
  (0.385/0.35 = 1.1; Figure 2 (c)). The overflow depth is 0.046–0.384 m for stair 1 and 0.002–0.078 m for stair 2.
- The difference of the draining of G from the analytic solution is largest at 1 minute, −0.40 %, and falls to −0.17 % at 10 minutes,
  −0.05 % at 60 minutes and −0.02 % at 120 minutes. At the onset of the flow the level of the inlet cell (15, 8) is 3.0 mm below the
  mean of G (ledger at 1 minute); the water left on G is 0.19 m³ more than the analytic solution at 20 minutes, then catches up, and
  is only 0.05 m³ more after 2 hours. From 5 minutes on, the level of the inlet cell oscillates around the mean of G by −1.1 to
  +1.5 mm (the ledger holds instantaneous values every minute).
- The difference of the volume on B2 (at most −0.55 %, at 49 minutes when the check starts) is mainly inherited from the lag in the
  draining of G. The volume on B1 is 0.18–0.19 m³ (0.2 mm in level) below the ODE from 20 to 30 minutes, which makes the discharge of
  stair 2, whose overflow depth is still 2–5 cm, 0.5–1.5 % smaller. Stair 2 starts to flow at 26 minutes in the ledger (25.4 minutes
  in the ODE).
- The volume on B1 peaks at 250.1 m³ at 73 minutes, and the discharge of stair 2 peaks at 0.0185 m³/s at 74 minutes. After 2 hours
  the volumes are G 131.14 m³ (level 0.146 m), B1 237.27 m³ (−4.736 m) and B2 81.59 m³ (−9.909 m), adding up to the initial 450 m³.
- In configuration 2 the mean level of B1 passes −4.75 m, the start of closing, at 38 minutes, and the decrease of the discharge changes
  (Figure 3 (b)). The discharge falls below 10 % of the maximum at 50 minutes and below 1 % at 100 minutes, and 0.50 % of the maximum
  still flows after 2 hours (the closing is asymptotic). After 100 minutes the discharge wobbles with the sloshing of the water surface
  on B1. After 2 hours this sloshing puts the level of the reference cell, −4.6998 m, 1.7 mm above the mean level of B1, −4.7015 m,
  and 0.2 mm above the closing height (the target discharge at that time is 0; Q of the ledger is the mean over the
  preceding minute). The reference cell lies in the south-east, away from the ramp (north-west) where the water enters,
  and at 30 minutes its level is 1.6 cm below the mean level of B1.
- In configuration 2' the level −1 m at the top of the ramp is above the closing height, so the gate stays closed from the start (Q = 0
  at all times).

## Limitations

- The validity of the stair discharge formula itself is not checked. The differences from the stair inflow formulas in the literature
  are in the table of [Hydraulics of structures and boundaries](../../../docs/en/users_guide/hydraulics.md) §2; the choice of the
  coefficient changes the discharge by −27 to +18 %.
- The transfer carries mass only; the momentum of the jet below the stairs and the pressurised flow after a storey fills up to its
  ceiling (shallow-water flow does not represent the ceiling) are not represented. Nor is the travel time on the stairs.
- Only wide pools (30 m pools for 0.5 m stairs) are checked. On long, narrow floors such as the corridors of an underground mall, the
  drawdown towards the inlet becomes larger, and the difference from a discharge measured with the depth away from the inlet also
  depends on the grid spacing.
- Submerged overflow, with the level of the lower storey above the inlet crest, and reverse flow are not exercised.
- The opening of configuration 2 is a linear multiplier of the discharge; the nonlinear relation between gate opening and discharge and
  the speed of opening and closing are not represented. The closing is asymptotic, and 0.50 % of the maximum still flows after
  2 hours. Because the gate closes on the level of one reference cell, levels elsewhere can exceed the closing height while the water
  surface is not flat.
- The final level of the reference cell in configuration 2 rides on the sloshing of the water surface on B1 (millimetres) and is
  sensitive to rounding. With an `-Ofast` build (`OPT = fast` in `make.inc`), the maximum level of the reference cell is −4.7001 m
  (−4.6998 m with the default build), which stays 0.1 mm below the closing height, and the discharge at the end is
  9.24 × 10⁻⁴ m³/s (9.55 × 10⁻⁴ m³/s). The criteria of `Check_floors.py` pass with both builds (an `-Ofast` build is not
  compared with the reference).

## How to run

```
make
./Run.sh            # serial: regression + (1)-(5) + (g1)-(g6) of configuration 2 + stop on invalid settings (about 31 s of CPU on 1 thread for configuration 1; about 2 minutes in total)
./Run_MPI.sh 2      # MPI (2 ranks; ./Run_MPI.sh 4 for 4 ranks)
python3 Fig.py      # draws Figures 1-3 in figs/ (python3 Fig.py en draws the English versions in en/figs/)
```

The reference is regenerated with `./Run.sh -u` only after a human has checked the results (absolute rule 1 of CLAUDE.md). The
per-push CI runs `./Run.sh` and `./Run_MPI.sh 2`, and the nightly CI runs it serially, with MPI (np = 1, 2, 4) and with a
`-fcheck=all` build.

| File | Contents |
|---|---|
| `param.txt` | Configuration 1 (with a reference) |
| `param_gate.txt` | Configuration 2 (a check without a reference) |
| `data_floors/` | Region mask, floor elevations, initial depth and the floor elevations with the ramp of configuration 2 (`mask.txt`, `z.txt`, `hinit.txt`, `z_ramp.txt`) |
| `make_data.py` | Script that writes `data_floors/` (the data are committed) |
| `Run.sh`, `Run_MPI.sh` | Run, comparison with the reference, checks and the stop on invalid settings |
| `Check_floors.py` | Criteria (1)–(5) and (g1)–(g6) |
| `reference/` | `Log.txt`, the two ledgers and `param.txt` to compare with, and the build record (`env/`) |
| `Fig.py` | Figures 1–3 (the setup from `param.txt`, `param_gate.txt` and `data_floors/`, the results from `result*/`) |
| `result/`, `result_gate/`, `result_gate_ref1/` | Results of configurations 1, 2 and 2' (`Log.txt`, ledgers in `structures/`, depth fields H every 10 minutes) |

## Related documents

- [Internal hydraulic structures](../../../docs/en/users_guide/structure.md) — joining several floors (building the grid, stair parameters), culverts, the discharge ledger, the weir coefficient `culv_cw` and the gate rule
- [Hydraulics of structures and boundaries](../../../docs/en/users_guide/hydraulics.md) §1 and §2 — Honma's weir formula and the comparison of stair inflow formulas
- developer.md §156 (floors side by side and stair weirs; §156.4 is this test and §156.7 the gate reference cell) and §22 (gate rule of culverts)
- [test/culvert](../../culvert/en/README.md) (the three ranges of the culvert discharge law) and the example [underground_mall](../../../examples/underground_mall/en/README.md)

## References

[^honma40]: Honma, M. (1940): Coefficient of discharge of low overflow weirs. *J. Jpn. Soc. Civil Eng.*, 26(6), 635–645; 26(9), 849–862 (in Japanese). (Honma formula; coefficients 0.35 and 0.91)
[^toda04]: Toda, K., Oyagi, R., Inoue, K. and Mabata, S. (2004): Inundation process in underground space during urban floods. *Disaster Prevention Research Institute Annuals*, Kyoto University, 47(B), 293–302 (in Japanese). http://hdl.handle.net/2433/129236 (a pond model giving the inflow from the ground to the underground and from upper to lower floors by the step-drop formula, μ = 0.544)
