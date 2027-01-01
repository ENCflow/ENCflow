# A guide map to sediment and landform change (primer: from the phenomenon to the features)

> English mirror of docs/users_guide/geomorph_guide.md. The Japanese file is the master copy.

[Back to the sediment and landform chapter](geomorph.md) | [Back to the user's guide index](../users_guide.md) | Primers by phenomenon: [River sediment and bed change](river_sediment.md) · [Bars, meanders, banks and levees](river_banks.md) · [Slope failures and debris flows](debris_flow.md) · [Sediment on coasts and at river mouths](coastal_sediment.md) · [Erosion of slopes and landforms over long times](landscape.md)

**From the hillslopes to the sea, sediment moves in many different ways. Here you find out what is at work in the
phenomenon you want to see, and which features to use.**

This page is the entrance for people who are new to the computation of sediment and landform change. The computation
of flow is built on one equation, the [shallow water equations](shallow_water.md), and that of water quality on
another, the [advection-dispersion equation](advection_dispersion.md). Sediment has no such single equation. Gravel
rolling along a river bed, a debris flow running down a valley and a hill that becomes round over tens of thousands of
years differ in what moves the sediment, in how it moves and in how fast it moves. When the equations differ, so do
the features to use.

Instead, **the same four questions can be asked of every phenomenon**. This page looks at the movement of sediment
from the mountains to the sea, explains the four questions and the yardsticks that tell the phenomena apart, and then
selects the features to use for each phenomenon. How the phenomena work and how they are computed is explained step by
step in five primers. This page contains hardly any equations.

If you are in a hurry, [the figure of section 1](#journey) and [the tables of section 4](#select) are enough.
Words you do not know can be looked up in the [glossary](../glossary.md).

**Contents**

1. [The journey of sediment from the mountains to the sea](#1-the-journey-of-sediment-from-the-mountains-to-the-sea)
2. [Ask the same four questions of every phenomenon](#2-ask-the-same-four-questions-of-every-phenomenon)
3. [Three yardsticks that tell the phenomena apart](#3-three-yardsticks-that-tell-the-phenomena-apart)
4. [From the phenomenon to the features](#4-from-the-phenomenon-to-the-features)
5. [Preparing the input and combining features](#5-preparing-the-input-and-combining-features)
6. [What cannot be computed, and how far to trust the result](#6-what-cannot-be-computed-and-how-far-to-trust-the-result)
7. [In which order to read, and what to run first](#7-in-which-order-to-read-and-what-to-run-first)
- [Addendum: similar words sorted out](#addendum-similar-words-sorted-out)

<a id="journey"></a>

## 1. The journey of sediment from the mountains to the sea

The rock of the mountains weathers and turns into soil. When it rains, the soil of the hillslopes is eroded little by
little, and sometimes it fails all at once. The failed soil travels down the valley into the river, the river carries
it downstream, and in the end it settles at the river mouth and on the coast. The next figure shows the phenomena
along this way, place by place.

![The movement of sediment from the mountains to the sea, and the primers that explain it](../../figs/geoguide_journey_en.svg)

Here is each place in a few words. The terms in bold are used on the following pages too.

- **Hillslopes**: raindrops, and rainwater running over the ground, erode the soil (**hillslope erosion**). Rock in
  contact with water and air slowly turns into soil (**weathering**), and limestone dissolves in water
  (**dissolution**). Each time the soil gets wet and dries, it moves slowly downhill (**creep**). When long or heavy
  rain raises the groundwater, the soil of a slope can fail all at once (**slope failure**).
- **Torrents and valleys**: the failed soil, or the sediment on the valley floor, mixes with water into one body and
  rushes down (**debris flow**; when it consists of volcanic ash and the like, it is a **lahar**). When failed soil
  blocks a river, a **landslide dam** forms, and it can break when the water spills over it. A flow that carries
  sediment also cuts into the rock of the river bed (**incision**).
- **Reservoirs**: the flow slows down, so the sediment brought by the river settles (**reservoir sedimentation**).
  Gravel and sand settle at the inlet, fine mud travels further in before it settles. Opening the bottom gates to let
  it out is called **flushing**.
- **Rivers**: gravel and coarse sand roll and hop along the bed (**bed load**), fine sand is carried floating in the
  water (**suspended load**), and mud passes through together with the water (**wash load**). Where the amount carried
  differs from place to place, the bed rises or falls (**bed-level change**). **Bars** form on the bed, the banks
  collapse, and the river **meanders**. When a flood overtops a levee, the levee is eroded and breaks (**levee
  breach**), and the ground around the gap is dug out deeply (**scour hole**).
- **River mouths**: the river slows down as it enters the sea and drops its sediment. Sand settles near the mouth and
  builds **river-mouth bars** and **deltas**; mud spreads far out.
- **Coasts**: breaking waves stir up the sand and carry it along the shore (**longshore drift**). Waves also move the
  sand seaward and shoreward (cross-shore transport). Tsunamis carry sand from the sea floor and the beach onto the
  land. When a slope on the coast or on the sea floor fails, it pushes the water aside and causes a tsunami
  (**landslide tsunami**).

The colours of the discs in the figure show what moves the sediment. There are three carriers; the fourth is not a
carrier but a change of the rock and the soil themselves.

| Colour | What moves it | Phenomena |
|---|---|---|
| Blue | flowing water, waves | sediment transport in rivers, bed-level change, drift along coasts, erosion by rain |
| Orange | gravity (falling, sliding) | slope failure, collapse of banks, rockfall from cliffs, creep |
| Violet | sediment and water flowing as one body | debris flows, mudflows, lahars |
| Grey | change of the rock and the soil themselves | weathering, dissolution, uplift |

Within one phenomenon, one carrier often hands over to another. At a river bank, the flow erodes the toe (blue), the
soil above collapses under its own weight (orange), and the flow then carries the collapsed soil away (blue). **Most
real landform changes are made of such handovers.** This is why features are used in combination ([section
5](#combine)).

<a id="questions"></a>

## 2. Ask the same four questions of every phenomenon

The equations of sediment differ from phenomenon to phenomenon, but the questions they answer are the same. Even for a
phenomenon you have never met before, thinking through these four in order shows what has to be computed.

![The four questions common to every phenomenon](../../figs/geoguide_questions_en.svg)

1. **What moves it?** Is it the drag of the flow on the bed (the **bed shear stress**), gravity, or waves? Once you know
   what moves it, you know which input is needed (discharge, rain, slope angle, wave height).
2. **When does it start to move?** When the driving force exceeds the holding forces (the weight of the grains,
   friction, the cohesion of clay, the roots of plants). This threshold is why some sediment normally rests and moves
   in large amounts only during a flood or heavy rain.
3. **How much is carried?** A flow has a "capacity", an amount it can carry, which is set by its strength. If there is
   little sediment at hand, the amount actually carried cannot exceed the "supply". A river bed of bare rock is such a
   case. For fine grains, it also takes a distance before the capacity is reached.
4. **How does the ground change?** It rises or falls by the difference between the sediment that comes in and the
   sediment that goes out.

Question 4 has a point that is easy to get wrong. **What changes the height of the ground (the ground elevation) is
not the size of the transport, but the difference between what comes in and what goes out.**

> **An example by hand.** Take a 100 m long reach of a river 30 m wide. Suppose that the sand entering from upstream
> exceeds the sand leaving downstream by 30 m³ per day (volume of the grains alone). About 40 % of deposited sand is
> pore space, so its bulk volume is 30 ÷ 0.6 = 50 m³. The reach has an area of 3000 m², so the bed rises by 50 ÷ 3000
> ≈ 1.7 cm per day. The answer is the same whether 1030 m³ enter and 1000 m³ leave, or 30 m³ enter and 0 leave.

For the main phenomena, the answers to the four questions are as follows.

| Phenomenon | 1 What moves it | 2 When it starts | 3 How much is carried | 4 Change of the ground |
|---|---|---|---|---|
| Bed load | the bed shear stress | when the bed shear stress exceeds the resistance due to the weight of the grains | the capacity, set by the strength of the flow | rises where the capacity decreases downstream, falls where it increases |
| Suspended load | the eddies of the flow | when the eddies win against the settling velocity of the grains | approaches the capacity over a distance | rises where more settles than is entrained |
| Wash load | the eddies of the flow | whenever there is flow | set by the amount that arrives from upstream | the bed does not change; it settles where the flow comes to rest |
| Slope failure, collapse of banks | gravity | when the weight exceeds the friction and the cohesion of the soil; it fails more easily when the groundwater rises | all of the failed soil | falls where it fails, rises where it stops |
| Debris flow | gravity (water and sediment as one body) | when failed soil takes in water, or when much water sets the sediment of the valley floor in motion | grows by scouring the valley floor, up to a concentration set by the slope of the valley | scours steep valleys, stops and settles where the slope is gentle |
| Longshore drift | breaking waves and the current they make | when breaking waves stir up the sand | set by the wave height and by the angle at which the waves meet the shore | the shoreline moves by the difference between what comes from one neighbour and what goes to the other |
| Creep | gravity, together with wetting and drying, freezing, and living things that disturb the soil | always, very slowly | nearly proportional to the slope | ridges become lower and rounder, hollows fill up |

### When the ground changes, the flow changes too

When the ground changes, the depth of the water and the way it gathers change, and we are back at question 1. This
return (**feedback**) can work in two directions.

- **The settling direction (negative feedback)**: where the bed rises, the water becomes shallower and the bed becomes
  steeper towards downstream. The flow speeds up and its capacity grows, so the bed rises more and more slowly.
- **The growing direction (positive feedback)**: when water gathers in a slight hollow, the hollow is eroded further
  and gathers even more water. Valleys on slopes, bars, meanders and the branches of a delta grow in this way from
  small differences.

In phenomena with growing feedback, **small differences in the initial ground, and the errors of the computation, grow
along with them**. Details such as where a valley forms, or which bank collapses first, change when the **grid**
(the small squares, laid out like a checkerboard, into which the land is divided; one of the squares is called a
**cell**) or the settings are changed. Run several computations with slightly different conditions side by side, and
read the properties they have in common (the spacing of the valleys, the extent of the deposit, the amount of
sediment).

<a id="scales"></a>

## 3. Three yardsticks that tell the phenomena apart

Which computation to use is almost entirely decided by three things: how readily the grains settle, how the water and
the sediment are mixed, and how fast the change is.

<a id="scale-settling"></a>

### How fast do the grains settle?

The smaller a grain, the more slowly it settles. The next table is a trial calculation of the settling velocity of
quartz grains in clean water with the formula of Rubey.[^rubey33] The last column shows how they are carried in the
following river.

> **The example river**: a gently curving river 30 m wide and 2 m deep with a velocity of 1 m/s (discharge 60 m³/s).
> The friction velocity, which expresses how strongly the flow drags on the bed, is taken as 0.08 m/s.

| Grain | Settling velocity | Time to settle 1 m | How it is carried in the example river |
|---|---|---|---|
| Gravel (10 mm) | 33 cm/s | 3 seconds | at the threshold of motion |
| Coarse sand (1 mm) | 10 cm/s | 10 seconds | rolls and hops along the bed (bed load) |
| Medium sand (0.5 mm) | 6 cm/s | 16 seconds | some grains roll, others float |
| Fine sand (0.2 mm) | 2.5 cm/s | 40 seconds | floats in the water (suspended load) |
| Silt (0.02 mm) | 0.04 cm/s | 46 minutes | passes through with the water (wash load) |
| Clay (0.002 mm) | 0.0004 cm/s | 3 days | same as above; in natural water the grains stick together and settle faster |

The same grain floats in a strong flow, rolls in a weaker one and rests in one that is weaker still. Sand of 0.5 mm
rolls or floats in the example river, but settles and comes to rest in a reservoir. **Do not decide from the grain
size alone that "sand means bed load"; think of the grain and the strength of the flow as a pair.** How the modes are
told apart is explained in the [primer on river sediment and bed change](river_sediment.md).

<a id="scale-mixture"></a>

### How much sediment is mixed into the water?

| State | Share of sediment by volume | How it moves | How it is computed |
|---|---|---|---|
| Turbid river | 0.4 % for turbid water with 10 g per litre | the flow of the water hardly changes | solve the flow of the water and let it carry the sediment |
| Debris flow | 30 to 54 % (the range that the Japanese sabo guideline uses for planning [^nilim16]) | water and sediment move as one body and stop where the slope is gentle | solve the water and the sediment as one flow |
| Deposited sediment, soil before it fails | about 60 % (the value for the sediment of the river bed in the same guideline) | at rest | the balance of forces decides whether it fails |

In thin suspensions, the sediment can be treated as cargo carried by the water. When it is thick, the sediment changes
the weight and the resistance of the flow, and other equations are needed. **Is the sediment carried by the water, or
does it move together with the water?** This is the largest divide between the kinds of computation.

<a id="scale-time"></a>

### How long does it take the ground to change?

![The time it takes to change the ground elevation by 1 m](../../figs/geoguide_metre_en.svg)

The time it takes to change the ground elevation by 1 m differs between the phenomena by as much as 12 orders of
magnitude. When the front of a debris flow stops, 1 m is deposited in a few seconds; the sandy bed of a river in flood
changes by 1 m in 5 to 10 days. (Both are trial calculations. The value for the river bed is that of a river 4 m deep
with a slope of 1/3000 and a grain size of 0.5 mm, at a place where the transport rate from the formula of Meyer-Peter
and Müller [^mpm48] changes by 10 to 20 % over 100 m. The whole resistance of the flow was assumed to act on the
grains, so the change comes out on the fast side; [estimates about ten times slower](river_sediment.md#amount) are
also possible.) Just below dams, the bed falls by 1 m in 1 to 20 years.[^ww84] The erosion of ploughed fields takes
250 to 650 years,[^montgomery07] the mean erosion of drainage basins 5,000 to 20,000 years, and the erosion of bare
rock 80,000 to 190,000 years.[^portenga11]

A flow computation advances with a time step of one second or less. A flood of a few days, or one debris flow, can be
computed in real time. The floods of a hundred or of ten thousand years cannot be computed one by one, so landforms
over long times are computed in the following two ways.

- **Speed up the change of the ground**: while the flow is computed for 1 hour, the ground is changed by the amount of
  10 to several hundred hours (morphological acceleration).[^roelvink06]
- **Take a typical flood or rainfall as repeated**: the various floods or rains of a year are replaced by one typical
  event, which is then regarded as having been repeated thousands of times.

Both are approximations. If the change is sped up too much, the flow cannot keep up with the change of the ground, and
the result changes.

<a id="select"></a>

## 4. From the phenomenon to the features

From here on, this page is about the features of ENCflow. Sediment and landform change is enabled by writing
`fn_geomorph` in `&list_sysparam`, and the processes to compute are chosen one by one with `f_…` in `&list_geomorph`.
For the change of a gravel bed, the following input is all you need.

```
&list_sysparam
  fn_geomorph = '-'     ! use sediment and landform change (its settings are in &list_geomorph of this file)
  f_out_z = 1           ! write the ground elevation (the change is Z0001… − Z0000)
  …                     ! the other settings are those of a flow computation
/
&list_geoinfo
  sd0 = 5.0             ! soil depth (thickness of the erodible soil, m); always write a value larger than 0
  …
/
&list_geomorph
  f_fluvial = 1         ! compute bed load
  fluv_d50 = 0.01       ! grain size of the bed (m)
  fluv_slope = 1        ! gravity pulls the grains down where the bed is inclined
/
```

A group `&list_…` is read only if `&list_sysparam` has the `fn_…` line for it (`&list_geoinfo` is read without one).
When the line is missing, `… is not read, because fn_… is not written …` appears on the screen at start-up, and the run
goes on without that group. If a change of settings changes nothing in the result, look for this message first.

To narrow down which `f_…` to choose, first settle the following three points with the yardsticks of section 3.

| Question | Answer | Feature to use |
|---|---|---|
| Is the sediment carried by the water, or does it move together with the water? | carried by the water | bed load `f_fluvial`, suspended load `f_suspend` |
| | together with the water | debris flow `f_debris` |
| Do the grains settle readily? | gravel, coarse sand | `f_fluvial` |
| | fine sand | `f_fluvial` and `f_suspend` |
| | mud | `f_suspend` |
| Over what time do you want to see the change? | one flood, one debris flow | compute in real time (`morfac = 1`) |
| | several years to several hundred years | speed up the landform change (`morfac` greater than 1) |

The next tables are the starting points for each phenomenon. Run the computation with only the features in the column
"Start with", look at the result, and then add the features of the column "Consider adding" one at a time. The names
of the features link to how to write their settings. The features that do not start until you write certain values are
collected in the [table of section 5](#required). When the flow of water carries the bed load `f_fluvial`, write
`fluv_slope = 1` as well, as in the input above. Without it, a front of sand advancing into deeper water advances
unevenly from row to row (a straight channel one cell wide does not need it; [bedload](geomorph.md#bedload-f_fluvial)).

<a id="select-river"></a>

### River sediment and bed change

The modes of transport, the threshold of motion and the reason why the bed rises and falls are explained in the
[primer](river_sediment.md).

| Phenomenon | Start with | Consider adding | Examples, verification cases |
|---|---|---|---|
| Rise and fall of a bed of gravel or coarse sand | [bed load](geomorph.md#bedload-f_fluvial) `f_fluvial` | sediment feed at the inlet `fluv_bcfeed`, mixed grain sizes `f_bedmix` | [joganji_flume](../../../examples/joganji_flume/en/README.md) |
| Change of a bed of fine sand | `f_fluvial` + [suspended load](geomorph.md#suspended-sediment-f_suspend) `f_suspend` | a transport formula for rivers `f_esform = 4` | [breach_mississippi](../../../examples/breach_mississippi/en/README.md) |
| Passage and deposition of mud (wash load) | `f_suspend` (give the settling velocity of the mud, `susp_wf`, and the concentration that flows in, `inflow_cs`) + [ledger of the fines](geomorph.md#ledger-of-fines-in-the-bed-f_bedfines) `f_bedfines` (counts the mud settled on the bed separately from the original sand and gravel) | `f_fluvial` if the sand and gravel of the bed move as well | [reservoir_sediment](../../../examples/reservoir_sediment/en/README.md) |
| Sedimentation and flushing of reservoirs | `f_fluvial` + `f_suspend` + `f_bedfines` | acceleration `morfac`, opening and closing of gates [`fn_bedmotion`](bedmotion.md) | [reservoir_sediment](../../../examples/reservoir_sediment/en/README.md)<br>[sediment_bypass](../../../examples/sediment_bypass/en/README.md) |
| The surface of the bed becomes coarse (armouring) | `f_fluvial` + [mixed grain sizes](geomorph.md#mixed-grain-sizes-f_bedmix) `f_bedmix` | — | [joganji_flume](../../../examples/joganji_flume/en/README.md)<br>[test/bedmix](../../../test/bedmix/en/README.md) |

<a id="select-banks"></a>

### Bars, meanders, banks and levees

The conditions under which bars form, the secondary flow in bends, the way banks collapse and the course of a levee
breach are explained in the [primer](river_banks.md).

| Phenomenon | Start with | Consider adding | Examples, verification cases |
|---|---|---|---|
| Bars and shifting channels, retreat of sand and gravel banks | `f_fluvial` + slope correction `fluv_slope` + collapse at the [angle of repose](river_banks.md#banks) (the steepest angle at which sand stays up) [`f_repose`](geomorph.md#bank-retreat-and-collapse) | in bends, `f_secflow` below | [meander](../../../examples/meander/en/README.md) |
| Retreat of cohesive banks | `f_fluvial` + [bank erosion](geomorph.md#bank-retreat-and-collapse) `f_berode` | `f_repose`; for banks that fall in blocks, [`f_rockfall`](geomorph.md#rockfall-and-talus-f_rockfall) (`rf_bank = 1`) | [meander](../../../examples/meander/en/README.md)<br>[test/berode](../../../test/berode/en/README.md) |
| Growth and cutoff of meanders | `f_fluvial` + `f_repose` + [secondary flow in bends](geomorph.md#cross-sectional-bed-shape-in-bends) `f_secflow` and `fluv_slope` (used as a pair) | [fixation of bars](geomorph.md#fixation-of-inner-bank-bars) `f_fixation`, `f_suspend` and `f_bedfines` | [meander](../../../examples/meander/en/README.md)<br>[meander_cutoff](../../../examples/meander_cutoff/en/README.md) |
| Failure of a levee (breach) and the flooding | [breach](channel.md#breach-list_channel_breach) `&list_channel_breach`, or [`fn_bedmotion`](bedmotion.md#5-application-c-breaching-a-resolved-levee), which lowers the ground of the levee | [destruction of houses](bldgdebris.md) `fn_bldgdebris` | [levee_breach](../../../examples/levee_breach/en/README.md) |
| Erosion and deposition around a levee breach | the row above + `f_fluvial` + `f_suspend` | the transport formula for rivers `f_esform = 4` | [breach_mississippi](../../../examples/breach_mississippi/en/README.md)<br>[breach_flume](../../../examples/breach_flume/en/README.md) |

<a id="select-debris"></a>

### Slope failures and debris flows

Why rain makes slopes fail, when a failure turns into a debris flow, and where it stops are explained in the
[primer](debris_flow.md).

| Phenomenon | Start with | Consider adding | Examples, verification cases |
|---|---|---|---|
| Finding slopes that are likely to fail in rain | [debris flow](geomorph.md#debris-flow--landslide-f_debris--fn_dbinit--f_slide) `f_debris` (`f_dbed = 0`) + judgement only, `f_slide = 2` + rain [`fn_precip`](forcing.md) + [groundwater](gwflow.md) `fn_gwflow`; `f_out_fs = 1` writes the factor of safety | — | [test/slide](../../../test/slide/en/README.md) |
| Failed soil becomes a debris flow and runs down | `f_debris` + place and depth of the failure [`fn_dbinit`](geomorph.md#how-to-trigger) | [resistance law](geomorph.md#resistance-and-erosion-deposition-laws) `f_dbres`, erosion and deposition law `f_dbed`, returning stopped sediment to the ground `f_dbstop`, failure by rain `f_slide = 1` | [debris_fan](../../../examples/debris_fan/en/README.md) |
| Landslide dams and their failure | `f_debris` + place and depth of the failure `fn_dbinit` (or failure by rain `f_slide = 1`) + `f_fluvial` | treatment of the water in the failed soil `f_dbwet` | [debris_dam](../../../examples/debris_dam/en/README.md) |
| Lahars, mudflows | `f_debris` (`f_dbres` 4 or 1) + rain `fn_precip` (or an inflow that contains sediment, `inflow_cs`) | infiltration of the rain `fn_gwflow`, `f_dbstop` | [ashfall_lahar](../../../examples/ashfall_lahar/en/README.md) |
| Snow avalanches, debris avalanches, pyroclastic flows | `f_debris` (`f_dbres` 4 or 5, `f_dbed = 0`) + place and depth of the failure `fn_dbinit` | taking up the snow or sediment of the track `f_dbed = 4`, `f_dbstop` | [snow_avalanche](../../../examples/snow_avalanche/en/README.md)<br>[test/volcano](../../../test/volcano/en/README.md) |
| Tsunamis caused by slope failures | a mass of soil that runs along the bottom of the water ([moving bed layer](geomorph.md#moving-bed-layer--landslide-tsunami-f_bedslide)) `f_bedslide` + place and depth of the failure `fn_bsinit` | a debris flow that enters the water from the land `f_debris` (write the water depth of the handover, `bs_hplunge`, too) | [landslide_tsunami](../../../examples/landslide_tsunami/en/README.md) |

<a id="select-coast"></a>

### Sediment on coasts and at river mouths

How waves carry sand, why the shoreline moves and what decides the shape of a delta are explained in the
[primer](coastal_sediment.md).

| Phenomenon | Start with | Consider adding | Examples, verification cases |
|---|---|---|---|
| Deltas, river-mouth bars | `f_fluvial` + sediment feed at the inlet `fluv_bcfeed` + `f_suspend` + `f_bedfines` | `fluv_slope`, `f_repose`, acceleration `morfac`, fixation `f_fixation` | [delta](../../../examples/delta/en/README.md) |
| Amounts of sand gained and lost by drift along a shore (the movement of the shoreline is converted from the amount of sand) | `f_fluvial` + [longshore drift](geomorph.md#wave-driven-longshore-transport-fn_wave) `fn_wave` | length over which the direction of the shore is read `wave_lsm`, treatment of river mouths `wave_vmax` | [delta](../../../examples/delta/en/README.md)<br>[test/wave_shore](../../../test/wave_shore/en/README.md) |
| Movement of sand where the waves break, erosion and recovery of beaches | [wave field](wavefield.md) `fn_wavefield` (with the currents driven by the waves, `wf_flow = 2`) + [`f_wfsed`](wavefield.md#action-on-sediment-f_wfsed) + `f_fluvial` + `f_suspend` | [transport in the swash zone](wavefield.md#swash-zone-transport-f_wfswash) `f_wfswash` | [test/wfsed](../../../test/wfsed/en/README.md)<br>[test/wfswash](../../../test/wfswash/en/README.md)<br>[delta](../../../examples/delta/en/README.md) |
| Sand and mud carried by tsunamis and storm surges | `f_fluvial` + `f_suspend` | entrainment formula `f_esform`, roughness of the sand grains `sed_rn`, [water quality](wq.md) `fn_wq` to carry mud | [tsunami_dune](../../../examples/tsunami_dune/en/README.md)<br>[tsunami_deposit](../../../examples/tsunami_deposit/en/README.md)<br>[tsunami_harbor](../../../examples/tsunami_harbor/en/README.md) |
| Trees of a coastal forest washed away by a tsunami | the row above + [drag of trees](vegetation.md) `fn_vegdrag1` + [loss of trees](vegloss.md) `fn_vegloss` | [driftwood](driftwood.md) `fn_driftwood` | [tsunami_treeloss](../../../examples/tsunami_treeloss/en/README.md) |

<a id="select-landscape"></a>

### Erosion of slopes and landforms over long times

Erosion by rain, why hills become round and how a river cuts into rock are explained in the [primer](landscape.md).

| Phenomenon | Start with | Consider adding | Examples, verification cases |
|---|---|---|---|
| Erosion and turbid runoff of bare land and fields with water running over them | [hillslope erosion](geomorph.md#hillslope-erosion-f_wash) `f_wash` + `f_suspend` + rain [`fn_precip`](forcing.md) | infiltration of the rain [`fn_gwflow`](gwflow.md) | [test/wash](../../../test/wash/en/README.md)<br>[badland_storm](../../../examples/badland_storm/en/README.md) |
| Valleys cut into a cliff without visible flow of water | [dry-slope erosion](geomorph.md#dry-slope-erosion-f_splash) `f_splash` (write `spl_cb`, which makes valleys grow, too) + rain `fn_precip` + `fn_gwflow` to let the rain soak in | `spl_lc`, which sets the spacing of the valleys, `f_creep` | [badland](../../../examples/badland/en/README.md)<br>[badland_round](../../../examples/badland_round/en/README.md) |
| Ridges and hills become round | [creep](geomorph.md#hillslope-creep-f_creep) `f_creep` | weathering `f_wthr` | [test/creep](../../../test/creep/en/README.md)<br>[badland_round](../../../examples/badland_round/en/README.md) |
| Incision of a river bed of rock | `f_fluvial` + [bedrock incision](geomorph.md#bedrock-incision-by-flowing-water-f_rockinc) `f_rockinc` | what debris flows cut is found in a separate computation (`f_debris` + `rock_kdb` of `f_rockinc`) | [bedrock_cover](../../../examples/bedrock_cover/en/README.md)<br>[debris_bedrock](../../../examples/debris_bedrock/en/README.md) |
| Growth of mountains and valleys | `f_fluvial` + `f_rockinc` + [uplift](geomorph.md#long-term-landform-evolution-f_wthr--f_uplift) `f_uplift` + `morfac` | `f_creep`, `f_wthr` | [mountain_valley](../../../examples/mountain_valley/en/README.md) |
| Rockfall from cliffs and their retreat | [rockfall and talus](geomorph.md#rockfall-and-talus-f_rockfall) `f_rockfall` | `f_splash`, `f_creep` | [mesa](../../../examples/mesa/en/README.md) |
| Limestone landforms | [dissolution](geomorph.md#limestone-dissolution-f_dissol) `f_dissol` + rain `fn_precip` + groundwater `fn_gwflow` (without it, `dissol_src = 2`) | `f_rockfall`, `f_uplift` | [karst](../../../examples/karst/en/README.md)<br>[tower_karst](../../../examples/tower_karst/en/README.md)<br>[stone_forest](../../../examples/stone_forest/en/README.md) |
| Valleys carved by glaciers | [glacier](glacier.md) `fn_glacier` (sliding `f_glslide = 1`, erosion `f_glero = 1`) + precipitation `fn_precip` + air temperature [`fn_meteo`](forcing.md#meteorological-forcing-field-list_meteo) + snow [`fn_snow`](forcing.md#snowpack-and-snowmelt-list_snow) | — | [glacier_valley](../../../examples/glacier_valley/en/README.md) |

Guide values for the coefficients and the grain sizes are in [Recommended values by
pattern](geomorph.md#recommended-values-by-pattern) of the chapter. Combinations across chapters, and phenomena not
listed here, can be looked up in the [use-case collection](usecases.md).

<a id="combine"></a>

## 5. Preparing the input and combining features

### Input that a sediment computation needs in addition

Besides the input of the flow computation, four things have to be decided.

| What to decide | Setting | If it is omitted |
|---|---|---|
| Grain size | `fluv_d50` for bed load; `susp_d50` for suspended load, or for mud the settling velocity `susp_wf` | gravel of 1 cm for bed load, sand of 0.2 mm for suspended load. Always replace them with the values of the place in question |
| Thickness of the erodible soil (**soil depth**), the limit of how deep the ground can be eroded | `sd0` (uniform), or `f_sdtype = 1` with `fn_sd` (distribution). Where a distribution is 0 nothing can be eroded, as on rock or a revetment | the run stops at the start |
| Sediment entering from upstream | [sediment feed](geomorph.md#transport-formula-and-bed-update) `fluv_bcfeed`, [sediment of the inflow](boundary.md#segment-inflow-list_bound_inflow) `inflow_qb` and `inflow_cs` | water without sediment enters, and the bed at the inlet is scoured and falls |
| Length of time | end of the computation `tt`, and the acceleration [`morfac`](geomorph.md#run-control-common-to-all-processes) | no acceleration (`morfac = 1`) |

<a id="required"></a>

### Values you must write when you add a feature

The following features stop at the start of the run unless these values are written. The values depend on the place or
the material, so there is no stand-in for them.

| Feature | Values you must write | Meaning |
|---|---|---|
| Ledger of the fines `f_bedfines` | `fines_la` | thickness of the layer in which mud mixes with the grains of the bed (m); a few cm to 0.1 m |
| Mixed grain sizes `f_bedmix` | `bmix_d`, and `bmix_frac0` (or `fn_bmix`) | 2 to 8 grain sizes (m) from fine to coarse, and the share of each (adding up to 1) |
| Bank erosion `f_berode` | `berode_kb` | coefficient of the speed at which the flow erodes the bank (m/s); fit it to the retreat observed in the past |
| Fixation `f_fixation` | `fix_tfix`, `fix_ctau` | time after drying until the ground is fixed (hours), and how much harder it becomes to move |
| Rockfall `f_rockfall` | `rf_hc` | height at which a cliff or a bank starts to fall in blocks (m) |
| Bedrock incision `f_rockinc` | `rock_hstar`, and `rock_beta` or `rock_kp` with `rock_tauc` | thickness of gravel that hides the rock (m), and the strength of abrasion by gravel or of plucking by the flow |
| Moving bed layer `f_bedslide` | `fn_bsinit` (or `bs_hplunge`) | distribution of the place and depth of the failure (or the water depth at which it takes over from a debris flow) |
| Longshore drift `fn_wave` | `wave_h0`, `wave_t` (or the time series `wave_val`) | height (m) and period (s) of the waves offshore |
| Transport in the swash zone `f_wfswash` | `wfswash_tanbe` | slope of the beach face in equilibrium |
| Loss of trees `fn_vegloss` | `vl_mcrit` or `vl_droot` | the strength that fells a tree, or the depth of the roots |

The other coefficients run with their defaults if you do not write them, and the values used are shown with
`(default)`. A default is a starting point. Always replace the values that depend on the place, such as the grain
size.

### Features that go together and features that do not

Features can be superposed, but there are some rules. If one is broken, the run stops at the start and shows the
reason.

| Rule | Reason |
|---|---|
| Suspended load `f_suspend` and debris flow `f_debris` cannot be used together | both keep the amount of sediment in the water in the same variable |
| Hillslope erosion `f_wash` and the ledger of the fines `f_bedfines` need `f_suspend` | both work on top of the computation of the sediment suspended in the water |
| `f_berode`, `f_fixation`, `f_bedmix` and `fn_wave` need `f_fluvial` | they are built on the computation of bed load |
| The judgement of slope failure `f_slide` and the failure depth `fn_dbinit` need `f_debris` | the failed soil is handed to the computation of debris flow |
| `f_wfsed` of the wave field and longshore drift `fn_wave` cannot be used together | the same movement of sand would be counted twice |
| For debris flow `f_debris` and the moving bed layer `f_bedslide`, set `morfac = 1` | they are fast phenomena and are solved in real time |

There is also a rule for representing the sea. If the sea is made of ordinary cells, with the elevation of the sea
floor given and filled with water from the start, both sand and mud settle on the sea floor. If the sea is represented
by the sea mask `fn_sw`, the sea floor does not change. Deltas and tsunami deposits are computed in the first way
([Representing the sea and where sediment
goes](geomorph.md#representing-the-sea-and-where-sediment-goes-common-to-all-processes)).

### Start with one feature and add one at a time

If several features are switched on at once and the result looks wrong, there is no telling which of them is the
cause. Proceed in this order.

1. **Compute the flow alone.** Check that water levels and velocities agree with measurements or with hand
   calculations. In a sufficiently strong flow, the bed load is proportional to the cube of the velocity
   ([primer](river_sediment.md)), so an error of 10 % in the velocity changes the sand carried by 30 %.
2. **Add the one feature that plays the leading part.** Give the four items of the table above the values of the place
   in question. The other coefficients can stay at their defaults.
3. **Check the sediment budget.** Add up the change of the ground elevation, `Z0001… − Z0000`, and compare it with the
   amounts that came in and went out ([equation of the budget](geomorph.md#output-and-monitoring)). Read the warnings
   printed at the end, too.
4. **Change the coefficients and look at the range.** Run the computation with the grain size and the coefficients
   likely to matter set to both ends of their plausible range.
5. **Add one feature and compare with the run before.** If the difference is small, the computation is easier to
   explain and faster without it.
6. **Change the grid and compare.** Halve the grid spacing (the length of the side of a cell) and check that the
   quantities you want to read do not change.

Show the ranges found in 4 and 6 together with the result. If only one computation is shown, a plausible picture looks
more certain than it is.

<a id="limits"></a>

## 6. What cannot be computed, and how far to trust the result

### Phenomena that cannot be computed

ENCflow does not compute the following phenomena. Where there is something close that can be done, it is given on the
right.

| Phenomenon | What can be done now |
|---|---|
| When, where and how wide a levee breaks | give the time and the width, and compute the flooding and the erosion around the breach afterwards; run several computations with different widths ([limits of breaches](channel.md#limits-of-breaches)) |
| [Local scour](usecases.md#uc-local-scour) around bridge piers and structures | only scour and deposition that are wide in plan |
| Failure of a levee by the water inside it ([piping, sliding](usecases.md#uc-piping)) | give the time and the shape of the breach and compute what follows |
| Turbid water plunging to the bottom of a lake ([density current](usecases.md#uc-density-current)) | transport with the depth-averaged concentration |
| Clay particles sticking together (flocculation) and mud being compacted (consolidation) | give the settling velocity of the aggregates in `susp_wf` |
| The path of single [falling rocks](usecases.md#uc-rockfall-trajectory) that bounce and roll | the shape in which the fallen rock piles up below the cliff (talus) |
| Soil moved by [wind](usecases.md#uc-aeolian), [sea cliffs cut by waves](usecases.md#uc-sea-cliff), and soil movement by [freezing and thawing](usecases.md#uc-periglacial) | — |

### How far to trust the result

Sediment computations are far more uncertain than flow computations, for two reasons.

- **Sediment transport formulas are empirical formulas fitted to experiments and observations.** A study that compared
  12 bed load formulas with many measurements found none that performed well throughout.[^gomez89]
- **Errors pile up.** The error of the velocity becomes an error of the transport, then an error of the ground, and
  that changes the flow again.

In the examples where computations with ENCflow were compared with measurements, too, some things agree and others do
not.

| Compared with | What agreed | What did not agree |
|---|---|---|
| Scour where a levee of a large river broke ([breach_mississippi](../../../examples/breach_mississippi/en/README.md)) | the volume of soil eroded is 0.96 times the surveyed one | the channel deeper than 5 m is half as wide and two thirds as long as in the survey |
| Model of a river ([joganji_flume](../../../examples/joganji_flume/en/README.md)) | the area over which the bed changed, and the amount of soil eroded | the places where it changed (correlation coefficient 0.1 to 0.2) |
| Flume experiment of a fan built by debris flows ([debris_fan_flume](../../../examples/debris_fan_flume/en/README.md)) | the length of the fan and the sediment concentration of the flow | the width, and the thickness at the head of the fan, are too large |
| Large flume experiment of a dune eroded by a tsunami ([tsunami_dune](../../../examples/tsunami_dune/en/README.md)) | the total amount of sand carried inland (0.6 to 1.1 times the measured one with `f_esform = 2`) | the concentration of the suspended sand (40 % of the measured one or less) and the place where it settles. With another formula (`f_esform = 3`) the concentration agrees, but in most of the experiments 1.5 to 2.6 times too much sand is carried |

Comparisons of this kind are listed by field in the [verification and validation
list](../validation.md#7-sediment-and-landform-change). The landform change of real slopes, and records of real debris
flows and avalanches, have not been compared yet.

As our own guide, sediment computations are good for **orders of magnitude, the direction of a change, and comparing
conditions (with and without countermeasures)**. They are not good for **predicting the depth at one particular
point**.

<a id="start"></a>

## 7. In which order to read, and what to run first

### What each document is for

| Document | What it contains | When to read it |
|---|---|---|
| Primers: [river sediment](river_sediment.md), [bars and banks](river_banks.md), [slope failures and debris flows](debris_flow.md), [coasts and river mouths](coastal_sediment.md), [slopes and long times](landscape.md) | how the phenomena work, how they are computed, how to choose the features | before you compute the phenomenon for the first time |
| Chapters: [sediment and landform change](geomorph.md), [nearshore wave field](wavefield.md) | how to write the settings, parameter tables, output, limits | when you write the input file |
| Explanations: [sediment transport, hillslope and long-term processes](sediment.md), [debris flow, slope failure and moving bed layer](massflow.md), [nearshore wave field](wavefield_models.md) | equations, basis of the defaults, references | when you choose equations or coefficients, or explain the result to others |
| [Applications](geomorph_applications.md) | how to set up tsunami deposits, deltas, volcanic flows, sabo facilities and others | when you set up a similar phenomenon |
| [Examples](../../../examples/README.en.md), [verification cases](../../../test/README.en.md) | input that runs as it is, results, and comparisons with measurements or theory | when you start by copying something close |

The five primers can be read in any order. If in doubt, start with [River sediment and bed change](river_sediment.md):
its ideas of the threshold of motion, the capacity and the difference between in and out appear in the other four as
well.

### Examples to run first

They are listed from the shortest run to the longest. The parameter files of all of them are ready to use. For the
examples, first run `make`, which writes the terrain and the other input (Python is needed).

| Example | What to look at | Approximate run time |
|---|---|---|
| [test/fluvial](../../../test/fluvial/en/README.md) | a mound of water collapses, scours the sand of the bed and drops it all around | 10 seconds (1 thread) |
| [test/slide](../../../test/slide/en/README.md) | the judgement whether a slope with rising groundwater fails | 13 seconds (1 thread) |
| [badland](../../../examples/badland/en/README.md) | valleys are cut into a cliff and their spacing becomes regular | 1 to 1.5 minutes |
| [breach_flume](../../../examples/breach_flume/en/README.md) | water spills out of a gap in a levee and scours the sandy bed | 1 to 2 minutes (1 thread) |
| [debris_fan](../../../examples/debris_fan/en/README.md) | failed soil runs down a valley and is deposited in a residential area on the fan | 2 minutes (4 threads) |
| [meander](../../../examples/meander/en/README.md) | a river increases its bends; the outer bank retreats and sand settles at the inner bank | 40 minutes for the base case (1 thread) |
| [reservoir_sediment](../../../examples/reservoir_sediment/en/README.md) | 20 years of sand and mud settle in a reservoir | 45 minutes (1 thread) |
| [delta](../../../examples/delta/en/README.md) | sand settles at a river mouth, and the flow branches and builds a delta | 1 hour (4 threads) |

If you are new to ENCflow itself, run a flow computation in the [tutorial](../tutorial.md) first.

<a id="words"></a>

## Addendum: similar words sorted out

### A.1 Names of grain sizes

| Name | Japanese engineering classification [^jgs] (mm) | Classification common in Europe and North America [^wentworth22] (mm) |
|---|---|---|
| Clay | below 0.005 | below 0.0039 (1/256) |
| Silt | 0.005–0.075 | 0.0039–0.0625 (1/16) |
| Sand | 0.075–2 | 0.0625–2 |
| Gravel | 2–75 | 2–64 (2–4 is granule, 4–64 is pebble) |
| Stones (cobble, boulder) | above 75 | 64–256 is cobble, above 256 is boulder |

"Mud" on this page stands for clay and silt together.

### A.2 How sediment is carried

| Term | Meaning |
|---|---|
| Sediment transport | all the sediment carried by a flow, including bed load, suspended load and wash load |
| Bed load | sediment that rolls, slides and hops without leaving the bed |
| Suspended load | sediment held up by the eddies and carried in the water while it is exchanged with the bed |
| Wash load | transport of fine grains that are hardly found in the bed. How much passes is set by the amount that arrives from upstream rather than by the strength of the flow [^einstein50] |
| Drift | sand carried by waves and currents on a coast. Along the shore it is longshore drift, at right angles to the shore cross-shore transport |
| Sediment feed | supplying sediment at the upstream end in a computation or an experiment |

In field observation, "suspended load" can mean all the sediment floating in the water, including the wash load. When
you use values from the literature, check which of the two is meant.

### A.3 Eroding and settling

| Term | Meaning |
|---|---|
| Erosion | removal of the ground in general |
| Scour | flowing water digging a small area deeply |
| Incision | a river cutting into the rock of its bed and deepening the valley |
| Bed-level change | change of the height of the river bed by the sediment coming in and going out: a rise is aggradation (deposition), a fall is degradation (erosion) |
| Scour hole | a deep, pond-like hollow dug by the flood water around a gap in a levee (Japanese: *ochibori*, *oppori*) |
| Reservoir sedimentation | settling of sediment in a reservoir |
| Talus | a slope of rock that fell from a cliff and piled up below it |

### A.4 Failing and flowing

The distinction between hillside collapses, landslides and debris flows follows the explanation of the Japanese
Ministry of Land, Infrastructure, Transport and Tourism.[^mlit06]

| Term | Meaning |
|---|---|
| Hillside collapse (*gake-kuzure*) | a slope weakened by infiltrated water falls down suddenly. "Slope failure" on this page includes the same phenomenon on mountain slopes |
| Landslide (*jisuberi*) | part or all of a slope moves slowly downward under groundwater and gravity. Fast and large ones, such as those that fall into water and cause a tsunami, are sometimes called landslides too |
| Debris flow (*dosekiryū*) | the sediment of a mountain or a valley floor is swept downstream at once by long or heavy rain |
| Mudflow | a debris flow of fine grains |
| Lahar (volcanic mudflow) | volcanic ash and rock flowing mixed with water |
| Debris avalanche | sediment of a large collapse of a mountain that flows far without containing much water |
| Landslide dam (natural dam) | failed soil that has blocked a river |

## References

[^rubey33]: Rubey, W. W. (1933): Settling velocities of gravel, sand, and silt particles. *American Journal of Science*, 25(148), 325–338. (the original was not checked; the formula has the same form as in [Sediment transport, hillslope and long-term processes](sediment.md#4-suspended-sediment-f_suspend), with a kinematic viscosity of water of 1.0 × 10⁻⁶ m²/s and a submerged specific gravity of the grains of 1.65)
[^nilim16]: National Institute for Land and Infrastructure Management, Ministry of Land, Infrastructure, Transport and Tourism, Japan (2016): Manual of technical standard for establishing sabo master plan for debris flow and driftwood, with commentary (in Japanese). *Technical Note of NILIM*, No. 904. <https://www.nilim.go.jp/lab/bcg/siryou/tnn/tnn0904pdf/ks0904.pdf> (the concentration of a flowing debris flow is between 0.30 and 0.9 C*; C* is the volume concentration of the sediment deposited on the bed, about 0.6)
[^mpm48]: Meyer-Peter, E. and Müller, R. (1948): Formulas for bed-load transport. *Proc. 2nd Meeting IAHSR*, Stockholm, 39–64. (the original was not checked; the formula was used in the form $`8(\tau_* - 0.047)^{1.5}`$)
[^ww84]: Williams, G. P. and Wolman, M. G. (1984): Downstream effects of dams on alluvial rivers. *U.S. Geological Survey Professional Paper*, 1286. doi:10.3133/pp1286. (287 cross-sections downstream of 21 dams in the USA. The bed fell by 0 to about 7.5 m, mostly in the first 10 to 20 years; from the abstract. The range in the figure was derived from 7.5 m in 10 years and 1 m in 20 years)
[^montgomery07]: Montgomery, D. R. (2007): Soil erosion and agricultural sustainability. *Proceedings of the National Academy of Sciences*, 104(33), 13268–13272. doi:10.1073/pnas.0611508104. (Table 1: for fields under conventional ploughing, the median of 448 measurements of erosion is 1.5 mm/year and the mean 3.9 mm/year)
[^portenga11]: Portenga, E. W. and Bierman, P. R. (2011): Understanding Earth's eroding surface with ¹⁰Be. *GSA Today*, 21(8), 4–10. doi:10.1130/G111A.1. (mean erosion of drainage basins: median 54, mean 218 m per million years; exposed rock: median 5.4, mean 12 m per million years)
[^roelvink06]: Roelvink, J. A. (2006): Coastal morphodynamic evolution techniques. *Coastal Engineering*, 53(2–3), 277–287. doi:10.1016/j.coastaleng.2005.10.015. (the method of the acceleration factor; from the abstract)
[^gomez89]: Gomez, B. and Church, M. (1989): An assessment of bed load sediment transport formulae for gravel bed rivers. *Water Resources Research*, 25(6), 1161–1186. doi:10.1029/WR025i006p01161. (the text was not checked; the conclusion of the comparison of 12 formulas is as cited by Barry et al., 2004)
[^einstein50]: Einstein, H. A. (1950): The bed-load function for sediment transportation in open channel flows. *U.S. Department of Agriculture Technical Bulletin*, 1026. <https://ageconsearch.umn.edu/record/156389> (defines the wash load as the transport of grains finer than those of the bed, and states that its amount cannot be related to the flow)
[^jgs]: General Building Research Corporation of Japan: Plain testing series, Soil 06: engineering classification of geomaterials (in Japanese). <https://www.gbrc.or.jp/assets/test_series/documents/so_06.pdf> (the grain size classes of Fig. 1)
[^wentworth22]: Wentworth, C. K. (1922): A scale of grade and class terms for clastic sediments. *The Journal of Geology*, 30(5), 377–392. <https://zenodo.org/record/1431467> (the class limits of Table I)
[^mlit06]: Study group on information on precursors for warning and evacuation in sediment disasters (2006): On the use of information on precursors for warning and evacuation in sediment disasters (in Japanese). Ministry of Land, Infrastructure, Transport and Tourism, Japan. <https://www.mlit.go.jp/common/001021004.pdf> (explanation of debris flows, hillside collapses and landslides)
