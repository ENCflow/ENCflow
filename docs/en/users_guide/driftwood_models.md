# Driftwood models explained (supplement to the driftwood chapter)

> English mirror of docs/users_guide/driftwood_models.md. The Japanese file is the master copy.

[Back to the driftwood chapter](driftwood.md) | [Back to the user's guide index](../users_guide.md)

This page gives the transfer rules of the three-ledger model of the
[driftwood chapter](driftwood.md), the draft of the representative log, the
area bases and the volume budget, the sources of the practical values and
the basis of the defaults, and capture and jamming at structures (the fourth
ledger; §6). The implementation is in `src/m_driftwood.f90` (the drag term of the
jam in `src/m_swflow_enc.f90`); the design history and literature checks are in
developer.md §50 (in Japanese).

**Contents**

1. [Ledgers and transfer rules](#1-ledgers-and-transfer-rules)
2. [Draft of the representative log](#2-draft-of-the-representative-log)
3. [Area bases and volume budget](#3-area-bases-and-volume-budget)
4. [Sources of the practical values](#4-sources-of-the-practical-values)
5. [Parameters and the basis of their defaults](#5-parameters-and-the-basis-of-their-defaults)
6. [Capture and jamming at structures](#6-capture-and-jamming-at-structures)
7. [Verification cases](#7-verification-cases)
8. [Changes that altered results (for comparing with earlier versions)](#8-changes-that-altered-results-for-comparing-with-earlier-versions)

## 1. Ledgers and transfer rules

Three ledgers are used: the standing stock $`w_{st}`$, the moving wood
$`h_d`$ and the deposited wood $`w_d`$; only $`h_d`$ is advected
conservatively with the water (or the water–sediment mixture in debris
flow). The mixed flow depth used for the tests is $`H = h + \max(h_s, 0)`$
and $`V`$ is the cell speed; distinguish them from the water-only dry-cell
test $`h \le d_d`$.

| Path | Condition | Transfer |
|---|---|---|
| ① hydraulic recruitment $`w_{st} \to h_d`$ | $`H >`$ dw_hrec and $`V >`$ dw_vrec | rate dw_wrec |
| ② erosion entrainment $`w_{st} \to h_d`$ | $`z_{ref} - z >`$ dw_droot (net lowering from the reference) | all of the remainder |
| ③ stopping / deposition $`h_d \to w_d`$ | all if $`h \le d_d`$; otherwise $`H < h_f`$ or $`V <`$ dw_vstop | rate dw_wstop |
| ④ refloating $`w_d \to h_d`$ | with dw_wfloat > 0, $`H >`$ dw_rfloat $`\times h_f`$ and $`V >`$ dw_vfloat | rate dw_wfloat |

In cells whose trees are managed by [Trees washed out and overturned](vegloss.md) (`fn_vegloss`), the
share 1 − `vl_resid` of the standing stock goes to the moving wood in the step in which the trees are
lost, in place of ① and ②.

For each rate $`w`$ (m³/m²/s) the transfer in one step is capped by the
remaining amount $`S`$ of the source ledger:

```math
\Delta = \min\left(w\,\Delta t,\ S\right)
```

After advection and landform updates the local order is ② → ① → (⑤ capture at
structures; §6) → ③ → ④ → dam capture → period-maximum update. A cell passing the dry-cell test is
still tested for refloating in ④ if enabled. The entrainment test uses the
net lowering from the reference elevation $`z_{ref}`$ (at initialisation;
the saved value on restart), not the accumulated erosion increments, and
does not distinguish which process lowered $`z`$. The subsidence or uplift
given by a [prescribed bed motion](bedmotion.md), however, is not erosion,
because the trees and their roots move with the ground: the displacement
added to $`z`$ is also added to $`z_{ref}`$, and $`z_{ref} - z`$ does not
change.

## 2. Draft of the representative log

The draft $`h_f`$ is the buoyancy balance of a horizontal cylinder of
diameter $`D`$ = dw_dlog and specific gravity $`s_g`$ = dw_sglog (submerged
area fraction = specific gravity)[^braudrick00]. With $`\theta`$ the
central angle of the submerged segment,

```math
\frac{\theta - \sin\theta}{2\pi} = s_g,\qquad
h_f = \frac{D}{2}\left(1 - \cos\frac{\theta}{2}\right)
```

so $`s_g = 0.5`$ gives $`\theta = \pi`$ and $`h_f = D/2`$ (half submerged).
In general $`h_f \ne s_g D`$ ($`s_g = 0.3`$ gives $`h_f \approx 0.34 D`$).

## 3. Area bases and volume budget

$`w_{st}`$ is wood volume per geometric cell area; $`h_d`$ and $`w_d`$ use
the same effective area as the water. With $`A = \Delta x\,\Delta y`$ and
$`f = g_v\,w_{frac}`$ ($`w_{frac} = 1`$ without specified channel widths),
the volume in the domain is

```math
Q = \sum_{i,j} A\left[w_{st,ij} + f_{ij}\,(h_{d,ij} + w_{d,ij})\right]
```

Recruitment subtracts $`\Delta w`$ from $`w_{st}`$ and adds $`\Delta w / f`$
to $`h_d`$. The rate dw_wrec uses the geometric area; dw_wstop and
dw_wfloat use the effective area (m³/m²/s). In a closed domain without dam
capture the sum of the current stocks $`Q`$ preserves the initial volume
(apart from numerical error). The jammed wood $`w_j`$ (§6) is a column quantity per the
same effective area as $`h_d`$ and $`w_d`$; when capture cells are given,
$`f_{ij}\,w_{j,ij}`$ joins the sum.

## 4. Sources of the practical values

Guides based on the Japanese sabo planning manual[^nilim904].

- **dw_dlog**: the manual estimates the mean driftwood diameter as roughly
  the mean diameter at breast height (DBH) of the standing trees upstream;
  survey DBH values can be used directly.
- **Standing stock**: from the single-tree volume $`V_1`$ and the tree
  density $`N`$ (trees/m²), $`w_{st} = N\,V_1`$ with
  $`V_1 = \tfrac{\pi}{4} D_{bh}^2 H_t f_s`$ ($`D_{bh}`$ breast-height
  diameter, $`H_t`$ tree height, $`f_s`$ form factor 0.3–0.7), converted to
  m³/m² in preprocessing. Observed envelopes of generated driftwood in
  torrents are about 1,000 m³/km² (= 0.001 m³/m²) for conifer and about
  100 m³/km² (= 0.0001 m³/m²) for broadleaf forests.
- **Validation metric**: the manual cites field evidence that, without
  countermeasure works, 80–90 % of the generated driftwood reached the
  valley outlet (outflow ratio 0.8–0.9).
- **Erosion entrainment (dw_droot)** follows the same idea as the manual's
  generation estimate (standing trees within the failure/debris-flow area
  become driftwood).
- **Hydraulic recruitment**: thresholds and rates are calibration
  parameters (the manual has no depth/velocity washout criterion, so no
  standard values exist).
- **Refloating**: flume experiments show that logs parallel to the flow or
  with rootwads move at about 1.2 times their buoyant depth, while logs
  oblique to the flow move below the buoyant depth by
  pivoting[^braudrick00]. The default dw_rfloat = 1.5 is on the stable side.
- **Impact forces** (postprocessing): the design standard[^nilim905]
  applies the boulder impact formula with the flow velocity and the maximum
  log diameter. Feeding the maximum velocity V9999 and the representative
  log properties into that formula (or the FEMA P-646 log impact formula)
  gives a standard-consistent impact-force map.

## 5. Parameters and the basis of their defaults

The labels in the Basis column are explained in [How to read the basis of a default](../users_guide.md#how-to-read-the-basis-of-a-default).

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| standing stock | 0.001 m³/m² (uniform on land cells) | default when neither input is given | **literature value** envelope of generated driftwood in conifer torrents, 1,000 m³/km² (broadleaf 1/10)[^nilim904]; a magnitude guide when the forest location is unknown |
| dw_dlog / dw_sglog | 0.3 m / 0.5 | representative diameter and specific gravity | **literature value** middle of the manual's estimate (mean DBH 0.2–0.4 m)[^nilim904] and a middle specific gravity of green wood; draft 0.15 m |
| dw_wrec / dw_hrec / dw_vrec | 1e-5 m/s / 0.5 m / 1.0 m/s | hydraulic recruitment | **empirical** no practical standard; middle values meant for calibration |
| dw_droot | 0.5 m | rooting depth | **empirical** representative rooting depth relative to shallow-failure and channel-scour depths |
| dw_wstop | 0.01 m/s | grounding deposition rate | **empirical** near-immediate deposition after grounding |
| dw_vstop / dw_wfloat | 0 / 0 | slow-flow deposition and refloat | **empirical** depth criterion only and no refloat = upper bound of reach (conservative) |
| dw_rfloat | 1.5 | refloat buoyancy margin | **literature value** on the stable side of the onset of motion ≈ 1.2 × draft[^braudrick00] |
| the two recruitment paths | both default when neither is given | dw_wrec / dw_droot | **method** erosion entrainment never fires unless the terrain moves, so it is harmless; giving only one disables the other (explicit intent respected) |
| fn_dwtrap | — (enables when given) | map of the capture ratio E | **given** set by the log length and the opening width; the module carries no length (§6) |
| f_dwjam | 1 | effect of the jam on the flow | **method** 1 = drag in the cells holding the jam; 0 is the ledger only (the flow equals a run without driftwood; for comparison) |
| dw_jamcd / dw_jamphi | 1.0 / 0.3 | drag coefficient and packing ratio of the jam | **empirical** the structure of the coefficient follows the porous-obstruction formula[^follett20]; the values are provisional. Compared with flume experiments[^schalko18vaw], they fit jams formed by wood that arrives together with branches and leaves (11 points), overestimate the backwater for logs only and underestimate it for jams packed as a box. To be calibrated; guide values for each way a jam forms in §6 |
| dw_jamgrow | none | cells whose jammed amount reaches it get a capture ratio of 1; until then the capture ratio rises in proportion to the jammed amount | **given** approximates wood catching more easily once a jam has started (§6); the guide is a multiple of the packing ratio times the representative diameter (one layer of logs); not given = constant capture ratio |

**Where to look when revising the defaults**

- The most direct source for the standing stock is the stand volume
  (m³/ha) of forest registers or forest-resource data, divided by
  1 ha = 10⁴ m². The fraction that is actually recruited can be estimated
  from the generation rates of the driftwood countermeasure
  guideline[^nilim904].
- The representative diameter and specific gravity depend on species
  (conifer / broadleaf) and stand age; the same guideline tabulates them in
  its estimation method.
- The drag coefficient and the packing ratio of a jam follow from how densely it is packed and from
  the share of branches and leaves ("Basis of the coefficients" in §6).

Verification (developer.md §50.6): in [test/driftwood](../../../test/driftwood/en/README.md)
an empty &list_driftwood and a configuration with every default written
explicitly give byte-identical saved states.

## 6. Capture and jamming at structures

Giving the map of the capture ratio `fn_dwtrap` enables path ⑤, from the moving wood
$`h_d`$ to the jammed wood $`w_j`$, and the drag of the jam. $`w_j`$ is an immobile ledger
that only grows. A culvert, whose opening is narrower than a cell, takes the jam at its inlet
as a loss in its discharge law with the per-culvert selector `culv_jam = 1` ("Loss at a culvert
inlet" in this section).

**Capture rule (own).** The capture ratio $`E`$ is "the share of the driftwood passing a
capture cell once that is caught". The computation stays inside the cell. In a well-mixed
cell, if capture proceeds at a constant rate $`k`$ during the residence time
$`\Delta x / |V|`$, the captured share of the passing wood is $`k\tau/(1 + k\tau)`$. Setting
$`k\tau = E/(1-E)`$ so that this equals $`E`$, the amount captured in one step is

```math
\Delta = h_d\,\frac{r}{1+r},\qquad r = \frac{E}{1-E}\,\frac{|V|\,\Delta t}{\Delta x}
```

($`\Delta x`$ is the shorter side of the cell). $`E \ge 1`$ takes all of $`h_d`$ at that
moment; applied after the advection, it means "stop all the wood that has entered". Capture
is applied after
the recruitment (① ②) and before the grounding deposition (③). In a steady uniform flow
along a grid axis (constant velocity and time step), the captured share is $`E`$ in the equations
even with the discretization that applies advection and capture in turn. With changing or oblique
flow it is an approximation. The verification case (a straight channel along an axis) gives 0.304
for $`E = 0.3`$, and 0.303 when the flow starts as uniform flow, so about 1 % more is captured. The
cause of this difference has not been identified ([test/driftwood](../../../test/driftwood/en/README.md)).

**Wood catching more easily as the jam grows (own).** Logs that are already caught hold the
logs that follow, so the capture ratio rises as the jam grows. When `dw_jamgrow` is given, the
capture ratio becomes a function of the jammed amount $`w_j`$ of the cell.

```math
E_{\text{eff}}(w_j) = E + (1 - E)\,\min\!\left(\frac{w_j}{w_{\text{full}}},\ 1\right),
\qquad w_{\text{full}} = \texttt{dw\_jamgrow}
```

Without a jam it is the given $`E`$, it is 1 once the jammed amount has reached
$`w_{\text{full}}`$, and it is linear in between. The argument is the jammed amount (the
amount covering the water surface) because driftwood arrives at the surface; with the share of
the water column occupied, $`w_j/(\varphi h)`$, as the argument, wood would catch less easily
as the water rises. $`\varphi d`$ (the packing ratio times the representative diameter)
corresponds to the amount with which the jam covers the water surface with one layer of logs.
The functional form and this guide are ENCflow's own simplifications, not formulas from the
literature. A flume experiment is reported in which the captured share is small while few logs
have been caught and all the logs fed are caught once the number caught exceeds a certain
value[^mlit23]; the original text has not been checked.

With $`A`$ the cumulative wood that has arrived per area of the capture cells,
$`dw_j/dA = E_{\text{eff}}(w_j)`$, and the solution is

```math
w_j = \frac{E\,w_{\text{full}}}{1-E}\left[\exp\!\left(\frac{(1-E)\,A}{w_{\text{full}}}\right) - 1\right]
\quad (A \le A^*),
\qquad
w_j = w_{\text{full}} + (A - A^*) \quad (A > A^*),
\qquad A^* = \frac{w_{\text{full}}}{1-E}\ln\frac{1}{E}
```

$`A^*`$ is the amount that arrives before the capture ratio becomes 1. In the verification
cases the jammed share is 0.5–1.0 % larger than this solution (§7).

**Estimating the backwater (in general).** Wood packed across the full width of a river becomes a porous
obstruction that lets little water through, and the water level upstream rises. There are two main ways to
estimate the rise.

- **Design equations fitted to flume experiments**: the equation of Schalko (2018)[^schalko18vaw] is
  $`\Delta h/h_0 = 5.4\,F_0\,(L/d)^{1/3}\,\varphi^{4/3}\,(1 + 9\,FM)`$. $`\Delta h`$ is the rise, $`h_0`$ and $`F_0`$ the
  depth and the Froude number without the jam, $`L`$ the length of the jam, $`d`$ the diameter of the logs,
  $`\varphi`$ the packing ratio (solid volume of the logs ÷ bulk volume of the jam) and $`FM`$ the volume of
  branches and leaves ÷ solid volume of the logs. The faster the flow, the denser the jam and the more
  branches and leaves, the larger the rise.
- **Momentum balance (lumped formula)**: one formula gives the depth upstream from the momentum lost by the
  drag of the logs[^follett20]. The properties of the jam are collected in the structural coefficient
  $`C_A = L\,C_d\,a/(1-\varphi)^3`$, where $`a`$ is the frontal area per unit volume ($`a = 4\varphi/(\pi d)`$ for
  cylinders) and $`C_d`$ the drag coefficient of a log (about 1 for a rigid cylinder). When the water downstream is
  shallow enough, the discharge per unit width through a jam that blocks the full depth is
  $`q = \sqrt{2 g h_1^3/(3\sqrt{3}\,C_A)}`$ ($`h_1`$: depth upstream of the jam)[^follett24].

Both are for jams packed as a box across the full width. The rise of real jams can be smaller.

- **A jam formed by arriving wood** is not a box and keeps places where water passes easily. For design, it has been
  proposed to take about 3/5 of the value for a box as the average case, and to go down to about 1/3 when the sand of the bed
  can be scoured as well[^schalko18vaw].
- **Wood that arrives later** adds little to the rise. Once the first wood has blocked the section of the flow, further wood attaches
  to the upstream side of the jam and spreads on the surface like a carpet. In flume experiments, the rise was proportional to about
  the 1/4 power of the amount of wood[^schalko18vaw].
- **With a jam at a single bridge pier**, water passes at the sides, and formulas for jams across the full width
  overestimate the rise greatly[^panici26].

**Drag of the jam.** ENCflow puts a drag of the same form as the structural coefficient $`C_A`$ above into the
semi-implicit term of the momentum equation (the discretization is ENCflow's own). The depth upstream is not
set by a formula; the flow inside the jam is solved, so floods with a changing discharge and places where water
spreads over a floodplain can be computed. The pore velocity inside the jam is $`u/(1-\varphi)`$, so the
deceleration with respect to the superficial velocity $`u`$ is $`\dfrac{C_D\,a}{2(1-\varphi)^3}|u|u`$ ($`C_D`$: drag
coefficient `dw_jamcd`). Assuming that the jam of a cell occupies the whole depth with the packing ratio
$`\varphi`$ and blocks the fraction $`(w_j/h)/\varphi`$ of the cell length, the drag term of an edge becomes

```math
F_{\text{jam}} = -\,\kappa_0 \min\!\left(\frac{w_e}{h_f},\ \varphi\right)|\mathbf{V}|_e,
\qquad \kappa_0 = \frac{2\,C_D}{\pi\,d\,(1-\varphi)^3}\ \ [\mathrm{m^{-1}}]
```

$`w_e`$ is the mean of $`w_j`$ of the two cells of the edge, $`h_f`$ the same edge depth as
in the friction term and $`|\mathbf{V}|_e`$ the speed on the edge. The $`\min`$ expresses
that wood that does not fit in the water column adds no drag. Being a semi-implicit term, it
adds no time-step restriction. In cells with a channel width (`fn_width`) the velocity is the
in-channel velocity and the jammed amount is per plan area of the channel, so the same
expression applies unchanged.

In steady one-dimensional flow this adds one term to the gradually-varied-flow equation,
which is the analytical solution used for verification.

```math
\frac{dh}{dx} = \frac{S_0 - \dfrac{n^2 q^2}{h^{10/3}} - \kappa_0 \min\!\left(\dfrac{w}{h},\ \varphi\right)\dfrac{q^2}{g\,h^2}}{1 - \dfrac{q^2}{g\,h^3}}
```

**A jam packed over the full depth.** Where $`w/h \ge \varphi`$ holds in the whole jam, the coefficient of the drag is
the constant $`\kappa_0\varphi`$. Leaving out the slope and the bed friction, integration from the upstream end of a jam of
length $`L`$ (depth $`h_1`$) to its downstream end (depth $`h_2`$) gives

```math
\frac{g}{3}\left(h_1^3 - h_2^3\right) - q^2\ln\frac{h_1}{h_2} = \kappa_0\,\varphi\,q^2 L
```

$`h_2`$ is the larger of the depth downstream and the critical depth. For a jam represented by cells, $`L`$ is the length of
the number of cells holding wood plus one, because the drag acts on the edges on both sides of those cells. The
computations of the example [woodjam_flume](../../../examples/woodjam_flume/en/README.md) agree with the depth of this
formula within −1.5 to +0.8 %.

**A jam set by the amount of wood.** When the wood is not enough to fill the depth ($`w/h < \varphi`$), the coefficient of the drag is
proportional to $`w/h`$. The same integration gives a formula set only by the solid volume per unit width of the channel,
$`V_s/B`$, whatever the shape of the jam. A computation in which wood arrives and is captured is usually in this state.

```math
\frac{g}{4}\left(h_1^4 - h_2^4\right) - q^2\left(h_1 - h_2\right) = \kappa_0\,q^2\,\frac{V_s}{B}
```

When the water downstream is shallow enough, the depth upstream $`h_1`$ is proportional to the 1/4 power of the amount of wood. In the
flume experiments, it was not the depth but the rise $`h_1 - h_0`$ that was proportional to about the 1/4 power. The more wood there is,
the more the rise of this formula therefore exceeds the experiments. The reason is that the wood is assumed to spread evenly over the
whole depth, and the part that spreads on the surface at the upstream side of the jam is not distinguished.

**Relation to the lumped formula (own derivation).** For the same drag coefficient, the lumped formula of the momentum
balance above and this formula give different rises.

- When the drag is large and the water downstream is shallow enough (when $`h_2`$ and the logarithm can be left out), the
  integral above becomes $`q^2 = \dfrac{2 g h_1^3}{3\,C_A}\cdot\dfrac{C_d}{C_D}`$. It gives the same rise as the lumped formula,
  $`q^2 = \dfrac{2 g h_1^3}{3\sqrt{3}\,C_A}`$, when $`C_D = \sqrt{3}\,C_d \approx 1.73\,C_d`$.
- The difference comes from the depth whose velocity is used for the drag. The lumped formula follows when the drag is
  evaluated with the fast flow at the downstream end of the jam and the depth there is taken as the one with the largest
  discharge, $`h_1/\sqrt{3}`$. The formula here adds up the drag with the depth that changes inside the jam.
- For a small rise the two formulas are the same ($`C_D = C_d`$). A drag coefficient of 1 in the literature therefore
  corresponds to about 1–1.73 for `dw_jamcd`.

**Loss at a culvert inlet (own).** The opening of a [culvert](structure.md) is narrower than a
cell, and the cell flow converging on the inlet is far slower than the flow inside the opening,
so the edge drag above cannot express the blockage of the opening (the loss scales with the
square of the velocity; in a trial with a 10 m grid and a 1 m × 1 m opening, a jam of 100 m³
placed in the inlet cell reduced the discharge by only 0.1 %). A culvert with `culv_jam = 1`
therefore takes the jam as a loss coefficient on the velocity in the opening.

**Capture (ENCflow's own).** A culvert passes no driftwood, so the wood that would have
entered with the water is taken to pile up at the inlet. In each cell of the cell group on
the side the culvert is drawing from in that step (the intake cell group for a positive
discharge, the outlet cell group for a negative one), the same share of the moving wood
$`h_d`$ as the water drawn by the culvert is transferred to $`w_j`$. With $`\Delta h`$ the
depth drawn from the cell (the culvert discharge split equally over the cell group) and
$`h`$ the depth after drawing,

```math
\Delta w_j = h_d\,\frac{\Delta h}{h + \Delta h}
```

(cells with a cross-section shape σ are counted by volume, i.e. the rectangular-equivalent
depth; this is the same share with which structures carry the substance of
[water quality](wq.md)). Nothing is transferred in a step with zero discharge. The capture
does not change the concentration of wood in the cell (per volume of water), so in a steady
flow the concentration of the intake cells equals the concentration arriving from upstream,
and the jammed share is the ratio $`Q_c/Q_{\text{in}}`$ of the culvert discharge $`Q_c`$ to
the discharge $`Q_{\text{in}}`$ entering the intake cell group from upstream. Where all the
water of the cells heads for the culvert ($`Q_c = Q_{\text{in}}`$) all the wood jams, at a
pace set by the time it takes to replace the water of the cell (the water volume of the cell
÷ the discharge drawn).

**Loss coefficient.** Consider a jam of thickness $`L`$ and packing ratio $`\varphi`$
covering the section $`B \times D`$ of the opening. Its solid volume is
$`V_j = \varphi L B D`$, so the structural coefficient of the same form as above becomes

```math
C_A = \frac{L\,C_D\,a}{(1-\varphi)^3} = \frac{4\,C_D}{\pi d\,(1-\varphi)^3}\,\frac{V_j}{BD}
    = 2\,\kappa_0\,\frac{V_j}{BD}
```

$`V_j`$ is the sum of the solid volumes of $`w_j`$ in the cell group on the higher-water
side (m³).

**Full pipe.** $`C_A`$ is added to the sum of losses of the energy equation:
$`Q_p = BD\sqrt{2g\,\Delta\eta' / (1 + c_e + f_L + C_A)}`$.

**Free surface (weir).** A loss $`C_A u_c^2/2g`$ is assumed just upstream of the
critical-flow section. With the upstream head $`H`$ and the critical depth $`y_c`$,
$`H = y_c + (1 + C_A)\,u_c^2/2g`$ and $`u_c^2 = g\,y_c`$ give $`y_c = H/(1.5 + C_A/2)`$.
The discharge is proportional to $`y_c^{3/2}`$, so it becomes

```math
\left(\frac{1.5}{1.5 + C_A/2}\right)^{3/2} = \left(1 + \frac{C_A}{3}\right)^{-3/2}
```

times the discharge without the loss. This multiplier is applied to the weir discharge of
the Honma formula (free and submerged overflow). The critical depth $`d_c`$ used for the
downstream head of the pipe formula is computed from the discharge after the multiplier is
applied.

With the default coefficients ($`d`$ = 0.3 m, $`\varphi`$ = 0.3, $`C_D`$ = 1, giving
$`\kappa_0`$ = 6.19 m⁻¹), $`c_e`$ = 0.5 and conduit length 0, a 1 m × 1 m opening gives
$`C_A`$ = 0.74 for a solid volume of 0.06 m³ (weir × 0.72, full pipe × 0.82) and $`C_A`$ = 6.2
for 0.5 m³ (weir × 0.19, full pipe × 0.44).

The limits of this formulation are as follows.

- The loss is a function of $`V_j/(BD)`$ only. The ratio of the log length to the size of the
  opening, the shape of the jam and the position of the jam relative to the water level are not
  considered.
- The weir multiplier rests on the assumption that the loss is estimated with the velocity
  $`u_c`$ at the critical-flow section. The jam sits in the deeper water in front of the
  opening, so the loss comes out larger than if it were estimated with the velocity there. For
  a large $`C_A`$ the weir multiplier (proportional to $`C_A^{-3/2}`$) falls faster than the
  full-pipe multiplier (proportional to $`C_A^{-1/2}`$). No measurement to compare it with is
  available yet.
- The capture assumes that the wood heads for the inlet in the same share as the water (a
  well-mixed cell). Differences between the motion of water and wood, such as wood floating at
  the surface and passing in front of the inlet, being drawn towards the inlet, being stopped
  by a screen, or thin wood passing through, are not expressed. The captured share cannot be
  given.
- The jam never shrinks, and the discharge does not fall to zero. When the flow reverses, only
  the jam in the cell group on the higher-water side is read.

**Basis of the coefficients.** Experiments with jams blocking the full width of a flume[^schalko18vaw][^schalko18] were computed, and the
coefficients with which the rise agrees with the measurements were sought (example
[woodjam_flume](../../../examples/woodjam_flume/en/README.md)). $`\varphi`$ is the value of the experiments for jams packed as a box, and the
default 0.3 for jams formed by arriving wood. The values in the table are medians. The parentheses give the 10–90 % range for boxes, and the
smallest to the largest value for arriving wood.

| Jam | Tests | $`C_D`$ that fits the measurements | Guide value of $`C_D`$ | Rise with the guide value, computed ÷ measured |
|---|---|---|---|---|
| box, logs only | 334 | 1.76 (1.22–2.87) | 1.7 | 0.98 (0.71–1.19) |
| box, with branches and leaves ($`FM`$ = 2–17 %) | 214 | medians of 2.5–9.8 for the classes of the share | $`1.7\,(1 + 35\,FM)`$ | 0.99 (0.72–1.23) |
| arriving wood, logs only | 30 | 0.29 (0.20–0.64) | 0.3 | 1.01 (0.50–1.39) |
| arriving wood, with branches and leaves ($`FM`$ = 8 and 16 %) | 11 | 1.09 (0.71–1.50) | 1.0 (default) | 1.01 (0.86–1.21) |

- **1.7 is close to the value for a drag coefficient of 1 of a cylinder in the lumped formula** (relation above).
- **35 is ENCflow's own fit.** It regards branches and leaves as rods with 1/35 of the thickness of the logs that obstruct the
  flow with the same drag coefficient as the logs. For the same volume, the frontal area is inversely proportional to the
  thickness. The value that fits depends on the kind of branches and leaves.
- **For jams formed by arriving wood, the coefficients that fit are much smaller.** Places where water passes easily remain. The
  computation assumes that the wood spreads evenly, so the difference can only be expressed by the size of the coefficient.
- **A single $`C_D`$ cannot express the differences by packing and thickness.** For boxes, the $`C_D`$ that fits the measurements is 2.7 for
  dense jams ($`\varphi`$ above about 0.36), 1.1 for thin logs (diameter below 3 mm) and 2.5 for thick logs (11.5 mm or more) at the
  scale 1/30.
- **The drop at the exit of the jam is included in the coefficient.** In the experiments with boxes, about half of the difference between the
  depths upstream and downstream remains at the downstream end of the jam. A depth-averaged computation does not represent
  this drop, so the drag inside the jam is made larger to match.

**Limits.**

- The defaults $`C_D`$ = 1.0 and $`\varphi`$ = 0.3 are provisional. That they fit jams formed by wood arriving together with branches and
  leaves has been checked with only 11 points from 2 experiments. They overestimate the rise for logs only (median 1.75) and underestimate it
  for jams packed as a box (0.80 for logs only, 0.34 with branches and leaves). $`\varphi`$ acts through $`(1-\varphi)^3`$, so the
  sensitivity is large.
- Whether a jam is packed as a box or collects with places left where water passes easily is not computed. The user decides it when choosing the
  coefficients ([Choosing the coefficients](driftwood.md#capture-and-jamming-at-structures-fn_dwtrap)).
- All the guide values are for jams that block the full width. For a jam that blocks only part of the width of a cell, such as one at a single
  bridge pier, they overestimate the rise.
- Until the full depth is packed, the drag is set by the solid volume of the jam. For the same solid volume per unit channel
  width, changing the placement and the grid spacing changed the backwater by less than 1 % (trial computations during
  development). When the volume is computed from the size of a jam, including the wood piled up above the water makes the
  backwater too large ([the driftwood chapter](driftwood.md#capture-and-jamming-at-structures-fn_dwtrap)).
- The drag of the jam is not included in the bed shear (sediment transport), because it is a
  form drag, not a shear acting on the grains.
- What it cannot do (judging whether a log gets caught, the shape and collapse of the jam,
  pressure flow under a deck, blockage of openings narrower than a cell, and so on) is listed
  in [the driftwood chapter](driftwood.md#capture-and-jamming-at-structures-fn_dwtrap).

## 7. Verification cases

- [test/driftwood](../../../test/driftwood/en/README.md): volume conservation and deposition for both erosion entrainment and hydraulic recruitment, transport over a slope break of wood recruited hydraulically (wood from erosion entrainment stops nearby because the flow on the test slope is shallower than the draft, so its transport is not checked), and comparison of saved states from split and uninterrupted runs. Capture and jamming at structures are checked in a straight channel: volume conservation (including the jam), agreement of the backwater from the drag of the jam with the solution of the gradually-varied-flow equation above (ratio of the rises 1.005; 0.986 where the packing limit is active), the capture ratio (0.304 for 0.3), the capture ratio rising with the jam through `dw_jamgrow` (jammed shares 0.439 and 0.933 for the solutions 0.4345 and 0.928 above), byte identity of the flow with `f_dwjam = 0` with a run without driftwood, and split continuation. The loss at a culvert inlet is checked in a set-up that drains an upstream pool through a single culvert: the discharge obtained from the decrease of the storage agrees with the discharge law including the loss of the jam at that time (within 0.04 % in the weir regime with $`C_A`$ = 6.2, and within 0.12 % through the full-pipe and weir regimes with $`C_A`$ = 0.74), the flow with `culv_jam = 0` and with `f_dwjam = 0` is byte-identical to a run without driftwood, and split continuation. The capture at the inlet is checked in a set-up with a culvert that draws 15 % of the main flow: the jammed share (0.1510) agrees with the share of the water drawn (0.1512). For the motion of the ground as a whole, lowering or raising the erosion-entrainment set-up uniformly by 1 m with a prescribed bed motion leaves the driftwood ledger equal to that of the run without the motion.
- [examples/bridge_wood_jam](../../../examples/bridge_wood_jam/en/README.md): backwater and bypass flooding from driftwood jammed at a bridge (comparison of no driftwood, a jam that does not act on the flow and a jam with drag; spread from the capture assumption and the packing ratio; the relation between the jam volume and the backwater compared with the gradually-varied-flow formula above).
- [examples/woodjam_flume](../../../examples/woodjam_flume/en/README.md): the backwater of driftwood jams that block the full width, compared with flume experiments (548 tests with jams packed as a box and 41 points with jams formed by arriving wood). With the default coefficients, the median of computed ÷ measured is 0.80 (logs only) and 0.34 (with branches and leaves) for boxes, and 1.75 (logs only) and 1.01 (with branches and leaves) for arriving wood. How to choose the coefficients for each way a jam forms, effects of the grid and of the placement of the wood, an estimate at the size of a river.
- [examples/timberyard](../../../examples/timberyard/en/README.md): timber influx from a log yard by storm surge (comparison of countermeasures: delaying the release, moving the yard away, raising the seawall; a supplement compares the deposition parameters; the impact-force postprocessing).
- [examples/tsunami_town](../../../examples/tsunami_town/en/README.md): coastal forest and log yard in a tsunami, chained with house destruction (supplement).

## 8. Changes that altered results (for comparing with earlier versions)

With the same input, versions before the following dates give different results. The table is a guide when comparing with results run
earlier. No setting reproduces the earlier results. The development record (developer.md) is in Japanese.

| Date | What changed | Effect on the results | Development record |
|---|---|---|---|
| 2026-12-24 | The reference elevation $`z_{ref}`$ of the erosion entrainment moves with the displacement of the prescribed bed motion (`fn_bedmotion`) (§1) | Runs that combine the erosion entrainment of driftwood (`dw_droot`) with a prescribed bed motion whose displacement is comparable to `dw_droot`. Until then a subsidence was counted as erosion: when it exceeded `dw_droot` (default 0.5 m), all the trees became driftwood even where no water had arrived. An uplift made the erosion look smaller by the amount of the uplift (in configurations 7 and 7′ of test/driftwood, 12.0 m³ and 0 m³ of the trees became driftwood; now both give 5.6 m³, as in the run whose ground does not move). Cells whose trees are managed by `fn_vegloss` do not change | §219 |

## References

[^braudrick00]: Braudrick, C. A. and Grant, G. E. (2000): When do logs move in rivers? *Water Resour. Res.*, 36(2), 571–583. (flume experiments on draft and onset of motion)
[^nilim904]: NILIM (2016): Guidelines for sabo master planning (debris flow and driftwood), commentary. *NILIM Technical Note*, No. 904 (in Japanese; title translated). (practical values and generation mechanisms)
[^nilim905]: NILIM (2016): Technical standard for the design of debris-flow and driftwood countermeasures, commentary. *NILIM Technical Note*, No. 905 (in Japanese; title translated). (log impact force, §4.3)
[^follett20]: Follett, E., Schalko, I. and Nepf, H. (2020): Momentum and energy predict the backwater rise generated by a large wood jam. *Geophys. Res. Lett.*, 47(17), e2020GL089346. (momentum equation treating a jam as a porous obstruction and its structural coefficient; the text was not read, and the formulas follow Follett et al. 2024)
[^follett24]: Follett, E., Beven, K., Hankin, B., Mindham, D. and Chappell, N. (2024): The importance of retention times in Natural Flood Management interventions. *Proc. IAHS*, 385, 197–201. doi:10.5194/piahs-385-197-2024. (structural coefficient of a jam and the discharge through a jam that blocks the full depth)
[^mlit23]: Report of the regional-issue (sabo) programme of the river and sabo technology research and development of the Ministry of Land, Infrastructure, Transport and Tourism, Japan (https://www.mlit.go.jp/river/gijutsu/tiiki_sabou/pdf/r5_tiiki_report4.pdf). The statement on the flume experiment (number of logs caught and captured share) comes from a search summary; the original text has not been checked (title and authors not confirmed either)
[^schalko18]: Schalko, I., Schmocker, L., Weitbrecht, V. and Boes, R. M. (2018): Backwater rise due to large wood accumulations. *J. Hydraul. Eng.*, 144(9), 04018056. (paper on the flume experiments on the backwater due to accumulations; the text was not read, and the contents follow the doctoral thesis, Schalko 2018)
[^schalko18vaw]: Schalko, I. (2018): Modeling hazards related to large wood in rivers. *VAW-Mitteilungen*, 249, ETH Zürich. doi:10.3929/ethz-b-000293084. (flume experiments on the backwater due to accumulations, design equation, experiments with jams formed by arriving wood and with a movable bed)
[^panici26]: Panici, D. and de Almeida, G. A. M. (2026): Modelling backwater increase from large wood accumulations at single bridge piers. *J. Fluid Mech.*, 1048, A41. doi:10.1017/jfm.2026.12378. (experiments and formula for the backwater of a jam at a single bridge pier)
