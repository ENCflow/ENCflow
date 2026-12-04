# test/damwq — water-quality ledger of a dam (completely mixed) and a retention pond

> English mirror of test/damwq/README.md. The Japanese file is the master copy.

[日本語](../README.md)

On a closed slope covered with water of uniform concentration 100 mg/L, this check counts in the ledger `wq.csv` the mass
that moves to a dam (intake from a capture column, constant release) and to retention ponds (absorption up to the capacity),
and compares the closure of the ledger and the completely mixed analytical values (cumulative release 2700 g, pond 120 g,
dam mass = concentration × storage). The treatment is in "Reservoirs and retention ponds" of the
[water-quality](../../../docs/en/users_guide/wq.md#reservoirs-and-retention-ponds) chapter.

The ledger closes in every recorded row, and the cumulative release and the pond mass agree with the analytical values in
every printed digit (2700.0000 g, 120.00000 g). `Check_damwq.py` judges the closure of the last row and the uniformity of the
concentration at the last output. The agreement with the analytical values is kept by the comparison with the reference
`wq.csv` (ULP = 1).

## Setup

![Setup: plan, paths of the mass and long section](figs/setup.png)

**Figure 1** Setup. (a) Plan. Water 0.05 m deep with concentration 100 mg/L is placed on every cell of a slope that falls to
the east. Walls close all four sides. The column i = 36 is the capture column of the dam, which moves all water reaching it
into the dam. The dam releases a constant 5 L/s into the release cell (38, 10). The four columns east of the capture column
form the low end, a pool that receives the release. (b) Long section. The pond capacity is drawn as storage below the
ground. When the low end fills up to the ground of the capture column (dashed), its water touches the capture column and
returns to the dam (recirculation). (c) Paths of the mass and the ledger columns that count them.

| Item | Value |
|---|---|
| Domain | 40 m × 20 m (40 × 20 cells, Δx = Δy = 1 m). Walls on all four sides |
| Topography | uniform slope falling to the east (slope 0.1, z = 3.9 → 0.0 m; `data_damwq/z.txt`), uniform from north to south |
| Roughness | n = 0.03 |
| Initial state | depth 0.05 m on every cell, concentration `wq_c0` = 100 mg/L (total mass 4000 g) |
| Ponds | 24 cells at i = 15–18, j = 8–13, capacity 0.05 m (`data_damwq/rscap.txt`; 1.2 m³ in all) |
| Dam | capture column i = 36 of 20 cells (ground 0.4 m), release cell (38, 10). Constant release `f_dam_mode` = 1, `dam_q0` = 0.005 m³/s. Level and storage (0.4 m, 0 m³)–(1.5 m, 150 m³) |
| Water quality | no decay, settling or groundwater |
| Duration | dt = 0.1 s, 5400 s |
| Output | ledger `wq.csv` and dam ledger `dams/dam0001.csv` every 600 s, depth H and concentration C every 2700 s |

## Theory

**Closure of the ledger.** In a closed domain without decay, settling or groundwater, the mass only moves among three stores:
the surface, the dam and the ponds. In terms of the ledger columns (defined in "Output and monitoring" of the
[water-quality](../../../docs/en/users_guide/wq.md#output-and-monitoring) chapter):

```math
M_s(t) + M_d(t) + M_r(t) = M_0 = C_0\,h_0\,A = 100 \times 0.05 \times 800 = 4000\ \mathrm{g}
```

```math
M_d(t) = F_d(t) - F_o(t),
\qquad
M_r(t) = F_r(t)
```

**Complete mixing in the dam.** The storage of the dam is treated as one pool of uniform concentration (a completely mixed
reactor)[^chapra97]. The mass of the captured water is added to the pool, and the release carries the pool concentration
$`M_d/V`$ (§6 of [water-quality models](../../../docs/en/users_guide/wq_models.md#6-reservoirs-ponds-and-sewer-surcharge)).

```math
\frac{dV}{dt} = Q_{\mathrm{in}} - Q_0,
\qquad
\frac{dM_d}{dt} = C_{\mathrm{in}}\,Q_{\mathrm{in}} - \frac{M_d}{V}\,Q_0
```

If the captured water keeps the concentration $`C_{\mathrm{in}} = C_0`$, the two equations give
$`d(M_d - C_0V)/dt = -(Q_0/V)(M_d - C_0V)`$, and starting from an empty dam ($`M_d = V = 0`$), $`M_d = C_0 V`$ holds throughout.
The release has the concentration $`C_0`$, and its cumulative mass is set by the release rate alone.

```math
M_d(t) = C_0\,V(t),
\qquad
F_o(t) = C_0\,Q_0\,t = 100 \times 0.005 \times 5400 = 2700\ \mathrm{g}\quad (t = 5400\ \mathrm{s})
```

The dam is a bucket model that stores all water reaching the capture column and releases it by the operating rule; the flow on
the reservoir surface and the backwater are not solved (the [structures](../../../docs/en/users_guide/structure.md#dams-and-lakes-list_struct_dam)
chapter). $`V(t)`$ is the storage in the dam ledger `dams/dam0001.csv`.

**Absorption by the ponds.** Pond cells absorb surface water up to the capacity $`s_r`$ into separate storage and do not give it
back (overflow after the pond is full is not absorbed; the [geographic information](../../../docs/en/users_guide/geoinfo.md#ponds)
chapter). The mass moves in the same proportion as the water. With $`f`$ the depth absorbed in a step and $`h`$ the depth left,
the following part of the column mass $`c_q`$ of the cell moves to the pond (developer.md §30.7).

```math
\Delta m = c_q\,\frac{f}{h + f}\,\Delta x\,\Delta y
```

In this setup the initial water on the pond cells (0.05 m = the capacity) is absorbed at the start of the run, and the ponds
are full at once. Water coming from upslope flows over them.

```math
F_r = C_0 \sum_{\mathrm{pond}} s_r\,\Delta x\,\Delta y = 100 \times 24 \times 0.05 = 120\ \mathrm{g}
```

**Low end and recirculation.** All water reaching the capture column moves to the dam, so only the initial water and the
release collect in the four columns east of it (ground 0.3–0.0 m). The capacity up to the capture ground $`z_c`$ = 0.4 m and the
time to fill it are (an estimate from the input topography):

```math
V_{\mathrm{low}} = \sum_{i=37}^{40} (z_c - z_i)\,n_y\,\Delta x\,\Delta y = (0.1 + 0.2 + 0.3 + 0.4) \times 20 = 20\ \mathrm{m^3},
\qquad
t_{\mathrm{fill}} = \frac{V_{\mathrm{low}} - 4\ \mathrm{m^3}}{Q_0} = 3200\ \mathrm{s}
```

After that the water of the low end touches the capture column and returns to the dam, and capture balances release
($`Q_{\mathrm{in}} = Q_0`$).

**Concentration output.** The concentration map is the column mass divided by the depth; it is written as 0 on cells whose
depth is $`d_d`$ (`dd`, 1 mm by default) or less.

```math
C = c_q / h \quad (h > d_d),
\qquad
C = 0 \quad (h \le d_d)
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`M_s`$, $`M_d`$, $`M_r`$ | mass on the surface, in the dam and in the ponds (`mass_surface_g`, `mass_dam_g`, `mass_rs_g`) | g |
| $`F_d`$, $`F_o`$, $`F_r`$ | cumulative capture, release and pond absorption (`to_dam_g`, `rel_dam_g`, `to_rs_g`) | g |
| $`C_0`$ | initial concentration (100) | g/m³ = mg/L |
| $`h_0`$, $`A`$ | initial depth (0.05) and domain area (800) | m, m² |
| $`V`$ | storage of the dam | m³ |
| $`Q_{\mathrm{in}}`$, $`Q_0`$ | inflow to the dam and constant release (0.005) | m³/s |
| $`C_{\mathrm{in}}`$ | concentration of the captured water | g/m³ |
| $`s_r`$ | pond capacity (0.05) | m |
| $`c_q`$ | column mass | g/m² |
| $`f`$, $`h`$ | depth absorbed in a step and depth left | m |
| $`z_c`$, $`z_i`$ | ground of the capture column (0.4) and ground of column i | m |
| $`n_y`$ | number of rows (20) | — |
| $`d_d`$ | minimum depth for writing the concentration (0.001) | m |

## Pass criteria

`Run.sh` makes three judgements, and the case passes when all of them hold.

**1. Agreement with the reference** (`../Scripts/Run_case.sh`, `Compare_ref.sh`). Each number of `result/Log.txt` and
`result/wq.csv` is compared with the number at the same position in `reference/`. $`a`$ is the run value, $`b`$ the reference
value and $`q`$ the last printed digit of that number.

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) \le 1
```

The fourth whitespace-separated number (the Runge column of Log.txt and the `in_map_g` column of wq.csv, neither used for
judging) is not compared (`SKIPCOLS = 4`). The tolerance is one last digit (ULP = 1) because the storage height S in Log.txt
sits on a rounding boundary of the printout, and its last digit changes by one on machines with a different CPU
(developer.md §10). If `param.txt` differs from `reference/param.txt`, the comparison stops as impossible.

**2. The ledger closes** (`Check_damwq.py closure`). In the last row of `wq.csv` (t = 5400 s), the following two hold, and
$`F_d`$, $`F_o`$, $`F_r`$ and $`M_r`$ are all positive. The relative tolerance $`10^{-6}`$ is looser than the printout of the
ledger (8 significant digits).

```math
\left| M_s + M_d + M_r - 4000 \right| \le 10^{-6} \times 4000,
\qquad
\left| (F_d - F_o) - M_d \right| \le 10^{-6}\,F_d
```

**3. The concentration stays uniform** (`Check_damwq.py uniform`). In the last concentration output (the last `C0*.txt` in name
order, `result/C0002.txt`, t = 5400 s), every cell with a positive value satisfies the following. Cells written as 0 because
the depth is $`d_d`$ or less are not included.

```math
99.9 \le \min C,
\qquad
\max C \le 100.1 \quad (\mathrm{mg/L})
```

`Check_damwq.py` does not judge the analytical values of the cumulative release and the pond mass themselves (only that they
are positive). The values in the reference `wq.csv` agree with the analytical values in every printed digit, and item 1 keeps
that agreement.

## Results

![Results: mass in the stores, cumulative transfers, residuals of the identities, final concentration](figs/damwq.png)

**Figure 2** (a) Mass in the three stores and their sum. The crosses are $`C_0 V`$ from the storage in the dam ledger.
(b) Cumulative capture, release and pond absorption, and the analytical values (dashed, dotted). The vertical dotted line is
the estimated time when the low end fills (53 min). (c) Relative residuals of the ledger identities and the analytical values.
The grey band is the tolerance of item 2, which judges the last row. Points equal to the printed digits are placed at 1e-12.
(d) Concentration at the last output. The colour range is the tolerance of item 3. Grey cells have depths of 1 mm or less,
where the concentration is written as 0.

| Item | Run (t = 5400 s) | Analytical value, tolerance | Judgement |
|---|---|---|---|
| Sum of the three stores | 2041.6263 + 1838.3737 + 120.00000 = 4000.0000 g | 4000 g, difference up to 0.004 g | pass (item 2) |
| Capture − release and dam mass | 4538.3737 − 2700.0000 = 1838.3737 g and 1838.3737 g | difference up to 0.0045 g | pass (item 2) |
| Cumulative release | 2700.0000 g | 100 × 0.005 × 5400 = 2700 g | every printed digit agrees (kept by item 1) |
| Pond absorption and mass | 120.00000 g (both) | 100 × 1.2 = 120 g | every printed digit agrees (kept by item 1) |
| Dam mass and concentration × storage | 1838.3737 g and 100 × 18.383737 m³ | — | every printed digit agrees in all 10 rows (not judged) |
| Final concentration (80 cells with positive values) | 100.0000–100.0000 mg/L | 99.9–100.1 mg/L | pass (item 3) |
| Comparison with the reference | `Log.txt` and `wq.csv` both identical | up to one last digit | pass (item 1) |

- The two identities of the ledger hold to the printed digits in all 10 recorded rows (Figure 2 (c)). The sum in the 600 s
  row is 3999.99996 g, within the rounding of the last printed digit (0.0001 g).
- In the first flood within 10 minutes, 34.43 m³ of the 36 m³ of water on the capture column and upslope reaches the dam
  (`to_dam` = 3442.9937 g). The rest is the 1.2 m³ taken by the ponds and thin water left on the slope.
- Until 50 minutes nothing is captured; the dam mass falls by 300 g every 10 minutes through the release (storage
  31.43 → 19.43 m³), and the mass on the surface (the low end) rises by the same amount.
- The low end fills at about 53 minutes as estimated, and capture and release then balance at 5 L/s (Qin = Qout in
  `dam0001.csv`, storage 18.3837 m³). If the capture increment of 195.373 g between 50 and 60 minutes entered at 5 L/s, the
  recirculation began at 3209 s, close to the estimate of 3200 s.
- Of the final surface mass of 2041.6263 g, about 2005.6 g is in the 80 cells of the low end (level 0.4007 m, volume
  20.056 m³), and the other 36 g or so is thin water of 1 mm depth or less left on the slope and on the pond cells (700 cells).
  The concentration of the thin water is written as 0 and is outside item 3 (grey in Figure 2 (d)).
- Item 2 sees only the last row, and item 3 only the cells with a positive concentration. The intermediate rows and the
  concentration of the thin water are seen only by the comparison with the reference (item 1).

## Limitations

- The concentration is uniform everywhere, so the dilution of complete mixing (water of different concentrations mixing in
  the pool) is not checked. With $`C_{\mathrm{in}} = C_0`$, complete mixing and plug flow give the same release concentration.
- The dam is a bucket model that does not solve the flow on the reservoir surface or the backwater. The ponds only absorb and
  have no way back. Settling in the pool is not implemented (§6 of
  [water-quality models](../../../docs/en/users_guide/wq_models.md#6-reservoirs-ponds-and-sewer-surcharge)).
- Decay, spill, several outlets referring to one lake, and the fixed-level lake (whose inflow leaves the system) are not used.
  Dam operating rules are checked in [test/damops](../../damops/en/README.md), and the mass carried by pumps, culverts and
  diversions in [test/wqstruct](../../wqstruct/en/README.md).
- Restart is a computation not in Run.sh. developer.md §30.7 records that a run saved at 2700 s and continued to 5400 s
  matched the continuous run bit for bit in H, C and Log, and in every digit of `mass_dam`.

## How to run

```
make
./Run.sh            # serial (about 20 s of CPU on 1 thread). Compares with the reference (ULP = 1) and judges items 2 and 3
./Run_MPI.sh 2      # MPI (2 ranks; ./Run_MPI.sh 4 for 4 ranks)
python3 Fig.py      # draws Figures 1 and 2 in figs/ (English version: python3 Fig.py en, in en/figs/)
```

`Run_MPI.sh N` compares the `Log.txt` and `wq.csv` of an N-rank run with the same serial reference under the same condition
(ULP = 1, `SKIPCOLS = 4`) and judges item 2 (not item 3). For a bitwise check on the same machine, use `ULP=0 ./Run.sh`. The
nightly CI (`.github/workflows/nightly.yml`) runs `./Run.sh` and `./Run_MPI.sh` with 1, 2 and 4 ranks. The reference is
recreated with `./Run.sh -u` only after a person has checked the results (absolute rule 1 of CLAUDE.md).

| File | Contents |
|---|---|
| `param.txt` | parameters (capture column, release cell and operating rule of the dam, initial concentration) |
| `data_damwq/z.txt`, `rscap.txt` | ground level (slope 0.1 falling to the east) and pond capacity (0.05 m, 24 cells) |
| `Run.sh`, `Run_MPI.sh` | run and judgements (items 1–3 serial, items 1 and 2 with MPI) |
| `Check_damwq.py` | item 2 (`closure`) and item 3 (`uniform`) |
| `reference/` | the `Log.txt`, `wq.csv` and `param.txt` compared against, and the build record (`env/`) |
| `Fig.py` | Figures 1 and 2 |
| `result/` | results (`wq.csv`, `dams/dam0001.csv`, H and C at 0, 2700 and 5400 s and the final state `*9998`) |

## Related documents

- [Water quality](../../../docs/en/users_guide/wq.md) — "Reservoirs and retention ponds" and "Output and monitoring" (ledger columns)
- [Water-quality models](../../../docs/en/users_guide/wq_models.md) §6 — the completely mixed pool and the pond pool
- [Structures](../../../docs/en/users_guide/structure.md) — capture and operating rules of dams and lakes; the formulas are in §4 of [hydraulics of structures and boundaries](../../../docs/en/users_guide/hydraulics.md)
- [Geographic information](../../../docs/en/users_guide/geoinfo.md) — ponds (`fn_rscap`)
- developer.md §30.7 (implementation and verification of the completely mixed pool and the pond entrainment), §10 (why the reference comparison uses ULP = 1)
- [test/damops](../../damops/en/README.md), [test/wqstruct](../../wqstruct/en/README.md)

## References

[^chapra97]: Chapra, S. C. (1997): *Surface Water-Quality Modeling*. McGraw-Hill. (the standard textbook of water-quality modelling, including the mass balance of completely mixed lakes)
