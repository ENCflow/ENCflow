# Hydraulics of structures and boundaries (supplement to the structures, boundary and channel chapters)

> English mirror of docs/users_guide/hydraulics.md. The Japanese file is the master copy.

[Back to the structures chapter](structure.md) | [Back to the boundary chapter](boundary.md) | [Back to the channel chapter](channel.md) | [Back to the user's guide index](../users_guide.md)

This page gives the discharge formulas and the basis of their coefficients
for the [internal hydraulic structures](structure.md) (pumps, culverts,
diversions, dams), the [boundary conditions](boundary.md) (free outflow,
long-wave radiation, lateral Neumann, periodic, segment inflow) and the levee overtopping of the
[channel chapter](channel.md). The implementation is in
`src/m_boundary_structure.f90` (structures), `src/m_swflow_enc_bc.f90`
(edge boundaries and inflow) and `src/m_swflow_enc_channel.f90` (levee
overtopping); the design history is in developer.md §17, §22, §68.30 and
§69.9.

**Contents**

1. [Weir formula (Honma)](#1-weir-formula-honma)
2. [Culverts (sluices)](#2-culverts-sluices)
3. [Pumps and diversions](#3-pumps-and-diversions)
4. [Operation of dams and lakes](#4-operation-of-dams-and-lakes)
5. [Edge boundaries](#5-edge-boundaries)
6. [Parameters and the basis of their defaults](#6-parameters-and-the-basis-of-their-defaults)
7. [Verification cases](#7-verification-cases)
8. [Changes that altered results (for comparing with earlier versions)](#8-changes-that-altered-results-for-comparing-with-earlier-versions)

## 1. Weir formula (Honma)

Levee (virtual wall) overtopping and the free-surface regime of culverts use
Honma's weir formula[^honma40] (for where formulas are used and where the
shallow water equations are solved as they are, see
[Overflow and free overfall](overflow.md)). With the upstream overflow depth
$`h_1`$ and the downstream one $`h_2`$ (both above the crest or invert):

```math
q = 0.35\,h_1\sqrt{2g\,h_1}\quad\left(\frac{h_2}{h_1} < \frac{2}{3},\ \text{free}\right),
\qquad
q = 0.91\,h_2\sqrt{2g\,(h_1 - h_2)}\quad\left(\frac{h_2}{h_1} \ge \frac{2}{3},\ \text{submerged}\right)
```

$`q`$ is the discharge per unit width and the two branches are continuous at
the switch $`h_2/h_1 = 2/3`$. The coefficients 0.35 and 0.91 are Honma's
experimental values for broad weirs and are the standard of Japanese river
planning for levee overtopping and breach discharge. When both water
levels exceed the crest with a small difference, a critical-flow drop
formula gives too much discharge and oscillates, which is why the
submerged branch is needed for levee overtopping ([channels](channel.md)).
The flow goes from the higher to the lower level. For the overflow of virtual
walls this discharge per unit width is multiplied by the length of the wall
carried by each edge of the grid
([Channels explained](channel_models.md#length-of-the-wall-and-passage-widths-of-the-edges)).

**Levee overflow coefficient (`bank_cw`) and side overflow.** For the levees of the channel, giving `bank_cw`
replaces the free-overflow coefficient 0.35 with that value $`C`$ and the submerged-overflow coefficient with
$`C \times 0.91/0.35`$ (the same proportional form as `culv_cw` of culverts; when omitted, Honma's values stay and the
discharge is bit-identical to before). Where water overflows sideways along the river, as at an overflow levee, the
speed of the river flow changes the discharge. According to Subramanya & Awasthy (1972), the De Marchi coefficient of
a sharp-crested side weir in subcritical flow is $`C_d = 0.864\sqrt{(1 - F^2)/(2 + F^2)}`$ ($`F`$ is the Froude
number of the river flow; the discharge is $`q = (2/3)\,C_d\sqrt{2g}\,h^{3/2}`$)[^subramanya72], and the coefficient
in the Honma form, $`C = (2/3)\,C_d`$, is 0.38, 0.36 and 0.33 for $`F`$ = 0.3, 0.4 and 0.5 (Figure 3 (a)). In the subcritical range
of floods this is close to Honma's 0.35, so the default is unchanged; the uncertainty of the coefficient, including the
shape of the crest and the treatment of submergence, is checked with runs that change `bank_cw` (example
[retention_basin](../../../examples/retention_basin/en/README.md)). As a guide, in flume experiments on a road embankment the
free-overflow coefficient is 0.36 to 0.40 in the Honma form (prototype height 3.2 m, overflow depth 0.14 to 2 m; example
[embankment_flume](../../../examples/embankment_flume/en/README.md)).

![Weir formula and the three culvert regimes](../../figs/hydraulics_laws_en.svg)

**Figure 1:** Weir formula and culvert discharge (formula values). (a) Unit discharge of Honma's formula against the
tailwater ratio ($`h_1`$ = 1 m). Free and submerged overflow join continuously at $`h_2/h_1 = 2/3`$. (b) The three
states of a culvert ($`B = D`$ = 1 m, $`c_e`$ = 0.5, $`L`$ = 0, dry tailwater). The flow is weir-controlled until the
inlet is submerged ($`h_1 < D`$), after which the full-pipe discharge caps it; the discharge does not dip just after
$`h_1 = D`$ (§2).

**Weirs and dams built from the terrain.** When a weir or dam is represented by terrain cells instead of virtual walls
or structures (structures do not carry sediment, so a computation that moves sediment does this), the overflow is solved
by the shallow water equations, not by the weir formula above. If the crest of the spillway is only 1 cell long in the
flow direction and a large drop lies right below it, the overflow comes out larger than the weir formula. The water of
the crest cell is pulled by the steep water-surface gradient of the drop into supercritical flow, and the discharge of
the edge from the pool onto the crest is not limited by the critical flow for the overflow depth of the pool (the cap
on climbing edges, [`f_dry_head_cap`](dry_head_cap.md), limits the depth but not the velocity). In a trial for the example
[reservoir_sediment](../../../examples/reservoir_sediment/en/sedimentation.md) (grid spacing 20 m), a 1-cell crest with a
60 m wide spillway and a 30 m drop right below it passed 200 m³/s at an overflow depth of 0.53 m. Honma's free-overflow
formula (above) gives 36 m³/s and the critical flow over a broad crest, $`q = (2/3)^{3/2}\sqrt{g}\,H^{3/2}`$, gives
39 m³/s, so the overflow was about 5 times larger[^chow59]. With a 2-cell crest, 199 m³/s passed at an overflow depth of
1.79 m, 0.89 times Honma's formula and about 0.8 times the critical flow over a broad crest. When a weir or dam is built
from the terrain, make the crest of the spillway at least 2 cells long in the flow direction. The excess of a 1-cell
crest appears even when the drop is smaller than the grid spacing. If 2 cells are not possible, `f_overfall = 1` in
`&list_enc` brings the discharge of a 1-cell crest to critical flow. High steps, oblique overflow and submergence are
covered in [Overflow and free overfall](overflow.md).

## 2. Culverts (sluices)

A box culvert $`B \times D`$ with inverts $`z_{in}`$, $`z_{out}`$ and length
$`L`$ is evaluated with the higher side as upstream, and three regimes are
joined continuously with $`\min`$:

```math
Q_w = B\,q(h_1, h_2)\ (\text{weir of §1}),
\qquad
Q_p = C_p\sqrt{\eta_u - \max\!\left(\eta_d,\ z_{out} + \tfrac{d_c + D}{2}\right)},
\qquad
C_p = BD\sqrt{\frac{2g}{1 + c_e + f_L}},
\quad
f_L = \frac{2g\,n^2 L}{R^{4/3}},\ R = \frac{BD}{2(B + D)}
```

```math
Q = \begin{cases}
0 & (h_1 \le 0\ \text{or}\ \eta_u \le z_{out})\\
Q_w & (h_1 < D:\ \text{inlet not submerged, weir-controlled})\\
\min(Q_w,\ Q_p) & (h_1 \ge D:\ \text{the full-pipe capacity caps the flow})
\end{cases}
```

![Long section and symbols of a culvert, its three states, the order of the discharge evaluation and the cap per step](../../figs/hydraulics_culvert_en.svg)

**Figure 2:** Symbols of a culvert and how its discharge is set (schematic). (a) The higher side is upstream, and
$`h_1`$ and $`h_2`$ are measured from the inlet invert $`z_{in}`$. $`\eta_u`$ and $`\eta_d`$ are the levels of the
representative (first) cell of each cell group. (b) The three states. (c) The order of the evaluation. (d) The volume
moved in one step is capped at half the volume $`A_h\,|\eta_u - \eta_d|`$ that brings both sides to the same level.

$`h_1 = \eta_u - z_{in}`$ and $`h_2 = \max(\eta_d - z_{in}, 0)`$. The pipe
formula is the energy equation combining an orifice (entrance loss
$`c_e`$) with Manning pipe friction $`f_L`$, the same construction as the
standard culvert design of the FHWA[^fhwa12]. The defaults $`c_e`$ = 0.5
(square-edged entrance) and $`n`$ = 0.02 (upper practical value of concrete
pipes with joints and deposits) are **empirical**. When the outlet is not
submerged, the downstream head is taken at the outlet invert +
$`(d_c + D)/2`$ as in the FHWA outlet control. $`d_c`$ is the critical depth
of the rectangular barrel for the weir discharge $`Q_w`$,
$`d_c = \min\!\left(D, (Q_w^2/gB^2)^{1/3}\right)`$, obtained explicitly
without iteration. As the barrel approaches capacity $`d_c \to D`$ and the
reference returns to the crown, and right after the inlet submerges
(h₁ = D) $`Q_p \approx Q_w`$, so the three regimes join smoothly through
$`\min`$ (Figure 1 (b); in the tank drainage of [test/culvert](../../../test/culvert/en/README.md) the
discharge recovered from the depth is judged to decrease monotonically with no dip just above $`h_1 = D`$
and to follow the law within 0.2 %). Using the crown as the reference
regardless of inlet submergence would make $`Q_p \to 0`$ right after the
upstream level passes the crown, and the discharge would dip temporarily
(developer.md §22, Japanese; differences from earlier versions in §8). The gate opening (`culv_gate_rule`) is a linear multiplier of
the discharge and the flap (`culv_flap`) blocks reverse flow; the order of
evaluation is three regimes → opening → flap. In addition the transfer per
step is capped at the volume that fills half of the representative level
difference, $`|Q| \le 0.5\,A_h\,|\eta_u - \eta_d|/\Delta t`$ ($`A_h = A_{in}A_{out}/(A_{in} + A_{out})`$,
where $`A_{in}`$ and $`A_{out}`$ are the effective plan areas Σgv·Δx·Δy of the two cell groups;
the volume that levels the two sides is $`A_h\,|\eta_u - \eta_d|`$, and $`A_h`$ is half the harmonic
mean; the channel width fn_width is not included). The cap prevents back-and-forth
oscillation at coarse Δt (developer.md §22, Japanese). With one cell of area $`A`$ on each side, it does not act while
$`\Delta t \le A\,|\eta_u - \eta_d|/(4Q)`$. There is no warning when it acts, and the discharge is then smaller than
that of the law.

**When the inlet is deeply submerged.** The discharge of a culvert is set either at the inlet (inlet control) or by the
barrel and the outlet (outlet control). Under inlet control the barrel can convey more water than the inlet accepts, and
the length and roughness of the barrel and the tailwater have no effect on the discharge[^txdot]. Even with a horizontal
bed, a deeply submerged culvert with a square-edged inlet is under inlet control up to a length of about 10 barrel
heights[^bodhaine68]. The flow separates at the upper edge of the opening and contracts, and in flume experiments the
discharge follows the formula below[^charbeneau04]. $`h`$ is the specific energy upstream, measured from the inlet
invert. $`C_d`$ is 0.49–0.68 and $`C_c`$ is 0.57–0.76, depending on the shape of the inlet.

```math
Q = C_d\,BD\sqrt{2g\,(h - C_c D)}
```

In design, the headwater is determined by considering both inlet control and outlet control[^txdot]. The discharge law
of ENCflow does not contain this formula for inlet control: for a submerged inlet it uses only $`Q_p`$, which
corresponds to outlet control. When the inlet is deeply submerged and the outlet is not, $`Q_p`$ equals the formula above
with $`C_d = 1/\sqrt{1 + c_e + f_L}`$ (0.82 with the default $`c_e`$ and no friction) and $`C_c`$ = 1. The discharge of
a short culvert is therefore too high under deep submergence.

The example [culvert_flume](../../../examples/culvert_flume/en/README.md) compares the discharge with experiments on 1:6
models of a box culvert[^charbeneau04] and with the discharge coefficients in a manual of the U.S. Geological Survey
(USGS)[^bodhaine68]. With the default coefficients, the discharge differs as follows. The differences from the
experiments are means for each inlet shape.

| Headwater (from the invert) | Compared with | Difference of discharge |
|---|---|---|
| below $`D`$ (inlet not submerged) | experiments (6 inlet shapes) | −14 to +6 % |
| 1.5–2.1 $`D`$ | experiments (3 of the shapes) | 0 to +20 % |
| 3–5 $`D`$, barrel 1 $`D`$ long | USGS coefficients | +19 to +21 % |
| 3–5 $`D`$, barrel 30 $`D`$ long | USGS coefficients | −10 to −6 % |

**Choosing the entrance loss coefficient.** Values for the inlets of box culverts from a design manual[^txdot]:

| Shape of the inlet | $`c_e`$ |
|---|---|
| Rounded or bevelled upper edge, or a barrel tapered towards the inlet | 0.2 |
| Square upper edge, wingwalls flared by 30–75° | 0.4 |
| Square upper edge, no wingwalls or wingwalls flared by 10–25° | 0.5 (default) |
| Square upper edge, wingwalls parallel to the flow | 0.7 |

For the shape with parallel wingwalls, 0.7 reduces the difference from the experiments above to −6 to +5 % even with the
inlet submerged. The values that fit the experiments on short culverts range from 0.4 to 1.4 with the shape and the
level, and they grow with the headwater. A value above the design value underestimates the discharge when the tailwater is
above the top of the barrel. Do not increase the value for a long culvert: even with the default, its discharge is lower
than that with the USGS coefficients.

**Loss of driftwood jammed at the inlet (`culv_jam = 1`).** When the [Driftwood](driftwood.md)
module is used and a culvert has `culv_jam = 1`, a loss coefficient
$`C_A = 2\kappa_0 V_j/(BD)`$ is formed from the solid volume $`V_j`$ of the wood jammed in the
cell group on the higher-water side and enters the two discharges above:

```math
Q_w \to Q_w\left(1 + \frac{C_A}{3}\right)^{-3/2},
\qquad
C_p \to BD\sqrt{\frac{2g}{1 + c_e + f_L + C_A}}
```

$`d_c`$ is computed from $`Q_w`$ after the multiplier is applied.
$`\kappa_0 = 2C_D/(\pi d(1-\varphi)^3)`$ is the drag coefficient of a driftwood jam. The
full-pipe form adds $`C_A`$ to the sum of losses of the energy equation. The weir multiplier is
the ratio of discharges when a loss $`C_A u_c^2/2g`$ occurs just upstream of the critical-flow
section, and the same multiplier is applied to submerged weir flow. Both are **ENCflow's own**
formulations; the derivation and the limits are in
[Driftwood models explained](driftwood_models.md) §6. With $`C_A = 0`$ (no jam, or
`culv_jam = 0`) the multiplication and the addition themselves are skipped, and the discharge
is bit-identical to the formulas above (configuration 6 of
[test/driftwood](../../../test/driftwood/en/README.md) checks the agreement with the
discharge law).

**Weir coefficient (`culv_cw`) and water flowing down stairs into underground spaces.** Giving
`culv_cw` replaces the free-overflow coefficient 0.35 with that value $`C`$ and scales the
submerged-overflow coefficient to $`C \times 0.91/0.35`$ in proportion (so that the two formulas
stay continuous at the switch $`h_2/h_1 = 2/3`$). When omitted, Honma's 0.35 and 0.91 stay and the
discharge is bit-identical to before. When the entrances of stairs to underground malls and
subway stations are represented by culverts, it is used to check the difference from the
stair-inflow formulas of the literature. The formulas of the literature all let the overflow at
the entrance (the top of the stairs) set the inflow, and they neglect the travel time and the
acceleration on the stairs[^takahashi90]. Their ratios to the discharge of the Honma formula are
as follows (the definition of $`h`$ differs a little between the sources: the full-scale
experiment uses the upstream depth including the velocity head, and the NILIM formula the depth
above the entrance sill).

| Formula | $`h`$ = 0.1 m | 0.2 m | 0.3 m | 0.5 m | $`C`$ giving the same discharge | Source |
|---|---|---|---|---|---|---|
| Honma $`q = 0.35\sqrt{2g}\,h^{1.5}`$ | 1 | 1 | 1 | 1 | 0.35 (default) | [^honma40] |
| Step-drop formula $`q = \mu h\sqrt{gh}`$, $`\mu = 0.544`$ | 1.10 | 1.10 | 1.10 | 1.10 | 0.385 | [^toda04] |
| Full-scale stair experiment $`q = 1.980\,h^{1.621}`$ | 0.97 | 1.05 | 1.10 | 1.18 | 0.34–0.41 | [^ishigaki05] |
| NILIM experiment $`Q = 1.59\,B\,H^{1.65}`$ | 0.73 | 0.81 | 0.86 | 0.92 | 0.25–0.32 | [^mlit02] |

The step-drop $`\mu = 0.544 = (2/3)^{1.5}`$ is critical flow over a broad crest, the value used in
the underground-inundation analyses of Kyoto University (around Hakata Station, the Oike
underground mall in Kyoto and others)[^toda04]. The full-scale stair experiment measured a stair
1 m wide with 20 steps over $`h`$ ≈ 0.04–0.51 m and concluded that the step-drop formula
represents the inflow through stairs[^ishigaki05]. The NILIM formula is the one the guideline of
the Ministry of Land, Infrastructure, Transport and Tourism on flood measures for underground
spaces uses to estimate the inflow[^mlit02] (its original source, Civil Engineering Journal
vol. 43 no. 2, has not been checked). The Honma formula lies within the spread of these formulas
(−27 to +18 %). A formula whose exponent differs from 1.5 cannot be reproduced by one
coefficient, so choose $`C`$ that fits over the depth range of interest. The upstream depth in
the formula is the depth at the representative cell (the first cell of the intake cell set),
which is lower than the depth farther away by the drawdown of the water surface towards the
entrance (by an amount that depends on the grid spacing).
The example [underground_mall](../../../examples/underground_mall/en/README.md) shows how the volumes
entering the underground floors change when the coefficient of the stairs is fitted to the step-drop
formula (0.385) and to the NILIM formula (0.29).

![The De Marchi coefficient of side weirs against the Froude number, and the stair inflow formulas relative to Honma's formula](../../figs/hydraulics_coef_en.svg)

**Figure 3:** The default coefficient 0.35 and other formulas (formula values). (a) The De Marchi coefficient of side
weirs in Honma's form against the Froude number. (b) The stair inflow formulas relative to Honma's formula (the same
formulas as in the table above). The full-scale stair experiment is dotted outside the measured depths.

## 3. Pumps and diversions

Pumps and diversions have no hydraulic law: they are given as a
piecewise-linear $`Q(\text{reference})`$ of a reference value (water level
$`\eta`$ or depth $`h`$; linear interpolation, end values held outside) or as
a constant. Every step caps the transfer by the water actually present on
the intake side, so nothing is taken that is not there. A diversion is
passive and stops when the receiving level is at or above the intake
level (gravity cannot climb). A pump transfers forcibly to outside the
domain or to outlet cells; with intake from the conduit layer
(`f_pump_src = 1`) it draws from the storage of the conduit continuum. An
outlet cannot be placed on a sea-mask (fn_sw) cell; discharge into the sea
is expressed as drainage outside the system with the outlet omitted
([structures](structure.md)). The
specific capacity of urban pumping stations, 1–3 m³/s/km², corresponds to
10–20% of a 50 mm/h rainfall and is a **practical rule of thumb**.

## 4. Operation of dams and lakes

The capture set of the lake surface absorbs all arriving water into the
storage $`V`$ and releases it by the operation rule (a bucket model that
does not solve the flow on the water surface). Level and storage are
related by the HV curve (`dam_hv`) or the linear HV $`V = A(H - H_{\min})`$
($`A`$ = number of captured cells × cell area).

```math
Q = Q_0\ (\text{mode 1}),
\qquad
Q = r\,Q_{in}\ (\text{mode 2}),
\qquad
Q = Q(H)\ (\text{mode 3: piecewise, orifice or square-root law})
```

```math
Q_{ori} = BD\sqrt{\frac{2g}{1 + c_e}}\sqrt{H - z_b},
\qquad
Q_{\sqrt{}} = Q_{\max}\sqrt{\frac{H - z_b}{H_{sur} - z_b}}
```

Modes 1 and 2 carry the **emergency ramp** (above $`H_{tad}`$ the release
grows linearly to the inflow up to the surcharge level $`H_{sur}`$); the
excess over the surcharge is spilled and the storage below the minimum
level is dead storage. This is a **practical approximation** of the flood
operation of Japanese dam rules (emergency operation during exceptional
floods) as a linear ramp in storage. The default $`H_{tad}`$ =
minimum + 0.9 × (surcharge − minimum) is a placeholder when no rule value
is known. The flood response of a storage lake appears as the storage
attenuation $`A\,dH/dt = Q_{in} - Q(H)`$ (Figure 4 (b)), so the pass-through setting
(r = 1) is inappropriate for large lakes. The level zones and the emergency ramp are shown in
Figure 4 of the [structures chapter](structure.md#dams-and-lakes-list_struct_dam). The completely mixed water
quality is in [Water-quality models](wq_models.md) §6.

![Three ways of giving the level–release relation of mode 3, and lake area and storage attenuation](../../figs/hydraulics_rating_en.svg)

**Figure 4:** Level and release in mode 3 (natural regulation). (a) Examples of the three ways (formula values). A
polyline keeps its end value above the last point. When a surcharge level is given, storage above it spills in every
way. (b) Storage attenuation of a triangular inflow with the square-root law of (a) (linear HV; not ENCflow output).
The larger the lake, the lower and later the release peak; with pass-through (r = 1) the inflow leaves unchanged.

**Restricted level and regulation start flow** (modes 1 and 2). With the
restricted level $`H_{lim}`$ (`dam_hlim`), rule releases never lower the
reservoir below the floor $`V(H_{lim})`$ ($`Q\,\Delta t \le V - V(H_{lim})`$;
default: the minimum level). $`H_{lim}`$ corresponds to the lower end of the
flood-control capacity (the flood-storage preparation level)[^mlit19]. With
the regulation start flow $`Q_{on}`$ (`dam_qon`) and the release cap
$`Q_{\max}`$ (`dam_qmax`), mode 2 becomes

```math
Q = \begin{cases}
Q_{on} & (Q_{in} \le Q_{on}) \\
\min\{\,Q_{on} + r\,(Q_{in} - Q_{on}),\ Q_{\max}\,\} & (Q_{in} > Q_{on})
\end{cases}
```

At the floor the release is $`Q = \min(Q_{in}, Q_{on})`$ (the level is held and
the inflow passes through); above the floor with $`Q_{in} \le Q_{on}`$ the
reservoir is brought back to the floor at $`Q_{on}`$. Mode 1 with a floor (an
inflow below $`Q_0`$ passes through at a held level; above it, $`Q_0`$ is
released and the rest stored) is the **constant-release method** of the MLIT
technical standards[^mlit19]. The mode-2 form represents the
**constant-rate constant-release method**[^mlit19] (for an inflow at or above
the regulation start flow, a fixed ratio of the inflow until the peak, a
constant release after the peak) up to the peak without history; the
post-peak constant release is not represented (after the peak the release
keeps following the formula and decreases, storing more than the real rule).
The form of the formula (the rate applied to the excess over the start flow,
continuous at $`Q_{on}`$), bringing the reservoir back to the floor at
$`Q_{on}`$ after a flood, and the cap $`Q_{\max}`$ are choices of this project
(original). The source defines the methods in words. The relation between inflow and release is shown in
Figure 5 of the [structures chapter](structure.md#operating-rules-from-practice-modes-1-and-2).

**Replaying records** (modes 4 and 5). The recorded release $`Q_{rec}(t)`$ or
reservoir level $`H_{rec}(t)`$ is given as it is. $`t`$ is the end time of the
step, interpolated linearly as in the boundary time series.

```math
Q = Q_{rec}(t)\ (\text{mode 4}),
\qquad
Q\,\Delta t = \max\{\,V + Q_{in}\,\Delta t - V(H_{rec}(t)),\ 0\,\}\ (\text{mode 5})
```

($`V`$ is the storage at the end of the previous step.) Both keep the dead
storage limit and the spill above the surcharge, and the emergency ramp is not
applied. The part by which the model inflow differs from the record shows up
in the reservoir level in mode 4 and in the release in mode 5.

**External operation** (mode 6). The release $`Q_{ext}`$ is given from outside
through BMI (the value set last; `dam_q0` until the first set).

```math
Q = Q_{ext}\ (\text{mode 6})
```

The dead storage limit and the spill above the surcharge are the same as in
modes 4 and 5, and the emergency ramp is not applied. How the release is
decided (the operating rule) belongs to the caller's program; ENCflow neither
describes nor records that rule
([dams in BMI](../../../bmi/README.en.md#dam-reservoir-quantities-and-external-operation)).

## 5. Edge boundaries

Edge boundaries act only on edges where valid non-sea cells touch the grid
frame. They do not act on sea-mask (fn_sw) cells (the sea level is forced
by the [tide](tide.md)).

**Free outflow (type 1).** Advancing flow passes with the normal component
of the cell velocity, and standing water drains by a critical-depth drop:

```math
u_n = \max\!\left(\mathbf{u}\cdot\mathbf{n},\ u_c\,\max(\hat{\mathbf{d}}\cdot\mathbf{n}, 0)\right),
\qquad
u_c = \left(\frac{2}{3}\right)^{3/2}\sqrt{g\,h},
\qquad
q = u_n h
```

$`u_c h = (2/3)^{3/2}\sqrt{g}\,h^{3/2}`$ is the unit discharge of broad
critical flow (free overfall)[^chow59]; the drop velocity is projected as a
vector along the flow direction $`\hat{\mathbf{d}}`$ onto the three open
faces (Figure 5 (a); the ENC shares $`\sum L_k \mathbf{n}_k = \Delta x`$ make the total
equal to the natural width). The $`\max`$ excludes inflow.
$`\hat{\mathbf{d}}`$ is the direction of the cell velocity, and the outward direction of the edge in still
water. In boundary cells of a subgrid channel width, $`\hat{\mathbf{d}}`$ is the channel direction and the
passing speed is the velocity $`u_{ch}`$ of the upstream channel faces
($`u_n = \max(u_{ch}, u_c)\max(\hat{\mathbf{d}}\cdot\mathbf{n}, 0)`$). The total outflow is
$`\max(u_{ch}, u_c)\,h\,W`$ ($`W`$ is the channel width), so a uniform channel flow leaves without changing the
depth of the last cell.

**Long-wave radiation (type 2).** Only the deviation from the reference
level $`\eta_{ref}`$ is transmitted:

```math
u_n = \sqrt{\frac{g}{h}}\,(\eta - \eta_{ref}),
\qquad
u_n = u_{n,e} + \sqrt{\frac{g}{h}}\,(\eta - \eta_e)\ (\text{Flather: child grid of a nest})
```

The first is a Sommerfeld-type radiation condition passing the outgoing
characteristic $`\eta \pm u\sqrt{h/g}`$ of long waves; the second is the
Flather condition[^flather76] with external level and velocity, used by
`nest_bc = 3` of [nesting](nest.md). Still water gives zero flux and the
inflow of a drawdown is allowed (Figure 5 (b)). Both velocities are multiplied by the projection
$`\max(\hat{\mathbf{r}}\cdot\mathbf{n}, 0)`$ onto the outward direction of the edge $`\hat{\mathbf{r}}`$ (the channel
direction in boundary cells of a subgrid channel width) and distributed over the 3 open faces, so the total is per
natural width.

Type 2 passes without reflection small-amplitude long waves that reach the edge at normal incidence. For a plane linear
long wave incident at an angle $`\theta`$ from the normal, with incident and reflected amplitudes $`a_i`$ and $`a_r`$,
putting $`\eta - \eta_{ref} = a_i + a_r`$ and the normal velocity $`u_n = \sqrt{g/h}\,(a_i - a_r)\cos\theta`$ at the
edge into the formula above gives the reflection coefficient

```math
\left|\frac{a_r}{a_i}\right| = \frac{1 - \cos\theta}{1 + \cos\theta}
```

(the reflection coefficient of a first-order absorbing boundary condition; this family of conditions is Engquist &
Majda[^engquist77]). It is 0.07 at $`\theta`$ = 30°, 0.17 at 45° and 0.33 at 60°. These are values of the continuous
equations; the reflection of obliquely incident waves on the grid has not been measured. A wave whose amplitude is not
small compared with the depth is partly reflected too, because the flux $`\sqrt{gh}\,(\eta - \eta_{ref})`$ differs from
the flux of a nonlinear simple wave. A nonhydrostatic computation solves the cells within `nh_bc_margin` of the boundary
as hydrostatic ([nonhydrostatic](nonhydrostatic.md) §4), so a short dispersive wave changes speed where it enters that
band and is partly reflected.

In a narrow channel, a wave at normal incidence is reflected as well. In a corner cell next to a wall edge the diagonal
face that leaves through the corner is closed, so the width open to the wave is narrower by $`1 - 1/\sqrt{2}`$ = 0.29 of a
cell for each corner. For a channel $`N`$ cells wide between two walls the open share of the width is
$`r = 1 - (2 - \sqrt{2})/N`$. The discharge leaving at the edge, $`r\sqrt{gh}\,(a_i + a_r)`$, equals the discharge in the
channel, $`\sqrt{gh}\,(a_i - a_r)`$, which gives the reflection coefficient

```math
\left|\frac{a_r}{a_i}\right| = \frac{1 - r}{1 + r}
```

(0.41 for $`N`$ = 1, 0.11 for 3 and 0.03 for 10). In trial runs of a wave reaching the edge of a channel 30 m deep, a wave
0.1 m high was reflected with a coefficient of 0.414 for $`N`$ = 1, 0.108 for 3 and 0.013 for 61 (0.005 by the formula),
and a wave 4 m high with 0.44 for $`N`$ = 1.

**Lateral Neumann (type 3).** The partner cell $`(i_n, j_n)`$ outside the grid is
taken as the mirror cell $`(\mathrm{clamp}(i_n), \mathrm{clamp}(j_n))`$ moved into the
grid along the normal of the edge (Figure 5 (c)), and the momentum equation of the boundary face is
solved with the same formula as an interior face (the normal gradients of water level
and ground are zero; the gradient along the boundary remains). The wet/dry rule, the adaptive
Runge–Kutta, the suppression of excessive outflow and the reassignment of blocked openings follow
the same rules as interior faces, and the face closes only when both its own cell and the mirror
cell are dry. The advection term of the
boundary face is computed from its own control volume with the same formula as an interior
face, and positions outside the grid (where the advection stencils of the boundary face or
of interior faces leave the grid) read the mirror (developer.md §90.19). A face with both of its
ends outside the grid is read from the boundary face onto which it is shifted along the normal of
the side (outside a corner where two type 3 sides meet, the mean of the boundary faces of the two
sides; developer.md §239). Because the outside has zero gradient, momentum carried in from outside does not
accelerate the flow entering through the side. The surface slope across the side is also zero, however, so
nothing pushes back a flow that has started to enter. Where the flow near the inflow side is not uniform
along the side (near a river mouth, a delta or a structure, where the current changes the waves, or
where the topography changes), water can keep entering and the inflow can grow ([limits in the
boundary-condition chapter](boundary.md#what-it-cannot-do-and-the-limits-of-accuracy)). For the diffusion
term, the diffusion of the cells touching the side is computed
with the mirror in place of the neighbours outside the grid, and the boundary face adds the
mean of the diffusion of its own cell and the mirror cell ([diffusion term](diffusion.md)).
Scalars such as suspended sediment and water quality enter with the concentration of the mirror
cell, the horizontal mixing of water quality ([water-quality supplement](wq_models.md) §7) acts by the
difference between the concentrations of the own cell and the mirror cell, and bed load copies the flux of the
face one cell inside along the normal of the side (all with zero gradient). The initial velocity (`u0`, `v0`)
is placed on the boundary faces as the mean of the own cell and the mirror cell, as on interior faces, so a
uniform flow across the side starts as if it continued outside. The type serves wave-driven longshore currents ([coastal wave field](wavefield.md)),
and in a flow that is uniform alongshore the boundary rows have the same solution as the interior
rows (developer.md §90).
Copying the velocity and flux of a boundary face directly from the face one cell inside
is not used, because it diverges through a positive feedback between the water level of
the boundary row and the boundary flux.

The diagonal face at a corner where two edges meet is solved once, against its own cell, if both edges are type 3. If the other
edge is free outflow (type 1) or long-wave radiation (type 2), the formula of that type is used, and if either is a wall, the
face is closed. A uniform flow that crosses four edges obliquely decays by bed friction alone, and its depth does not change
(un4 of [test/stageside](../../../test/stageside/en/README.md)).

Where cells that are not computed (outside the domain mask) touch a type 3 edge, the outside is a continuation of them. The
diagonal boundary face that leads there from the neighbouring cell is closed, like an interior face towards a cell that is not
computed. On a coast whose land is left out of the computation, a flow that is uniform alongshore therefore has the same
solution in the boundary rows and the interior rows as well (the mask configuration of
[test/wfcurrent](../../../test/wfcurrent/en/README.md)).

Where sea cells (sea mask `fn_sw`) touch a type 3 edge, the same sea continues outside. The diagonal boundary face of the
column next to the sea cells has a sea cell as its mirror and is solved against the level of the sea with the same formula as
an interior face between land and sea. That it has no advection term and passes no bed load is also the same as for an interior
face. If the flow is uniform alongshore, the boundary rows and the interior rows therefore have the same solution in the column
next to the sea as well (t and r of [test/stageside](../../../test/stageside/en/README.md)).

Where a levee or seawall (a virtual wall on cell boundaries) reaches a type 3 edge, the same wall also stands between the
mirror cells, so the wall is taken to continue straight on outside, normal to the edge. The cells on the two sides of the
wall are neighbours along the edge, so the diagonal boundary faces that connect one of them with the mirror of the other cross
the wall. The discharge of these faces is set by the same overflow formula and the same counting of the length of the wall as on
the edges inside ([channels explained](channel_models.md#length-of-the-wall-and-passage-widths-of-the-edges) §1), and they pass
no water while the level is below the crest. They pass no bed load either. In a flow that is uniform along the wall, the
boundary rows have the same solution as the interior rows ([test/wallflow](../../../test/wallflow/en/README.md); in a trial with
an overflow 1 m above the crest for 40 s, the depths of the rows differed by 0.2 mm, which comes from the advection term).

Where a fully breached opening ([channels explained](channel_models.md) §4) reaches a type 3 edge, the levee that continues outside is
taken to have the same opening. These diagonal boundary faces are then solved like the diagonal edges of a breach inside, and bed load
passes them. In a flow that is uniform along the levee, the bed of the boundary rows is also the same as that of the interior rows
([test/breachflow](../../../test/breachflow/en/README.md); no difference with the diffusion wave, which has no advection term, and within 0.4 mm with the dynamic wave). With
the setting that does not open the diagonal edges of a breach (`f_br_diag = 0`), these faces remain walls, as they do inside.

![Projection of the critical velocity of free outflow onto the three open faces, radiation, and the mirror cells of the side Neumann condition](../../figs/hydraulics_edge_en.svg)

**Figure 5:** The three types of edge boundary (schematic; square cells, regular octagon of the default diagonal
ratio). (a) Projection of the critical velocity of free outflow onto the three open faces. The arrow length is
$`\max(\hat{\mathbf{d}}\cdot\mathbf{n}_k, 0)`$, and for still water the total is the grid spacing Δ. (b) Radiation:
outflow above the reference level, inflow below it. (c) Mirror cells of the side Neumann condition (an east edge).

**Periodic (type 4).** Used for the pair of the north and south edges. The same field is taken to repeat without end at every
north-south length $`L`$ of the computed rows.

```math
f(x,\ y + L,\ t) = f(x,\ y,\ t)
```

$`f`$ stands for every computed quantity: the water level, the velocity, the sediment concentration, the bed level, the wave energy
and so on. There is no boundary equation; the northernmost row and the southernmost row are joined by the same equations as
neighbouring rows inside. Since there is no edge, no wave is reflected there and no water enters or leaves. With walls on the west and
east edges the total volumes of water and sediment do not change. In return, the wavelengths of patterns along the shore are limited to
$`L`$ divided by whole numbers, and no pattern longer than $`L`$ appears. Patterns that grow by themselves, such as disturbances of a
longshore current, may behave differently depending on $`L`$[^allen96], so compare with a run of a different length. For computations of
coasts, XBeach has a boundary based on the same idea (`cyclic`)[^xbeach-lat].

The computation of a cell reads at most the 2 neighbouring rows. In a parallel run (MPI) the grid is divided into strips of rows, and each
strip is computed after receiving 2 rows on either side from the neighbouring strips. The periodic boundary uses this structure: the copied
rows at both ends of the grid take the place of the rows received from a neighbouring strip. Whenever strips exchange rows, the copies are
rewritten with the values of the opposite rows, so the rows at the ends go through the same procedures as the rows inside, and the result at
the seam does not differ from that of any other row, rounding included ([test/periodic](../../../test/periodic/en/README.md) checks this by
bitwise agreement with runs whose grid rows are rotated). Three copied rows are needed so that quantities that depend on the neighbours,
such as the passage widths, are found correctly at the start for the 2 rows that the computation reads. Totals and ledgers are summed over
the computed rows only.

It can be used with functions that compute from neighbouring rows only (flow, sediment, waves and so on). Combined with functions that
exchange between distant rows, or whose behaviour at the seam has not been checked, such as channel networks, structures and groundwater,
the run stops at start-up ([boundary conditions chapter](boundary.md#periodic-boundary-f_bc_n--f_bc_s--4)).

**Segment inflow (type D).** The total discharge $`Q`$ of the segment is
distributed over the open faces:

```math
q_m = \alpha\,\frac{Q\,w(d_m)}{\sum_k w(d_k)L_k} + (1 - \alpha)\frac{Q}{\sum_k L_k},
\qquad
w = 1,\ d,\ d^{5/3}\ (\texttt{inflow\_dist} = 0, 1, 2),
\qquad
\alpha = \mathrm{clamp}\!\left(2(1 - Fr_{\max}),\ 0,\ 1\right)
```

$`L`$ is the passage width of an inflow face, and $`d_m`$ is the depth used for the
weight (see below; the same as the depth $`h_m`$ of the cell when the water surface is level).
The weight $`d^{5/3}`$ is the conveyance distribution of a uniform-slope
cross-section under the Manning law[^chow59], a river-like distribution in
which deeper cells also flow faster (Figure 6 (a)). $`Fr_{\max}`$ is the Froude number of
the flow that the weighted distribution puts into the deepest cell: weighted for
$`Fr \le 0.5`$, uniform for $`Fr \ge 1`$, continuous in between (Figure 6 (b); since
$`\alpha Fr \le 1/2`$ the weighted part never gives the deepest cell more than half the
critical discharge, which stabilises dry cross-sections). Being a
continuous function of the depth, the distribution has no switching
oscillation and no memory, and restarts are exact. Faces of cells that
touch a wall corner or nodata and lack the interior edge that would pass
the inflow are closed automatically (developer.md §69.9).

$`Fr_{\max}`$ is computed from the discharge per cell width (the discharge per passage width $`q_m`$ times the ratio of the passage
width to the cell width, 0.41 for square cells) and the largest depth in the segment. In fast rivers, modes 1 and 2 start to blend
in the uniform distribution at a Froude number of 0.5, and in supercritical flow the distribution is uniform, so that in a section
with floodplains too much water enters the floodplains. Keep the inflow segment several river widths away from the reach of
interest.

**Depth used for the weight.** With the depth $`h_m`$ of the cell as the weight, a tilt of the water surface across the river would
feed back into the distribution. Where the tilt raises the surface by $`\eta'`$, the discharge per unit width would increase by
$`q' = p\,q\,\eta'/h`$ ($`p`$ is the exponent of the weight, 5/3 for $`h^{5/3}`$). The energy that this inflow gives to a swing of the
surface across the river is $`p`$ times the energy that the flow carries away downstream (our own estimate for linear waves). In a
slow river with little friction, the gain exceeds the losses, and a swing grows with the period of a wave that crosses the river
and returns, $`2B/\sqrt{gh}`$ ($`B`$ is the width). The depth is therefore measured from the mean water level $`\eta_s`$ of the
segment (our own method):

```math
\eta_s = \frac{\sum_m w(h_m)\,L_m\,(z_m + h_m)}{\sum_m w(h_m)\,L_m},
\qquad
d_m = \min\!\left(\max(\eta_s - z_m,\ 0),\ 1.5\,h_m\right)
```

$`z_m`$ is the ground elevation of the inflow cell. This treats the water level of a section across the flow as a single value, like
a one-dimensional river model. The tilt does not feed back into the distribution, so the swing does not grow (in rivers 16–120 m
wide whose surface starts with a tilt of 1 cm, the standard deviation of the difference in water level between the two sides drops to
1 mm or less; [test/inflowdist](../../../test/inflowdist/en/README.md)). The mean carries the weight $`w(h_m)`$ so that thin pools
above the river do not pull it up. The upper limit $`1.5\,h_m`$ keeps the water of the river from entering too much where the depth
measured from the river level is large, such as low land behind a levee. If two rivers with different water levels are put in one
segment, the mean level does not fit either of them and too much water enters the river with the lower level (36 % and 64 % for two
rivers of the same shape whose levels differ by 1 m). Give each river its own segment.

The velocity of an inflow face is the face discharge $`q_m`$ divided by the
edge depth (the mass is set by $`q_m`$ alone; the velocity is used by the
advection and by the reconstruction of the cell velocity). The edge depth
is the depth of the inflow cell, with a floor at the depth of the incoming
flow so that the velocity does not diverge when water enters a dry bed or
a thin layer:

```math
h_e = \max\!\left(h,\ \min(h_c,\ h_n),\ d_v\right),\qquad
h_c = \left(\frac{q_m^2}{g}\right)^{1/3},\qquad
h_n = \left(\frac{q_c\, n}{\sqrt{S}}\right)^{3/5}
```

$`h_n`$ is the Manning uniform-flow depth on the bed slope $`S`$ from the
inflow cell to its inner neighbour, and $`q_c`$ is the discharge per cell
width ($`q_m`$ is per passage width of the face; for the normal face of a
square cell $`q_c = 0.41\,q_m`$). On gentle slopes the floor is $`h_c`$, on
steeper slopes the uniform-flow depth, so the floor never exceeds the depth
of the flow (Figure 6 (c)). With $`S \le 0`$ it is $`h_c`$. The floor $`h_c`$ alone exceeds
the depth of the flow when the Froude number of the uniform inflow is above
the passage ratio (0.41 for square cells); the inflow cell then flows slower
than the uniform flow, floods leave it uneroded, and it seeds steps
(developer.md §89.23 and §89.25, in Japanese; for the difference from earlier
versions, see §8; the form of this floor is our own simplification).

![Distribution of the segment inflow over a cross-section, the blending factor α, and the floor of the inflow edge depth](../../figs/hydraulics_inflow_en.svg)

**Figure 6:** Segment inflow (formula values). (a) Share given to each face of a section of 11 cells ($`\alpha`$ = 1).
`inflow_dist` = 0 also gives dry cells an equal share; 1 and 2 give shares to the wet cells only. (b) The blending
factor $`\alpha`$ and $`\alpha\,Fr_{\max}`$. (c) Floor of the inflow edge depth ($`q_m`$ = 2 m²/s, $`n`$ = 0.035).
The floor is the smaller of $`h_c`$ and the uniform-flow depth $`h_n`$.

## 6. Parameters and the basis of their defaults

The labels in the Basis column are explained in [How to read the basis of a default](../users_guide.md#how-to-read-the-basis-of-a-default).

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| culv_width / culv_height / culv_zin / culv_zout | required | section and inverts (§2) | **given** dimensions from the structure register |
| culv_length | 0 | pipe length $`L`$ | **given** 0 = no friction loss |
| culv_manning | 0.02 | pipe roughness $`n`$ | **customary value** upper practical value of concrete pipes |
| culv_ce | 0.5 | entrance loss coefficient $`c_e`$ | **literature value** square-edged entrance[^fhwa12]; values for each shape and the difference from experiments in §2 |
| culv_flap / culv_gate_rule / culv_gate_ref | 0 / none / 1 | flap, opening rule, reference side | **given** the opening is a linear multiplier (approximation) |
| culv_jam | 0 | put the loss of the driftwood jammed at the inlet into the discharge law (§2) | **method** enabled with 1; the loss formula is ENCflow's own ([Driftwood models explained](driftwood_models.md) §6) |
| pump_q0 / pump_rule / f_pump_ref | — | constant discharge / operation rule / reference (§3) | **given** operation rule |
| div_q0 / div_rule | — | constant discharge / rating (§3) | **given** |
| dam_hv / dam_hmin / dam_hsur | — | HV curve / linear HV floor and surcharge (§4) | **given** project data; a lake of unknown depth: normal level − 5 m (empirical) |
| f_dam_mode / dam_q0 / dam_rate | — | operation mode and values (in mode 6, dam_q0 is the release until a target is given from outside) | **given** |
| dam_hlim / dam_qon | minimum level / none | restricted level (floor of rule releases) / regulation start flow (§4) | **given** operating rules[^mlit19] |
| dam_qout_val / dam_h_val (and fn_*) | — | release / water-level time series (replaying records, §4) | **given** operation records |
| dam_hq_rule / dam_ori_* / dam_qmax | — | natural-regulation rating / orifice / square-root law (dam_qmax is the release cap in mode 2) | **given** the orifice $`c_e`$ default 0.5 is the culvert value |
| dam_tadashigaki | min + 0.9(surcharge − min) | start level of the emergency ramp | **customary value** practical placeholder |
| f_bc_w/e/n/s | 0 | type of the edge boundary (§5) | **method** 0: wall, 1: free outflow (critical drop), 2: radiation, 3: lateral Neumann, 4: periodic (only the pair of the north and south edges) |
| bc_eta_* | derived from the initial state | reference level of the radiation | **derived** explicit value > e0 of f_htype=2 > initial level of each boundary cell; the last gives exactly zero radiation flux at t = 0 cell by cell. On restart it is derived again from the restored state ([Suspend and restart](restart.md)) |
| inflow_dist | 0 | distribution of the segment inflow (§5) | **method** 2 = Manning conveyance[^chow59]; use 2 for river cross-sections. Measuring the depth from the mean water level of the segment and blending with the uniform distribution are our own methods |

**Where to look when revising the defaults**

- The culvert entrance loss coefficient ranges 0.2–0.9 with the inlet
  shape; pick it from the table in §2 for box culverts and from the tables
  of the FHWA design manual[^fhwa12] for other shapes. Pipe
  roughness: concrete 0.012–0.015 (new) to 0.02 (aged, with deposits),
  corrugated steel 0.024.
- Pump and dam operation rules come straight from the operator's rules
  (release rules, emergency operation). The HV curve can be replaced by a
  linear approximation (dam_hmin, dam_hsur) from the bathymetry or from the
  gross and effective storage of the dam specifications.

The coefficients 0.35 and 0.91 of levee overtopping ([channels](channel.md))
are those of the Honma formula in §1. For channel levees they can be changed
with `bank_cw` (§1); for seawalls they are fixed.

## 7. Verification cases

| Case | Content | Point |
|---|---|---|
| [test/culvert](../../../test/culvert/en/README.md) | drainage through a culvert (three regimes) | the ledger agrees with the discharge law, and the discharge does not dip right after the inlet submerges |
| [culvert_flume](../../../examples/culvert_flume/en/README.md) (example) | discharge and headwater of a box culvert | difference from flume experiments and the USGS discharge coefficients, and the effect of the entrance loss coefficient, the grid and the time step |
| [test/damwq](../../../test/damwq/en/README.md) | constant release of a dam and a pond | storage and release ledger agree with the analytical solution |
| [test/damops](../../../test/damops/en/README.md) | dam operation rules (restricted level, regulation start flow, record time series) | formulas and series match at every recorded row, volume of the closed system conserved, restart continuation |
| [test/bmi_dam](../../../test/bmi_dam/en/README.md) | external operation of dams (BMI) | a release given from outside matches a time-series dam on every row, the sample controller, volume of the closed system conserved |
| [test/coastal_drain](../../../test/coastal_drain/en/README.md) | pumping station from the conduit layer with a sea outfall | transfer of the pumping station |
| [test/floors](../../../test/floors/en/README.md) | floors placed side by side on one grid with stair weirs (default coefficient and `culv_cw`) | target discharge of the flow ledger agrees with the weir formula; drainage of a flat pool over a weir agrees with the analytic solution and with the ODE of two weirs |
| [test/nhcurrent](../../../test/nhcurrent/en/README.md) | uniform flow and sine wave from prescribed levels | use of prescribed-level boundaries |
| [test/inflowdist](../../../test/inflowdist/en/README.md) | distribution of the segment inflow (`inflow_dist` = 1, 2) | shares match the formula, no swing of the water surface grows, the water level is level across a slow river with floodplains (difference 5 mm). In a fast river a little of the uniform distribution blends in and the difference is 57 mm |
| [test/sedinflow](../../../test/sedinflow/en/README.md) | total segment inflow with sediment | ledger closure of the inflow |
| [test/nest_identity](../../../test/nest_identity/en/README.md) | Flather versus radiation boundary | both agree for a still parent grid |
| [test/periodic](../../../test/periodic/en/README.md) | periodic boundary | agrees with theory for a flow slowed by friction and for a standing wave, agrees in every bit with runs whose grid rows are rotated, conserves the volumes of water and sediment |
| [tutorials/wave](../../../tutorials/wave/en/README.md) Step 3 | radiation boundary | transmission and reflection of waves |

## 8. Changes that altered results (for comparing with earlier versions)

With the same input, versions before the following dates give different results. As a guide when comparing with
results run earlier, the main changes to structures and boundary conditions are listed (newest first). The changes to
the water-quality mass carried by structures and withdrawals and to the horizontal mixing at a lateral Neumann edge (type 3)
are in the table of §11 of the [water-quality supplement](wq_models.md), the change to levees that reach a type 3 edge in the
table of §7 of [channels explained](channel_models.md), and the change to a shoreline that meets a type 3 edge in the table of
§7 of [cap on the edge depth](dry_head_cap.md). The development record (developer.md) is in Japanese.

| Date | What changed | Effect on the results | Development record |
|---|---|---|---|
| 2027-01-02 | The Froude number that sets how much of the uniform distribution is blended into the distribution of a segment inflow (`inflow_dist` = 1, 2) is computed from the discharge per cell width instead of the discharge per passage width of the face (§5) | Runs with `inflow_dist` = 1 or 2 in which the Froude number of the inflow exceeds 0.2. Before, the Froude number was 2.4 times too large (square cells), so the uniform distribution started to blend in at 0.2, and at 0.4 the distribution was uniform (in the river with floodplains and a slope of 1/1000 of [test/inflowdist](../../../test/inflowdist/en/README.md), the difference in water level across the inlet was 373 mm; now it is 57 mm) | §283.29 |
| 2027-01-02 | The weights of the distribution of a segment inflow (`inflow_dist` = 1, 2) use the depth from the mean water level of the segment down to the ground of the cell (up to 1.5 times the depth of the cell) instead of the depth of the cell (§5) | Runs with `inflow_dist` = 1 or 2 in which the water surface at the inlet is not level across the river (no change where it is level). Before, more water entered on the higher side and strengthened the tilt, and in slow rivers of about 0.5 m/s the water surface at the inlet kept swinging from bank to bank (in the river 16 m wide of [test/inflowdist](../../../test/inflowdist/en/README.md), the standard deviation of the difference in water level between the two sides was 199 mm; now less than 0.1 mm) | §283.24 |
| 2026-12-27 | Opening the western or eastern edge (types 1 to 3) has no effect when the valid cells do not reach the outermost column on that side (§5) | Runs that open the western or eastern edge of a grid whose three or more outermost columns on that side have no valid cell (for example, a catchment cut out with the domain mask). Before, the velocity of the outflow (or of the other types) was put on faces inside the catchment and disturbed the flow there (in [test/openside](../../../test/openside/en/README.md), water 1 m deep that should stay at rest started to move and its depth was 0.02 to 1.5 m after 20 s; in the Chichibu catchment on a 500 m grid with all four edges as free outflow, the depth after 6 hours changed by more than 1 cm in 111 of the 2,870 cells). It does not happen at the northern and southern edges | §257 |
| 2026-12-27 | The end cells of a grid of one row or one column can be used for a section inflow. A grid of a single cell stops with a message that gives the reason (§5) | Runs with a section inflow at an end cell of a grid of one row or one column. Before, the program wrote outside the array it had prepared (the results did not change in the runs tried, but other values could have been damaged) | §257 |
| 2026-12-25 | The boundary faces of a lateral Neumann edge (type 3) also start with the initial velocity (`u0`, `v0`) (§5) | Runs with an initial velocity across a type 3 edge. Before, the boundary faces started from a velocity of 0, and the initial flow stopped at the edge as if it met a wall (in un4 of [test/stageside](../../../test/stageside/en/README.md), a depth that should stay at 2 m fell to 0.6 m within 10 minutes). Also in runs that start from still water, if the initial water level was not in balance, the rows at a type 3 edge were one time step ahead of the others (at most 1 cm in depth in a trial with a step of 0.3 m in the water level) | §240 |
| 2026-12-25 | The diagonal face at a corner next to a lateral Neumann edge (type 3) advances once per time step. If the other edge is free outflow or long-wave radiation, it has the value of the formula of that type (§5) | Runs in which a type 3 edge meets another open edge at a corner. Before, the corner face was advanced twice, once for each of the two edges, so that friction and the like acted twice. The effect is confined to the surroundings of the corner and is normally small (1e-5 m/s in the velocity of the five columns next to the corner in a channel whose type 3 edges meet a radiation edge; up to 3 mm in the depth of the corner cell on uneven ground where a type 3 edge meets a free-outflow edge). It is large in a run whose uniform initial flow crosses four edges (0.11 m less depth after 10 minutes in the same un4) | §240 |
| 2026-12-25 | Where sea cells (sea mask `fn_sw`) touch a lateral Neumann edge (type 3), the diagonal boundary face of the neighbouring cell is solved against the level of the sea (§5) | Runs in which sea cells touch a type 3 edge and water flows between the sea and the land (a rising and falling tide, a river flowing into the sea and the like). Before, the gradient to the sea level did not enter this face, and the flow next to the sea was disturbed at the edge (in [test/stageside](../../../test/stageside/en/README.md), the velocity along the bank, which should be 0, reached 0.16 m/s where a channel flows into the sea, and a run with inflow from the sea diverged and stopped before 20 minutes with the default advection rules). Bed load no longer leaves the domain through this face either | §238 |
| 2026-12-24 | Where cells that are not computed (outside the domain mask) touch a lateral Neumann edge (type 3), the diagonal boundary face that leads outside them is closed (§5) | Runs that leave the land or other cells out of the computation with the domain mask, where the rim of the mask reaches a type 3 edge, and that have a flow along the shore driven by the wave force or the like. Before, this face stayed open and the flow next to the excluded cells was disturbed (in the mask configuration of [test/wfcurrent](../../../test/wfcurrent/en/README.md), the longshore current that should be uniform at 0.027 m/s ranged from 0.017 to 0.059 m/s from row to row) | §230 |
| 2026-12-23 | At the start of a restart (`f_state_restore = 1`), the depth of the prescribed water level cells is not set again from the stage; the run continues from the saved depth ([prescribed water level cells in the boundary chapter](boundary.md#prescribed-water-level-cells-list_bound_stage)) | Restarted runs that combine prescribed water level cells with a process that changes the bed or the depth of those cells (landform change, infiltration, evapotranspiration and so on). Before, the depth of the cells differed from the uninterrupted run by the change of one step, and the difference remained (in the virtual-wall run with bed load of §4 of [Channel models](channel_models.md), the depth differed by up to 5 mm 90–100 minutes after the restart, and by 9 mm with the movable soil limited to 0.5 m) | §7.11 |
| 2026-12-20 | The volume exchanged between a lake and the groundwater by the lake-level groundwater forcing (`dam_gw`) is computed without multiplying by the building porosity gv of the lake cells (the groundwater amount is per cell area; [forcing the groundwater head to the lake level in the structures chapter](structure.md#forcing-the-groundwater-head-to-the-lake-level-dam_gw)) | Runs that give gv < 1 to the lake cells of `dam_gw`. Before, the volume the lake lost was gv times the volume the groundwater gained, and the difference was created (in the groundwater-forcing setting of test/damops, when the soil of two lake cells with gv 0.5 and 0.8 filled in the first step, the lakes lost 26 m³, the groundwater gained 40 m³ and the total water grew by 14 m³). Runs whose lake cells all have gv = 1 do not change | §192.3 |
| 2026-12-17 | The stage to which the depth of a prescribed water level cell is reset at the start of a restart (`f_state_restore = 1`) is the value of the saved time ([prescribed water level cells in the boundary chapter](boundary.md#prescribed-water-level-cells-list_bound_stage)) | Restarted runs whose stage is given as a time series, when the stage at the restart time differs from its value at the start time of the run. Before, only in the first step after the restart the depth of the prescribed cells was set from the stage at the start time, and the run departed from the straight run (param_rev.txt of test/wqbound restarted at 3900 s, when the stage is 0.083 m: the total depth differed by relative 3e-6 at 90 minutes and 3e-5 at 120 minutes). Now it is bit-identical to the straight run | §7.4 |
| 2026-12-17 | The `t(hour)` and `t(min)` of the dam CSV files and of the discharge ledgers of structures are written wider with 4 decimals when they do not fit the width of 13 ([Input and output formats](io.md#output-file-scheme)) | Dam CSV files and discharge ledgers of runs with very long times. Before, `t(min)` was filled with `*` from 1×10⁸ minutes (about 190 years). The output of times that fit the width and the value columns do not change | §160.5 |
| 2026-11-03 | Prescribed water level cells become water outside the system for transported quantities (water quality, suspended sediment, saltwater layer, driftwood, debris): every step the column quantity of a prescribed cell is reset to the boundary concentration times the depth ([prescribed water level cells in the boundary chapter](boundary.md#prescribed-water-level-cells-list_bound_stage)) | Runs that combine prescribed water level cells with transported quantities. Before, a quantity that flowed into a prescribed cell kept accumulating there: at an outlet drain it stayed in the ledger as surface mass, and at backwater or tidal boundaries the apparent concentration rose and the mass came back into the domain when the flow reversed | §30.9 |
| 2026-10-28 | The advection term of the boundary face of the lateral Neumann edge (type 3 of the edge boundaries) is computed from a control volume that reads mirror cells outside the grid (§5) | Runs in which flow enters through a lateral Neumann edge. Before, the value of the face one cell inward was copied, so when the flow was non-uniform along the side the inflow could keep strengthening and diverge | §90.16, §90.19 |
| 2026-10-28 | The floor of the edge depth on the inflow face of a section inflow is the smaller of the critical depth $`h_c`$ and the Manning uniform-flow depth $`h_n`$ for the bed slope from the inflow cell inward (before, $`h_c`$; §5) | Section inflows whose uniform-flow Froude number exceeds the passage ratio (0.41 for square cells). Before, the floor exceeded the depth of the flow and held back the velocity of the inflow cell (0.71 times the uniform-flow velocity in a channel one cell wide with slope 0.05 and Froude number 1.8 in test/uniflow), and floods left the inflow cell uneroded, seeding steps | §89.25 |
| 2026-10-12 | The downstream side of the level difference for the pipe flow of a culvert is the outlet invert + $`(d_c + D)/2`$ when the outlet is not submerged (§2) | The discharge of culverts right after the inlet submerges. Before, the crown of the outlet was used as the reference, so the discharge dipped temporarily right after the upstream level passed the crown (with B = D = 1 m, 0.51 m³/s at an upstream depth of 1.02D, against 1.60 m³/s now) | §22 |
| 2026-10-04 | The drop velocity of free outflow (type 1) and the velocity of long-wave radiation (type 2) are projected, as vectors along the flow direction (for still water and for radiation, the outward direction of the edge), onto the 3 open faces of a boundary cell (the total is per natural width; §5, [edge boundaries in the boundary chapter](boundary.md#edge-boundaries-list_bound_edge)) | Runs with free-outflow or long-wave-radiation edges. Before, the same velocity stood on all 3 faces, so they drained or transmitted 1.24 times the natural width (an artificial drawdown of −0.38 m over the last 6 cells of the straight channel in test/bendloss, now −0.02 m; the total water S at 14 s in Step 3 of tutorials/wave was 1.0026, now 1.0042) | §68.30 |

The § numbers of the development record are sections of docs/developer.md.

## References

[^honma40]: Honma, M. (1940): Coefficient of discharge of low overflow weirs. *J. Jpn. Soc. Civil Eng.*, 26(6), 635–645; 26(9), 849–862 (in Japanese). (Honma formula; coefficients 0.35 and 0.91)
[^subramanya72]: Subramanya, K. and Awasthy, S. C. (1972): Spatially varied flow over side-weirs. *Journal of the Hydraulics Division*, ASCE, 98(HY1), 1–10. doi:10.1061/JYCEAJ.0003188 (bibliographic data and the presentation of the formula in secondary sources checked; the paper itself not checked. Relation between the De Marchi coefficient of side weirs in subcritical flow and the Froude number)
[^fhwa12]: Schall, J. D., Thompson, P. L., Zerges, S. M., Kilgore, R. T. and Morris, J. L. (2012): Hydraulic Design of Highway Culverts, 3rd ed. *FHWA Hydraulic Design Series*, 5 (HDS-5), FHWA-HIF-12-026. (entrance loss coefficients and pipe friction of culverts)
[^txdot]: Texas Department of Transportation: *Hydraulic Design Manual*, Chapter 8, Section 3. https://www.txdot.gov/manuals/des/hyd/chapter-8--culverts/section-3--hydraulic-operation-of-culverts.html (inlet control and outlet control, and Table 8-5 of entrance loss coefficients, which follows Table 4-1 of AASHTO, *Highway Drainage Manual Guidelines*, 4th ed.)
[^bodhaine68]: Bodhaine, G. L. (1968): Measurement of peak discharge at culverts by indirect methods. *Techniques of Water-Resources Investigations of the United States Geological Survey*, Book 3, Chapter A3. https://pubs.usgs.gov/twri/twri3-a3/ (the six types of culvert flow and their discharge coefficients; Figure 15 gives the barrel length and bed slope for which a submerged inlet is under inlet control)
[^charbeneau04]: Charbeneau, R. J., Benson, K. S. and Trub, J. D. (2004): Evaluation of hydraulic effects of culvert safety end treatments. Technical Report 0-2109-2 (FHWA/TX-06/0-2109-2), Center for Transportation Research, The University of Texas at Austin. https://library.ctr.utexas.edu/ctr-publications/0-2109-2.pdf (experiments on models of box culverts; formulas for inlet control and their coefficients for each inlet shape)
[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill. (critical-depth drop and broad-crested weir, Manning conveyance)
[^flather76]: Flather, R. A. (1976): A tidal model of the north-west European continental shelf. *Mém. Soc. R. Sci. Liège*, Ser. 6, 10, 141–164. (Flather radiation condition)
[^engquist77]: Engquist, B. and Majda, A. (1977): Absorbing boundary conditions for the numerical simulation of waves. *Mathematics of Computation*, 31(139), 629–651. (The family of local absorbing boundary conditions and its application to the wave equation and the linearized shallow-water equations. Bibliographic data checked; the text not consulted. The reflection coefficient in §5 comes from the derivation given there.)
[^allen96]: Allen, J. S., Newberger, P. A. and Holman, R. A. (1996): Nonlinear shear instabilities of alongshore currents on plane beaches. *Journal of Fluid Mechanics*, 310, 181–213. doi:10.1017/S0022112096001772 (in shallow-water computations that are periodic along the shore, the disturbances of the longshore current behave differently when the length of the domain equals the wavelength of the fastest-growing wave and when it is much longer; checked in the abstract, main text not checked)
[^xbeach-lat]: Deltares: *XBeach manual*, Lateral boundary conditions. https://xbeach.readthedocs.io/en/latest/xbeach_manual.html (the options for the lateral sides `neumann`, `wall`, `no_advec` and `neumann_v`, and `cyclic`, which joins the two sides)
[^takahashi90]: Takahashi, T., Nakagawa, H. and Nomura, I. (1990): Simulation method on inundation in an underground space due to intrusion of overland flood flows. *Disaster Prevention Research Institute Annuals*, Kyoto University, 33(B-2), 427–442 (in Japanese). http://hdl.handle.net/2433/72272 (the street and the underground mall solved on 2D shallow-water grids, joined at the stairs by the step-drop flux; the travel time and the acceleration on the stairs are neglected)
[^toda04]: Toda, K., Oyagi, R., Inoue, K. and Mabata, S. (2004): Inundation process in underground space during urban floods (in Japanese: 都市水害時の地下空間の浸水過程について). *Disaster Prevention Research Institute Annuals*, Kyoto University, 47(B), 293–302. http://hdl.handle.net/2433/129236 (a pond model giving the inflow from the ground to the underground and from upper to lower floors by the step-drop formula, μ = 0.544)
[^ishigaki05]: Ishigaki, T., Toda, K., Baba, Y., Inoue, K., Nakagawa, H., Yoshida, Y. and Tagawa, H. (2005): Hydraulic experiments on evacuation from underground spaces with full-scale models of stairs and doors (in Japanese: 実物大階段およびドア模型を用いた地下空間からの避難に関する水理実験). *Disaster Prevention Research Institute Annuals*, Kyoto University, 48(B), 639–646. http://hdl.handle.net/2433/26543 (q = 1.980 h^1.621 on a full-scale stair 1 m wide with 20 steps)
[^mlit02]: Committee on flood measures for underground spaces (2002): Guideline and commentary on flood measures for underground spaces (main volume and technical materials; in Japanese: 地下空間における浸水対策ガイドライン 同解説). Ministry of Land, Infrastructure, Transport and Tourism. https://www.mlit.go.jp/river/basic_info/jigyo_keikaku/saigai/tisiki/chika/pdf/honpen.pdf (inflow through stairs Q = 1.59 B H^1.65)
[^mlit19]: Water and Disaster Management Bureau, Ministry of Land, Infrastructure, Transport and Tourism (2019): Technical Criteria for River Works, Planning, technical materials (in Japanese: 河川砂防技術基準 計画編 技術資料), Facility layout planning, Chapter 2, Chapter 2-1, Section 3 Reservoirs (dams), 3.1.2 Flood-control methods and 3.1.3 Flood-control capacity (March 2019 edition). https://www.mlit.go.jp/river/shishin_guideline/gijutsu/gijutsukijunn/keikaku/pdf/2-1-3_g.pdf (definitions of the constant-rate constant-release, constant-release, natural-regulation and variable-rate methods; the lower end of the flood-control capacity = the normal highest level or the flood-storage preparation level; release in advance when a flood is expected)
