# test/gwbed — analytical verification of the streambed exchange limit (f_gwbed)

> English mirror of test/gwbed/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A check of the streambed exchange limit (`f_gwbed = 1` in `&list_gwflow`,
[the groundwater chapter of the User's Guide](../../../docs/en/users_guide/gwflow.md#streambed-exchange-f_gwbed1-2-list_gwflow_bed),
developer.md §16.5), which gives the exchange between surface water and
soil-layer groundwater on channel-mask cells a limit per unit area k_bed.
It acts in two places: the vertical infiltration capacity of channel cells
is replaced by k_bed (losing side), and the edge discharge between channel
and non-channel cells in the lateral flow model is capped at
|q_k| ≤ k_bed·l_k·h_e (gaining and losing sides). Both are set up in
configurations whose behaviour is known analytically and are confirmed by
the reference comparison (configuration 1) and by the analytical
comparisons of `Check_gwbed.py` (three configurations).

The discrete forms of the leakance form (`f_gwbed = 2`; developer.md §157) are also compared with analytical
values in configurations 4 and 5. Laterally, the Darcy discharge of the edges between channel and non-channel
cells is multiplied by the series-resistance factor λd⊥/(λd⊥ + K_sh); vertically, the infiltration is
K_b + λh while the water table is deeper than M = K_b/λ below the bed (a disconnected river), and the cell is
filled from the surface water regardless of the infiltration capacity once the water table is within M (a
connected river). The comparison with the analytical solutions of bank storage during a flood is in
[test/gwbank](../../gwbank/en/README.md).

## Set-up

2 columns × 11 rows (Δx = Δy = 2 m). The rows are three identical
[floodplain, channel, floodplain] three-cell stacks separated by rows
outside the domain (rows 2, 6 and 10 are channel cells rw = 1, rows 4 and 8
are masked out). Three stacks are used so that the MPI band boundaries cross
channel/floodplain edges (2 rows per rank at np = 4).

| Configuration | File | Content |
|---|---|---|
| 1 gaining | `param.txt` | channel z = −3 m, floodplain 0 m, a levee (bank0 = 2, floodplain datum) separates the surface water. Uniform initial depth 1.2 m. Green-Ampt K_sv = 1e-2 m/s (psif = 0) + lateral K_sh = 0.1 m/s, soil 1 m, sy = 0.2, k_bed = 1e-3 m/s (3600 mm/h). dt = 0.25 s, 1800 s |
| 2 cut-off | `param_lined.txt` | configuration 1 with k_bed = 0 |
| 3 vertical | `param_vert.txt` | flat, no levee, no lateral flow. Initial depth 0.1 m, K_sv = 36 mm/h, k_bed = 3.6 mm/h. dt = 0.5 s, 3600 s |
| 4 leakance, lateral | `param_leak.txt` | configuration 1 with the streambed exchange in the leakance form (`f_gwbed = 2`). K_b = 2e-3 m/s (7200 mm/h), λ = 1e-3 1/s (86.4 1/day), M = K_b/λ = 2 m |
| 5 leakance, vertical | `param_leakvert.txt` | flat, no levee, no lateral flow, every cell a channel cell (`rw_all.txt`). Initial depth 0.5 m, K_b = 1e-5 m/s (36 mm/h), λ = 2e-5 1/s (1.728 1/day), M = 0.5 m. dt = 0.5 s, 7200 s |

**Analytical values of configuration 1.** The floodplain saturates within
20 s (capacity sd·sy = 0.2 m) and is refilled from its surface water every
step by exactly what it lost, so it is always saturated when the lateral
step runs (interface saturated thickness h_e = sd). The channel cells
saturate within about 200 s, after which every inflow exfiltrates to the
surface. The floodplain-to-channel head difference stays above 0.9 m, so the
Darcy discharge exceeds the cap by far and every edge discharge equals the
cap k_bed·l_k·sd exactly. Each floodplain cell is connected to the channel
by one axial and one diagonal edge and each channel cell by four edges
(l_ax = (1 − r/2)Δy, l_diag = (r/2)√(Δx² + Δy²), r = the default `gw_diagratio`
1/3 (from 2026-11-05; 2/(2 + √2) before); l_ax is the
passage width of the axial edge including the transfer of blocked diagonal
shares (`f_gw_opening = 1`, the default), which adds r/2 for the one diagonal
of each cell that points out of the domain; without the transfer it is
(1 − r)Δy), hence for t ≥ 300 s

- floodplain surface depth: dh/dt = −k_bed·sd·(l_ax + l_diag)/A = −5.345e-4 m/s
- channel surface depth: dh/dt = +2 k_bed·sd·(l_ax + l_diag)/A = +1.069e-3 m/s
- floodplain Hg = 0.2 − k_bed·sd·(l_ax + l_diag)·dt/A = 0.2 − 1.33629e-4 (constant),
  channel Hg = 0.2
- S_grnd = (12 × 0.19986637055078 + 6 × 0.2)/18 = 0.19991091370052 (constant),
  S_total = 1.2 unchanged

**Configuration 2.** The channel cells neither infiltrate nor exchange
laterally, so the channel Hg = 0 and h = 1.2 m stay unchanged for all time
and S_grnd = 12 × 0.2/18 after saturation. With f_gwbed = 0 the floodplain
groundwater would flow into the channel and exfiltrate, so this invariance
verifies the cut-off.

**Configuration 3.** The surface water remains for the whole run and the
capacity is never reached, so
S_grnd(t) = (12 K_sv + 6 k_bed) t / 18 = 7e-6 t (S_grnd(3600) = 0.0252 m).
On the flat bed the surface water flows from the channel cells (which
infiltrate less) to the floodplain, but the infiltration
min(K·dt, h, remaining capacity) = K·dt is unaffected.

**Configuration 4.** Laterally, the leakance form multiplies the Darcy discharge of the edges between channel
and non-channel cells by f = λd⊥/(λd⊥ + K_sh) (d⊥: the grid spacing normal to the interface; the distance
between centres for axial links and that distance/√2 for diagonal links, both Δy = 2 m on a square grid).
With K_sh = 0.1 m/s, f = 1/51. The water table of the channel cells starts 1 m (< M) below the bed, and they are
filled from the surface water at the first step as connected rivers. Once the floodplain has saturated (20 s),
the outflow of each floodplain cell is c·Δ (Δ = total-head difference between floodplain and channel,
c = f K_sh sd (l_ax/Δy + l_diag/Δs_diag)/A = 4.902e-4 1/s); the channel receives two cells' worth and
exfiltrates it, and the floodplain replaces what it lost from its surface water at the next step. Δ therefore
decreases geometrically, Δ ← Δ(1 − 3c dt) every step, and so does cap − S_grnd of the Log (= (2/3)c dt Δ).

**Configuration 5.** All cells are identical channel columns, so there is no surface flow. While the water
table is deeper than M below the bed (Hg < 0.1 m) the river is disconnected and the infiltration (K_b + λh)dt
gives h_n = (h0 + M)(1 − λdt)^n − M (the exact solution of the explicit scheme). At the step after the water
table comes within M of the bed (t = 5268 s), the column is filled from the surface water regardless of the
infiltration capacity (Hg = 0.2 m). `Check_gwbed.py` compares S_grnd with the same recurrence run in Python.

| File | Content |
|---|---|
| `Run.sh` / `Run_MPI.sh N` | compares Log.txt of configuration 1 with the reference (ULP = 0) → `Check_gwbed.py gain` → runs configurations 2 to 5 and `Check_gwbed.py lined` / `vert` / `leak` / `leakvert`. MPI runs configurations 1, 4 and 5; for 4 and 5, Log.txt (except the Runge column) is byte-compared with np = 1 of the same binary |
| `Check_gwbed.py {gain\|lined\|vert\|leak\|leakvert} <result>` | S_grnd and S_total of the Log (relative 1e-12), and the h increments and Hg of the probes (5-digit output; absolute 2e-5) against the analytical values. leak: the ratio of cap − S_grnd between outputs (relative 1e-8) and the head difference of the probes (absolute 1e-4); leakvert: S_grnd (relative 1e-10) |
| `Fig.py` | the figure below, `figs/gwbed.png` |

## Run

```bash
make
./Run.sh
./Run_MPI.sh 4
python3 Fig.py en   # en/figs/gwbed.png (without the argument: Japanese version in figs/)
```

## Figure

![Streambed exchange limit](figs/gwbed.png)

Left: probes of configuration 1. After saturation the channel depth (●)
grows at the analytical rate +1.069e-3 m/s (solid line) and the floodplain
(■) decreases at −5.345e-4 m/s (dashed line). With k_bed = 0 (green) the
channel depth stays at 1.2 m. Middle: S_grnd is constant after saturation,
0.19991091370 in configuration 1 (each of the 12 floodplain cells is short
by one step's loss of 1.33629e-4 m) and 12 × 0.2/18 in configuration 2.
Right: S_grnd of configuration 3 lies on 7e-6 t.

## Findings

| Check | Computed | Result |
|---|---|---|
| Config 1 S_grnd (t ≥ 300 s) | 0.19991091370052 (all 14 digits of the analytical value) | PASS |
| Config 1 channel / floodplain dh per 100 s | +0.10690 / −0.05345 (analytical ±2e-5) | PASS |
| Config 1 Hg (channel / floodplain) | 0.20000 / 0.19987 | PASS |
| Config 2 channel Hg, h and S_grnd | 0 / 1.2 unchanged, 0.13333333333333 | PASS |
| Config 3 S_grnd(3600) | 0.0252 = 7e-6 × 3600 (all digits) | PASS |
| Config 4 ratio of cap − S_grnd | (1 − 3c dt)^400 within a relative 2.1e-10 (c = 4.902e-4 1/s) | PASS |
| Config 4 head difference of the probes | within 8.3e-6 m of Δ(1 − 2c dt) | PASS |
| Config 5 S_grnd | relative 3.6e-13 from the recurrence; connects at t = 5268 s, 0.2 from 5400 s | PASS |
| Regression | Log.txt of configuration 1 matches the reference with ULP = 0 (serial, np = 1, 2, 4) | PASS |
| Parallel | the output of configurations 4 and 5 (Log.txt, distributions, probes) is byte-identical to the serial run for np = 1, 2, 4 | PASS |
