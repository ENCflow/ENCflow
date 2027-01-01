# test/crossing — rivers crossing at different levels: joining the cells before and after the crossing by a culvert

> English mirror of test/crossing/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Verification case for representing two rivers that cross one above the other by giving the crossing cells to one river
(river X) and joining the cells just before and just after the crossing of the other river (river Y) by a single culvert
("Rivers crossing at different levels" in
[Internal hydraulic structures](../../../docs/en/users_guide/structure.md#rivers-crossing-at-different-levels-inverted-siphons-aqueducts);
developer.md §161). `Check_crossing.py` checks that the depth of river X, which is still water, does not change at all
(the water of the two rivers does not mix), that the target discharge of the culvert follows the smaller of the Honma formula
and the equalisation cap, that the volume is conserved, and that the levels on both sides of river Y converge to equilibrium.
Two bad examples lacking the separation are run alongside, and the case checks that the depth of X does change in them (the
check catches the leak). There is no reference.

dem (separated by terrain) and bank (separated by virtual levee walls) give the same result: the depth of X stays 2.0000 m in
all 7 fields H, the target discharge on the 120 lines of the ledger agrees with the discharge law within the printed digits,
and the volume moved to the downstream reach of Y is 6749.97 m³ at 60 minutes (equilibrium: 6750 m³). In the bad examples
the depth of X changes by up to 0.14 m (touch) and up to 0.88 m (nowall).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: an east–west river X and a north–south river Y in a closed box of 41 × 41 cells. Y is split before and after the crossing and joined by a culvert. Longitudinal sections of the separation in the 4 configurations](figs/setup.webp)

**Figure 1** Setup. (a) Plan of the whole domain (bank). The shade is the initial depth, the thick lines are the virtual levee
walls (between channel cells and non-channel cells), and the dashed arrow is the culvert. (b) Close-up around the crossing:
the cell numbers (i, j), the inlet cells A and outlet cells B, and the representative cells (●) whose levels set the
discharge. (c)–(f) Longitudinal sections along the centre column of river Y, i = 21, with the initial water surface. dem
separates the rivers by 10 m of ground in the separator rows, bank by virtual levee walls (crest 6 m) on ground at 1 m. In
touch the Y cells of row j = 19 are also channel cells, and no wall stands between them and X. nowall has no levee, and the
separating ground of 1 m is below the water level.

| Item | Value |
|---|---|
| Domain, grid | 410 m × 410 m, 41 × 41 cells (Δx = 10 m). ENC grid |
| River X (occupies the crossing) | 3 rows j = 20..22 from the west end to the east end (123 cells). Bed 0 m |
| River Y (goes through the culvert) | 3 columns i = 20..22. Upstream reach j = 1..18 and downstream reach j = 24..41 (54 cells = 5400 m² each). Bed 0 m |
| Separation | Rows j = 19 and j = 23 (non-channel cells) |
| Culvert | Inlet (21, 18), (20, 18), (22, 18); outlet (21, 24), (20, 24), (22, 24) (the first cell is the representative cell). Width B = 2 m, height D = 5 m, invert 0 m, length 20 m. No gate, both directions |
| Boundaries | Walls on all four sides (no water leaves) |
| Initial state | Still water. X 2 m deep, upstream reach of Y 3 m, downstream reach 0.5 m. The land is dry |
| Roughness | Manning's n = 0.03 (uniform) |
| Time | Δt = 0.5 s, 3600 s |
| Output | Flow ledger `structures/culvert0001.csv` every 30 s, field H every 600 s (7 files), `Log.txt` every 60 s (S shown to all digits) |

| Configuration | Representation of the rivers | Separation | Criteria |
|---|---|---|---|
| `dem` | Terrain only (no channel model). Land at 10 m | Ground of the separator rows 10 m | 1–5 |
| `bank` | Channel cells of the channel mask `fn_rw`. Low land at 1 m around them | Virtual levee walls `bank0 = 5` (crest = 1 + 5 = 6 m) | 1–5 |
| `touch` (bad example) | Same as `bank` | The 3 Y cells of row j = 19 are also channel cells (initial depth 3 m). The upstream reach of Y touches X directly | 1', 3 |
| `nowall` (bad example) | Same as `bank` | No levee (`bank0` not given). The separating ground of 1 m is below the water level | 1', 3 |

`make_crossing.py` writes the input `data_crossing/` and the settings `p_<configuration>.txt` every time `Run.sh` runs.

## Theory

**Discharge law of the culvert.** The culvert sets the discharge from the higher, $`\eta_u`$, and the lower, $`\eta_d`$, of the
levels at the representative cells on the inlet and outlet sides. While the depth does not reach the section height D, it is
the weir form of the Honma formula[^honma40].

```math
Q_w =
\begin{cases}
0.35\,B\sqrt{2g}\,h_1^{3/2} & (h_2 < \tfrac{2}{3}\,h_1) \\
0.91\,B\sqrt{2g}\,h_2\sqrt{h_1 - h_2} & (h_2 \ge \tfrac{2}{3}\,h_1)
\end{cases}
\qquad h_1 = \eta_u - z_{in},\quad h_2 = \max(\eta_d - z_{in},\ 0)
```

In this case $`h_1`$ never exceeds the initial 3 m and never reaches D = 5 m, so the culvert never runs full (orifice
formula); it is always a free-surface weir.

**Equalisation cap.** The volume moved in one step is limited to what fills half of the level difference between the two
sides (a stabilisation original to ENCflow that prevents back-and-forth oscillation; developer.md §22).

```math
Q = \mathrm{sign}(\eta_{in} - \eta_{out})\,\min\!\left(Q_w,\ \frac{0.5\,A_h\,\lvert \eta_{in} - \eta_{out} \rvert}{\Delta t}\right),
\qquad A_h = \frac{A_{in}\,A_{out}}{A_{in} + A_{out}}
```

Moving a volume $`V`$ reduces the level difference by $`V/A_h`$. Here $`A_{in} = A_{out}`$ = 300 m² (3 cells), so $`A_h`$ =
150 m². At levels around 1.75 m the submerged weir formula $`0.91\,B\sqrt{2g}\,h_2\sqrt{\Delta\eta}`$ and the cap
$`0.5\,A_h\,\Delta\eta/\Delta t`$ are equal at $`\Delta\eta`$ ≈ 9 mm; for smaller level differences the cap sets the discharge.

**Transfer and conservation.** In every step $`Q\,\Delta t`$ is taken from the inlet cells and the same volume is added to
the outlet cells. No water enters the cells in between (the separators and X), and the total volume is conserved exactly. In
the closed box the cumulative volume $`V`$ of the ledger equals the gain of the downstream reach of Y and the loss of the
upstream reach.

```math
V(t) = \int_0^t Q\,dt = V_d(t) - h_d^0\,A_Y = h_u^0\,A_Y - V_u(t)
```

**Equilibrium.** The two sides of Y have the same area $`A_Y`$ and the same bed, so the level settles at the mean of the
initial depths, and the volume moved is as follows.

```math
\eta_\infty = \frac{h_u^0 + h_d^0}{2} = 1.75\ \mathrm{m},\qquad V_\infty = (h_u^0 - \eta_\infty)\,A_Y = 6750\ \mathrm{m^3}
```

**Two-tank ODE (reference).** Treating both sides of Y as level pools, the moved volume $`V`$ follows the equation below
(`Fig.py` solves it with the fourth-order Runge–Kutta method with a step of 0.5 s, without the cap). It is not used in the
criteria.

```math
\frac{dV}{dt} = Q_w\!\left(h_u^0 - \frac{V}{A_Y},\ h_d^0 + \frac{V}{A_Y}\right)
```

As the level difference becomes small, $`Q_w \propto \sqrt{\Delta\eta}`$, so $`V`$ reaches $`V_\infty`$ in a finite time
(12.0–12.5 minutes).

**Separation and false coupling.** X is still water with nothing acting on it from outside, so as long as the two rivers are
separated its depth does not move from 2 m at all. The virtual levee walls of the channel stand only on edges between channel
cells and non-channel cells (diagonals included), never on edges between two channel cells (developer.md §17). In touch the
upstream reach of Y and X meet as channel cells, and X, the upstream reach of Y and (through the culvert) the downstream reach
become one body of water. At rest the total volume of 44400 m³ (X 24600, upstream reach of Y 16200 plus 900 in row j = 19,
downstream reach 2700) spreads over a water surface of 23400 m² to a level of 1.897 m, and the depth of X falls by 0.10 m. In
nowall the water flows over the separators onto the land (ground 1 m); the volume of 43500 m³ spreads over the 231 channel
cells and the 1450 land cells to a level of 1.121 m, and the depth of X falls by 0.88 m (both are estimates from volume
conservation).

| Symbol | Meaning | Unit |
|---|---|---|
| $`Q`$ | Target discharge of the culvert (Qtarget of the ledger; + = inlet → outlet) | m³/s |
| $`Q_w`$ | Discharge of the Honma formula | m³/s |
| $`B`$, $`D`$ | Section width and height (2, 5) | m |
| $`g`$ | Gravitational acceleration (9.8) | m/s² |
| $`\eta_{in}`$, $`\eta_{out}`$ | Levels at the representative cells on the inlet and outlet sides (ref_in, ref_out of the ledger) | m |
| $`\eta_u`$, $`\eta_d`$ | The higher and the lower of $`\eta_{in}`$ and $`\eta_{out}`$ | m |
| $`h_1`$, $`h_2`$ | Upstream and downstream depths measured from the invert | m |
| $`z_{in}`$ | Inlet invert (0) | m |
| $`A_{in}`$, $`A_{out}`$ | Areas of the inlet and outlet cell groups (300 each) | m² |
| $`A_h`$ | $`A_{in} A_{out}/(A_{in} + A_{out})`$ (150) | m² |
| $`\Delta t`$ | Time step (0.5) | s |
| $`A_Y`$ | Area of one side of Y (5400) | m² |
| $`h_u^0`$, $`h_d^0`$ | Initial depths of the upstream and downstream reaches of Y (3, 0.5) | m |
| $`V`$ | Cumulative volume of the ledger (inlet → outlet) | m³ |
| $`V_u`$, $`V_d`$ | Volumes of the upstream and downstream reaches of Y from the fields H | m³ |
| $`\eta_\infty`$, $`V_\infty`$ | Equilibrium level and volume moved | m, m³ |

## Pass criteria

`Check_crossing.py` checks criteria 1–5 in dem and bank, and criteria 1' and 3 in touch and nowall. When all hold, `Run.sh`
prints `=== crossing verification PASS ===` and exits with 0.

**1. No false coupling** (dem, bank). Over every field H (`H0000`–`H0006`, printed as f12.4) and every cell of X (j = 20..22,
i = 1..41)

```math
\max \lvert h - 2 \rvert \le 0.00005\ \mathrm{m}
```

**1'. The false coupling is caught** (touch, nowall). The same quantity satisfies $`\max \lvert h - 2 \rvert > 0.1`$ m.

**2. Discharge law** (dem, bank). On every line of the ledger except the one at t = 0 (120 lines), the target discharge
$`Q_{target}`$ lies within the range of the discharge law (signed; the smaller of the Honma formula and the cap with
$`A_h`$ = 150 m²) evaluated at the 9 combinations of ref_in and ref_out of the same line shifted by the rounding of the print.

```math
\min_{a,b} Q(\eta_{in} + a,\ \eta_{out} + b) - \delta_Q \le Q_{target} \le \max_{a,b} Q(\eta_{in} + a,\ \eta_{out} + b) + \delta_Q
```

Here $`a \in \{-\delta_{in}, 0, \delta_{in}\}`$, $`b \in \{-\delta_{out}, 0, \delta_{out}\}`$, and $`\delta_x = 0.5 \times 10^{\lfloor \log_{10} \lvert x \rvert \rfloor - 7}`$
is half the last digit of the print with 8 significant digits (with a further margin of $`10^{-12}`$ at both ends). The
criterion passes when no line falls outside and at least one line has a non-zero discharge law.

**3. Conservation of volume** (all configurations). S (mean depth over all cells) on every line of `Log.txt` satisfies, with
the first value $`S_0`$,

```math
\max_n \lvert S_n - S_0 \rvert < 10^{-12}\ \mathrm{m}
```

**4. Closure of the ledger** (dem, bank). For each field H that has a ledger line at the same time (the 7 files from 0 to
3600 s)

```math
\max\left(\lvert V_d^H - h_d^0 A_Y - V \rvert,\ \lvert h_u^0 A_Y - V_u^H - V \rvert\right) < 0.5\ \mathrm{m^3}
```

holds, and at least 2 fields H are compared. The rounding of the printed H is at most 54 cells × 100 m² × 0.00005 m =
0.27 m³.

**5. Equilibrium** (dem, bank). On the last line of the ledger (60 minutes), $`\lvert \eta_{in} - \eta_{out} \rvert < 0.005`$ m
and $`\lvert V - 6750 \rvert < 1`$ m³.

`Run_MPI.sh N` runs the 4 configurations on N ranks (default 2) with the same criteria, also runs dem and bank on 1 rank, and
checks that `Log.txt`, the ledger and the last field `H0006.txt` are identical byte for byte between N ranks and 1 rank (with
N = 2 and 4 the inlet at j = 18 and the outlet at j = 24 fall in the bands of different ranks).

## Results

![Results: levels on both sides of river Y, ledger target discharge and the law, residual of criterion 2, closure of the ledger](figs/result.webp)

**Figure 2** Results of dem (bank is identical). (a) Levels at the representative cells (lines) and the mean levels of the
two sides of Y from the fields H (markers). The black lines are the two-tank ODE, the dotted line the equilibrium 1.75 m.
(b) Magnitude of the target discharge in the ledger (● inlet → outlet, ○ reverse) and the Honma formula (solid) and the cap
(dashed) evaluated at the representative-cell levels of the same line. The target discharge lies on the lower of the two
lines. (c) Residual of criterion 2 (difference from the law ÷ target discharge) and the tolerance of each line (grey).
(d) Differences of criterion 4 and the tolerance ±0.5 m³.

| Criterion | dem | bank | Pass condition |
|---|---|---|---|
| 1. Largest change of the depth of X | 0.0000 m (7 files) | 0.0000 m (7 files) | ≤ 0.00005 m |
| 2. Lines off the discharge law | 0 (of 120) | 0 (of 120) | 0 lines |
| 3. $`\max \lvert S - S_0 \rvert`$ | 0 (61 lines) | 0 (61 lines) | < 1e-12 m |
| 4. Largest closure difference of the ledger | 0.059 m³ (7 files) | 0.059 m³ (7 files) | < 0.5 m³ |
| 5. Level difference and volume on the last line | 0.0000 m, 6749.97 m³ | 0.0000 m, 6749.97 m³ | < 0.005 m, 6750 ± 1 m³ |

- In dem and bank, `Log.txt` and the 7 fields H are identical byte for byte, and the ledgers differ only in the last digit of
  Q (mean discharge over the interval) on 2 lines (28.0 and 50.0 minutes); V, Qtarget, ref_in and ref_out are the same. The
  separation is well above the water level, so a wall of terrain and a virtual levee wall give the same result.
- The largest target discharge is 15.33 m³/s at 0.5 minutes. The first 23 lines (0.5–11.5 minutes) are set by the Honma
  formula (12 lines free, 11 lines submerged from 6.5 minutes), and the 97 lines from 12.0 minutes are set by the cap.
- The moved volume reaches 99 % of 6750 m³ at 11.5 minutes, overshoots to 6767.39 m³ at 12.5 minutes (+17.39 m³ = 0.26 %) and
  comes back. Its difference from the two-tank ODE is −11.59 to +20.72 m³ (within 0.31 % of 6750 m³), and the ODE reaches
  6750 m³ between 12.0 and 12.5 minutes.
- The levels at the representative cells are not the pool means. At 0.5 minutes ref_out is 0.7283 m, 0.14 m above the
  downstream mean of 0.5854 m (from V of the ledger; the water welling up in the outlet cells forms a mound), and ref_in is
  2.9034 m, 1.1 cm below the upstream mean of 2.9146 m.
- After 30 minutes the water on both sides is still not fully at rest, and the levels at the representative cells swing
  between 1.7315 and 1.7838 m (seiches of the reaches of Y; the damping by roughness is slow). The level difference between the
  two representative cells stays at or below 0.084 mm, and the magnitude of the target discharge at or below 0.0127 m³/s.
  Criterion 5 looks only at the last line (level difference 0.023 mm, volume difference −0.026 m³).
- The tolerance of criterion 2 becomes wide on the later lines set by the cap. The level difference is of the order of 1e-5 m,
  so with the rounding of the print to 8 significant digits the law is fixed only to a relative width of 1e-3 to 0.3 after
  20 minutes (largest 0.33 at 54.0 minutes), and the residual reaches 0.98 times the tolerance at 47.0 minutes. On the later
  lines the criterion checks only as far as the printed digits allow.

![Results: largest change of the depth of river X in the 4 configurations, and maps of the change of depth at 60 minutes](figs/result_leak.webp)

**Figure 3** Change of the depth of river X. (a) Largest change of the depth of X, $`\max \lvert h - 2 \rvert`$, in each field H.
The grey area is the pass region of criterion 1' (above 0.1 m). (b)–(d) Change of depth from the start at 60 minutes (blue =
gain, orange = loss; ground colour = dry cells; the dashed frame is X).

| Configuration | Value of criterion 1' (largest change of the depth of X) | Time | Change of the depth of X at 60 minutes | Criterion 3 |
|---|---|---|---|---|
| touch | 0.1416 m | 20 minutes | −0.12 to −0.09 m | 0 (61 lines) |
| nowall | 0.8817 m | 10 minutes | −0.88 m | 0 (61 lines) |

- In touch the water of the upstream reach of Y flows into X through the channel cells of row j = 19, X and the upstream reach
  of Y become one body of water, and through the culvert it levels out with the downstream reach as well. At 60 minutes X is at
  1.88–1.91 m, swinging around the estimated rest level of 1.897 m (change of X −0.10 m). Against the threshold of 0.1 m of
  criterion 1', the change after the water settles is only 0.10 m, and the verdict rests on the maximum while the swings are
  large (0.1416 m at 20 minutes).
- In nowall the water flows over the separating ground of 1 m and spreads over all the land (17521 m³ on the land at
  60 minutes); the depth of X falls by 0.88 m within 10 minutes and stays there, levelling at the estimated 1.121 m (change
  −0.879 m).
- In both, S is constant to all digits (criterion 3). The mixing of the two rivers is not a volume error but a false coupling
  through the grid; criterion 3 cannot catch it, criteria 1 and 1' do.

## Limitations

- Only two rivers of still water. Rivers with flow (inflow from upstream, outflow downstream) and layouts that touch only
  diagonally are not checked ([open item 00bc](../../../docs/handoff/00bc.md)).
- The depth never reaches the section height, so the full-pipe flow (orifice formula) and pipe friction are not passed. Of the
  120 lines of the ledger, 97 are set by the cap and only the first 23 by the Honma formula. The discharge law in all three
  regimes is checked by [test/culvert](../../culvert/en/README.md).
- Criterion 1 looks at the 7 fields H, one every 10 minutes. The depth of X at the steps in between is not checked (the volume
  is checked every minute by criterion 3).
- In dem and bank the separation is well above the water level; a levee crest close to the water level (overtopping) is not
  covered.
- The culvert carries no momentum (no jet at the outlet) and does not represent delay and storage in the pipe (the estimate in
  developer.md §161.1). The discharge is set by the level of one representative cell and depends on the grid spacing (the
  difference in discharge due to the gap between the representative cell and the pool mean is in
  [test/floors](../../floors/en/README.md)).
- The aqueduct approximation (while the surface is free, the inlet weir formula without friction in the flume) is not checked.

## How to run

```
make
./Run.sh            # run and check the 4 configurations (about 1 minute or less on 1 thread)
./Run_MPI.sh 2      # run and check the 4 configurations on 2 ranks; dem and bank are also compared byte for byte with 1 rank
python3 Fig.py      # draw Figures 1–3 into figs/ (python3 Fig.py en draws the English version into en/figs/)
```

There is no reference. The verdict is given by `Check_crossing.py` (the exit code of `Run.sh` and `Run_MPI.sh`). The per-push
CI (`.github/workflows/ci.yml`) runs the serial `./Run.sh` and the MPI `./Run_MPI.sh 2`.

| File | Contents |
|---|---|
| `make_crossing.py` | Writes `data_crossing/` (ground elevation `z_*.txt`, channel masks `rw_*.txt`, initial depths `hinit_*.txt`) and the settings of the 4 configurations `p_<configuration>.txt` |
| `Run.sh`, `Run_MPI.sh` | Run and check (screen output in `Screen.log`) |
| `Check_crossing.py` | Criteria 1–5 and 1' |
| `Fig.py` | Figures 1–3 (drawn from `data_crossing/`, `p_<configuration>.txt` and `result_<configuration>/`) |
| `result_<configuration>/` | Results (`Log.txt`, fields `H0000`–`H0006`, flow ledger `structures/culvert0001.csv`, `FILENUMBER.csv`) |

## Related documents

- [Internal hydraulic structures](../../../docs/en/users_guide/structure.md#rivers-crossing-at-different-levels-inverted-siphons-aqueducts) —
  representing rivers crossing at different levels, what must be set, what cannot be done
- [Channels](../../../docs/en/users_guide/channel.md#levees-virtual-walls) — virtual levee walls
- [Explanation of the hydraulic laws of structures and boundaries](../../../docs/en/users_guide/hydraulics.md) §1, §2 — the
  Honma weir formula and the discharge law of culverts
- developer.md §161 (rivers crossing at different levels; §161.1 decisions, §161.3 this case), §22 (internal hydraulic
  structures; equalisation cap), §17 (virtual levee walls), §156 (flow ledger)
- [test/culvert](../../culvert/en/README.md), [test/floors](../../floors/en/README.md)

## References

[^honma40]: Honma, M. (1940): Coefficient of discharge of low overflow weirs. *J. Jpn. Soc. Civil Eng.*, 26(6), 635–645; 26(9), 849–862 (in Japanese). (Honma formula; coefficients 0.35 and 0.91)
