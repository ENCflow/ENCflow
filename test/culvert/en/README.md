# test/culvert — Culvert discharge law: draining an upstream tank through three ranges

> English mirror of test/culvert/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A regression test in which a single 1 m × 1 m box culvert across an embankment (`&list_struct_culvert`;
[Internal hydraulic structures](../../../docs/en/users_guide/structure.md)) drains an upstream tank into a downstream column that
is always dry. While the upstream depth $`h_1`$ falls from 3 m to 0.43 m, the flow passes in turn through the three ranges of the
discharge law in [Hydraulics of structures and boundaries](../../../docs/en/users_guide/hydraulics.md) §2 (the pipe formula as the
cap, a submerged inlet with the weir formula still smaller, and a free weir with the inlet not submerged). Pass or fail is decided
by agreement of `Log.txt` with the reference (ULP = 0) and by four judgements that `Check_culvert.py` makes from the discharge
law and the volume balance.

Since the downstream side is dry, the discharge depends on $`h_1`$ alone and can be recovered from the differences of the storage S
in `Log.txt`. The recovered discharge decreases monotonically over the whole range and differs from the discharge law by −0.098 to
+0.055 % (tolerance ±0.2 %).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan and section near the culvert](figs/setup.webp)

**Figure 1** Setup. (a) Plan. In the 120 m × 110 m domain, the 10 western columns are the upstream tank (depth 3 m), column i = 11
is a 10 m high embankment, column i = 12 is the downstream column with a prescribed stage (▼), and the four sides are walls. The
culvert crosses the embankment and connects cell (10, 6) at the east end of the tank with cell (12, 6) of the downstream column.
(b) Section near the culvert (j = 6, t = 0). The discharge law measures the upstream depth $`h_1`$ from the water level
$`\eta_u`$ of the representative cell (10, 6) on the inlet side, and, while the outlet is not submerged, takes the downstream head
as the outlet invert + $`(d_c + D)/2`$ (the dashed line is its value at $`h_1 = D`$).

| Item | Value |
|---|---|
| Domain and grid | 120 m × 110 m, 12 × 11 cells (Δx = Δy = 10 m), ENC grid, walls on all four sides |
| Topography and roughness | i = 1–10 upstream tank z = 0, i = 11 embankment z = 10 m, i = 12 downstream column z = 0 (`data_culvert/z.txt`). Manning n = 0.03 |
| Initial condition | Depth 3.0 m in the upstream tank (110 cells, $`A_{up}`$ = 11000 m²; `hinit.txt`), dry elsewhere |
| Downstream column | All 11 cells have a prescribed stage η = −999 m (`stage.txt`). The stage is below the ground, so water that enters is removed and the column always stays dry |
| Culvert | Inlet (10, 6) → outlet (12, 6). Width B = 1 m, height D = 1 m, inverts $`z_{in} = z_{out} = 0`$, length L = 0 (no friction), entrance loss coefficient $`c_e = 0.5`$ |
| Time and output | Δt = 0.5 s, 4 hours. `Log.txt` every 2 minutes (`f_disp_debug = 1` prints S with all digits), the culvert ledger `result/structures/culvert0001.csv` every minute |

## Theory

**Weir formula.** While the inlet is not submerged ($`h_1 < D`$), the discharge follows Honma's weir formula[^honma40]. The
downstream side is dry and the downstream depth is $`h_2 = 0`$, so the free-overflow form applies.

```math
Q_w = 0.35\,B\,h_1\sqrt{2g\,h_1},
\qquad
h_1 = \eta_u - z_{in}
```

**Pipe formula.** Once the inlet is submerged ($`h_1 \ge D`$), the discharge $`Q_p`$ of an energy equation with the entrance loss
and pipe friction is the cap. While the outlet is not submerged, the downstream head is the outlet invert + $`(d_c + D)/2`$, as in
the outlet control of the FHWA culvert design[^fhwa12]. $`d_c`$ is the critical depth of the rectangular section for the weir
discharge.

```math
Q_p = C_p\sqrt{\eta_u - \max\!\left(\eta_d,\ z_{out} + \tfrac{d_c + D}{2}\right)},
\qquad
C_p = BD\sqrt{\frac{2g}{1 + c_e + f_L}},
\qquad
d_c = \min\!\left(D,\ \left(\frac{Q_w^2}{g B^2}\right)^{1/3}\right)
```

In this case L = 0, so the friction term $`f_L = 2g\,n^2 L/R^{4/3}`$ is 0 and $`C_p = \sqrt{2 \times 9.8/1.5} = 3.615\ \mathrm{m^{5/2}\,s^{-1}}`$.

**Joining.** The three ranges are joined by the minimum.

```math
Q = \begin{cases}
0 & (h_1 \le 0\ \text{or}\ \eta_u \le z_{out})\\
Q_w & (h_1 < D)\\
\min(Q_w,\ Q_p) & (h_1 \ge D)
\end{cases}
```

At $`h_1 = D`$, $`Q_w`$ = 1.5495 m³/s and $`Q_p`$ = 1.5637 m³/s, so the pipe formula starts almost from the weir discharge. The
two formulas cross at $`h_1`$ = 1.2502 m ($`Q`$ = 2.166 m³/s); deeper than that the discharge is $`Q_p`$, shallower it is $`Q_w`$.
So $`h_1`$ passes in turn through the range where the pipe formula is the cap ($`h_1 > 1.25`$ m), the range with a submerged inlet
where the weir formula is still smaller ($`D \le h_1 \le 1.25`$ m), and the weir range ($`h_1 < D`$). Because the downstream head is
set with $`d_c`$, $`Q(h_1)`$ has no dip just above $`h_1 = D`$ and is monotonic.

**Step cap.** The volume sent in one step is limited to the volume that fills half of the difference of the representative levels
on the two sides, $`\lvert Q \rvert \le 0.5\,A_h\,\lvert \eta_u - \eta_d \rvert/\Delta t`$ (a stabilisation original to ENCflow
that prevents back-and-forth oscillation; developer.md §22). $`A_h = A_{in} A_{out}/(A_{in} + A_{out})`$ is an area made from the
effective plan areas of the two cell groups; here both sides are one cell (100 m²), so $`A_h`$ = 50 m². With Δt = 0.5 s the cap is
still 21 m³/s after 4 hours, so it never acts.

**Recovering the discharge.** The downstream column removes all water, so the only loss of water from the domain is the culvert
discharge. S in `Log.txt` is the mean depth over all 132 cells ($`A_{total}`$ = 13200 m², including the embankment and the
downstream column), so rows k and k + 1, 2 minutes apart, give the mean discharge of the interval and the tank-mean depth at the
middle of the interval.

```math
Q_k = -A_{total}\,\frac{S_{k+1} - S_k}{t_{k+1} - t_k},
\qquad
\bar h_{1,k} = \frac{A_{total}}{A_{up}}\,\frac{S_k + S_{k+1}}{2}
```

The discharge law is evaluated with the level of one representative cell, so $`Q_k`$ departs from the law $`Q(\bar h_{1,k})`$ by the
slope and sloshing of the water surface in the tank. The target discharge Qtarget of the ledger and the level ref_in of the
representative cell are values of the same step, so they should match the law to the printed digits.

**Drain curve.** If the water surface of the tank is taken as level, the change of $`h_1`$ with time follows an ordinary
differential equation. `Fig.py` solves it with the fourth-order Runge–Kutta method and a 1 s step (Figure 2 (c) and (d)).

```math
A_{up}\,\frac{dh_1}{dt} = -Q(h_1),
\qquad
h_1(0) = 3\ \mathrm{m}
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`B`$, $`D`$ | Width and height of the culvert (1, 1) | m |
| $`\eta_u`$, $`\eta_d`$ | Water levels of the representative cells on the inlet and outlet sides ($`\eta_d`$ here is the ground 0 of a dry cell) | m |
| $`h_1`$ | Upstream depth $`\eta_u - z_{in}`$ | m |
| $`z_{in}`$, $`z_{out}`$ | Inlet and outlet inverts (0, 0) | m |
| $`d_c`$ | Critical depth of the rectangular section for the weir discharge | m |
| $`c_e`$, $`f_L`$ | Entrance loss coefficient (0.5) and pipe friction loss (0 with L = 0) | − |
| $`C_p`$ | Discharge coefficient of the pipe | $`\mathrm{m^{5/2}\,s^{-1}}`$ |
| $`A_h`$ | Area $`A_{in} A_{out}/(A_{in} + A_{out})`$ made from the effective plan areas $`A_{in}`$, $`A_{out}`$ of the two cell groups | m² |
| $`S`$ | Mean depth over all cells in `Log.txt` | m |
| $`A_{total}`$, $`A_{up}`$ | Areas of all cells and of the upstream tank (13200, 11000) | m² |

## Pass criteria

`Run.sh` makes five judgements. Judgement 1 is the agreement with the reference; judgements 2–5 are made by `Check_culvert.py`
from the ledger and `Log.txt`.

**1. Agreement with the reference** (`../Scripts/Run_case.sh`, `Compare_ref.sh`). Each number in `result/Log.txt` is compared with
the number at the same position in `reference/Log.txt`. $`a`$ is the computed value, $`b`$ the reference value and $`q`$ the last
printed digit of that number (S $`10^{-14}`$ m; Cn_max, h_max and V_max $`10^{-4}`$, and so on). The case passes when every number
satisfies the following (`ULP=0`: all printed digits agree) and the non-numeric items such as times and the numbers of rows and
columns agree.

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) = 0
```

If `param.txt` differs from `reference/param.txt`, the comparison stops as not comparable. `Run_MPI.sh N` compares a run on N ranks
(default 2) with the same serial reference under the same condition (`ULP=0`) and makes judgements 2–5 in the same way as the
serial run.

**2. The target discharge of the ledger matches the discharge law to the printed digits** (`Check_culvert.py`). In the 240 rows
of the ledger `culvert0001.csv` (every minute), the target discharge $`Q_{target}`$ is compared with the discharge law $`Q`$
computed from the levels ref_in and ref_out of the representative cells in the same row ($`\eta_u`$, $`\eta_d`$). The ledger prints
8 significant digits, so with $`\delta_u`$, $`\delta_d`$ and $`\delta_Q`$ as half of the last printed digit of $`\eta_u`$, $`\eta_d`$
and $`Q_{target}`$, a row passes when the difference is within the rounding passed through the law plus $`10^{-12}Q`$ for the
differences of double-precision evaluation:

```math
\left|Q_{target} - Q(\eta_u, \eta_d)\right| \le \max_{s_u,\, s_d = \pm 1}\left|Q(\eta_u + s_u\delta_u,\ \eta_d + s_d\delta_d) - Q(\eta_u, \eta_d)\right| + \delta_Q + 10^{-12}\,Q(\eta_u, \eta_d)
```

**3. The cumulative volume of the ledger matches the decrease of S** (`Check_culvert.py`). The downstream column drains all the
water that enters it, so the water in the domain decreases only by the culvert discharge. At the 120 times of `Log.txt` (every 2
minutes), the cumulative volume $`V`$ of the ledger is compared with the decrease of S × $`A_{total}`$. $`\delta_V`$ is half of the
last printed digit of $`V`$ (8 significant digits), $`A_{total} \times 10^{-14}`$ is the rounding of the two printed values of S,
and $`10^{-6}`$ m³ covers the rounding of the double-precision accumulation over 28,800 steps (estimated at about
$`10^{-7}`$ m³).

```math
\left|V(t) - A_{total}\bigl(S(0) - S(t)\bigr)\right| \le \delta_V + A_{total} \times 10^{-14} + 10^{-6}\ \mathrm{m^3}
```

**4. The recovered discharge decreases monotonically and passes through the three ranges** (`Check_culvert.py`). The case passes
when $`Q_k`$ of the theory section satisfies $`Q_{k+1} < Q_k`$ in all 120 intervals and the tank-mean depth $`\bar h_{1,k}`$ at the
middle of the interval falls at least once in each of the pipe range ($`\bar h_{1,k} > h_x`$), the submerged-weir range
($`D \le \bar h_{1,k} \le h_x`$) and the weir range ($`\bar h_{1,k} < D`$). $`h_x`$ = 1.2502 m is the crossing of the two formulas.
If the law dipped at $`h_1 = D`$ or $`h_x`$, the recovered discharge would rise in that interval and the case would fail.

**5. The recovered discharge is close to the discharge law** (`Check_culvert.py`). The case passes when the relative difference
between $`Q_k`$ and the law computed with the tank-mean depth is within 0.2 %.

```math
\left|\frac{Q_k}{Q(\bar h_{1,k})} - 1\right| \le 2 \times 10^{-3}
```

The law is evaluated at the level of a single representative cell, so $`Q_k`$ departs from the law by the fall of the water
surface towards the inlet (0.1–0.3 mm) and by the sloshing of the tank (theory section). The tolerance of 0.2 % is about twice the
largest departure in this case, 0.098 %. A difference of 1–2 % in the weir coefficient (0.35) or the pipe coefficient $`C_p`$
exceeds it (in trials that ran only the judgement with changed coefficients, the largest difference was 1.06 % with the weir
coefficient +1 % and 1.73 % with $`c_e`$ = 0.45).

## Results

![Results: discharge and upstream depth, relative difference from the law, upstream depth over time, depth differences](figs/law.webp)

**Figure 2** Results. (a) Discharge and upstream depth. Circles are the discharge recovered every 2 minutes from S in `Log.txt`
(horizontal axis: tank-mean depth), dots are the target discharge of the ledger (horizontal axis: depth of the representative
cell; thinned to every 3 minutes), and the black line is the discharge law. (b) Relative difference from the law (judgement 5).
(c) Upstream depth over time. The thick grey line is the drain curve of a level tank solved with the discharge law. (d) Depth
differences: representative cell − tank mean (instantaneous values of the ledger every minute) and tank mean − drain curve.

| Criterion | Quantity compared | Result |
|---|---|---|
| 1. Agreement with the reference | 121 rows of `Log.txt` | All digits agree (`PASS: result/Log.txt (identical)`) |
| 2. Target discharge of the ledger and the law | 240 rows of the ledger | Difference at most 0.991 of the rounding bound (relative $`8.3 \times 10^{-8}`$) |
| 3. Cumulative volume of the ledger and the decrease of S | 120 times every 2 minutes | Largest difference $`4.95 \times 10^{-4}`$ m³ (0.987 of the rounding bound) |
| 4. Monotonic decrease and the three ranges | 120 recovered intervals | Smallest drop from the previous interval 0.0074 m³/s (1.66 %); pipe 45, submerged weir 13, weir 62 intervals |
| 5. Relative difference from the law | 120 recovered intervals | −0.098 to +0.055 % (tolerance ±0.2 %) |

| Tank-mean depth $`\bar h_1`$ (m) | Range | Discharge recovered from S (m³/s) | Discharge law (m³/s) | Relative difference |
|---|---|---|---|---|
| 2.5054 | Pipe | 4.4345 | 4.4352 | −0.016 % |
| 1.5093 | Pipe | 2.6483 | 2.6492 | −0.035 % |
| 1.0064 | Submerged inlet, weir formula | 1.5635 | 1.5644 | −0.057 % |
| 0.5986 | Weir | 0.7172 | 0.7177 | −0.067 % |
| All 120 intervals | Pipe 45, submerged weir 13, weir 62 | 5.075 → 0.440 | | −0.098 to +0.055 % |

- All five criteria pass. The differences in criteria 2 and 3 reach 0.99 of the rounding bound, but the bound is an upper limit
  set by the rounding alone, so it is not exceeded as long as the run follows the law and the balance.
- The recovered discharge is smaller than in the previous interval in all 120 intervals and decreases monotonically from
  5.075 m³/s ($`\bar h_1`$ = 2.972 m) to 0.440 m³/s (0.433 m). There is no dip just above $`h_1 = D`$. The smallest drop from
  the previous interval is 0.0074 m³/s (1.66 %), in the last interval.
- The target discharge of the ledger matches the discharge law computed with the level of the representative cell in the same step
  within a relative $`8.3 \times 10^{-8}`$ (the ledger prints 8 significant digits). The culvert sets its discharge exactly by the
  law.
- The difference between the recovered discharge and the law (tank-mean depth) is, by range, −0.050 to +0.055 % in the pipe range,
  −0.098 to −0.052 % with the submerged weir, and −0.070 to −0.049 % in the weir range. In the weir range it is always smaller than
  the law because the representative cell sits on the water surface that falls towards the inlet and, after 180 minutes, is 0.1–0.3
  mm lower than the tank mean (Figure 2 (d); with the weir formula $`\Delta Q/Q = 1.5\,\Delta h_1/h_1`$, so at $`h_1`$ = 0.6 m,
  −0.2 mm corresponds to −0.05 %).
- The largest difference, −0.098 %, is in the interval from 90 to 92 minutes that contains the crossing $`h_1`$ = 1.25 m of the two
  formulas (the kink of the law). The scatter of the difference in the pipe range comes mainly from the sloshing of the level of
  the representative cell. That level oscillates around the tank mean by −5.5 to +10.6 mm in the first 10 minutes, −8.1 to +2.7 mm
  from 10 to 30 minutes and −2.0 to +1.0 mm from 60 to 120 minutes (the ledger holds instantaneous values every minute, so
  oscillations with shorter periods appear aliased).
- The tank-mean depth matches the drain curve within 0.3 mm (the difference is largest at 146 minutes, with the tank mean higher,
  because the discharge is slightly smaller than the law). After 4 hours the tank-mean depth is 0.4301 m and the drain curve
  0.4299 m.
- The cumulative volume V of the ledger is 28268.7 m³ after 4 hours, equal to the decrease of S × $`A_{total}`$ = 28268.7 m³ (86 %
  of the initial 33000 m³). All water that enters the downstream column leaves the domain.
- The depth ref_in of the representative cell falls below 2 m at 43 minutes, 1.25 m at 91 minutes (from the pipe formula to the weir
  formula), D = 1 m at 116 minutes (the top of the inlet emerges above the water surface) and 0.5 m at 214 minutes, and is 0.430 m
  after 4 hours.

## Limitations

- The discharge law of criteria 2 and 5 is the formula copied into `Check_culvert.py`. Only the range this case passes through is
  copied (free overflow with the outlet not submerged, culvert length 0, no opening rule or driftwood); when the formula of the law
  changes, the formula of the check is changed too. The drain curve (Figure 2 (c), (d)) is not judged.
- Because the downstream side is dry, submerged overflow ($`h_2/h_1 \ge 2/3`$), a submerged outlet
  ($`\eta_d > z_{out} + (d_c + D)/2`$), pipe friction ($`L > 0`$) and the step cap are not exercised. Reverse flow is used by
  [test/wqstruct](../../wqstruct/en/README.md), the weir coefficient `culv_cw` and the gate rule by
  [test/floors](../../floors/en/README.md), and debris accumulation at the inlet by configuration 6 of
  [test/driftwood](../../driftwood/en/README.md).
- The discharge law is evaluated with the level of one representative cell, so it is smaller than a discharge measured with the
  depth away from the inlet by the drawdown towards the inlet (0.05–0.07 % here with Δx = 10 m; the size depends on the grid and
  the discharge).
- The coefficients (0.35 of the weir, $`c_e`$ = 0.5) are empirical values, and this case only checks that the flow follows the
  formulas. The example [culvert_flume](../../../examples/culvert_flume/en/README.md) gives the difference from measurements in flume
  experiments. No comparison is made with discharges of real culverts.
- The transfer is done outside the momentum equations, so it is not included in the fluxes of flux lines (the discharge is read
  from the ledger; developer.md §22).

## How to run

```
make
./Run.sh            # serial (about 6 s of CPU on 1 thread); compares Log.txt with the reference (ULP = 0) and makes judgements 2–5
./Run_MPI.sh 2      # MPI (2 ranks; ./Run_MPI.sh 4 for 4 ranks); the same judgements as the serial run
python3 Fig.py      # draws Figures 1 and 2 in figs/ (python3 Fig.py en draws the English versions in en/figs/)
```

The reference is regenerated with `./Run.sh -u` only after a human has checked the results (absolute rule 1 of CLAUDE.md).
The nightly CI (rest-ref in `nightly.yml`) runs `Run.sh` and `Run_MPI.sh 2`.

| File | Contents |
|---|---|
| `param.txt` | The configuration (with a reference) |
| `data_culvert/` | Ground `z.txt`, initial depth `hinit.txt` and the stage cells `stage.txt` |
| `make_init.py` | Script that writes `data_culvert/` (the data are committed) |
| `Run.sh`, `Run_MPI.sh` | Run, comparison with the reference and the judgements of `Check_culvert.py` |
| `Check_culvert.py` | Judgements 2–5 (ledger and law, volume balance, monotonicity, difference from the law; standard library only) |
| `reference/` | `Log.txt` and `param.txt` to compare with, and the build record (`env/`) |
| `Fig.py` | Figures 1 and 2 (the setup from `param.txt` and `data_culvert/`, the results from `result/`) |
| `result/` | Results (`Log.txt`, the culvert ledger `structures/culvert0001.csv`, the fields at the start and after 4 hours) |

## Related documents

- [Internal hydraulic structures](../../../docs/en/users_guide/structure.md) — settings of the culvert (`&list_struct_culvert`) and the discharge ledger
- [Hydraulics of structures and boundaries](../../../docs/en/users_guide/hydraulics.md) §1 and §2 — Honma's weir formula and the three ranges of the culvert
- developer.md §22 (the family of internal hydraulic structures: the culvert discharge law, the equalisation cap and known compromises)
- [test/floors](../../floors/en/README.md), [test/wqstruct](../../wqstruct/en/README.md), [test/driftwood](../../driftwood/en/README.md)
- [Example culvert_flume](../../../examples/culvert_flume/en/README.md) — difference of the discharge law from flume experiments and from the discharge coefficients of the U.S. Geological Survey

## References

[^honma40]: Honma, M. (1940): Coefficient of discharge of low overflow weirs. *J. Jpn. Soc. Civil Eng.*, 26(6), 635–645; 26(9), 849–862 (in Japanese). (Honma formula; coefficients 0.35 and 0.91)
[^fhwa12]: Schall, J. D., Thompson, P. L., Zerges, S. M., Kilgore, R. T. and Morris, J. L. (2012): Hydraulic Design of Highway Culverts, 3rd ed. *FHWA Hydraulic Design Series*, 5 (HDS-5), FHWA-HIF-12-026. (entrance loss coefficients and pipe friction of culverts)
