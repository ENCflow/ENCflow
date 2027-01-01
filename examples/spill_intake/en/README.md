# spill_intake — When, and how concentrated, does a river spill reach a water intake? A model river with bends and pools

English mirror of [examples/spill_intake/README.md](../README.md).

When a harmful substance enters a river from a factory, the waterworks downstream stop taking water. To decide, they need to know when the
pollution arrives, how concentrated it is, and when they can take water again. Those who plan for the river basin also want to know whether
a dam release would help.

This example computes how a substance that enters a model river with bends and pools from a factory on the right bank reaches the intakes
2 km downstream, with two-dimensional shallow-water flow and [water-quality](../../../docs/en/users_guide/wq.md) transport. It changes the
discharge of the river, the bank of the intake, the mass spilled, a dam release and dead water along the banks, and compares the answers. It
also checks how far simple estimates, which can be worked out by hand, can be used.

The main results are as follows.

- **The volume of water in the reach divided by the discharge gives the time of arrival.** The run is only about 3 % later.
- **At the intake on the same bank as the factory, the concentration is 1.6 times the estimate for full mixing across the
  river.** At the far bank it is 0.41 times the estimate. When the strength of the mixing across the river is changed to the two ends of
  the range for meandering rivers, the ratio goes from 1.2 to 2.4 at the same bank and from 0.080 to 0.74 at the far bank.
- **A monitoring station on the far bank can miss the pollution.** 1 km downstream of the factory, the concentration at the far bank is
  1/30 of that at the bank of the factory.
- **In a river with little dead water, the duration of the spill almost sets how long the intake must stop.** When the mass spilled in 1
  hour grows from 10 to 1000 kg, the time above the drinking water standard grows only from 61 to 72 minutes.
- **A dam release dilutes the pollution only while the substance enters the river.** A release after the end of the spill does not lower the
  highest concentration, but it moves the pollution downstream faster and shortens the time above the standard from 69 to
  38 minutes.
- **Where dead water (side pools) lines the banks, the concentration stays above the standard for hours after the main part of the
  pollution has passed.** For 100 kg in 1 hour, 69 minutes become 261 minutes.
- **The grid spacing changes the concentration at the far bank and the time for which the intake stops.** With cells of 8 m, the concentration at
  the far bank is 1.2 times that on the 4 m grid. With cells of 2 m the flow near the banks is slower, and 69 minutes become
  77 minutes.

**Contents**

- [What happens in real spills](#what-happens-in-real-spills)
- [The model river and the spill](#the-model-river-and-the-spill)
- [Settings](#settings)
- [How to read the answer from the runs](#how-to-read-the-answer-from-the-runs)
- [How to run](#how-to-run)
- [Results](#results)
- [Comparison with simple estimates](#comparison-with-simple-estimates)
- [Sensitivity](#sensitivity)
- [Guide for use in other rivers](#guide-for-use-in-other-rivers)
- [What this model cannot represent, and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Related documents](#related-documents)

## What happens in real spills

- **How often**: 660 water-quality accidents were recorded in the class A river systems of Japan in 2025. In 7 of them, waterworks stopped
  taking water. Oil caused 83 % of the accidents and chemicals 5 % (MLIT 2026).
- **The accident in the Tone River system in May 2012**: Hexamethylenetetramine in the waste water of a factory entered the river and
  reacted with the chlorine of the purification plants to form formaldehyde. Eight plants in Tokyo and four prefectures stopped or reduced
  their intake, and the water was cut off in 360,000 households in Chiba Prefecture. The dams upstream made emergency releases to dilute
  the river water and to move the pollution downstream faster. The largest release was 200 m³/s from one dam (MHLW 2013).
- **The alarm model of the Rhine**: After the fire at a chemical factory in Basel in 1986, which sent a large amount of polluted water into
  the river, a model was made that predicts the time of arrival and the concentration. The error of the arrival time is less than 5 % on
  average. The model does not include the slow flow near the banks. In the accident of 1993, in which nitrobenzene entered from the left
  bank, it predicted the arrival 65 km downstream too early. Since the version of 1998, the bank of the spill can be given and the spreading
  across the river can be computed (brochure of the CHR).
- **The reserve of the waterworks**: The standard volume of the service reservoirs is 12 hours of the largest daily supply, which includes the
  reserve for accidents upstream (JWWA 2012). Whether the water supply is interrupted depends on whether the stop of the intake is shorter
  than this reserve.

A model of the section mean cannot tell which bank the pollution follows, or how much of it stays in the dead water along the banks. A
two-dimensional model computes both from the shape of the river and the flow.

## The model river and the spill

![Water depth of the river, the factory, the intakes and the measured sections, the sections at a pool and at a riffle, and the velocity](figs/setup.webp)

This is not a copy of any particular river. `make_init.py` makes it on a square grid of 4 m (16 cells across the river) with the following
shape.

- **Shape**: The river is 64 m wide and 3.0 m deep on average, with a series of bends. The direction of the centre line changes as a sine
  function of the distance (Langbein and Leopold 1966), with a wavelength of 615 m, a swing of 35° and a smallest radius of curvature of
  160 m. At the apex of each bend there is a pool, 5.3 m deep near the outer bank. Between the bends there are riffles, 2.7 m deep. The
  slope of the bed is 1/8000.
- **Weir**: A weir at the downstream end, 560 m downstream of the intakes, holds the water level. The reach is of the kind that forms
  upstream of a weir built to take drinking water, such as the Tone Ozeki weir on the Tone River. The depth changes little with the
  discharge, so the velocity is almost proportional to the discharge.
- **Discharge**: 100 m³/s in the base case, with a mean velocity of 0.51 m/s. A low flow of 50 m³/s and a high flow of 200 m³/s are also
  computed.
- **Spill**: Hexavalent chromium enters the river from a factory on the right bank at a rate of 100 kg per hour. This is the amount in
  0.8 m³ of a chromium plating bath (250 g of chromic anhydride per litre, Hayashi et al. 1959). It is treated as a dissolved substance that
  does not decrease. The Japanese drinking water standard is 0.02 mg/L (Ministry of the Environment).
- **Intakes**: One on the right bank (the side of the factory) and one on the left bank (the far side), 2 km downstream of the factory. The
  concentration at an intake is that of the cell closest to the bank with a depth of 1.5 m or more.
- **Dam release**: From 1 hour after the start of the spill, the discharge of the river rises from 100 to 200 m³/s in 10 minutes. The time
  that the released water takes from the dam to the factory is not included, so a real decision has to add it.
- **Side pools (wando)**: To see the effect of dead water along the banks, one case adds inlets on both banks from 200 m to 1900 m
  downstream of the factory. They are 40 m long, 20 m wide and 2 m deep and are placed every 48 m. This is a simplified form of the dead
  water between groynes. The ratio of the width to the length, 0.5, is close to the mean of more than 1,400 groyne fields along the Rhine
  (0.53, Weitbrecht 2004). The pools hold 27 % as much water as the main stream.

| Case | Discharge of the river | Length of the spill | Purpose |
|---|---|---|---|
| `normal` | 100 m³/s | 1 h | Base case |
| `low`, `high` | 50, 200 m³/s | 1 h | Effect of the discharge |
| `release` | 100 → 200 m³/s | 1 h | Release after the spill has ended |
| `leak` | 100 → 200 m³/s | 3 h | Release while the spill goes on |
| `wando` | 100 m³/s | 1 h | Dead water along the banks |
| `short` | 100 m³/s | 10 min | Check of the superposition, and base case of the [sensitivity](#sensitivity) runs |

## Settings

| Phenomenon | Mechanism | Settings |
|---|---|---|
| Flow in a river with bends and pools | Two-dimensional shallow-water flow | `z.txt` (bed level), `rn0` (roughness) |
| Discharge of the river and dam release | Section inflow at the upstream end | `inflow_val` in `&list_bound_inflow` |
| Water level at the weir | Prescribed water level cells | `stage_eta` in `&list_bound_stage` |
| Substance entering from the bank | Point source with a time series | `fn_wq_pt_cell`, `wq_pt_series` |
| Mixing across the river | River dispersion, across the flow | `wq_disp_t` |
| Concentration at the intakes and sections | Probes and transects | `fn_record` |

- **Roughness**: Manning's n is 0.030.
- **Mixing across the river**: The mixing coefficient across the river, $`\varepsilon_t`$, sets how fast a substance from one bank spreads to
  the other.
  - A guide value for natural rivers with gentle bends is $`0.6\,h\,u_*`$ ($`h`$ is the depth and $`u_*`$ the friction velocity, Fischer et al.
    1979). A dye test in the Missouri River, which has gentle bends and is 150 to 220 m wide, gave the same value (Yotsukura et al. 1970).
    The runs are given this value of 0.6 as it is (`wq_disp_t`,
    [river dispersion](../../../docs/en/users_guide/wq.md#river-dispersion-wq_disp_l-wq_disp_t)).
  - The depth, the velocity and the roughness set the strength of the mixing in every cell and at every time. The same setting therefore
    serves the runs with other discharges, and `release` and `leak`, where the discharge changes on the way.
  - The numerical diffusion of the grid is added to the given mixing. The run without mixing (`mix0` in [Sensitivity](#sensitivity)) shows
    that it is about $`0.06\,h\,u_*`$.
- **Edge depth on sloping banks**: `f_hcap_upwind = 3` and `f_dry_head_cap = 5` are used together. They reduce the extra resistance that
  appears in a river with sloping banks and act on the velocity near the banks (`edge0` in [Sensitivity](#sensitivity); [cap of the edge depth, §4.2](../../../docs/en/users_guide/dry_head_cap.md#42-5-the-same-edge-depth-in-both-directions-on-a-deeply-submerged-slope)).
- **Time**: The time step is 0.4 s (0.35 s in the cases where the discharge reaches 200 m³/s). The flow settles for 40 minutes before the
  spill starts. At 50 m³/s the water surface takes longer to stop oscillating, and the flow settles for 100 minutes.
- **Upstream end**: 460 m upstream of the factory. Just downstream of a section inflow the velocity distribution follows the rule that
  shares out the discharge, so the end is placed far enough away not to affect the concentration near the banks. The discharge is shared
  out equally over the width (`inflow_dist = 0`). With the setting that weights it by the depth (2), more water enters on the side
  where the surface is higher, and this strengthens the tilt. The surface near the inlet keeps swinging from bank to bank with a period
  of about 24 s, and the flow in front of the factory becomes uneven too
  ([boundary conditions chapter](../../../docs/en/users_guide/boundary.md#segment-inflow-list_bound_inflow)).

## How to read the answer from the runs

- **Superposition**: When the flow does not change with time and the substance does not decrease, the concentration is proportional to the
  amount spilled, and spills at different times can be added. The concentration for another amount follows by proportion. The concentration
  for a spill of 3 hours is the sum of 3 time series for 1 hour, each shifted by 1 hour. This cannot be used for `release` and `leak`, whose
  discharge changes on the way, so they are computed directly.
- **Check of the superposition**: The sum of 6 time series for a spill of 10 minutes (`short`), each shifted by 10 minutes, was compared with
  the direct run of a spill of 1 hour (`normal`). The time above the standard agrees within 0.1 minutes, and the concentration while the
  spill lasts within 0.8 % at the right bank and 1.4 % at the left bank. The difference is not 0 because the transport scheme limits
  the gradients of the concentration to prevent oscillations, so the result is not strictly proportional to the amount. The runs in
  [Sensitivity](#sensitivity) use this superposition to obtain the values for a spill of 1 hour.
- **Fully mixed concentration**: The concentration after the substance has mixed across the whole river, which is the rate of the spill divided by
  the discharge. For 100 m³/s it is 27.8 g/s ÷ 100 m³/s = 0.278 mg/L.
- **Bank ratio**: The concentration at the bank divided by the fully mixed concentration. If it is larger than 1, the intake takes water that
  is more concentrated than an estimate with full mixing.
- **Time above the standard**: From the time when the concentration at the intake first exceeds 0.02 mg/L to the time when it last falls below
  it. It is taken as the lower limit of the time for which the intake must stop. The time for tests and confirmation is added to it in
  practice.
- **Strength of the mixing across the river**: The mixing coefficient is worked out backwards from the distribution of the concentration in the
  section. If the river is divided into strips that carry equal discharge, the spreading of a substance from one bank follows the solution
  of the diffusion equation (Fischer et al. 1979). $`\eta`$ is the fraction of the discharge between the bank of the spill and the point,
  and $`X`$ is the dimensionless distance that measures the progress of the mixing.

```math
\frac{C}{C_m} = \frac{1}{\sqrt{\pi X}} \sum_{n=-\infty}^{\infty} \exp\left(-\frac{(\eta - 2n)^2}{4X}\right),
\qquad X = \int_0^{s} \frac{\langle h^2 u\,\varepsilon_t \rangle}{Q^2}\,ds
```

  $`C_m`$ is the fully mixed concentration, $`u`$ the velocity, $`Q`$ the discharge and $`\langle\ \rangle`$ the mean over the section
  weighted by the discharge.

## How to run

```bash
cd examples/spill_intake
make                                # links to the executables, input and settings (make_init.py)
OMP_NUM_THREADS=1 make -j4 run      # the 6 cases of the table above except `short`
OMP_NUM_THREADS=1 make -j4 sens     # `short` and the sensitivity runs (optional)
make fine                           # grid of 2 m (optional)
make figs tables                    # figures (Japanese and English) and tables of numbers (English)
```

On a computer with 4 cores, `run` takes about 60 minutes, `sens` about 40 minutes and `fine` about 25 minutes.

The results go to `result_<case>/` and the screen output to `Screen_<case>.log`. `plot_results.py` uses only the cases that have finished for
the figures and the tables.

## Results

Times are counted from the start of the spill.

### The volume of water and the discharge set the arrival time

| Discharge of the river (m³/s) | Water from the factory to the intakes (m³) | Volume ÷ discharge | Mean velocity (m/s) | Mean arrival time of the substance | Time when the right-bank intake first exceeds the standard |
|---|---|---|---|---|---|
| 50 | 378,000 | 126 min | 0.26 | 130 min | 125 min |
| 100 | 389,000 | 65 min | 0.51 | 67 min | 65 min |
| 200 | 427,000 | 36 min | 0.94 | 36 min | 36 min |

The mean arrival time is the mean time at which the substance passes the section of the intakes, weighted by the amount, minus half of the
duration of the spill.

- The computed arrival time is only about 3 % later than the volume of water divided by the discharge. It is slightly later mainly because
  the substance travels near the bank, where the flow is slower than the mean of the section.
- The weir holds the water level, so four times the discharge raises the volume of water in the river by only 13 %. The arrival time is
  therefore almost inversely proportional to the discharge.
- At the right-bank intake the concentration first exceeds the standard at almost the same time as the volume divided by the discharge. In a
  real river, the velocity difference over the depth and other effects spread the pollution along the flow, so its front arrives earlier, by
  about 10 % according to the formulas from tracer tests ([Guide for use in other rivers](#guide-for-use-in-other-rivers)).

### High at the bank of the factory, low at the far bank

![Concentration from 20 to 120 minutes after the start of the spill](figs/maps.webp)

This is the concentration when 100 kg enters in 1 hour (`normal`). The substance flows down in a band along the right bank. The band widens
towards the far bank, but 2 km downstream it still does not fill the river.

![Concentration at the intakes against time: right and left bank with the simple estimate, and the three discharges](figs/arrival.svg)

| Discharge of the river (m³/s) | Fully mixed concentration (mg/L) | Intake | Bank ratio | Concentration while the spill lasts (mg/L) | Period above the standard | Length | Mass that reaches the standard |
|---|---|---|---|---|---|---|---|
| 50 | 0.56 | right | 1.6 | 0.89 | 125–205 min | 80 min | 2.2 kg |
| | | left | 0.41 | 0.23 | 123–194 min | 71 min | 8.8 kg |
| 100 | 0.28 | right | 1.6 | 0.45 | 65–134 min | 69 min | 4.5 kg |
| | | left | 0.41 | 0.11 | 64–128 min | 64 min | 18 kg |
| 200 | 0.14 | right | 1.6 | 0.22 | 36–99 min | 63 min | 9.0 kg |
| | | left | 0.41 | 0.057 | 36–96 min | 60 min | 35 kg |

The concentration while the spill lasts is the almost constant value between the passage of the front of the pollution and the arrival of the
end of the spill. The mass that reaches the standard is the amount that, spilled in 1 hour, makes this concentration exactly 0.02 mg/L.

- **Difference between the banks**: At 100 m³/s the concentration at the right-bank intake is 1.6 times the fully mixed
  concentration, and at the left-bank intake 0.41 times. A judgment by the fully mixed concentration alone underestimates the
  concentration at an intake on the same bank by 38 %.
- **Distance from the bank**: At 100 m³/s, the concentration is still more than 1.5 times the fully mixed value 12 m from the right bank,
  and about the fully mixed value in the middle of the river (32 m). Moving the intake a few metres into the river hardly changes the result.
- **Difference between the discharges**: Half the discharge gives about twice the concentration and about twice the arrival time. The bank
  ratio hardly depends on the discharge. The strength of the mixing across the river and the velocity are both proportional to the
  discharge, so the substance is mixed to the same degree after 2 km.

### A monitoring station on the far bank can miss the pollution

![Distance from the factory and concentration at the banks ÷ fully mixed concentration: computed and theory, and the effect of the grid spacing](figs/banks.svg)

These are the concentrations while 100 kg/h enters a river with a discharge of 100 m³/s.

| Distance from the factory (km) | Right bank (mg/L) | Left bank (mg/L) | Spill that reaches the standard at the right bank (kg/h) | Spill that reaches the standard at the left bank (kg/h) |
|---|---|---|---|---|
| 0.25 | 1.8 | 0.000010 | 1.1 | 200,000 |
| 0.5 | 1.5 | 0.0015 | 1.3 | 1,300 |
| 1 | 0.72 | 0.024 | 2.8 | 84 |
| 1.5 | 0.56 | 0.058 | 3.6 | 34 |
| 2 | 0.45 | 0.11 | 4.5 | 18 |

- At a station on the left bank 1 km downstream of the factory, the concentration is only 1/30 of that at the right bank. Spills
  between 2.8 and 84 kg/h exceed the standard at the right bank but do not reach it at the station on the left bank. The
  strength of the mixing changes this ratio, but even with strong mixing (`mix10` in [Sensitivity](#sensitivity)) the left bank has only
  1/5.7 of the concentration at the right bank. With weak mixing (`mix03`) it is 1/770.
- The broken lines in panel (a) are the theory with a mixing coefficient of 0.6 h u*, and the bands cover meandering rivers (0.3 to
  1.0 h u*; Boxall 2000). The computed values lie within this range,
  except at the right bank down to 500 m. Just downstream of the factory the substance flows in the shallow water along the bank, where it
  mixes more slowly, and the concentration at the right bank is above the upper end of the range. The mixing coefficient worked out from the computed concentrations is 0.64 h u* on average
  down to the intakes. It is larger than the given 0.6 because the numerical
  diffusion of the grid is added (0.06 h u* by itself in `mix0`, the run without any given mixing).
- When this mixing coefficient is put into the formula, the computed concentrations 1 to 2 km downstream are within 13 % of the theory at the
  right bank and 0.80–1.31 times the theory at the left bank, for all three discharges. When the substance enters
  from the left bank (`left` in [Sensitivity](#sensitivity)), they are within 16 % at the bank of the spill and 0.82–0.98 times at the far bank. The
  formula represents the mixing by its mean over the section. It leaves out that the deep part mixes faster, and that the deep side
  changes from bend to bend.

### In a river with little dead water, the duration of the spill almost sets how long the intake must stop

![Mass spilled in 1 hour and time above the standard](figs/mass.svg)

These are the times above the standard (min).

| Mass spilled in 1 h (kg) | Right bank | Left bank | Right bank (with side pools) | Left bank (with side pools) |
|---|---|---|---|---|
| 10 | 61 | never | 51 | never |
| 50 | 67 | 62 | 176 | 62 |
| 100 | 69 | 64 | 261 | 71 |
| 1000 | 72 | 68 | 516 | 247 |

- When the mass grows 100 times, from 10 to 1000 kg, the time above the standard at the right-bank intake grows only from 61 to
  72 minutes, because the concentration rises and falls steeply at the front and at the end of the pollution.
- When the spill lasts 3 hours instead of 1, the time above the standard grows from 69 to 189 minutes.
- At a lower discharge the front and the end of the pollution pass more slowly, so the time above the standard grows a little. For a spill of
  100 kg in 1 hour it is 63 minutes at 200 m³/s and 80 minutes at 50 m³/s.
- Even while the mass is unknown, the start and the end of the spill tell roughly how long the intake must stop. In a river with much dead
  water, however, this time depends strongly on the mass, as the two columns on the right show.

### A release from a dam dilutes only while the spill goes on

![Concentration at the right-bank intake with and without a release from a dam](figs/release.svg)

| Duration of the spill | Release | Highest concentration at the right bank (mg/L) | Period above the standard | Length | Time integral of the concentration (mg/L·s) |
|---|---|---|---|---|---|
| 1 h | no | 0.45 | 65–134 min | 69 min | 1,605 |
| 1 h | yes | 0.45 | 65–103 min | 38 min | 864 |
| 3 h | no | 0.45 | 65–254 min | 189 min | 4,815 |
| 3 h | yes | 0.45 | 65–219 min | 154 min | 2,467 |

- **A release after the end of the spill** (panel (a)) does not lower the highest concentration. The pollution is already mixed with the water
  of the river, and the released water only pushes it from behind. The faster flow shortens the time above the standard from
  69 to 38 minutes.
- **A release during the spill** (panel (b)) dilutes the part that enters after the release. The concentration at the right bank falls from
  0.45 to 0.22 mg/L. This is half, because the
  discharge has doubled. The concentration still stays far above the standard, and the time above the standard only falls from
  189 to 154 minutes. The small dips of the line without the release are the joints of the three runs of 1 hour that were added up.
- To dilute a spill of 100 kg/h to the standard at the right-bank intake, the discharge would have to be 22 times as large. A release can
  keep the standard by dilution only when the pollution is slightly above it.
- **Estimate by hand**: When the discharge changes on the way, add up the discharge from the time when the substance enters the river, and
  find the time when the sum reaches the volume of water in the reach. The end of the spill of 1 hour arrives after 125 minutes without
  the release and after 95 minutes with it. For 3 hours the times are 245 and 212 minutes. In the runs, the
  concentration at the right bank falls below the standard 7 to 9 minutes later than this, because the end of the pollution spreads.
- In this run the released water comes from upstream of the factory. A release from a dam on a tributary that joins the river between the
  factory and the intake lowers the concentration downstream of the confluence, even after the end of the spill.

### Dead water along the banks keeps the pollution long after the peak

![Mean concentration in the section and concentration at the right-bank intake with and without side pools](figs/wando.svg)

- The water of the pools is exchanged with the river in 54 minutes (median; 22 to 81 minutes). The median of the exchange
  coefficient $`k`$ (width ÷ exchange time ÷ velocity of the river) is 0.013 (0.009 to 0.033). Of the 35 pools on the
  right bank, 34 lie within the range of experiments with dead water between groynes, 0.01 to 0.035 (Weitbrecht 2004).
- The pools take up the substance while the polluted water passes and give it back slowly afterwards. For 100 kg in 1 hour, the highest
  concentration at the right-bank intake falls from 0.45 to 0.29 mg/L, but the time above the standard grows from
  69 to 261 minutes.
- The substance stays much longer than the exchange time of one pool, because the water that leaves a pool flows along the bank and enters the
  pools further downstream. The time in which the concentration in a pool on the right bank falls to 1/10 of its maximum is 90 minutes in the
  pool furthest upstream and 381 minutes in the one closest to the intakes.
- The difference grows with the mass. For 1000 kg, 72 minutes become 516 minutes. For 10 kg the time is shorter instead,
  51 minutes in place of 61, because the highest concentration is lower.
- If the duration of the spill alone decides when the intake restarts, it takes in the water that comes out of the dead zones.
- This is a river with much dead water, with pools along the whole length of both banks. With fewer pools the effect is smaller.

## Comparison with simple estimates

These are the values for a discharge of 100 m³/s and a spill of 100 kg in 1 hour.

| What | Estimate by hand | Estimate | Computed |
|---|---|---|---|
| Arrival time of the substance | Volume of water ÷ discharge | 65 min | 67 min |
| Concentration at the intake | Fully mixed concentration (rate of the spill ÷ discharge) | 0.28 mg/L | right 0.45 mg/L, left 0.11 mg/L |
| Bank ratio at the right bank | $`\sqrt{u W^2/(\pi\,\psi\,\varepsilon_t\,s)}`$ for a uniform channel ($`\psi = 1`$) | 2.1 | 1.6 |
| Bank ratio at the right bank | The same formula with the shape of the sections ($`\psi = 1.8`$) | 1.6 | 1.6 |
| Distance of full mixing | $`0.4\,u W^2/(\psi\,\varepsilon_t)`$ | 11 km with $`\psi = 1`$, 6.5 km with $`\psi = 1.8`$ | longer than 2 km |
| Time above the standard (right bank) | Duration of the spill | 60 min | 69 min |
| Time above the standard (right bank) | Formulas from tracer tests in rivers (Jobson 1996) | 87 min | 69 min |

$`u`$ is the mean velocity, $`W`$ the width of the river, $`s`$ the distance from the factory and $`\varepsilon_t = 0.6\,h\,u_*`$
(0.073 m²/s).

- **Formula of the bank ratio**: The formula for a uniform channel overestimates the bank ratio. Where the depth varies across the river, most of
  the water flows in the deep and fast part, where the mixing works well. The shape factor of the sections $`\psi`$ expresses this. It is 1 in a
  uniform channel and 1.0 to 3.6 in natural rivers (Beltaos 1980, as cited in Baek 2018). The value of 1.8 for this river is the product of
  1.4 from the distribution of the depth and the velocity, and 1.2 from the larger mixing coefficient in the deep part.
- **Time above the standard**: The spreading at the front and at the end of the pollution is added to the duration of the spill. The formulas
  from tracer tests in more than 60 rivers give a time 18 minutes longer than the run. The likely reason is that real rivers have dead
  water of all sizes and velocity differences over the depth, which the river of the run does not have. The formulas are
  an average over many rivers. In the run with side pools along both banks, the mean concentration of the section stays above the standard for
  147 minutes, longer than the formulas give.

## Sensitivity

Each run changes one condition of the spill of 10 minutes (`short`). The last column is for a spill of 100 kg in 1 hour, obtained by adding 6
time series shifted by 10 minutes each.

| Case | Changed condition | Bank ratio, bank of the spill | Bank ratio, far bank | Strength of the mixing (times $`h\,u_*`$) | Mean arrival time | Time above the standard, bank of the spill |
|---|---|---|---|---|---|---|
| `short` | Base case | 1.60 | 0.411 | 0.65 | 67 min | 69 min |
| `mix0` | No mixing | 5.39 | 0.000 | 0.060 | 72 min | 69 min |
| `mix03` | Mixing coefficient 0.3 | 2.40 | 0.080 | 0.32 | 68 min | 69 min |
| `mix10` | Mixing coefficient 1.0 | 1.22 | 0.743 | 1.1 | 66 min | 68 min |
| `disp` | Dispersion along the flow as well | 1.57 | 0.433 | 0.67 | 67 min | 72 min |
| `fine` | Grid of 2 m | 1.58 | 0.447 | 0.64 | 68 min | 77 min |
| `coarse8` | Grid of 8 m | 1.40 | 0.511 | 0.74 | 66 min | 65 min |
| `coarse16` | Grid of 16 m | 1.14 | 0.848 | 1.2 | 66 min | 69 min |
| `coarse8_flux0` | Grid of 8 m, carried by the water's own discharges | 1.06 | 0.917 | 1.7 | 66 min | 65 min |
| `rough` | Roughness 0.035 | 1.45 | 0.527 | 0.65 | 68 min | 70 min |
| `left` | Spill from the left bank | 0.46 | 1.67 | 0.65 | 67 min | 68 min |
| `intake` | The right-bank intake takes 2 m³/s | 1.59 | 0.410 | 0.65 | 67 min | 68 min |
| `edge0` | Default setting of the edge depth on the sloping banks | 1.52 | 0.469 | 0.65 | 69 min | 77 min |
| `dthalf` | Half the time step | 1.60 | 0.411 | 0.65 | 67 min | 69 min |

- **The mixing across the river sets the difference between the banks.** With a coefficient of 0.3 instead of 0.6 (`mix03`), the concentration is
  0.20 times as high at the far bank and 1.5 times at the same bank. With 1.0 (`mix10`), it is 1.8 times as high at the far bank and
  0.76 times at the same bank. The arrival time and the time above the standard at the same bank hardly change.
- **Where the strength of the mixing is not known, the concentration at the far bank is known only within a factor of 9.3.** Within the
  range for meandering rivers (0.3 to 1.0 h u*; Boxall 2000), the ratio to the fully mixed concentration goes from 1.2 to 2.4
  at the same bank and from 0.080 to 0.74 at the far bank.
- **The numerical diffusion of the grid also mixes the substance across the river.** Without any given mixing (`mix0`), the 4 m grid mixes at
  0.06 h u*. On the 8 m grid (`coarse8`), the mixing together with the given 0.6 is 0.74 h u*, and the concentration at the far
  bank is 1.2 times that on the 4 m grid. On the 16 m grid (`coarse16`) it is 1.25 h u*, and the concentration 2.1 times.
  The arrival times agree within 2 minutes on all grids.
- **A substance carried by the water's own discharges mixes too much.** `coarse8_flux0` is the run on the 8 m grid with `f_scalar_flux = 0`. The
  mixing becomes 1.66 h u*, and the concentration at the far bank 2.2 times that on the 4 m grid. By default, the
  substance is carried by discharges that are rearranged so that it does not mix with the neighbouring columns
  ([mixing with the neighbouring columns in oblique flow](../../../docs/en/users_guide/diagonal_diffusion.md)).
- **The 4 m grid underestimates the time above the standard by about 10 %.** On the 2 m grid (`fine`), the concentration at the bank of the
  spill changes by only 1 %, but the time above the standard grows from 69 to 77 minutes. On the 2 m grid, the flow within 8 m of
  the banks is 10 to 12 % slower, and the pollution along the bank takes longer to pass. The concentration at the
  far bank is 9 % higher. The highest concentration of the spill of 10 minutes (right bank) is 34 % lower, because the slow flow along the bank
  stretches the pollution along the river.
- **Dispersion along the flow**: With the spreading by the velocity difference over the depth (5.93 h u*; `disp`), the highest concentration of the
  spill of 10 minutes is 13 % lower. For a spill of 1 hour, the concentration at the right bank changes by only 2 %, and the time above the
  standard is 3 minutes longer.
- **Roughness**: With 0.035 (`rough`), the friction velocity grows, and with it the given mixing across the river. The concentration is 1.3
  times as high at the far bank and 0.91 times at the same bank. Because the weir holds the water level, the volume of water in the river
  grows by only 1 %, and the arrival is only 0.7 minutes later.
- **Bank of the spill**: With a spill from the left bank (`left`), the bank ratios 1 to 2 km downstream agree with those of the right-bank spill
  within 15 %. Near the factory they differ: the ratio at the bank of the spill is 8.0 at 250 m (6.5 in `short`, with the spill at the
  right bank) and 4.0 at 500 m (5.3). At the factory the right bank is the outside of a bend and the left bank the inside, and the
  spreading depends on the side where the substance enters. The bends alternate, so the difference becomes small downstream.
- **Withdrawal**: Taking 2 m³/s (2 % of the discharge of the river) at the right-bank intake (`intake`) changes the bank ratios by at most
  0.5 %, and the times hardly change.
- **Setting of the edge depth**: With the default setting (`edge0`), the slopes of the banks put extra resistance on the flow, and the velocity
  within 4 m of the banks is 9 % lower. The end of the pollution is delayed, so the time above the standard at the bank of the spill grows from
  69 to 77 minutes, and the concentration at the far bank is 14 % higher. Because the weir holds the water level, the volume of water
  in the river grows by only 0.4 %, and the arrival differs by about 2 minutes.
- **Time step**: Half the time step (`dthalf`) changes the bank ratios by at most 0.1 %, and the times hardly change.

## Guide for use in other rivers

- **Time of arrival**: Divide the volume of water in the river between the factory and the intake by the discharge. The volume comes from
  surveyed sections and the water level. If the discharge changes on the way, it is the time when the discharge added up reaches this
  volume. The front of the pollution arrives earlier, by about 10 % according to the formulas from tracer tests in rivers (Jobson 1996).
- **Concentration**: The rate of the spill divided by the discharge gives the fully mixed concentration. For an intake on the same bank,
  multiply it by the bank ratio, which can be estimated as $`\sqrt{u W^2/(\pi\,\psi\,\varepsilon_t\,s)}`$ (use it only while it is larger
  than 1). Take $`\varepsilon_t = 0.6\,h\,u_*`$ as a guide for the mixing coefficient. If the shape factor of the sections $`\psi`$ is not
  known, use 1, which gives an estimate on the high side.
- **Concentration at the far bank**: Compute both ends of the range of the mixing (0.3 to 1.0 h u* for meandering rivers) and
  judge by the range of the results. In the river of this example the concentration at the far bank differs by a factor of 9.3.
- **Place of a monitoring station**: At a place closer than the distance of full mixing, $`0.4\,u W^2/(\psi\,\varepsilon_t)`$, measure at both
  banks.
- **Time for which the intake stops**: Add the spreading of the pollution to the duration of the spill. By the formulas from tracer tests in
  rivers, it is about 40 % of the time of arrival for the mass of this example. In a river with much dead water, do not count from the end
  of the spill, but measure the concentration to decide the restart.
- **Mixing across the river**: Give the guide value itself to `wq_disp_t` (0.6 for a river with gentle bends). It needs no change in a run
  whose discharge changes on the way.
- **Grid spacing**: To see the difference between the banks, use a grid of up to about 100 n times the depth (n is the Manning roughness; 3 times
  for the n = 0.030 of this example). On a coarser grid the numerical diffusion becomes as strong as the guide value of the mixing. The part of
  the numerical diffusion can be worked out backwards from a run without mixing, as in `mix0`. When the time for which the intake stops
  matters, also run a grid with half the grid spacing and compare.
- **Short spills**: For a spill shorter than 10 minutes, also add the
  [dispersion](../../../docs/en/users_guide/wq.md#river-dispersion-wq_disp_l-wq_disp_t) along the flow (`wq_disp_l` = 5.93). Without it, the peak
  concentration is overestimated (`disp` in [Sensitivity](#sensitivity)).
- **Time for the flow to settle**: When a run starts with zero velocity, the water surface oscillates between the upper and the lower end of
  the river. The period is 4 times the length of the river divided by the wave speed $`\sqrt{gh}`$, about 40 minutes here. The friction at
  the bed damps the oscillation, so it lasts longer at a low flow. Before the substance enters, check that the discharge through the
  transects has become constant.
- **When the amount or the length of the spill is not known**: Compute a spill of 1 hour once for each likely discharge. The concentration is
  proportional to the amount, and a longer spill is the sum of time series shifted in time.
- **Long distances**: Tens of km downstream, the difference between the banks has disappeared, and the spreading along the flow and the dead
  water matter. A one-dimensional model of the section mean, or formulas fitted to tracer tests in the river, are more suitable.

## What this model cannot represent, and the limits of accuracy

- **The example is not compared with measurements.** The river is synthetic. What has been checked is the balance of the substance, the
  relation between the time of arrival and the volume of water, the agreement of the spreading across the river with theory, and that the
  median strength of the exchange with the side pools falls within the range of experiments. A comparison with measurements
  in a straight canal is in the example [canal_tracer](../../canal_tracer/en/README.md).
- **It cannot be used for oil.** Oil, which causes 80 % of the accidents, floats on the water and moves with the wind and the surface flow.
  This calculation is for substances that are dissolved and mixed over the depth.
- **The given coefficient sets the mixing across the river.** The mixing by the secondary flow in bends is not computed. It is included in the
  coefficient of 0.6, which is the same everywhere in the river. The guide value of 0.6 h u* has a range of ±50 %. Between the two ends of
  the range for meandering rivers (0.3 to 1.0 h u*), the concentration at the far bank differs by a factor of 9.3
  ([Sensitivity](#sensitivity)). Sharp bends reach 1 to 3 h u* (Boxall 2000).
- **About 10 % of the mixing across the river is numerical diffusion of the grid.** Numerical diffusion is strong where the flow
  follows neither an axis of the grid nor a direction of 45°, and weak where it does. Part of the differences of the mixing from place to
  place is therefore not that of a real river.
- **The time above the standard is underestimated by about 10 %.** The velocity near the bank decides how fast the end of the pollution passes. On
  the 4 m grid, the flow near the banks is more than 10 % faster than on the 2 m grid, and the pollution passes sooner. On the 2 m grid,
  69 minutes became 77 minutes ([Sensitivity](#sensitivity)). The highest concentration of a spill of 10 minutes, on
  the other hand, is too high (1.5 times that on the 2 m grid).
- **The spreading along the flow by the velocity difference over the depth is not included.** The time that the pollution takes to pass is
  underestimated. For spills shorter than 10 minutes, the peak concentration is overestimated as well
  ([explanation of the water-quality model, §7.1](../../../docs/en/users_guide/wq_models.md#71-how-a-substance-spreads-in-rivers-and-lakes)).
  `wq_disp_l` of the [river dispersion](../../../docs/en/users_guide/wq.md#river-dispersion-wq_disp_l-wq_disp_t) adds it.
- **The exchange of water with the side pools changes with the grid spacing.** A 4 m grid represents the eddies at the mouth of a pool only
  roughly.
- **Adsorption, settling and decay are not included.** When hexavalent chromium is reduced to the trivalent form, it attaches to sand and mud.
  In laboratory tests with aquifer sand, part of it attached to the grains within hours, and the change to the trivalent form took months
  (Miller et al. 2023). The water of a river contains far fewer grains than an aquifer, so the change in the 1 to 2 hours that the water
  takes to flow 2 km is considered small.
- **Intakes from groundwater and the treatment in the purification plant are not covered.**

## References

- Baek, K. O. (2018): Flowchart on choosing optimal method of observing transverse dispersion coefficient for solute transport in
  open channel flow. *Sustainability*, 10(5), 1332. [doi:10.3390/su10051332](https://doi.org/10.3390/su10051332) (definition of the shape
  factor of the sections and its range, which is cited from Beltaos 1980)
- Beltaos, S. (1980): Transverse mixing tests in natural streams. *Journal of the Hydraulics Division*, ASCE, 106, 1607-1625.
  (as cited in Baek 2018)
- Boxall, J. B. (2000): *Dispersion of solutes in sinuous open channel flows*. PhD thesis, University of Sheffield.
  <https://etheses.whiterose.ac.uk/id/eprint/14803/1/324444.pdf> (Table 2.3, mixing coefficients across the river summarized from the data in
  Rutherford 1994: 0.15 to 0.3 h u* in straight reaches, 0.3 to 1.0 h u* in meandering reaches, 1.0 to 3.0 h u* in sharp bends)
- Fischer, H. B., List, E. J., Koh, R. C. Y., Imberger, J. and Brooks, N. H. (1979): *Mixing in Inland and Coastal Waters*.
  Academic Press. (mixing coefficient across the river, and spreading of a substance from one bank)
- Jobson, H. E. (1996): *Prediction of traveltime and longitudinal dispersion in rivers and streams*. U.S. Geological Survey
  Water-Resources Investigations Report 96-4013. <https://pubs.usgs.gov/wri/1996/4013/report.pdf> (empirical formulas for the peak
  concentration and the time of passage from tracer tests in more than 60 rivers)
- Langbein, W. B. and Leopold, L. B. (1966): *River meanders — theory of minimum variance*. U.S. Geological Survey Professional Paper
  422-H. <https://pubs.usgs.gov/pp/0422h/report.pdf> (curve that represents the bends of a river by a sine function)
- Weitbrecht, V. (2004): *Influence of dead-water zones on the dispersive mass transport in rivers*. Dissertationsreihe am Institut für
  Hydromechanik der Universität Karlsruhe, 2004/1. <https://publikationen.bibliothek.kit.edu/1242004/2684> (shape of the groyne fields of
  the Rhine, and exchange coefficient between the dead water between groynes and the main stream. The values of Valentine and Wood 1979 are
  also taken from this thesis)
- Yotsukura, N., Fischer, H. B. and Sayre, W. W. (1970): *Measurement of mixing characteristics of the Missouri River between Sioux City,
  Iowa, and Plattsmouth, Nebraska*. U.S. Geological Survey Water-Supply Paper 1899-G. <https://pubs.usgs.gov/wsp/1899g/report.pdf>
  (measured mixing coefficient across a river with gentle bends: 0.6 h u*, accurate to about ±20 %)
- Ministry of the Environment, Japan: Drinking water quality standards (51 items, in Japanese).
  <https://www.env.go.jp/water/water_supply/kijun/kijunchi.html> (hexavalent chromium compounds: 0.02 mg/L or less as hexavalent chromium)
- Ministry of Health, Labour and Welfare, Japan (MHLW, 2013): The water-quality accident in the Tone River system in May 2012 (in Japanese.
  Reference 1 of the report of the study group on measures against precursors of disinfection by-products in water sources).
  <https://www.mlit.go.jp/common/830001728.pdf>
- Ministry of Land, Infrastructure, Transport and Tourism, Japan (MLIT, 2026): Water quality of class A rivers in Japan in 2025, chapter 2,
  section 5, water-quality accidents (in Japanese).
  <https://www.mlit.go.jp/river/toukei_chousa/kankyo/kankyou/suisitu/pdf/r7_suisitu/chap2_5.pdf>
- Japan Water Works Association (JWWA, 2012): Design criteria for waterworks facilities 2012 (excerpt, in Japanese).
  <https://www.mlit.go.jp/common/830003599.pdf> (effective volume of service reservoirs)
- Hayashi, Miwa and Takagi (1959): Effects of anionic impurities on chromium plating (in Japanese). *Journal of the Metal Finishing
  Society of Japan*, 10(11), 417-420. [doi:10.4139/sfj1950.10.417](https://doi.org/10.4139/sfj1950.10.417) (composition of the Sargent bath,
  from the abstract)
- Miller, L. G., Bobb, C. E., Foster, A. L., Wright, E. G., Bennett, S. C., Groover, K. D. and Izbicki, J. A. (2023):
  *Sequestration and reoxidation of chromium in experimental microcosms*. U.S. Geological Survey Professional Paper 1885-I.
  [doi:10.3133/pp1885I](https://doi.org/10.3133/pp1885I) (laboratory tests with aquifer sand, from the abstract)
- International Commission for the Hydrology of the Rhine Basin (CHR): *The Rhine Alarm Model* (brochure).
  <https://chr-khr.org/sites/default/files/chrpublications/brochure_ram_e.pdf>

## Related documents

- [The advection-dispersion equation: advection, diffusion and dispersion](../../../docs/en/users_guide/advection_dispersion.md)
  (primer: the kinds of spreading and the three stages of mixing)
- [Horizontal mixing in the water-quality chapter](../../../docs/en/users_guide/wq.md#horizontal-mixing-wq_diff) (how to use `wq_diff`)
- [River dispersion in the water-quality chapter](../../../docs/en/users_guide/wq.md#river-dispersion-wq_disp_l-wq_disp_t) (how to use
  `wq_disp_l` and `wq_disp_t`, and guide values)
- [Horizontal mixing in the explanation of the water-quality model](../../../docs/en/users_guide/wq_models.md#7-horizontal-mixing) (mechanisms
  of mixing and dispersion, sources of the coefficients, limits)
- [Boundary conditions chapter](../../../docs/en/users_guide/boundary.md) (section inflow and prescribed water level cells)
- Example [canal_tracer](../../canal_tracer/en/README.md) (comparison with a tracer experiment in a canal)
