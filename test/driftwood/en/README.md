# test/driftwood — Driftwood (fn_driftwood): volume conservation, backwater from the drag of a jam, capture rules and the loss at a culvert inlet

> English mirror of test/driftwood/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case tests the driftwood module, which represents driftwood with raster fields (ledgers) of standing stock, floating
wood, deposited wood and jammed wood ([Driftwood](../../../docs/en/users_guide/driftwood.md)). On a slope with a slope break
(configurations 1–4), it checks that the volume is conserved among the ledgers for both generation paths (erosion
entrainment by a debris flow and hydraulic recruitment by a flood), and in configurations 2 and 4 it also checks that wood is
carried over the slope break onto the flat part. Configurations 7 and 7′ lower and raise the whole ground of configuration 1
uniformly by 1 m with a prescribed bed motion ([Prescribed bed motion](../../../docs/en/users_guide/bedmotion.md)) and check that
a rise or fall of the ground as a whole is not counted as erosion (the ledger stays that of configuration 1). In a straight
channel (configurations 5–5g), it compares
the backwater from the drag of the wood jammed at trap cells with the solution of the gradually-varied-flow equation with the
drag term added, and compares the jammed share with the solution of the capture rule. In a culvert drainage test
(configurations 6–6g), it compares the discharge obtained from the decrease of the storage with the discharge law including the
loss of the jam at the inlet, and for a culvert that draws part of the main flow (configuration 6h), it compares the share
jammed at the inlet with the share of the water drawn. Byte comparisons also check that a run split by a restart continues
unchanged, that explicitly written defaults give the same result, and that settings in which the jam does not act on the flow
give the same flow as a run without driftwood.

The volume residual is 5.3e-13 m³ or less (tolerances 1e-9 m³ and 2e-8 m³), and the net wood moved over the slope break onto
the flat part is 0.0166 m³ and 0.0135 m³ (threshold 0.001 m³). The ratios of the backwater rise are 1.0047 and
0.9864 (tolerance 1 ± 0.03), the jammed shares are 1.005–1.013 times the solutions (tolerance ±3 %), the largest differences of
the culvert discharge from the discharge law are 0.038 % and 0.113 % (tolerance 0.5 %), and the jammed share of configuration 6h
is 0.9983 times the share of the water drawn (tolerance ±1 %). The ledgers of configurations 7 and 7′, whose ground moves by 1 m,
agree with that of configuration 1 to the recorded digits (tolerance 1e-6 m³).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

### Configurations 1–4 and 7: slope with a slope break

![Setup: longitudinal section of the slope, ledgers and paths of driftwood](figs/setup.webp)

**Figure 1** (a) Longitudinal section (uniform in y). x < 30 m is a slope with tanθ = 0.4 and x ≥ 30 m is flat; walls close
all four sides. Configurations 1–3 rain uniformly on dry ground, and configuration 4 places a body of water 1.5 m deep (dashed).
The yellow strip is the flat part counted by check (3) (columns i ≥ 31, x ≥ 30 m); the slope break is the boundary between
the last slope cell i = 30 (z = 0.2 m) and i = 31. Configurations 7 and 7′ move the ground of the layout of configuration 1.
(b) Ledgers and paths.
The circled numbers are the path numbers of [Driftwood models explained](../../../docs/en/users_guide/driftwood_models.md) §1,
labelled with the configurations that use each path. Only the jammed wood acts on the flow.

| Item | Value |
|---|---|
| Domain | 60 m × 20 m (60 × 20 cells, Δx = 1 m); walls on all four sides (closed domain) |
| Ground | `slope_break`: z = 0.4 (30 − x) for x < 30 m (x at cell centres), z = 0 for x ≥ 30 m |
| Roughness | n = 0.03 |
| Forcing, initial state | configurations 1–3 and 7: uniform rain of 200 mm/h on dry ground; configuration 4: uniform depth 1.5 m, no rain |
| Standing stock | configurations 1–3 and 7: 0.01 m³/m² in all cells (12 m³ in total); configuration 4: the default 0.001 m³/m² (1.2 m³) |
| Ground motion | configuration 7 only (`fn_bedmotion`): all cells move by the same amount, 1 m between 5 and 25 s at a constant rate (1 mm per step) |
| Steep-slope gravity correction | `f_gravity_correction = 2` |
| Time | Δt = 0.02 s; configurations 1, 3 and 7 run 30 s, configurations 2 and 4 run 60 s; the final state is saved in `save*/` |
| Output | in `result*/`: maps (H and, depending on the configuration, Hd and Wd) and the ledger `driftwood.csv` every 5 s or 10 s |

| Config. | File | Generation path and log properties (specific gravity 0.5 in all) | Stopping (`dw_wstop`, `dw_vstop`) | Checks |
|---|---|---|---|---|
| 1 | `param.txt` | erosion entrainment once the erosion of the debris flow (`f_debris = 1`) exceeds the root depth `dw_droot` = 2 mm; diameter 0.02 m | 0.005 m/s, 0.02 m/s | (1), (2) |
| 2 | `param_flood.txt` | no bed change; hydraulic recruitment for H > 2 mm and V > 0.2 m/s (rate 2e-5 m/s); diameter 0.005 m | 0.005 m/s, 0.01 m/s | (1)–(3) |
| 3 | `param_rt1.txt` → `param_rt2.txt` | configuration 1 saved at 15 s, restored and continued to 30 s | — | byte comparison |
| 4 / 4′ | `param_min.txt` / `param_minx.txt` | empty `&list_driftwood` (defaults) / all defaults written out; hydraulic recruitment for H > 0.5 m and V > 1 m/s (rate 1e-5 m/s); no erosion entrainment because the bed does not move; diameter 0.3 m | 0.01 m/s, 0 | (1)–(3), byte comparison |
| 7 / 7′ | `param_sub.txt` / `param_up.txt` | configuration 1 + a subsidence of 1 m / an uplift of 1 m | as in configuration 1 | bedmotion |
| 7a → 7b | `param_subrt1.txt` → `param_subrt2.txt` | configuration 7 saved during the subsidence (15 s), restored and continued to 30 s | as in configuration 1 | byte comparison |

The thresholds and rates of configurations 1 and 2 are smoke-test values chosen to cause generation and deposition within a
short run; they are not recommended field values.

### Configurations 5–6h: straight channel and culverts

![Setup: straight channel and culvert drainage test](figs/setup_jam.webp)

**Figure 2** (a) Plan of the straight channel of configurations 5–5g and 6h (y stretched). The normal-flow discharge enters at
the west end of a channel 20 m wide between dry high ground, and the east edge is a free outflow. The stock of columns 21–30
becomes driftwood by hydraulic recruitment and reaches the trap cells of column 100 (the position of a bridge or an open sabo
dam). In configuration 6h, a culvert whose intake cell group is column 100 and whose outlet cell group is column 140 draws part
of the main flow, and the discharge is recorded at the 3 dotted sections (columns 90, 120 and 150). (b) Around the trap cells.
Check (4) uses the depth h_up of column 99 and the mean h_dn of columns 102–105. (c) Cross-section. (d) Plan of the drainage test
of configurations 6–6g. A single 1 m × 1 m culvert through an embankment drains an upstream pool 3 m deep into a downstream
column that is always dry (the same arrangement as [test/culvert](../../culvert/en/README.md)). Green marks the stock at the
inlet. (e) Longitudinal section along row 6.

| Item | Straight channel (configurations 5–5g, 6h) | Drainage test (configurations 6–6g) |
|---|---|---|
| Domain | 800 m × 40 m (160 × 8 cells, Δx = 5 m) | 120 m × 110 m (12 × 11 cells, Δx = 10 m) |
| Ground | channel on rows 3–6 (20 m wide), bed z = 10 − 0.002 x, dry ground +8 m on both banks | flat (z = 0); column 11 is an embankment (z = 10 m) |
| Roughness | n = 0.03 | n = 0.03 |
| Boundaries | section inflow of 94.654311 m³/s into the 4 west-end cells (the discharge of the normal depth 2.0 m); free outflow at the east edge | column 12 has a prescribed stage (stage −999 m = an outlet that is always dry); walls elsewhere |
| Initial state | depth 2.0 m in the channel; at rest in configurations 5–5g, normal-flow velocity 2.366358 m/s in 6h | depth 3 m in columns 1–10 (upstream pool) |
| Stock | 0.02 m³/m² in the channel of columns 21–30 (20 m³ in total) | 0.005 m³/m² at the inlet (10,6) (0.5 m³); 6a–6g: 0.0002 m³/m² in the 3 cells (10,5)–(10,7) (0.06 m³) |
| Log properties | diameter 0.3 m, specific gravity 0.5; hydraulic recruitment for H > 0.5 m and V > 0.5 m/s (rate 1e-4 m/s, 1e-5 m/s in 6h); `dw_wstop` = 0.01 m/s, `dw_vstop` = 0 | same diameter and specific gravity; hydraulic recruitment for H > 0.5 m and V > 0 (rate 1 m/s; all the stock is recruited by the first record) |
| Structures | the 4 channel cells of column 100 are trap cells (`fn_dwtrap`); 6h: a culvert (10 m wide × 1 m high, invert at the bed, length 0, entrance loss 0.5) | one culvert (1 m wide × 1 m high, invert 0, length 0, entrance loss 0.5); inlet (10,6) (3 cells in 6a–6g), outlet (12,6) |
| Time | Δt = 0.2 s, 40 minutes (60 minutes in 6h) | Δt = 0.5 s, 12 hours (6 hours in 6a–6g) |
| Output | maps (H, V, Hd, Wd, Wj; every 10 minutes, 60 minutes in 6h), the ledger every minute, and in 6h the discharge at the 3 sections (`fluxes/`) | `Log.txt` every 10 minutes (mean depth S to 14 decimals), the ledger every 5 minutes (10 minutes in 6b–6d), the structure record |

| Config. | File | Capture ratio E | Action on the flow | Checks |
|---|---|---|---|---|
| 5 | `param_jam.txt` | 1 | yes (default `dw_jamcd` = 1.0, `dw_jamphi` = 0.3) | jam |
| 5a | `param_jamcap.txt` | 1 | yes (`dw_jamcd` = 2.0, `dw_jamphi` = 0.02; the packing limit is active) | jam |
| 5b → 5c | `param_jamrt1.txt` → `param_jamrt2.txt` | 1 | yes; configuration 5 saved at 20 minutes and continued | byte comparison |
| 5d | `param_jamoff.txt` | 0.3 | none (`f_dwjam = 0`) | ratio |
| 5e | `param_jamnone.txt` | — (no driftwood) | — | byte comparison of the flow with 5d |
| 5f | `param_jamgrow.txt` | 0.3, `dw_jamgrow` = 0.2 | none | grow |
| 5g | `param_jamgrow2.txt` | 0.3, `dw_jamgrow` = 0.02 | none | grow |

| Config. | File | Jam and settings | Checks |
|---|---|---|---|
| 6 | `param_jamculv.txt` | 0.5 m³ at a 1-cell inlet (large jam) | culv |
| 6a | `param_jamculv3.txt` | 0.06 m³ at a 3-cell intake group (small jam) | culv (both full-pipe and weir) |
| 6b | `param_jamculvoff.txt` | layout of 6a with `culv_jam = 0` | byte comparison of the flow with 6d, ledger |
| 6c | `param_jamculvled.txt` | layout of 6a with `culv_jam = 1` and `f_dwjam = 0` | byte comparison of the flow with 6d, ledger |
| 6d | `param_jamculvnone.txt` | no driftwood (the culvert of 6a) | baseline of the comparison |
| 6e | `param_jamculvbad.txt` | `culv_jam = 1` without the driftwood module | stops at the initialization |
| 6f → 6g | `param_jamculvrt1.txt` → `param_jamculvrt2.txt` | 6a saved at 3 hours and continued | byte comparison with 6a |
| 6h | `param_jamculvshare.txt` | a culvert drawing about 15 % of the main flow in the straight channel, `culv_jam = 1` and `f_dwjam = 0`; the wood is generated over 2000 s | share |

## Theory

**Ledgers and volume.** The standing stock $`w_{st}`$ does not move; once recruited it becomes floating wood $`h_d`$. Only
$`h_d`$ is advected with the water (with the water-sediment mixture in a debris flow); it moves to the deposited wood $`w_d`$ in
shallow or slow places, and to the jammed wood $`w_j`$ at trap cells and culvert inlets. The conditions of the paths are as
follows, and a transfer at a rate $`\dot w`$ moves $`\Delta = \min(\dot w\,\Delta t,\ R)`$ per step ($`R`$ is what remains in the
source ledger).

| Path | Condition | Transfer |
|---|---|---|
| ① hydraulic recruitment $`w_{st} \to h_d`$ | $`H >`$ `dw_hrec` and $`V >`$ `dw_vrec` | rate `dw_wrec` |
| ② erosion entrainment $`w_{st} \to h_d`$ | $`z_{ref} - z >`$ `dw_droot` | all that remains |
| ③ stopping and deposition $`h_d \to w_d`$ | all if $`h \le d_d`$; otherwise if $`H < h_f`$ or $`V <`$ `dw_vstop` | rate `dw_wstop` |
| ⑤ capture $`h_d \to w_j`$ | trap cells, culvert inlets | the capture rules below |

$`H`$ is the mixture flow depth, $`V`$ the cell speed, $`z_{ref}`$ the initial ground level (including the displacement of the
prescribed bed motion) and $`d_d`$ the dry depth. No configuration uses path ④ (re-floating). No configuration gives a void ratio or a channel width ($`g_v = w_{frac} = 1`$), so
the volume in the domain is

```math
M = \Delta x^2 \sum_{i,j}\left(w_{st} + h_d + w_d + w_j\right)
```

All transfers move volume between ledgers, so in the closed domain (configurations 1–4) and in configurations 5 and 5a, where
all the wood stops at the trap cells, $`M`$ stays equal to the initial volume of the stock
([Driftwood models explained](../../../docs/en/users_guide/driftwood_models.md) §1 and §3). This test does not compare the
amounts of generation and deposition with a solution; it checks conservation and that the paths work. The driftwood only reads
the flow; only the jammed wood acts on the flow (the drag at trap cells with `f_dwjam = 1` and the loss at the inlet of a culvert
with `culv_jam = 1`).

**Motion of the ground as a whole.** In the subsidence or uplift of an earthquake, the trees and their roots move with the ground,
so the displacement is neither erosion nor deposition. The displacement that the prescribed bed motion adds to the ground level
$`z`$ is also added to the reference $`z_{ref}`$ from which erosion is measured, and the quantity $`z_{ref} - z`$ of path ② does
not change. When all cells move by the same amount, the slopes of the ground and of the water surface and the depth do not change,
so the flow, the erosion and the driftwood ledger are those of the run without the motion. Configurations 7 and 7′ compare this
with configuration 1.

**Draft.** The draft $`h_f`$ used in the stopping test is the solution of the buoyancy balance of a horizontal cylinder of
diameter $`d`$ and specific gravity $`s_g`$ (submerged share of the cross-section = specific gravity)[^braudrick00]. With the
central angle $`\theta`$ of the submerged segment,

```math
\frac{\theta - \sin\theta}{2\pi} = s_g,
\qquad
h_f = \frac{d}{2}\left(1 - \cos\frac{\theta}{2}\right)
```

and with $`s_g = 0.5`$ in this test, $`\theta = \pi`$ and $`h_f = d/2`$ (0.01 m in configuration 1, 2.5 mm in configuration 2,
0.15 m in configurations 4–6h).

**Capture rule (ENCflow's own).** The capture ratio $`E`$ is the share of the wood that stops at a trap cell when it passes the cell once.
Treating the cell as well mixed, with capture proceeding at a constant rate during the residence time $`\Delta x/\lvert V\rvert`$,
the capture per step is

```math
\Delta = h_d\,\frac{r}{1 + r},
\qquad
r = \frac{E}{1 - E}\,\frac{\lvert V\rvert\,\Delta t}{\Delta x}
```

($`E \ge 1`$ takes all of $`h_d`$ at that moment). In uniform steady flow along a grid axis, the captured share equals $`E`$.
Configuration 5d, where the jam does not act on the flow, compares the ratio of the jammed volume $`V_j`$ to the generated volume
$`V_{\mathrm{rec}}`$ with $`E`$.

**Capture that rises as the jam grows (ENCflow's own).** Given `dw_jamgrow` = $`w_{\text{full}}`$, the capture ratio becomes a
function of the jam in the cell, $`E_{\text{eff}}(w_j) = E + (1 - E)\min(w_j/w_{\text{full}},\ 1)`$. With $`A`$ the accumulated
wood arriving per unit trap-cell area, $`dw_j/dA = E_{\text{eff}}(w_j)`$, and the solution with $`w_j(0) = 0`$ is

```math
w_j = \frac{E\,w_{\text{full}}}{1 - E}\left[\exp\!\left(\frac{(1 - E)\,A}{w_{\text{full}}}\right) - 1\right]\quad (A \le A^*),
\qquad
w_j = w_{\text{full}} + (A - A^*)\quad (A > A^*),
\qquad
A^* = \frac{w_{\text{full}}}{1 - E}\ln\frac{1}{E}
```

All 20 m³ of wood pass the 4 trap cells (100 m²) once, so $`A`$ = 0.2 m³/m², and the jammed share $`w_j/A`$ is 0.4345 for
$`w_{\text{full}}`$ = 0.2 ($`A^*`$ = 0.344 m³/m² is not reached; configuration 5f) and 0.9280 for 0.02 (the capture ratio
reaches 1 at $`A^*`$ = 0.034 m³/m², and everything is caught after that; configuration 5g).

**Drag of the jam and backwater (form of the formula from the literature[^follett20], discretization ENCflow's own).** The jam
is treated as a porous obstruction, and a drag set by the log diameter and the packing ratio enters the momentum equation as a
semi-implicit term. The drag term at an edge is

```math
F_{\text{jam}} = -\,\kappa_0\min\!\left(\frac{w_e}{h_e},\ \varphi\right)\lvert\mathbf{V}\rvert_e,
\qquad
\kappa_0 = \frac{2\,C_D}{\pi\,d\,(1 - \varphi)^3}
```

where $`w_e`$ is the mean of $`w_j`$ in the cells on both sides of the edge and $`h_e`$ the edge depth used in the friction term.
The $`\min`$ expresses that jammed wood that does not fit into the water column adds no drag. In steady one-dimensional flow,
the gradually-varied-flow equation gains one term.

```math
\frac{dh}{dx} = \frac{S_0 - \dfrac{n^2 q^2}{h^{10/3}} - \kappa_0\min\!\left(\dfrac{w}{h},\ \varphi\right)\dfrac{q^2}{g\,h^2}}{1 - \dfrac{q^2}{g\,h^3}}
```

The jam $`w_j`$ of a trap cell acts on both of its edges with $`w = w_j/2`$ each. Check (4) integrates this equation upstream
from the depth $`h_{dn}`$ downstream of the jam over a length $`2\Delta x`$ and compares the result $`h_{ana}`$ with the depth just
upstream of the jam. $`\kappa_0`$ is 6.1868 m⁻¹ in configuration 5 (default $`C_D`$ = 1.0, $`\varphi`$ = 0.3) and 4.5093 m⁻¹ in
5a ($`C_D`$ = 2.0, $`\varphi`$ = 0.02). The 20 m³ jam is $`w_j`$ = 0.2 m per trap cell, so $`w/h`$ at the edges is about
0.03–0.04: the limit $`\varphi`$ is not active in 5 and is active in 5a. The normal flow is subcritical with $`h`$ = 2.0 m,
$`q`$ = 4.7327 m²/s, $`V`$ = 2.3664 m/s and Froude number 0.535.

**Capture at a culvert inlet (ENCflow's own).** A culvert does not pass driftwood; the wood that would have entered with the
water collects at the inlet. In every step, in each cell of the intake cell group, the same share of the floating wood $`h_d`$
as of the water drawn by the culvert moves to $`w_j`$ (left formula below; $`\Delta h`$ is the depth drawn from the cell and
$`h`$ the depth after drawing). This capture does not change the wood concentration of the cell (per unit water volume), so in
steady flow the concentration of the intake cells equals the incoming concentration, and when all the wood passes the intake
cell group once, the jammed share equals the ratio of discharges (right formula).

```math
\Delta w_j = h_d\,\frac{\Delta h}{h + \Delta h},
\qquad
\frac{V_j}{V_{\mathrm{rec}}} = \frac{Q_c}{Q_{\mathrm{in}}}
```

$`Q_{\mathrm{in}}`$ is the discharge entering the intake cell group from upstream and $`Q_c`$ the culvert discharge (configuration
6h). Configurations 6 and 6a, which drain an upstream pool through a single culvert, correspond to $`Q_c = Q_{\mathrm{in}}`$, and
everything jams.

**Loss of the jam at the inlet (ENCflow's own).** The opening $`B \times D`$ is taken to be covered by a jam of packing ratio
$`\varphi`$, and the solid volume $`V_j`$ of the jam becomes a loss coefficient on the velocity in the opening,
$`C_A = 2\kappa_0 V_j/(BD)`$. The discharge law is the weir formula[^honma40] and the full-pipe formula (downstream head at the
outlet invert + $`(d_c + D)/2`$[^fhwa12]) of [test/culvert](../../culvert/en/README.md) with $`C_A`$ inserted. In full-pipe flow
it is added to the sum of losses in the energy equation; in weir flow a loss $`C_A u_c^2/2g`$ is assumed upstream of the
critical section, which multiplies the discharge by $`(1 + C_A/3)^{-3/2}`$. With a dry downstream side and a culvert of length 0,
for an upstream depth $`h_1`$,

```math
Q_w = 0.35\,B\,h_1\sqrt{2 g h_1}\left(1 + \frac{C_A}{3}\right)^{-3/2},
\qquad
Q_p = BD\sqrt{\frac{2g}{1 + c_e + C_A}}\,\sqrt{h_1 - \frac{d_c + D}{2}},
\qquad
d_c = \min\!\left(D,\ \left(\frac{Q_w^2}{g B^2}\right)^{1/3}\right)
```

and $`Q = Q_w`$ ($`h_1 < D`$) or $`\min(Q_w, Q_p)`$ ($`h_1 \ge D`$). With $`\kappa_0`$ = 6.1868 m⁻¹, the 0.5 m³ of configuration 6
gives $`C_A`$ = 6.1868 (weir × 0.1866, full pipe × 0.4417), and the 0.06 m³ of 6a gives 0.7424 (× 0.7177, × 0.8179). The full-pipe
formula starts to govern at $`h_1`$ = 1.250 m without a jam and 1.836 m in 6a; in 6 the weir formula alone governs for
$`h_1`$ ≤ 3 m (values obtained from the discharge law).

**Discharge in the drainage test.** The embankment and the downstream column are dry, so the water is only in the upstream pool
(area $`A_{up}`$ = 11000 m²), and the upstream depth $`h_1 = S A_{tot}/A_{up}`$ and the discharge $`Q = -A_{tot}\,\Delta S/\Delta t`$
follow from the mean depth $`S`$ in `Log.txt` (the mean over the domain $`A_{tot}`$ = 13200 m²). Since the downstream side is
dry, the discharge is a function of $`h_1`$ and the jam $`V_j(t)`$ at that time only, and $`Q`$ per output interval can be compared
directly with the discharge law.

| Symbol | Meaning | Unit |
|---|---|---|
| $`w_{st}`$, $`h_d`$, $`w_d`$, $`w_j`$ | standing stock, floating wood, deposited wood, jammed wood (column volume per cell area) | m³/m² |
| $`M`$, $`V_{\mathrm{rec}}`$, $`V_j`$ | volume in the domain, generated volume (`rec_hyd_m3` in the ledger), solid volume of the jam (`trap_m3`, `vol_jam_m3`) | m³ |
| $`H`$, $`h`$, $`V`$ | mixture flow depth, water depth, speed | m, m, m/s |
| $`z`$, $`z_{ref}`$ | ground level, reference level from which erosion is measured (initial ground level + displacement of the prescribed bed motion) | m |
| $`d`$, $`s_g`$, $`h_f`$, $`\theta`$ | log diameter, specific gravity, draft, central angle of the submerged segment | m, —, m, rad |
| $`E`$, $`E_{\text{eff}}`$, $`w_{\text{full}}`$ | capture ratio, capture ratio depending on the jam, jam at which the capture ratio reaches 1 (`dw_jamgrow`) | —, —, m |
| $`A`$, $`A^*`$ | accumulated wood arriving per unit trap-cell area, amount arriving before the capture ratio reaches 1 | m³/m² |
| $`\kappa_0`$, $`C_D`$, $`\varphi`$ | coefficient of the drag term of the jam, drag coefficient (`dw_jamcd`), packing ratio (`dw_jamphi`) | m⁻¹, —, — |
| $`w_e`$, $`h_e`$, $`w`$ | jam and depth at an edge, jam in the gradually-varied-flow equation | m |
| $`q`$, $`n`$, $`S_0`$, $`g`$ | unit discharge, roughness, bed slope, gravity (9.8) | m²/s, $`\mathrm{s\,m^{-1/3}}`$, —, m/s² |
| $`B`$, $`D`$, $`c_e`$, $`C_A`$ | width and height of the culvert, entrance loss coefficient, loss coefficient of the jam | m, m, —, — |
| $`h_1`$, $`d_c`$, $`Q_w`$, $`Q_p`$ | upstream depth, critical depth, weir and full-pipe discharges | m, m, m³/s |
| $`Q_c`$, $`Q_{\mathrm{in}}`$ | culvert discharge, discharge entering the intake cell group from upstream | m³/s |
| $`S`$, $`A_{tot}`$, $`A_{up}`$ | mean depth (`Log.txt`), areas of the domain and of the upstream pool | m, m² |

## Pass criteria

### Check_driftwood.py (configurations 1, 2 and 4)

`Check_driftwood.py <save> [stock0] [--no-transfer]` reads $`h_d`$, $`w_d`$ and $`w_{st}`$ of the final state from `<save>/driftwood.dat` and judges
sums over all cells $`k`$ ($`n_x n_y`$ = 1200). $`s_0`$ is the initial standing stock (0.01 in configurations 1 and 2, 0.001 m³/m²
given as the argument in configuration 4). The sums are in m·cell (the same as m³ since the cell area is 1 m²).

1. Volume conservation: $`\lvert \sum_k (h_{d,k} + w_{d,k} + w_{st,k}) - s_0 n_x n_y\rvert < 10^{-9}`$.
2. Recruitment and deposition happen: $`s_0 n_x n_y - \sum_k w_{st,k} > 10^{-3}`$ and $`\sum_k w_{d,k} > 10^{-3}`$.
3. Wood is carried from the slope onto the flat part: $`\sum_{i \ge 31} (h_d + w_d) - \sum_{i \ge 31} (s_0 - w_{st}) > 10^{-3}`$.
   The sums are over all cells of the flat part (columns $`i \ge 31`$), and the second term is the volume recruited on the flat
   part. In the closed domain the volume changes only by transfers among the ledgers and between cells (the conservation of
   (1)), so this difference equals the net volume moved from the slope onto the flat part across the boundary between columns 30
   and 31 (the slope break), and recruitment on the flat part does not affect it. In configuration 1 the wood does not pass the
   slope break (see the results), so `--no-transfer` makes the script only print the value.

### Check_bedmotion.py (configurations 7 and 7′)

`Check_bedmotion.py <result> <save> <D>` (−1 for 7, 1 m for 7′) compares with `result/` and `save/` of configuration 1. The
subscript 1 denotes the values of configuration 1.

1. Ledger: over all lines from 0 to 30 s (every 5 s), the largest difference from configuration 1 of the volume recruited by erosion
   entrainment (`rec_ero_m3`) and of the remaining stock (`vol_stock_m3`) is less than $`10^{-6}`$ m³. The script also checks that
   the volume recruited in configuration 1 exceeds $`10^{-3}`$ m³.
2. Final driftwood: over all cells, the largest difference from configuration 1 of $`h_d`$, $`w_d`$ and $`w_{st}`$ is less than
   $`10^{-9}`$ m³/m².
3. Final ground and depth: over all cells, $`\max\lvert z - (z_1 + D)\rvert < 10^{-9}`$ m and
   $`\max\lvert h - h_1\rvert < 10^{-9}`$ m.

### Check_woodjam.py (configurations 5–6h)

The ledger values are `rec_hyd_m3` ($`V_{\mathrm{rec}}`$), `trap_m3`, `vol_jam_m3`, `vol_float_m3` and `vol_stock_m3` in the last
line of `result*/driftwood.csv`. $`V_0`$ = 20 m³ is the whole stock of the straight channel.

**jam (configurations 5 and 5a).** `Check_woodjam.py jam <result> <save> [C_D φ]` (2.0 and 0.02 for 5a).

1. Volume conservation: with the sums of `<save>/driftwood.dat`, $`\lvert M - V_0\rvert < 10^{-9}\,V_0`$.
2. Ledger: `trap_m3` and `vol_jam_m3` both differ from $`V_0`$ by less than $`10^{-6}\,V_0`$.
3. Steady state: over all cells of the 4 channel rows, the largest depth difference between the last 2 outputs (30 and 40
   minutes) is less than $`10^{-3}`$ m.
4. Backwater: with means over the 4 channel cells, $`h_{up}`$ = depth of column 99, $`h_{dn}`$ = mean depth of columns 102–105 and
   $`w_j`$ = jam of column 100; with $`h_{ana}`$ the value obtained by integrating the gradually-varied-flow equation above
   upstream from $`h_{dn}`$ over a length $`2\Delta x`$ with $`w = w_j/2`$ (4th-order Runge–Kutta),
   $`\lvert (h_{up} - h_{dn})/(h_{ana} - h_{dn}) - 1\rvert < 0.03`$.

**ratio (configuration 5d).** `Check_woodjam.py ratio <result> 0.3`.

1. $`\lvert (V_j/V_{\mathrm{rec}})/E - 1\rvert < 0.03`$ ($`V_j`$ = `trap_m3`).
2. No wood is left at the end: `vol_float_m3` < $`10^{-6}\,V_0`$ and `vol_stock_m3` = 0.

**grow (configurations 5f and 5g).** `Check_woodjam.py grow <result> 0.3 <w_full>` (0.2 and 0.02).

1. With $`A = V_{\mathrm{rec}}/(4\Delta x^2)`$, $`\lvert (V_j/V_{\mathrm{rec}})/(w_j(A)/A) - 1\rvert < 0.03`$ ($`w_j(A)`$ is the
   solution above).
2. The same as item 2 of ratio.

**culv (configurations 6 and 6a).** `Check_woodjam.py culv <result> <V_j> [both]` (0.5 for 6; 0.06 and both for 6a).

1. Ledger: `trap_m3` and `vol_jam_m3` both differ from $`V_j`$ by less than $`10^{-6}\,V_j`$, `vol_float_m3` < $`10^{-6}\,V_j`$, and
   `vol_stock_m3` = 0.
2. Discharge law: for each interval $`k`$ of the `Log.txt` output (every 600 s), $`Q_k = -A_{tot}(S_{k+1} - S_k)/(t_{k+1} - t_k)`$
   is compared with the Simpson mean $`\bar Q_{\mathrm{law},k}`$ of the discharge law over the ends and the midpoint of the
   interval, with $`h_1`$ and $`C_A(t) = 2\kappa_0 V_j(t)/(BD)`$ ($`V_j(t)`$ is the `vol_jam_m3` time series of the ledger); over all
   intervals except the first (0–600 s; start of the flow and of the jam), $`\max_k \lvert Q_k/\bar Q_{\mathrm{law},k} - 1\rvert < 0.005`$.
3. Sensitivity: with the Simpson mean $`\bar Q_{0,k}`$ of the discharge law without a jam ($`C_A`$ = 0),
   $`\max_k Q_k/\bar Q_{0,k} < 0.95`$. With both, at least one interval each in which the full-pipe formula and the weir formula
   govern at the midpoint of the interval.

**share (configuration 6h).** `Check_woodjam.py share <result>`. With the discharges in the last line of the section records
(`fluxes/`), $`Q_{\mathrm{in}}`$ = column 90, $`Q_c = Q_{\mathrm{in}} - Q_{120}`$ ($`Q_{120}`$ at column 120) and $`Q_{dn}`$ = column 150:

1. $`\lvert (V_j/V_{\mathrm{rec}})/(Q_c/Q_{\mathrm{in}}) - 1\rvert < 0.01`$, $`0.05 < Q_c/Q_{\mathrm{in}} < 0.5`$ and
   $`\lvert Q_{dn}/Q_{\mathrm{in}} - 1\rvert < 10^{-4}`$.
2. The same as item 2 of ratio.

### Byte comparisons and the stop check in Run.sh

`Run.sh` compares the following pairs with `cmp` and requires identical bytes.

| Pair | Files | What it checks |
|---|---|---|
| configurations 3 and 1 | `driftwood.dat` and `state.dat` of `save_rt/` and `save/` | split continuation by a restart |
| configurations 7b and 7 | `driftwood.dat` and `state.dat` of `save_subrt/` and `save_sub/` | restart during the subsidence (the reference level $`z_{ref}`$ is saved) |
| configurations 4 and 4′ | `state.dat` and `driftwood.dat` of `save_min/` and `save_minx/` | empty setting and explicit defaults |
| configurations 5c and 5 | `driftwood.dat`, `state.dat` and `swflow_enc.dat` of `save_jamrt/` and `save_jam/` | restart including the jam |
| configurations 5e and 5d | all H and V outputs and `Log.txt` of `result_jamnone/` and `result_jamoff/` (14 files) | flow with `f_dwjam = 0` and without driftwood |
| configurations 6g and 6a | the same 3 files of `save_jamculvrt/` and `save_jamculv3/` | restart including the culvert jam |
| configurations 6b, 6c and 6d | all H and V outputs and `Log.txt` of each result and `result_jamculvnone/` (8 files) | flow with `culv_jam = 0` or `f_dwjam = 0` and without driftwood |

`Run.sh` further checks that the last `trap_m3` of 6c differs from 0.06 m³ by less than $`10^{-8}`$ (the jam enters the
ledger), that the ledger of 6b has no `trap_m3` column and `vol_float_m3` + `vol_deposit_m3` > 0.0599 m³ (the wood only floats
at the inlet), and that the run of 6e fails with `culv_jam = 1 requires the driftwood module` in the screen output. Each check
prints its result; when all pass, `=== driftwood verification PASS ===` is printed and `Run.sh` ends with exit code 0. A
continuation by a restart in general agrees to the ULP level (developer.md §28.4), but the 4 pairs of this case are compared for
byte identity.

## Results

### Configurations 1–4 and 7

![Results: driftwood distributions on the slope and the quantity of check (3)](figs/driftwood.webp)

**Figure 3** Driftwood at the end (30 s for configuration 1, 60 s for configurations 2 and 4). The top 3 rows are maps (columns:
floating hd, deposited wd and recruited stock₀ − wst; mm = 10⁻³ m³/m²); the dotted line is the slope break (the boundary between
columns 30 and 31, x = 30 m). The bottom panel shows, for each edge, the wood downstream (east) of the edge minus the volume
recruited downstream, which is the net volume moved downstream across the edge (negative values moved upstream). The value at
the slope break (circles) is the value of check (3), and yellow is the flat part counted by check (3).

| Config. | (1) volume residual (m·cell) | (2) recruited / deposited (m·cell) | (3) net volume over the slope break (m·cell) | Byte comparison | Result |
|---|---:|---|---|---|---|
| 1 debris flow + erosion entrainment | 0.000e+00 | 5.600 / 5.600 | 0 (not judged) | — | pass |
| 2 hydraulic recruitment (flood) | 3.233e-13 | 0.1996 / 0.1019 | 1.663e-2 | — | pass |
| 3 restart | — | — | — | `driftwood.dat` and `state.dat` equal those of configuration 1 | pass |
| 4 minimal input (defaults) | 1.310e-14 | 0.2254 / 0.005546 | 1.354e-2 | `state.dat` and `driftwood.dat` equal those of 4′ | pass |

| Config. | (1) largest difference of the ledger (m³) | (2) largest difference of the wood (m³/m²) | (3) largest difference of the ground / depth (m) | Byte comparison | Result |
|---|---:|---:|---|---|---|
| 7 subsidence of 1 m | 0 | 3.6e-15 | 5.7e-13 / 4.6e-15 | — | pass |
| 7′ uplift of 1 m | 0 | 4.8e-15 | 5.6e-13 / 4.2e-15 | — | pass |
| 7a → 7b | — | — | — | `driftwood.dat` and `state.dat` equal those of configuration 7 | pass |

- In configuration 1, between 20 and 25 s the erosion of the debris flow exceeds the root depth of 2 mm, and the whole stock of
  columns 2–29, 5.6 m³ (560 cells), becomes driftwood by erosion entrainment. Floating wood appears only in the outputs at 24–26 s,
  and by 27 s everything is deposited (a calculation not in Run.sh, with output every 1 s). The centroid of the wood has moved
  only 0.16 m downstream of where it was recruited; 0.032 m·cell (0.6 %) reaches the last slope cell (column 30), and there is no
  wood on the flat part (i ≥ 31). While the wood floats, the flow depth on the slope (the sum of the water depth and the sediment
  column, H = h + hs) is 2.8 mm or less, shallower than the draft of 1 cm (diameter 0.02 m, specific gravity 0.5). Under the rule
  that wood deposits at the rate `dw_wstop` when H is shallower than the draft (path ③ in
  [Driftwood](../../../docs/en/users_guide/driftwood.md)), the wood stops near where it was recruited. Since the wood does not
  pass the slope break, check (3) is not applied.
- In configuration 2, 0.1996 m·cell (1.7 % of the stock) becomes driftwood by hydraulic recruitment in columns 10–31; at 60 s,
  0.0977 is floating and 0.1019 is deposited. The deposit is almost only on the slope (2.3e-11 on the flat part), and the wood on
  the flat part is 0.0211 m·cell of floating wood. Of this, 0.0045 was recruited in the first flat column (column 31), and the
  remaining 0.0166 m·cell (8 % of the recruited volume) is the net volume carried from the slope over the slope break. The wood on
  the flat part drops sharply: 0.84 mm in column 31, 0.24 mm in column 32 and 0.026 mm in column 33 (maxima per column; below
  0.001 mm from column 34 on).
- In configuration 4, the flow of the water body down the slope recruits 0.2254 m·cell (19 % of the stock) from all of columns
  2–60; at 60 s, 0.2199 is floating. Of the 0.1845 m·cell of wood on the flat part, 0.1710 was recruited on the flat part, and the
  net volume over the slope break is 0.0135 m·cell. Across the edges at x = 35–56 m (from the boundary between columns 35 and 36
  to that between columns 56 and 57), the net transport is upstream (the minimum is −0.0156 m·cell, across the boundary between
  columns 44 and 45).
- The amounts depend on choices in the flow computation. With the steep-slope gravity correction set to 1 (a calculation not in
  Run.sh: the param copied with only `f_gravity_correction` changed, run serially), recruited / deposited of configuration 2 is
  0.1860 / 0.1009 m·cell and its value of check (3) is 0.0212 m·cell, and those of configuration 4 are 0.2303 / 0.005908 m·cell
  and 0.0139 m·cell (with 2, as in this test, the values of the table above; developer.md §93). All pass checks (1)–(3), and the
  wood of configuration 1 still does not pass the slope break.
- In configurations 7 and 7′ the ground is still moving between 20 and 25 s, when the trees are recruited. Even so, the amount, the
  time and the deposition of the recruited wood are those of configuration 1, and the differences are of the size of rounding. The
  displacement of 1 m is 500 times the root depth of 2 mm, so counting it as erosion would change the result completely. With a
  program that does not move the reference level, the whole stock of 12 m³ of configuration 7 becomes driftwood 0.04–0.06 s after
  the ground starts to move, and in configuration 7′ the uplift hides the erosion and no tree is recruited (calculations not in
  Run.sh).

### Configurations 5–5g

![Results: backwater of the jam and the solution of the gradually-varied-flow equation; jammed shares and solutions](figs/result.webp)

**Figure 4** (a) Depth profiles at 40 minutes for configurations 5, 5a and 5d (means over the 4 channel cells) and the solution of
the gradually-varied-flow equation integrated upstream from h_dn (dashed; after the 2Δx of the jam it continues without a jam).
Yellow marks the h_dn section. (b) Close-up around check (4). The grey bands are the ±3 % tolerance of the rise and the diamonds
are h_ana. (c) Jammed shares of configurations 5d, 5f and 5g and the solutions of the capture rule (lines). Grey is the ±3 %
tolerance around the solutions.

| Config. | (1) volume residual (m³) | (2) ledger (m³) | (3) depth difference (m) | (4) h_dn / h_up / h_ana (m), ratio of the rise | Result |
|---|---:|---|---:|---|---|
| 5 | 4.796e-13 | 20.000000 | 3.00e-4 | 1.9931 / 3.0013 / 2.9966, 1.0047 | pass |
| 5a | 5.258e-13 | 20.000000 | 1.00e-4 | 1.9927 / 2.4882 / 2.4950, 0.9864 | pass |

| Config. | Judged values | Result |
|---|---|---|
| 5b → 5c | `driftwood.dat` (including the jam), `state.dat` and `swflow_enc.dat` equal those of configuration 5 | pass |
| 5d | jammed 6.0802 m³ / generated 20.0000 m³ = 0.3040 (E = 0.3) | pass |
| 5e | the 14 files of H, V and `Log.txt` equal those of 5d | pass |
| 5f | jammed 8.7791 m³ / generated 20 m³ = 0.4390 (solution 0.4345) | pass |
| 5g | jammed 18.6522 m³ / generated 20 m³ = 0.9326 (solution 0.9280) | pass |

- All the wood is generated by 240 s and reaches the trap cells between 180 and 480 s.
- The backwater $`h_{up} - h_{dn}`$ of configuration 5 is 1.0082 m (for a normal depth of 2.0 m; analytical 1.0035 m). Upstream of
  the jam, the computed depth is 4.7–8.7 mm deeper than the solution of the gradually-varied-flow equation continued without a jam
  up to column 1, and differs by −6.9 to +2.1 mm in 5a (dashed lines in Figure 4 (a); a comparison not in Run.sh).
- In 5a, $`w/h`$ at the edges is 0.040, so the limit $`\varphi`$ = 0.02 is active and the drag is smaller; the backwater is
  0.4955 m (analytical 0.5023 m).
- The cause of the 0.5–1.4 % difference of the rise from the analytical solution has not been isolated. The analytical solution of
  the check integrates only the jam section $`2\Delta x`$, and $`h_{dn}`$ is the mean of columns 102–105 (the depth of column 101 just
  downstream of the jam is 2.045 m in 5 and 2.016 m in 5a).
- The jammed shares of all 3 configurations exceed the solutions: by +1.3 % in 5d, +1.0 % in 5f and +0.5 % in 5g. The capture
  happens between 180 and 420 s (5d), and the flow starts from rest. With the initial velocity set to the normal-flow 2.366358 m/s
  in 5d (a calculation not in Run.sh), the share is still 0.3030, so the start-up alone does not explain it. The cause has not been
  isolated.
- In 5e, the flow of 5d with `f_dwjam = 0` is byte-identical to the run without driftwood. A setting in which the jam does not act
  on the flow computes only the ledger.

### Configurations 6–6h

![Results: culvert discharge and discharge law, build-up of the jam, share of the water drawn](figs/result_culvert.webp)

**Figure 5** (a) Discharge per output interval −A ΔS/Δt (points) and the discharge law of the completed jam (lines) for
configurations 6 and 6a. The dotted line is the discharge law without a jam. (b) Differences of check (2) (grey is the ±0.5 %
tolerance; filled points are intervals governed by the weir formula, open points by the full-pipe formula). (c) Build-up of the
jam at the inlet, V_j(t)/V_j (the first interval, in yellow, is excluded from the check). (d) Time series of the share of the
water drawn, Q_c/Q_in, obtained from the section discharges in configuration 6h (grey is the ±1 % tolerance around the final
value, yellow the period of wood generation), and the jammed share at the end (diamond).

| Config. | (1) jam (m³) | (2) intervals, range of h₁, largest difference from the discharge law | (3) Q/Q₀, governing formula | Result |
|---|---|---|---|---|
| 6 | 0.500000 (floating 1.4e-66) | 71 intervals, 2.858 → 0.765 m, 0.0378 % | 0.187–0.286, weir in 71 intervals | pass |
| 6a | 0.060000 (floating 3.0e-35) | 35 intervals, 2.662 → 0.377 m, 0.1128 % | 0.717–0.827, full pipe in 5 and weir in 30 intervals | pass |

| Config. | Judged values | Result |
|---|---|---|
| 6b, 6c | both equal 6d in the 8 files of H, V and `Log.txt`; jam of 6c 0.060000 m³, floating + deposited of 6b 0.060000 m³ | pass |
| 6e | stops at the initialization (`culv_jam = 1 requires the driftwood module`) | pass |
| 6f → 6g | `driftwood.dat`, `state.dat` and `swflow_enc.dat` equal those of 6a | pass |
| 6h | $`Q_{\mathrm{in}}`$ = 94.6543, 80.3403 at column 120, 94.6543 m³/s at column 150 → $`Q_c/Q_{\mathrm{in}}`$ = 0.15122; jammed 3.0194 m³ / generated 20 m³ = 0.15097, ratio 0.9983 | pass |

- The jam at the inlet builds up over minutes to tens of minutes, because the wood of the intake cells is captured in the share
  of the water drawn. At the end of the first interval (600 s) it is 97.82 % complete in 6 and 94.88 % in 6a, and at the end of
  the next interval (1200 s) 99.886 % and 99.709 %. This is why check (2) excludes the first interval.
- The 0.5 m³ of 6 (apparent volume 1.7 m³) reduces the discharge to 0.19–0.29 times that without a jam; a little wood blocks a
  1 m × 1 m opening substantially. With the 0.06 m³ of 6a it is 0.72–0.83 times.
- The differences from the discharge law (largest 0.038 % and 0.113 %) arise because the discharge law is evaluated at the depth of
  the representative cell of the inlet. The discharge in the structure record (`structures/culvert0001.csv`) agrees within 3e-6
  with the discharge law at the depth of the representative cell and the jam at that time, and the depth of the representative
  cell differs from the mean depth of the pool by up to 4.9 mm (6) and 3.1 mm (6a) (0.26 % and 0.10 % in the instantaneous
  discharge; a check not in Run.sh). The check compares means over the 600 s intervals.
- The flows of 6b (`culv_jam = 0`) and 6c (`f_dwjam = 0`) are the same as that of 6d without driftwood; in 6c the jam enters only
  the ledger, and in 6b the wood stays floating in the inlet cells.
- In 6h, from the start of the culvert until the flow settles, the share of the water drawn rises from 0.1451–0.1491 during the
  first 6 minutes to 0.1506 (10 minutes) and 0.1512 (20 minutes and later). The wood is generated during 0–33.3 minutes, and half
  of the jam collects by 20 minutes. Dividing the volume jammed between records by the share of the water drawn at that time and
  summing gives 20.04 m³, which returns the generated 20 m³ within 0.2 % (a calculation not in Run.sh). The jammed share is 0.17 %
  smaller than the final share because of the wood that arrived while the share of the water drawn was still smaller.
- The earlier the wood arrives, the larger this difference. With the wood generated in 200 s (`dw_wrec` = 1e-4 m/s; a
  calculation not in Run.sh), the jam is 2.9892 m³, the share 0.14946 and the ratio 0.9883, outside the ±1 % tolerance. The check
  holds under the condition that most of the wood arrives after the flow has settled.

## Limitations

- Whether the amounts and places of generation, deposition and transport are right is not judged (there is no solution to
  compare with). The thresholds and rates of configurations 1 and 2 are smoke-test values. Recommended values are in
  "Recommended values by pattern" of [Driftwood](../../../docs/en/users_guide/driftwood.md).
- In configuration 1 the wood does not pass the slope break, so it is not verified that wood generated by a debris flow is carried
  onto the flat part. Transport from the slope onto the flat part is verified by configurations 2 and 4 (check (3)).
- No configuration uses re-floating (path ④, `dw_wfloat`) or capture by dams (`refloat_m3` and `to_dam_m3` in the ledgers are 0).
  Volume conservation is checked in the closed domain and in configurations 5 and 5a, where everything stops; the budget of wood
  leaving through an edge is not checked.
- The capture rules are checked only in a straight channel along a grid axis. The captured share in oblique or changing flow is an
  approximation. The capture ratio E is an input; whether wood gets caught (log length and opening width) is not judged.
- The backwater comparison checks the discretization of the drag term of the jam against the solution of the gradually-varied-flow
  equation, not the validity of the coefficients. The defaults $`C_D`$ = 1.0 and $`\varphi`$ = 0.3 are provisional values, and
  $`\varphi`$ enters through $`(1-\varphi)^3`$ and is therefore sensitive. The difference from the backwater measured in flume
  experiments[^schalko18] and the coefficients that fit them are given in the example
  [woodjam_flume](../../../examples/woodjam_flume/en/README.md).
- The loss of the jam at the inlet rests on the assumption that the loss is estimated with the velocity at the critical section,
  and there are no measurements to compare with. The capture assumes that the wood moves to the inlet in the same share as the
  water, and does not represent differences such as wood passing by the inlet or being drawn into it. Reversed flow and cells with
  a cross-section shape σ are not used.
- For the motion of the ground, only the case in which all cells move by the same amount is checked. With a displacement that
  differs from place to place the flow also changes, and there is no solution to compare with.
- What cannot be done, such as the shape and collapse of jams and pressure flow under bridge girders, is summarized in
  [the driftwood chapter](../../../docs/en/users_guide/driftwood.md#capture-and-jamming-at-structures-fn_dwtrap). The driftwood
  results with building debris enabled at the same time are checked in [test/bldgdebris](../../bldgdebris/en/README.md).

## How to run

```
make
./Run.sh            # serial (configurations 1–4 → 5–5g → 6–6h → 7–7b; about 4 minutes or less on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks; default 2)
python3 Fig.py      # draws Figures 1–5 in figs/ (English version: python3 Fig.py en, in en/figs/)
```

There is no comparison with a reference. Pass or fail is judged by `Check_driftwood.py`, `Check_woodjam.py`, `Check_bedmotion.py`
and the byte comparisons and the stop check in `Run.sh`. `Run_MPI.sh` runs configurations 1, 2, 5, 6a, 6h and 7 on N ranks,
applies the same checks, and compares `state.dat` and `driftwood.dat` with the `save*_serial/` left by `Run.sh` (copies of `save`,
`save_flood`, `save_jam`, `save_jamculv3`, `save_jamculvshare` and `save_sub`) using `cmp` (in the default build a difference fails the run; in a
`make OPT=fast` build it only warns; developer.md §172.2). In CI, the nightly verification (verify-serial in
`nightly.yml`) runs this case serially with a release build and judges it by the exit code of `Run.sh`. It is not run
with MPI.

| File | Content |
|---|---|
| `param.txt` and the other `param_*.txt` | parameters of configurations 1–7b |
| `make_jam.py` | inputs `jam_*.txt` of configurations 5–6h (ground, initial depth, stock, capture ratio, stage cells; made by `Run.sh`) and constants |
| `make_bed.py` | inputs `bm_*.txt` of configurations 7–7b (time table and uniform matrices of the displacement; made by `Run.sh`) |
| `Run.sh`, `Run_MPI.sh` | runs and checks |
| `Check_driftwood.py` | checks (1)–(3) of configurations 1, 2 and 4 (configuration 1 without (3)) |
| `Check_woodjam.py` | checks of configurations 5–6h (jam, ratio, grow, culv, share) |
| `Check_bedmotion.py` | checks of configurations 7 and 7′ (comparison with configuration 1) |
| `Fig.py` | Figures 1–5 |
| `save*/`, `result*/` | final states (`driftwood.dat`, `state.dat` and others) and outputs (ledger `driftwood.csv`, `Log.txt`, section discharges `fluxes/`, structure records `structures/`) |

## Related documents

- [Driftwood](../../../docs/en/users_guide/driftwood.md) — the 2 generation paths, stopping and re-floating, capture and jamming at structures, recommended values by pattern
- [Driftwood models explained](../../../docs/en/users_guide/driftwood_models.md) §1–§3 and §6 — ledgers and transfer rules, draft, volume budget, capture rules, drag of the jam and the loss at a culvert inlet
- [Prescribed bed motion](../../../docs/en/users_guide/bedmotion.md) §10 — displacement of the ground and the rules that measure erosion
- [Internal hydraulic structures](../../../docs/en/users_guide/structure.md) (culverts), [Hydraulics of structures and boundaries](../../../docs/en/users_guide/hydraulics.md) §2
- developer.md §50 (driftwood module; §50.3 verification record, §50.4 literature check of the draft, §50.6 defaults, §50.7 jam and drag, §50.8 loss at a culvert inlet, §50.10 `dw_jamgrow`, §50.11 capture at the inlet), §219 (displacement of the prescribed bed motion and the reference level of erosion), §62 (policy on defaults), §93 (steep-slope gravity correction), §28.4 (restart continuation), [design memo on jams](../../../docs/woodjam_plan.md) (in Japanese)
- [test/culvert](../../culvert/en/README.md) (discharge law of a culvert without a jam), [test/bldgdebris](../../bldgdebris/en/README.md) (building debris; configuration 2 enables driftwood at the same time), [examples/bridge_wood_jam](../../../examples/bridge_wood_jam/en/README.md) (backwater and bypass flooding from driftwood jammed at a bridge), [examples/woodjam_flume](../../../examples/woodjam_flume/en/README.md) (backwater from the drag of a jam compared with flume experiments)

## References

[^braudrick00]: Braudrick, C. A. and Grant, G. E. (2000): When do logs move in rivers? *Water Resour. Res.*, 36(2), 571–583. (flume experiments on draft and onset of motion)
[^follett20]: Follett, E., Schalko, I. and Nepf, H. (2020): Momentum and energy predict the backwater rise generated by a large wood jam. *Geophys. Res. Lett.*, 47(17), e2020GL089346. (momentum equation treating a jam as a porous obstruction and its structural coefficient; the text was not read)
[^schalko18]: Schalko, I. (2018): Modeling hazards related to large wood in rivers. *VAW-Mitteilungen*, 249, ETH Zürich. doi:10.3929/ethz-b-000293084. (flume experiments on the backwater due to accumulations)
[^honma40]: Honma, M. (1940): Coefficient of discharge of low overflow weirs. *J. Jpn. Soc. Civil Eng.*, 26(6), 635–645; 26(9), 849–862 (in Japanese). (Honma formula; coefficients 0.35 and 0.91)
[^fhwa12]: Schall, J. D., Thompson, P. L., Zerges, S. M., Kilgore, R. T. and Morris, J. L. (2012): Hydraulic Design of Highway Culverts, 3rd ed. *FHWA Hydraulic Design Series*, 5 (HDS-5), FHWA-HIF-12-026. (entrance loss coefficients and pipe friction of culverts)
