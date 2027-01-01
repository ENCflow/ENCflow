# Building destruction and debris models explained (supplement to the building destruction and debris chapter)

> English mirror of docs/users_guide/bldgdebris_models.md. The Japanese file is the master copy.

[Back to the building destruction and debris chapter](bldgdebris.md) | [Back to the user's guide index](../users_guide.md)

This page gives the destruction criterion and rate, the feedback to the
void ratio, the area bases and the volume budget, the correspondence of the
thresholds with the literature, the basis of the defaults and the speed at
which debris is carried (how far it lags behind the water) for the
[building destruction and debris chapter](bldgdebris.md). The draft and the
basic transfer rules are shared with
[Driftwood models explained](driftwood_models.md). The implementation is in
`src/m_bldgdebris.f90`; the design history and literature checks are in
developer.md §63 (in Japanese).

**Contents**

1. [Destruction criterion and rate](#1-destruction-criterion-and-rate)
2. [Feedback to the void ratio](#2-feedback-to-the-void-ratio)
3. [Area bases and volume budget](#3-area-bases-and-volume-budget)
4. [Thresholds and the literature](#4-thresholds-and-the-literature)
5. [Parameters and the basis of their defaults](#5-parameters-and-the-basis-of-their-defaults)
6. [How fast debris is carried, and its lag behind the water](#6-how-fast-debris-is-carried-and-its-lag-behind-the-water)
7. [Verification cases](#7-verification-cases)

## 1. Destruction criterion and rate

The criterion $`X`$ is the mixed flow depth $`H = h + \max(h_s, 0)`$ for
`f_bdcrit = 1` and, for `f_bdcrit = 2`, the freshwater-normalised fluid force
per unit width

```math
X = \bigl[h + (1 + s)\max(h_s, 0) + s_{g,\mathrm{log}}\,h_d + s_{g,\mathrm{bd}}\,h_{bd}\bigr]\,V^2
\quad [\mathrm{m^3/s^2}]
```

($`s`$: submerged specific gravity of the sediment, $`s_{g,\mathrm{log}}`$:
specific gravity of the wood; the wood term enters only when the driftwood
module is enabled). The load is the definition of the output Fd9999, while
F9999 keeps its water-and-sediment-only definition.

With the first threshold $`c_1`$ and the second $`c_2`$ the multiplier is

```math
a(X) = \min\left(1,\ \max\left(0,\ \frac{X - c_1}{c_2 - c_1}\right)\right)
```

zero at or below $`c_1`$, rising linearly between them and one at or above
$`c_2`$. Explicitly specifying only the first threshold disables the ramp:
the multiplier is one when $`X > c_1`$. The ramp is a piecewise-linear
approximation of the fragility functions in the literature (cumulative
washout probability against inundation depth[^suppasri13][^koshimura09]):
read the median of the curve as $`(c_1 + c_2)/2`$ and its width as
$`c_2 - c_1`$. The destroyed amount in one step is

```math
w = \min\left(w_{bs},\ \mathtt{bd\_wdes}\;a(X)\,\Delta t\right)
```

The "destructible fraction" is a rate multiplier, not a cap on cumulative
damage (sustained a = 0.5 keeps destroying the remaining stock at half the
rate). Of the destroyed amount $`w`$, the share bd_fsink deposits on the spot
into $`w_{bd}`$ and the rest enters $`h_{bd}`$; the sinking share can also
refloat under the refloat rule of $`w_{bd}`$ if enabled (there is no separate
permanently immobile ledger). The stopping and refloating conditions and
the cap on the rate transfers have the same form as in
[Driftwood models](driftwood_models.md) §1.

## 2. Feedback to the void ratio

The damage is $`d = 1 - w_{bs}/w_{bs0}`$ (zero where the initial stock
$`w_{bs0}`$ is zero). With `f_bdgv = 1` the void ratio is updated to

```math
g_v = g_{v0} + (1 - g_{v0})\,f_w\,d
```

where $`f_w`$ is the destructible share of the building footprint from
`fn_bdfrac` (default 1), which bounds the feedback. It differs from the ramp
multiplier $`a`$ and does not multiply the initial stock or the destruction
rate (fold the destructible volume and the wooden fraction into
`fn_bdstock` or `bd_stock0`). The update multiplies the effective-area
columns $`h`$, $`h_s`$, $`h_{bd}`$, $`w_{bd}`$ and others by
$`g_{v,\mathrm{old}}/g_{v,\mathrm{new}}`$ to conserve volume, so the depth
and water level drop before the next flow calculation. The local order is
load evaluation → ① destruction / feedback → ② stop → ③ refloat → dam
capture → maximum update; $`H`$ is evaluated at the start of the local
calculation and the dry-cell test uses the water depth $`h`$ at that point.

## 3. Area bases and volume budget

$`w_{bs}`$ is volume per geometric cell area, while $`h_{bd}`$ and $`w_{bd}`$
use the effective area. With $`A = \Delta x\,\Delta y`$ and
$`f = g_v\,w_{frac}`$ ($`w_{frac} = 1`$ without specified channel widths),
the volume in the domain is

```math
Q = \sum_{i,j} A\left[w_{bs,ij} + f_{ij}\,(h_{bd,ij} + w_{bd,ij})\right]
```

The destroyed amount $`w`$ is divided by $`f`$ when added to $`h_{bd}`$ or
$`w_{bd}`$. In a closed domain without dam capture the sum of the current
storages $`Q`$ conserves the initial volume (apart from numerical error).

## 4. Thresholds and the literature

- **Depth threshold (f_bdcrit = 1)**: Shuto[^shuto93] relates tsunami
  intensity to house damage: wooden houses are destroyed above about 2 m of
  inundation depth and partially damaged around 1 m. The fragility
  functions of the 2011 Tohoku tsunami (by structural type and
  storeys)[^suppasri13] also show the washout probability of wooden houses
  rising steeply around 2 m and most houses washed away above 4 m. Since
  fragility functions are probability curves while this module uses a
  threshold plus rate (or a two-threshold linear ramp), read "the median
  of the curve as the midpoint of bd_hcrit to bd_hcrit2, and the width of
  the curve as the ramp width" (the example uses 1.0–3.0 m). RC buildings
  are far less likely to be washed away at the same depth, which is why
  the stock (wooden fraction) and fn_bdfrac represent them.
- **Load threshold (f_bdcrit = 2)**: the unit is that of F9999, m³/s²
  (freshwater-normalised; × ρ_w gives N/m). Convert it from the
  force-based fragility functions[^koshimura09]
  $`F = \tfrac{1}{2}\rho C_D u^2 h`$ via $`X = hV^2 = F/(\tfrac{1}{2}\rho C_D)`$,
  or compare the water-only F9999 map with observed damage. FEMA
  P-646[^fema12] multiplies the hydrodynamic force of a debris-laden flow
  by a factor $`k_s`$ (1.25 recommended); this module computes the same
  effect from the floating-matter columns (the driftwood and debris terms).
  These terms are "the average destructive force of a flow carrying
  floating matter", not a replacement of the impact or damming load of
  individual logs and debris (NILIM No. 905[^nilim905] §4.3, the individual
  loads of FEMA P-646).

## 5. Parameters and the basis of their defaults

The labels in the Basis column are explained in [How to read the basis of a default](../users_guide.md#how-to-read-the-basis-of-a-default).

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| building stock | 0.3 m³/m² (cells with buildings, gv < 1) | default when neither input is given | **empirical** footprint 0.4 × 1.5 storeys × structural volume of wooden houses (about 0.5 m³/m² of floor area). The run stops when gv is 1 everywhere so that an input is given |
| bd_dlog / bd_sg | 0.3 m / 0.5 | representative size and apparent specific gravity | **empirical** size class and specific gravity of wooden structural members; draft 0.15 m |
| bd_hcrit / bd_hcrit2 | 1.0 / 3.0 m | ramp of the depth threshold | **literature value** wooden houses destroyed above 2 m[^shuto93] as the median, with the width of the wooden washout curves[^suppasri13]. Both default when neither is given (ramp on); the first threshold alone means no ramp (explicit intent respected) |
| bd_fcrit / bd_fcrit2 | 2.0 / 6.0 m³/s² | ramp of the load threshold | **calibration** corresponds to $`hV^2`$ at 2 m depth and 1–1.7 m/s (convertible from the force-based curves[^koshimura09]); meant to be re-placed from the water-only F9999 map |
| bd_wdes | 5e-4 m/s | destruction rate | **empirical** the default stock of 0.3 m³/m² is destroyed in 10 min, the duration of one tsunami surge |
| bd_wstop | 0.01 m/s | grounding deposition rate | **empirical** same as driftwood |
| bd_vstop | 0.05 m/s | velocity threshold of slow-flow deposition | **empirical** debris in stagnant ponded water stays where it is (the value of the example). It differs from the driftwood default of 0 because urban debris left by stagnation is closer to reality |
| bd_fsink / bd_wfloat | 0 / 0 | sinking fraction and refloat | **empirical** all floating and no refloat = upper bound of reach (conservative) |
| f_bdgv | 1 | feedback to the void ratio | **method** returns the added storage and reduced drag of destroyed houses to the flow (§3) |

**Where to look when revising the defaults**

- The building stock can be replaced region by region from floor-area
  statistics (urban planning surveys, property registers) × the structural
  volume per floor area of wooden houses.
- Read the thresholds off the fragility literature (depth vs. collapse
  rate[^shuto93][^suppasri13], fluid force vs. damage rate[^koshimura09])
  for the house types of your area. For the force threshold, a practical
  way is to run water only once and place "the value where collapse
  starts" on the F9999 map.

Verification (developer.md §63.9): in [test/bldgdebris](../../../test/bldgdebris/en/README.md)
an empty &list_bldgdebris with gv.txt and a configuration with every
default written explicitly give byte-identical saved states.

## 6. How fast debris is carried, and its lag behind the water

### 6.1 A body pushed by water lags behind the water

A body at rest does not reach the speed of the water at once, even when it floats. It is pushed by a force that depends on the difference of
the speeds (the drag), and approaches the speed of the water gradually. For a body that starts to float at rest in a flow of constant speed
$`U`$, the equation of motion is

```math
C_M\,m\,\frac{dv}{dt} = \frac{1}{2}\,\rho\,C_D\,A\,(U - v)^2
```

where $`v`$ is the speed of the body, $`m`$ its mass, $`A`$ the submerged area seen from the direction of the flow, $`\rho`$ the density of
water and $`C_D`$ the drag coefficient. The inertia coefficient $`C_M`$ (1 + the added-mass coefficient) expresses that the body behaves as
if it were heavier, by the surrounding water that has to move with it.

With $`X = U t`$, the distance that the water has moved, the solution is

```math
v = U\left(1 - \frac{1}{1 + X/L_r}\right),
\qquad
X - x = L_r \ln\left(1 + \frac{X}{L_r}\right),
\qquad
L_r = \frac{2\,C_M\,m}{\rho\,C_D\,A} = \frac{2\,C_M\,\ell}{C_D}
```

$`X - x`$ is the distance by which the body lags behind the water. The last equality holds for a floating box ($`m = \rho A \ell`$, with
$`\ell`$ the length along the flow).

- **The lag is set by the length along the flow.** Neither the draft, nor the specific gravity, nor the speed of the flow enters $`L_r`$. A
  longer body is heavier for the area on which it is pushed, so it needs a longer distance to pick up speed.
- **When the water has moved by $`L_r`$, the body moves at half the speed of the water.** It reaches 90 % when the water has moved 9 times
  $`L_r`$.
- **The lag distance keeps growing, but its share shrinks.** It grows only logarithmically, so the farther a body is carried, the closer it
  follows the water.

The equation without the added mass ($`C_M = 1`$) has been reported to match the measured speed of model debris pushed by a bore well
[^shafiei16]. The form with $`C_M`$ and the formula of the lag distance are our own derivation by integrating it.

A study that compared four computational models of tsunami debris[^takabatake21] gives a guide to the coefficients. The drag coefficient is
1.5 in three of the models (in one of them, 3.0 only when the water first hits), and the inertia coefficient is 1.75 to 3.0 in two of them.
With $`C_D = 1.5`$ and $`C_M = 1.75`$, $`L_r`$ is 2.3 times the length of the body.

Table: guide to the distance by which a body lags behind the water ($`C_D = 1.5`$, $`C_M = 1.75`$; estimates). In parentheses, the share of
the distance that the water has moved.

| Length of the body | After the water has moved 20 m | 100 m | 500 m | 2,000 m |
|---|---|---|---|---|
| 2 m | 8 m (39 %) | 15 m (15 %) | 22 m (4 %) | 28 m (1 %) |
| 5 m | 12 m (58 %) | 26 m (26 %) | 44 m (9 %) | 60 m (3 %) |
| 10 m | 14 m (72 %) | 39 m (39 %) | 73 m (15 %) | 104 m (5 %) |

The coefficients are uncertain. In the same study, the inertia coefficient multiplies the difference between the accelerations of the water
and the body. If it is read as an added-mass coefficient, $`C_M = 2.75`$, $`L_r`$ is 3.7 times the length of the body, and the lag after the
water has moved 100–500 m is 1.2–1.4 times the values in the table. The study also notes that computing the front of the tsunami correctly
matters for reproducing how debris starts to move.

Real debris also departs from the water for other reasons.

- **Friction with the ground**: while the water is shallower than the draft, the debris drags on the ground and hardly moves.
- **Clusters**: pieces that lie side by side first move as one block, so they lag like a long body. In a wave-basin experiment, more boxes
  moved more slowly[^rueben14]. In an experiment with model shipping containers, more containers travelled a shorter distance and spread over
  a wider angle (Nistor et al. 2016, cited from a review[^nistor17]).
- **Sideways spreading**: a survey of the containers and ships that drifted out of ports in the 2011 Tohoku tsunami found that most of them
  stayed well within a sector of ±22.5° about the direction normal to the shore (Naito et al. 2014, cited from a review[^nistor17]). The
  causes and guide values of the spread are summed up in
  [where drifting objects go, explained](drift_prediction.md#3-size-and-shape-of-the-spread) §3.

### 6.2 How ENCflow treats it

The moving debris $`h_{bd}`$ is carried by the discharge of the water. Its speed is always that of the water, which corresponds to
$`L_r = 0`$ in the formulas above. The size of the pieces, their inertia, collisions, orientation and sideways spreading are not included (the
moving wood of the [driftwood module](driftwood_models.md) is carried in the same way).

Compared with a wave-basin experiment of boxes carried by a tsunami[^rueben14] (example
[tsunami_debris](../../../examples/tsunami_debris/en/README.md); scale of about 1:20), this treatment gives the following.

- **Where the water arrives suddenly, it carries the debris too early and too far.** The debris passes a point about 4 m ahead of the place
  where 1, 4 or 9 boxes of 0.6 m were put 0.9, 1.6 and 2.5 s earlier than in the experiment. The difference by the number of boxes does not
  appear.
- **In a slowly varying flow it agrees well.** While the boxes move back offshore, their speed and the speed of the water differ by no more
  than 0.03 m/s on average.
- **The sideways spreading does not appear.** The boxes of the experiment spread within ±22.5° (the direction from the start to the farthest
  point, without a fixed obstacle). The computed debris goes straight ahead.
- **The equation with inertia explains most of the lag.** When the group of boxes is treated as one body and the equation of motion is solved
  in the computed flow with the coefficients above, the error of the position until about the farthest point falls from 1.3–2.5 m to
  0.2–0.3 m. This error depends, however, on the computed front of the bore: with another grid or another setting of the front
  (`f_front_velocity`), it can reach 1.1–1.3 m.

### 6.3 How to use it

- **Read the arrival time as an early estimate and the reach as a far estimate.** While the tsunami runs up, real debris lags behind the
  computed debris.
- **Whether the lag matters depends on the length of the body and the distance travelled.** It matters much when you look at the time a 10 m
  long block takes to reach a building 100 m away. When you look at the extent of the debris, the distance carried is too long by about 10–20 %
  over a few hundred metres, and by a few percent over a few kilometres.
- **When you look at how far debris may drift sideways, allow a margin outside the computed extent.** A sector of ±22.5° from the source
  towards the land is one guide (6.1). The destinations of ships, cars and containers can be computed with the spread by
  [Where drifting objects go](drifters.md) (for the ideas behind it, see [the explanation](drift_prediction.md)).
- **When you use the speed of the water as the impact speed, note whether the flow accelerates or decelerates there.** Where the water speeds
  up, it is an upper estimate. Where the water slows down abruptly, as just in front of a building, a real body can be faster than the water
  because of its inertia.
- **For the arrival time and speed of individual objects, move the objects one by one.** ENCflow itself does not do this, but a Python
  sample, `bmi/python/drift_bodies.py`, moves rectangular bodies one by one and is coupled with the flow through BMI
  ([usage](../../../bmi/README.en.md#sample-for-drifting-bodies)). Besides the drag and added mass of 6.1, it includes the friction on the
  bed, the contact between bodies and the force by which the bodies push back on the flow. Compared with the basin experiment above, the
  mean position of the boxes on their way to the shore agrees with an error of 0.2 m where there is no fixed obstacle (0.3 to 0.5 m with
  other settings of the flow). The sideways spreading appears when the force on the flow is included, but it is only 40 to 70 % of the measured
  one and depends on the grid spacing. The way back to the sea does not agree ([comparison in the example](../../../examples/tsunami_debris/en/README.md#moving-the-boxes-one-by-one-bmi)).
  For ships there is a sample with forces that depend on the heading and the depth, and with mooring lines, `bmi/python/drift_ships.py`
  ([usage](../../../bmi/README.en.md#sample-for-drifting-and-moored-ships)). Compared with a model experiment of a group of ships afloat in a
  bay, the destinations show the same tendency in shallow water, where ships run aground. In deeper water, where no ship runs aground, far too
  few ships go out to sea. The debris model has the same shortfall. The reason lies in the computed flow that carries drifting objects (on a
  coarse grid, its seaward part comes out too weak). In the backwash of the shallow case, ships keep moving seaward by their momentum while the debris slows down
  with the water, so a larger share of the ships goes out to sea
  ([comparison in the example](../../../examples/drifting_ships/en/README.md#difference-from-the-debris-model)).
- **For a single object, a post-process is enough.** Integrate the equation of 6.1 in time in the computed depth and velocity
  (`plot_results.py` of the example does this).

### 6.4 Limits

- The guide above is for a box that floats from the start in a flow of constant speed. It does not apply as it is to the timber of houses
  that break up while they are carried, or to objects that soak up water and sink.
- The comparison with experiments covers only boxes of one size in a basin at a scale of about 1:20, and ship models in a bay at a scale of
  1:100. The debris movement of a real tsunami has not been compared.
- The effect of debris on the flow (resistance, damming) is included neither for moving nor for deposited debris.

## 7. Verification cases

- [test/bldgdebris](../../../test/bldgdebris/en/README.md): debris-volume conservation, one-way coupling with driftwood, water-volume conservation under void-ratio feedback, split-run continuation.
- [test/gvchange](../../../test/gvchange/en/README.md): unit checks of the void-ratio update procedure.
- [examples/tsunami_town](../../../examples/tsunami_town/en/README.md): tsunami run-up into a town (damage and the fate of the debris with the tsunami height, a raised seawall and closing its opening; a supplement compares without/with driftwood, depth/load criterion, feedback on/off).
- [test/bmi_drift](../../../test/bmi_drift/en/README.md): the BMI sample that moves bodies one by one, checked against theoretical values such as the lag formula of 6.1, the distance to stop by friction, the speeds before and after a collision and the forces on a ship (§6.3).
- [examples/tsunami_debris](../../../examples/tsunami_debris/en/README.md): comparison with a wave-basin experiment of boxes carried by a tsunami (§6.2, §6.3).
- [examples/drifting_ships](../../../examples/drifting_ships/en/README.md): comparison with an experiment in a model bay of a group of ships carried by a tsunami, with ships moved one by one and with the debris model side by side (§6.3).

## References

[^shuto93]: Shuto, N. (1993): Tsunami intensity and disasters. In: Tinti, S. (ed.), *Tsunamis in the World*, Kluwer, 197–216. (tsunami intensity vs. house damage)
[^suppasri13]: Suppasri, A., Mas, E., Charvet, I., Gunasekera, R., Imai, K., Fukutani, Y., Abe, Y. and Imamura, F. (2013): Building damage characteristics based on surveyed data and fragility curves of the 2011 Great East Japan tsunami. *Nat. Hazards*, 66(2), 319–341.
[^koshimura09]: Koshimura, S., Oie, T., Yanagisawa, H. and Imamura, F. (2009): Developing fragility functions for tsunami damage estimation using numerical model and post-tsunami data from Banda Aceh, Indonesia. *Coastal Eng. J.*, 51(3), 243–273.
[^fema12]: FEMA (2012): Guidelines for Design of Structures for Vertical Evacuation from Tsunamis, Second Edition. *FEMA P-646*. (debris factor k_s and individual impact loads)
[^nilim905]: NILIM (2016): Technical standard for the design of debris-flow and driftwood countermeasures, commentary. *NILIM Technical Note*, No. 905 (in Japanese; title translated). (log impact force, §4.3)
[^shafiei16]: Shafiei, S., Melville, B. W., Shamseldin, A. Y., Beskhyroun, S. and Adams, K. N. (2016): Measurements of tsunami-borne debris impact on structures using an embedded accelerometer. *J. Hydraul. Res.*, 54(4), 435–449. doi:10.1080/00221686.2016.1170071 (secondary citation: from Eq. (6) and its explanation in the review by Nistor et al. 2017)
[^takabatake21]: Takabatake, T., Stolle, J., Hiraishi, K., Kihara, N., Nojima, K., Shigihara, Y., Arikawa, T. and Nistor, I. (2021): Inter-Model Comparison for Tsunami Debris Simulation. *J. Disaster Res.*, 16(7), 1030–1044. doi:10.20965/jdr.2021.p1030 (drag, inertia and ground friction coefficients in Table 1)
[^rueben14]: Rueben, M., Cox, D., Holman, R., Shin, S. and Stanley, J. (2014): Optical Measurements of Tsunami Inundation and Debris Movement in a Large-Scale Wave Basin. *J. Waterway, Port, Coastal, Ocean Eng.*, 04014029. doi:10.1061/(ASCE)WW.1943-5460.0000267
[^nistor17]: Nistor, I., Goseberg, N. and Stolle, J. (2017): Tsunami-Driven Debris Motion and Loads: A Critical Review. *Front. Built Environ.*, 3:2. doi:10.3389/fbuil.2017.00002 (review of the motion of tsunami debris and its loads)
