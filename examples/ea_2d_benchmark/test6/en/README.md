# ea_2d_benchmark/test6 — a dam-break flow hitting a building (compared with laboratory measurements, and at full scale)

> English mirror of examples/ea_2d_benchmark/test6/README.md. The Japanese file is the master copy.

[日本語](../README.md) | [entry page of the benchmark](../../en/README.md)

A narrow gate in a dam across a channel opens in an instant, and the water that rushes out hits a building standing obliquely in the
channel. This is Test 6 of the benchmark of two-dimensional flood models of the UK Environment Agency (Néelz and Pender 2013). It goes
back to a laboratory experiment at the Université catholique de Louvain (Soares-Frazão and Zech 2002) and is **the only one of the ten
tests that can be compared with measured values**. It shows whether a model can represent, as in a town next to a breached levee, the
places where a fast (supercritical) flow hits a building and suddenly becomes deep (hydraulic jump), and the slack water behind the
building.

There are two tests. **6A** has the size of the laboratory model (channel 3.6 m wide, initial depth 0.4 m); **6B** is 20 times larger (72 m
wide, 8 m deep). The conditions are those of the report, and all shallow-water settings of ENCflow are at their defaults. Depths and
speeds are compared in 6A both with the measurements and with the range of the results of the 12 participating models, and in 6B with the
range of the models.

**What this example shows**

- **Depths and speeds around the building agree with the measurements about as well as those of the participating models.** The
  differences from the measurements in 6A (RMS between 2 and 30 seconds) are 14 to 18 mm for the depth and 0.12 to 0.22 m/s for the
  speed. The measurements themselves contain fast fluctuations of about 0.01 m and 0.2 m/s. The results are inside the range of the
  participating models for 94 to 100 % of the time (depth) and 91 to 98 % (speed).
- **The reservoir empties faster than measured.** The discharge through the gate is 1.15 times the measured one, and slightly above the
  upper limit of the participating models. The sudden contraction of the flow at the corners of the gate is represented too weakly, and
  a finer grid does not cure it. The non-default setting `f_opening_dynamic = 4` reduces the discharge to 1.08 times the measured one.
- **The hydraulic jump moves with time.** The jump that forms in front of the building moves upstream as the flow from the reservoir
  weakens, and when it passes point G2, the depth there grows almost threefold. In the measurements this happens gradually between 13 and
  19 seconds, in the computation at once between 16 and 18 seconds.
- **6B is not simply an enlarged 6A.** Its roughness coefficient is three times the value that would keep the flows similar, so that the
  flow in front of the building is slower and deeper from the beginning, and the jump moves upstream earlier.
- **This flow cannot be computed without the advection term.** With the local inertial equations the discharge through the gate is two
  to four times as large, and the depths and speeds around the building are far outside the range.

**Contents**

- [Setup](#setup)
- [What the results are compared with](#what-the-results-are-compared-with)
- [Running](#running)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [Limits](#limits)
- [Related pages](#related-pages)

![Depth and speed of 6A after 10 seconds, and time series at G2, G4 and G6](figs/overview.webp)

Top: depth and speed of 6A after 10 seconds (white is outside the domain: dam and building). Bottom: time series; black dots are the
measurements, grey is the range of the participating models.

## Setup

| Item | 6A (size of the laboratory model) | 6B (full scale) |
|---|---|---|
| Channel | 99 m long, 3.6 m wide, flat bottom that rises only next to the side walls | 20 times larger (1,980 m, 72 m) |
| Dam and gate | the upstream 6.8 m are the reservoir; then a dam with a gate 1 m wide and 0.8 m long | 20 times larger (gate 20 m wide) |
| Building | 0.8 m × 0.4 m, about 3.4 m downstream of the gate, oblique to the flow | 20 times larger (16 m × 8 m) |
| Initial water | level 0.4 m in the reservoir, 0.02 m in the channel | 8 m, 0.4 m |
| Roughness | Manning's n = 0.01 | 0.05 |
| Grid and time step | 0.1 m, 0.01 s (largest Courant number 0.34) | 2 m, 0.05 s (0.38) |
| Duration | 2 minutes (measurements for the first 30 seconds) | 30 minutes |
| Output points | G1 to G5 downstream of the gate, G6 in the reservoir | the same places (20 times larger) |

All shallow-water settings are at their defaults ([dynamic wave](../../../../docs/en/users_guide/shallow_water.md), eight neighbours,
momentum-conserving advection of second order). No horizontal eddy viscosity is used.

Two things are adapted to ENCflow.

- **Walls, dam and building** are holes in the domain. In the official terrain, too, the oblique building consists of steps of cells.
- **The initial water surface** is level. The bottom next to the side walls is higher than in the middle of the channel, and a uniform
  depth would produce waves from the start.

## What the results are compared with

**The measurements** (6A) are the depths (G2, G4, G5, G6) and speeds (G2, G4) of the laboratory experiment, 260 points read from the
figures of the report.

**The range of the participating models** is the lower and the upper limit of the results of 12 models that solve the full shallow-water
equations (read from the figures of the report; see the [entry page](../../en/README.md#what-the-results-are-compared-with)).

**The independent two-dimensional solution** covers only the reservoir and the gate and was computed with a finite-volume method written
independently of ENCflow ([refs.py](../refs.py)). It is a standard method with HLLC fluxes and a second-order reconstruction (Toro 2001),
on grids of 0.1, 0.05 and 0.025 m. The water downstream of the gate does not influence the gate, so the building is not needed to study
how fast the reservoir empties.

## Running

```bash
cd examples/ea_2d_benchmark/test6
make            # link to the program, inputs input_6a/ and input_6b/, settings param_*.txt of 6B and of the sensitivity cases
make run        # 6A (about 8 minutes) and 6B (about 40 minutes)
make figs       # figures in figs/ and en/figs/; also computes the independent solution if it is missing (refs.py, about 10 minutes)
make tables     # the tables behind the numbers of this page
make sens       # the six sensitivity cases (optional; about 25 minutes)
```

`param.txt` holds the annotated settings of 6A; `make_inputs.py` writes the settings of 6B, `param_6b.txt`, by replacing values in it. On a
virtual machine with 4 cores (Xeon, 2.1 GHz) and 2 threads, 6A takes 8.4 minutes and 6B 38 minutes (participating models: 3 seconds to 12
minutes for 6A, 5 seconds to 23 minutes for 6B).

`make figs` redraws the figures that also use the results of the sensitivity cases (`gate.svg` and `sens.svg`) only when `make sens` has finished;
otherwise the figures supplied with the example stay as they are.

## Results

### The course of the flow

![Depth of 6A after 1, 2, 3, 5, 10 and 20 seconds](figs/depth.webp)

![Speed and Froude number of 6A after 3 and 10 seconds](figs/froude.webp)

The water leaves the gate, spreads like a fan while it speeds up, and hits the building after about 2 seconds. It is held back in front of
the building and becomes deep; a hydraulic jump forms about 0.3 m in front of it. Upstream of the jump the flow is supercritical (Froude
number above 1); in front of and right behind the building it is subcritical. The flow that passes the two sides of the building is
reflected by the side walls and forms oblique stripes downstream. As the flow from the reservoir weakens, the jump moves upstream; after
25 seconds it is about 1.2 m away from the building.

### 6A: comparison with the measurements

![Depths and speeds of 6A](figs/series6a.svg)

| | G2 depth | G4 depth | G5 depth | G6 depth (reservoir) | G2 speed | G4 speed |
|---|---|---|---|---|---|---|
| RMS difference from the measurements (2 to 30 s) | 14 mm | 18 mm | 18 mm | 11 mm | 0.22 m/s | 0.12 m/s |
| Mean of the measurements | 75 mm | 86 mm | 63 mm | 268 mm | 1.30 m/s | 1.05 m/s |
| Time inside the range of the models | 100 % | 94 % | 100 % | 17 % | 91 % | 98 % |
| Largest deviation from the range | 0 | +2 mm | 0 | −13 mm | −0.03 m/s | −0.01 m/s |

- **G2** (between the gate and the building): at first a shallow, fast flow of 0.03 to 0.04 m; when the jump passes, the depth rises to
  0.11 m and the speed drops from 2 m/s to 0.3 m/s. The measured depth rises gradually between 13 and 19 seconds, the computed one at once
  between 16 and 18 seconds.
- **G4 and G5** (beside and behind the building): the depth is 1 to 3 cm larger than measured between 7 and 12 seconds.
- **G6** (reservoir): the level falls faster than measured; see the next section.

The report states that none of the participating models predicted the place and time of the jumps consistently, and that a comparison
with a model experiment of this size does not show which of the models is better. The same holds for ENCflow: the ranges of depth and
speed are right, but the times at which the jumps pass are off by a few seconds.

### Discharge through the gate

![Depth of the reservoir, and the discharge coefficient of the gate](figs/gate.svg)

The surface area of the reservoir is constant, so the discharge through the gate follows from the fall of its level. Writing the discharge
like that of a weir, $`Q = 1.705\,C\,b\,H^{3/2}`$ (b is the width of the gate, H the depth of the reservoir), the coefficient C was
determined in two ways. Measurements and results of the participating models exist only at G6, so these are compared by the fall of the
depth at G6 between 5 and 26 seconds. The water in the reservoir sloshes, and the depth at G6 contains these oscillations of 1 to 2 cm.
The independent solution is therefore also compared by the fall of the mean level of the reservoir (5 to 30 seconds), which does not
contain them.

| | From G6 (6A) | From G6 (6B) | From the mean level (6A) |
|---|---|---|---|
| Measurements | 0.80 | — | — |
| Range of the participating models | 0.79–0.90 | 0.81–0.92 | — |
| Independent two-dimensional solution (grid 0.025 m) | 0.88 | — | 0.84 (0.86 on grids of 0.1 and 0.05 m) |
| ENCflow (default) | 0.92 | 0.94 | 0.96 |
| ENCflow, corner rule (`f_opening_dynamic = 4`) | 0.86 | — | 0.89 |

- **With the default settings, the discharge of ENCflow is 1.15 times the measured one and 1.1 times that of the independent solution.**
  Between the reservoir, 3.6 m wide, and the gate, 1 m wide, the flow has to turn sharply at the corners and contracts. The flow that
  separates at the corners and becomes narrow (the contracted jet) reduces the amount of water that can pass the gate. ENCflow represents
  this contraction too weakly. The causes are that the water cuts diagonally across the corners of the gate, and the way the momentum of
  the water going round the corners is counted ([passage-width
  adjustment](../../../../docs/en/users_guide/passage_width.md#limits) §7).
- **A finer grid does not cure it.** With a grid of 0.05 m the coefficient from the mean level drops only from 0.96 to 0.94, and the gap
  to the independent solution closes by only one fifth.
- **With the corner rule (`f_opening_dynamic = 4`), less than half of the gap to the independent solution remains.** This setting stops the
  flow that cuts diagonally across the corners and changes how the momentum of the water going round them is counted ([passage-width
  adjustment](../../../../docs/en/users_guide/passage_width.md#corner-rule) §5.4). The difference of the depth at G6 from the measurements
  (RMS) shrinks from 11 to 6 mm, and the time inside the range of the participating models grows from 31 to 95 % (up to 30 seconds). The
  discharge is still 1.08 times the measured one. Downstream of the gate, some points improve and others get worse
  ([Sensitivity](#sensitivity)).
- **The independent solution of the same equations is, at G6, also about one tenth above the measurements.** The likely reason is that the
  shallow-water equations contain neither the vertical changes of the flow direction nor the losses by eddies. But the measurements at G6
  exist only at 5 to 6 seconds and around 26 seconds, and they contain the sloshing as well, so they do not tell how much of the difference
  is the limit of the equations.
- In a computation where a gate or a narrow opening controls the discharge, the level upstream therefore falls too early, and the level
  downstream rises too early.

### 6B: full scale

![Depths and speeds of 6B](figs/series6b.svg)

There are no measurements for 6B. Around the building (G2, G4, G5) the depths are inside the range of the participating models for 96 to
99.7 % of the time, the speeds for 98 to 99 %. The reservoir (G6) is inside for 60 % and at most 7 cm (just under 1 % of the initial depth
of 8 m) below the lower limit, because the discharge through the gate is too large, as in 6A.

![Depths of 6A, and of 6B scaled down by 20](figs/scale.svg)

6A and 6B differ in the roughness. When the lengths are multiplied by 20, the flow keeps its shape (Froude similarity) if times and speeds
are multiplied by √20 and Manning's coefficient by $`20^{1/6} = 1.65`$, which gives 0.0165. 6B prescribes three times this value, 0.05. If
6B is scaled down by 20 and laid over 6A, the level of the reservoir falls almost as in 6A (near the gate, friction has little effect),
but the flow downstream is slower and deeper. At G2 the depth is about twice and the speed about half that of 6A from the beginning, and
the jump passes after 5 to 6 seconds (converted to the time of 6A) instead of 16 to 18 seconds. When results confirmed in a laboratory
model are applied to full scale, the difference in roughness has to be kept in mind.

The error of the total volume of water is 9 × 10⁻¹⁰ in 6A and 5 × 10⁻⁹ in 6B, relative to the initial volume.

## Sensitivity

One thing at a time is changed from the default run. 6A is compared for the 30 seconds with measurements, 6B for 10 minutes.

![Depths and speeds of 6A with another grid spacing, advection scheme, number of neighbours and equation](figs/sens.svg)

| Change | Time inside the range (mean of the depths, speeds) | Difference of the depths (RMS, largest) | Jump passes G2 at | Discharge coefficient C of the gate |
|---|---|---|---|---|
| (default of 6A) | 81 %, 93 % | — | 17.7 s | 0.96 |
| 6A, grid 0.05 m | 82 %, 89 % | 13 mm, +91 mm | 14.9 s | 0.94 |
| 6A, four neighbours (`p_diagratio = 0`) | 84 %, 94 % | 19 mm, +98 mm | 12.1 s | 0.95 |
| 6A, advection term with first-order upwinding (`f_advection_scheme = 2`) | 82 %, 98 % | 12 mm, +75 mm | 14.5 s | 0.96 |
| 6A, corner rule (`f_opening_dynamic = 4`) | 97 %, 82 % | 5 mm, −23 mm | 18.0 s | 0.89 |
| 6A, local inertial equations (`f_govequation = 1`) | 37 %, 37 % | 93 mm, +195 mm | 5.1 s | 3.8 |
| (default of 6B) | 89 %, 99 % | — | — | 0.94 |
| 6B, local inertial equations | 12 %, 6 % | 0.60 m, −2.65 m | — | 1.9 |

The jump passes G2 when the depth there exceeds 0.07 m after 5 seconds (measured: 16.8 s). The discharge coefficient follows from the
mean level of the reservoir for 6A, and from the depth at G6 for 6B.

- **Grid spacing, number of neighbours and accuracy of the advection term** hardly change the time inside the range. What changes is the
  time at which the jump in front of the building moves upstream and passes G2: it varies between 12 and 18 seconds. The largest
  differences of the depths come from this shift as well, because small differences in the forces move a jump. The participating models
  behave alike: their depths at G2 after 10 seconds range from 0.02 to 0.15 m.
- **The corner rule** lets less water through the gate, so less water reaches the building. The difference from the measurements (RMS)
  shrinks from 18 to 16 mm for the depth at G4, but grows from 14 to 17 mm at G2 and from 17.6 to 18.3 mm at G5. The differences of the
  speeds at G2 and G4 hardly change. For a few seconds after the jump has passed, the speed at G2 is up to 0.07 m/s below the range of the
  participating models, and the time inside the range drops from 88 to 67 %. The lines of this setting are only in the figure of the
  discharge through the gate.
- **The local inertial equations** let 4 times (6A) and twice (6B) as much water through the gate. The energy needed to accelerate the
  water in the narrow gate is what the advection term represents. Without it the water simply follows the slope of its surface and reaches
  6 m/s in 6A and 21 m/s in 6B (2.3 and 9.4 m/s in the default runs). The depth of the reservoir in 6A drops to 0.15 m within 9 seconds
  instead of 30. Equations without the advection term cannot be used where a flow is accelerated or slowed down abruptly.

## Limits

- **The discharge is too large where the flow narrows suddenly.** Where gates, openings or bridges with sharp corners control the
  discharge, the level upstream falls too early. Even with `f_opening_dynamic = 4`, 1.08 times the measured discharge remains. If measured
  or standard discharge coefficients are available, it is safer to prescribe the discharge by a formula as a
  [structure](../../../../docs/en/users_guide/structure.md) (weir, culvert, gate).
- **The time at which the jump passes is uncertain by a few seconds.** The depth at G2 begins to rise about 3 seconds later than measured,
  and with another grid or numerical scheme the jump passes at any time between 12 and 18 seconds. At full scale (20 times larger),
  3 seconds correspond to more than ten seconds.
- **The building consists of steps of cells.** The flow along its oblique walls and the position of its corners are represented only to the
  size of a cell (0.1 m in 6A).
- **Vertical motion is not included.** The collapse of the water right after the opening of the gate and the rollers in the jump cannot be
  represented by the shallow-water equations.
- **The range of the models and the measurements were read from figures**, with an error of about one pixel. The measurements at G1 and G3
  are not shown in the report and are not compared.

## Related pages

- [Test 3](../../test3/en/README.md): water that passes a hump by its momentum.
- [test/gateflow](../../../../test/gateflow/en/README.md): discharge coefficients of flow through openings in a wall, for different widths and
  directions, compared with a fine-grid solution.
- [Example toce_urban](../../../toce_urban/en/README.md): a flood entering a model town of rows of buildings, compared with another
  laboratory experiment.
- [Schemes of the advection term](../../../../docs/en/users_guide/advection.md), and
  [test/dambreak](../../../../test/dambreak/en/README.md) (comparison with the exact solution of a dam break).
- The cross-section of the channel and the position of the building were made from open data of the Environment Agency
  ([sources and terms of use of the data](../../en/README.md#sources-and-terms-of-use-of-the-data)).

## References

- Néelz, S. and Pender, G. (2013): *Benchmarking the latest generation of 2D hydraulic modelling packages*. Environment Agency, Report SC120002. ISBN 978-1-84911-306-9. (Specification of this test, figures of the results of the participating models and of the measurements)
- Soares-Frazão, S. and Zech, Y. (2002): *Dambreak flow experiment: the isolated building test case*. Technical Report, WP3 Flood Propagation, IMPACT (Investigation of Extreme Flood Processes and Uncertainty), EC Research Project EVG1-CT2001-0037. (The laboratory experiment; cited after the report)
- Toro, E. F. (2001): *Shock-Capturing Methods for Free-Surface Shallow Flows*. John Wiley & Sons. (The HLLC flux used in the independent solution)
