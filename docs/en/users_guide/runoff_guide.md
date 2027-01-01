# How rain becomes runoff, and how models represent it (primer)

> English mirror of docs/users_guide/runoff_guide.md. The Japanese file is the master copy.

[Back to the rainfall-runoff chapter](runoff.md) | [Back to the user's guide index](../users_guide.md) | [Primer on shallow water flow](shallow_water.md) | [Primer on hillslope erosion and long-term landforms](landscape.md)

**"By which paths, and in how much time, does the rain that has fallen become the water of a river? How much of that
do models represent?" We sort this out by following the paths of the rain.**

This page is a primer for people who want to compute the discharge of a river from rain. The same 60 mm of rain can
make a river rise several times more on one kind of land than on another. In a forest stream, much of the water that
swells the stream after heavy rain is not the rain of that day but water that was already in the soil. And a
computation whose discharge matches perfectly may have sent the water along paths that have nothing to do with the
real ones. The page explains, in order, what words such as "Hortonian", "saturated area", "baseflow", "runoff
coefficient", "lumped", "distributed" and "physically based model" refer to. At the end we look at how ENCflow
computes runoff.

The flow of water over the ground and in rivers is explained in the [primer on shallow water flow](shallow_water.md),
and how rain and flow wear away the soil of slopes in the [primer on hillslope erosion](landscape.md). How to combine
the settings is in the [rainfall-runoff chapter](runoff.md), and how to write each of them in chapters such as
[Rainfall and weather](forcing.md) and [Groundwater](gwflow.md).

If you are in a hurry, [the figure of section 2](#paths), [the two views of section 3](#twoviews), [the table of
section 4](#places), [section 7](#physical) and [section 10](#encflow) are enough. Terms are explained where they first
appear. If you skip ahead and meet a word you do not know, look in the [addendum](#words).

**Contents**

1. [Where the rain goes](#1-where-the-rain-goes)
2. [Five paths from rain to river](#2-five-paths-from-rain-to-river)
3. [A fast flood is not necessarily fast water](#3-a-fast-flood-is-not-necessarily-fast-water)
4. [The main path differs from place to place](#4-the-main-path-differs-from-place-to-place)
5. [Estimates by hand](#5-estimates-by-hand)
6. [Models differ in how they divide the land and how they choose the equations](#6-models-differ-in-how-they-divide-the-land-and-how-they-choose-the-equations)
7. [How physical is a "physically based" model?](#7-how-physical-is-a-physically-based-model)
8. [Fitting and checking](#8-fitting-and-checking)
9. [What is difficult on a computer](#9-what-is-difficult-on-a-computer)
10. [ENCflow combines a part for each path](#10-encflow-combines-a-part-for-each-path)
11. [Limits of this kind of computation](#11-limits-of-this-kind-of-computation)
12. [Summary](#12-summary)
- [Addendum: similar words sorted out](#addendum-similar-words-sorted-out)

<a id="fate"></a>

## 1. Where the rain goes

The area from which rain gathers into a river is called the **catchment** of that river. **Runoff** is rain leaving the
catchment as river water, and the rise of a river caused by rain is called a **flood** or storm runoff, however small.
The rain does not all reach the river at once.

| Where it goes | What happens | Until it reaches the river |
|---|---|---|
| Leaves, branches, litter | Water collects, and most of it evaporates from there (**interception**) | It does not |
| Soil | It soaks into the soil (**infiltration**). Part is taken up by roots and returns to the air; the rest moves down the slope or into the rock below the soil | Hours to months |
| The rock below the soil (**bedrock**) | It moves slowly through cracks and pores | The slowest |
| Ground surface | Rain that could not soak in runs down the slope | Tens of minutes to hours |
| Rivers and lakes | It falls on them directly and becomes river water | At once |

In the long run a lot of water also returns to the air. On average in Japan, 1,733 mm of rain and snow fall in a year,
and 609 mm of it (about one third) return to the air by evaporation and by transpiration from leaves. The two together
are called **evapotranspiration**. The rest becomes the water of rivers and of the ground[^mizu].

Unless water crosses the boundary of the catchment underground or is led in or out by canals, the following balance of
water (the **water balance**) always holds, in any catchment.

> rain that fell = water that left by the river + evapotranspiration + increase of the water stored in the catchment

During a heavy rain of a day or two, evapotranspiration is small. Water that did not leave by the river is stored
somewhere in the catchment. What models call a "loss" has not disappeared either; it is water that did not reach the
river during that storm.

### Reading how a river rises

A line that shows the discharge of a river (the amount of water that flows by in a second) against time is called a
**hydrograph**. The results of rainfall computations are almost always told by the shape of this line.

![How to read a hydrograph, and converting rain to discharge](../../figs/runoff_hydrograph_en.svg)

| Word | Meaning |
|---|---|
| peak discharge | The discharge at its highest. It decides the size of levees and bridges |
| lag time | The time from the rain to the rise of the river. It is measured in several ways, for example from the centre of the rain to the peak |
| recession | The decrease of the discharge after the peak. The more water a catchment stores, the slower it is |
| baseflow | The part that also flows on days without rain. It comes out of the soil and the bedrock |
| direct runoff | The part added by the rain. Where to draw the line to the baseflow is a convention, and there are several[^mlit] |

Dividing the discharge by the area of the catchment gives mm/h, the same unit as rain. Since it can then be read
beside the rain intensity, the figures of this page use this unit.

This page uses the following catchment as its example to the end.

> **The example catchment**: a catchment of 35 km² cut out of the mountains of Chichibu, Saitama Prefecture, Japan.
> The slopes are steep (median slope 37°), the median distance to a river is 360 m, and the main stream is 9 km long.
> The thickness of the soil above the bedrock (the **soil depth**) is taken to be 0.5 m. On this catchment falls either
> 10 mm/h ("rather heavy rain") for 12 hours or 30 mm/h ("intense rain") for 2 hours. The Japan Meteorological Agency
> describes the latter as rain "as if a bucket had been turned over"[^jmarain]. The values of the soil were chosen for
> the explanation. This is not a reproduction of a real flood.

> **By hand.** When 1 mm/h of rain falls on 1 km², 0.278 m³ of water fall in a second. For the example catchment and
> 10 mm/h this is 0.278 × 35 × 10 = 97 m³/s, and for 30 mm/h about 290 m³/s. This is the discharge if all the rain ran
> off at once; real peaks are usually smaller.

<a id="paths"></a>

## 2. Five paths from rain to river

The paths by which rain reaches a river fall into five groups. Which of them is the main one decides how the river
rises.

![Section with the five paths from rain to river, and the time needed to travel 100 m](../../figs/runoff_paths_en.svg)

| Path | Where it tends to occur | How the river rises |
|---|---|---|
| ① Falls straight into the river | Surfaces of rivers and lakes | At once. The surfaces are small, so the amount is small |
| ② Rain that cannot soak in flows over the ground | Pavement, trodden soil, land with few plants | Fast and high |
| ③ Flows over soil filled with water (**saturated** soil) | Valley floors, feet of slopes | Fast. The longer it rains, the larger the area it comes from |
| ④ Moves down through the soil and takes **preferential pathways** (root holes, cracks in the bedrock) | Forested slopes | Sometimes within hours, sometimes over many days ([section 3](#oldwater)) |
| ⑤ Moves through the bedrock | Mountains of rock with many cracks and pores | Low and long |

### Two reasons why water flows over the ground

**② occurs when the rain is too intense.** The highest rain intensity that a soil can take in is called its
**infiltration capacity**. When the rain is more intense, the excess stays on the ground and flows. It is called
**Hortonian** overland flow, after the person who explained floods in this way in 1933[^horton33].

The infiltration capacity changes a great deal with how the land is used. This is an example measured at 108 places in
the mountains of Hokkaido, Japan[^abe].

| Land | Infiltration capacity |
|---|---|
| Natural forest | 412–422 mm/h |
| Planted forest of larch or Sakhalin fir | 307–310 mm/h |
| After the trees were cut | 103 mm/h |
| Tracks used by machines | 29 mm/h |

The Japan Meteorological Agency uses its strongest term, "violent rain", for 80 mm/h or more[^jmarain]. The soil of a
forest takes in even heavier rain. On well-kept forest slopes ② is rare. On the machine tracks water starts to flow in
an intense rain of 30 mm/h. Note that these values were measured with water standing in cylinders driven into the
ground. The method is suited to comparing kinds of land, and its values can differ from the limit under falling rain.

**③ occurs when the soil is already saturated.** Saturation means that all the gaps between the soil grains are filled
with water. On valley floors and at the feet of slopes, water gathers from the slopes above, and the soil there is
saturated first. Even light rain cannot soak into saturated soil. Water that came down inside the slope also comes back
to the surface here (**return flow**, not to be confused with the return flow of waves on a beach). The two together are
called **saturation overland flow**[^db70].

② is decided by the intensity of the rain. ③ is decided by the amount of rain and by the place. The places where this
flow occurs are also where soil is eroded ([section 2 of the primer on hillslope erosion](landscape.md#rain)).

### Water in the soil first moves straight down

Rain that has soaked into the soil first moves straight down, because gravity pulls straight down. This movement is
called **vertical infiltration**. The water starts to move sideways only after it has reached something that hardly lets
water through, such as the bedrock, and has collected there. The sideways movement, down along the slope, is called
**lateral flow**.

Lateral flow has slow paths and fast paths.

- **The gaps between soil grains are a very slow path.** Even in forest soil that conducts water well (**hydraulic
  conductivity** 200 mm/h) and on a steep slope (0.5, that is, 50 m down over 100 m, about 27°), water moves 0.2 m in an
  hour (an estimate). It takes 3 weeks to travel 100 m. The hydraulic conductivity expresses how easily water passes
  through the soil; the larger it is, the more easily it passes ([Addendum A.2](#words)).
- **Preferential pathways are faster by orders of magnitude.** Forest soil has many wide holes, left by rotten roots or
  made by animals[^bg82]. The bedrock has cracks too. In a test on a forested slope in Austria, in which water with a
  tracer was released, it moved down the slope at 7–36 m per hour[^wien09]. On a steep slope in Oregon, USA, a tracer put
  into the bedrock passed through the cracks and reached the outlet at the foot of the slope at about 4 m per
  hour[^and97].

### On days without rain, a river is made of water from soil and bedrock

A river does not dry up during many days without rain because the water stored in the soil and the bedrock comes out
little by little. The more water a mountain can store in its bedrock, the less its river falls in a drought
([section 4](#places)).

Snow is **rain that comes later**. Water that fell in winter stays on the ground for months and comes out all together
in spring.

### When the path changes, the time changes by orders of magnitude

| Movement of water | Approximate speed | Time for 100 m | Source of the value |
|---|---|---|---|
| Mountain stream | 1–3 m/s | 30 s – 2 min | Assumed as a usual speed of mountain streams |
| Thin flow over the ground (4–9 mm deep at the foot of the slope) | 0.04–0.1 m/s | 15–45 min | Estimate |
| Preferential pathways in soil and bedrock | 4–36 m/h | 3 hours – 1 day | The two tests above |
| Gaps between soil grains | 0.02–0.2 m/h | 3 weeks – 7 months | Estimate |

*Conditions of the estimates. For the thin flow, the time until the water of rain that fell at the top of a 100 m
slope arrives at its foot: on a forest floor (roughness 0.3, slope 0.5) 44 minutes for 10 mm/h and 28 minutes for 30
mm/h, on pavement (roughness 0.02, slope 0.02) 15 minutes for 30 mm/h. The **roughness** expresses how rough the ground
is; the larger it is, the slower the water. For the gaps between grains, a hydraulic conductivity of 20–200 mm/h, a
slope of 0.5 and a **porosity** (fraction of the volume of the soil that is gaps) of 0.5.*

For the same 100 m, one path takes less than a minute and another half a year. Which path the rain takes, and how much
of it, decides how the river rises.

<a id="oldwater"></a>

## 3. A fast flood is not necessarily fast water

If water in the soil is that slow, a forest stream should hardly rise when it rains. In reality it rises within hours.

### Much of the added water was already in the catchment

Rainwater and water that was already in the soil and the bedrock differ slightly in the share of heavy hydrogen and heavy
oxygen they contain. With this as a marker, the origin of the water in a river can be separated. Many observations
since the 1970s have shown the same thing. In catchments with much rain and little human influence, in most cases
**the greater part of the water added to a river by heavy rain was not the rain of that day but water that was already
in the catchment**, even at the peak[^km13].

It is not always so. In urban rivers there are several cases in which 60 % or more of the water at the peak was rain
of that day. In mountains with thin soil and no trees there are cases in which almost all of it was[^km13].

### Pushed water comes out first

![A hose full of water, and a slope of moist soil. Water from before the rain, and the amount of rain](../../figs/runoff_oldwater_en.svg)

When you open the tap of a hose full of water, water comes out of the other end at once. What comes out is not the
water that has just left the tap but the water that was in the hose. Something similar happens in moist soil. When
rain soaks in from above, the water in the soil is pushed downward in turn, and what leaves the base of the soil is
water that was there before.

There is also a lot of that older water. If 30 % of a soil 1 m deep is water, it holds 300 mm of water (an estimate).
An intense rain of 30 mm/h for 2 hours brings only 60 mm.

There are, then, two speeds: the **speed of the response**, with which the change "it has rained" travels, and the
**speed of the water**, with which the water itself moves.

> **The example soil column**: a piece of soil cut out from top to bottom in the shape of a column is called a **soil
> column**. Rain of 10 mm/h was put on a moist soil column with the values of a forest soil in Okayama Prefecture, Japan
> (a trial computation;
> [example source_area](../../../examples/source_area/en/README.md#vertical-route-inside-a-wet-soil-layer)). At a
> depth of 0.5 m the water leaving downward started to increase after 3 hours. The rainwater itself, even if the rain
> went on, would arrive there after 17 hours if all the water in the soil is pushed along, and after 6 hours if the
> water held tightly by the grains does not move. The response was 2 to 6 times as fast as the water.

The discharge of a river tells only the speed of the response. It does not tell the speed of the water.

<a id="twoviews"></a>

### What sets the delay: lateral flow or vertical infiltration?

On a forested slope, where does the delay between the rain and the rise of the river arise? There are two views. One is
that it arises while water moves down along the slope inside the soil (**lateral flow**), the other that it arises while
water sinks straight down (**vertical infiltration**). This page calls them the **lateral-flow view** and the
**vertical-infiltration view**.

![Two views of where the delay arises: lateral flow and vertical infiltration](../../figs/runoff_twoviews_en.svg)

| | Lateral flow decides | Vertical infiltration decides |
|---|---|---|
| Where the delay arises | While water moves down along the slope inside the soil layer | While water sinks straight down through the soil layer |
| Movement down the slope | Through the soil layer. It takes time | Through preferential pathways at the boundary of soil and bedrock or in cracks of the bedrock. It drains at once, with hardly any delay |
| What matters | Length and slope of the hillside, lateral hydraulic conductivity | Soil depth, **water retention and conductivity** of the soil (how it holds water, and how easily it lets water through at each wetness) |
| Water from before the rain | Water that had collected at the foot of the slope comes out | Water in the soil is pushed and leaves the base of the soil |

Most models have been built on the lateral-flow view. The vertical-infiltration view has taken shape from observations on
steep forested slopes in Oregon, USA, and in Japan. The hydrologist Makoto Tani made a model of it[^tani23]. Soil whose
gaps hold both water and air is called **unsaturated**. Because this unsaturated part (the unsaturated zone, or vadose
zone) is its subject, the model is called the **VZ model**. For steep mountains with much rain, observations that support
the vertical-infiltration view have accumulated.

- **The delay does not depend on the slope of the hillside.** If lateral flow decided, steeper hillsides should
  respond earlier. When the records of a steep catchment in Oregon and of other catchments were collected and
  examined, neither the time from the rain to the peak nor the recession after it was related to the slope. The
  authors concluded that the vertical unsaturated flow decides the time[^md02].
- **Marked water sank, pushed down in turn.** On the slope in Oregon, water with a tracer was sprinkled for 3 days
  (about 140 mm). 92 % of the tracer was still in the unsaturated part of the soil. The authors write that the time
  new rain needs to reach the stream does not decide the timing of the flood[^and97].
- **The water pressure at the base of the soil peaked between the peak of the rain and the peak of the spring.** This
  was observed on a slope of 42° in Shiga Prefecture, Japan. A model that solves only vertical infiltration reproduced
  the water pressure and the discharge of this slope. The same model is reported to have agreed in three steep
  catchments, in Okayama, Shiga and Oregon, as well[^tani26]. For the catchment in Shiga, however, half of the computed
  water was taken off as lost to the deep bedrock before the comparison[^tani23].

Tani and co-authors conclude that vertical unsaturated flow governs the response to heavy rain[^tani26]. **For the
forested mountains of Japan, is the vertical-infiltration view not closer to reality?** This page takes that view. But
the question is not settled: it is not yet known on which slopes which view holds. There are observations that do not
agree. For rain on dry soil on the slope in Okayama, at three points the soil at a depth of 30–50 cm became wet 12–58
hours earlier than computed, and at one point later
([example vz_tani2023](../../../examples/vz_tani2023/en/README.md#comparison-of-pressure-heads-hydraulic-heads)).
Vertical infiltration does not always proceed in order from the top either. On slopes with few preferential pathways, on
gentle long slopes and on land with wide valley floors, lateral flow and flow over saturated soil become the main paths.

### The area that yields water spreads during the rain

The places where the soil is saturated (the **saturated area**) spread from the valleys onto the slopes during the rain
and shrink when the rain stops. Rain on the saturated area reaches the river at once. This view, in which the area that
quickly yields water to the river spreads and shrinks, is called the **variable source area** concept[^tarb].

![Saturated area of the example catchment, spreading during the rain and shrinking after it](../../../examples/source_area/en/figs/source_area.png)

*A computation of the lateral-flow view, with 10 mm/h of rain on the example catchment for 12 hours (a trial computation;
[example source_area](../../../examples/source_area/en/README.md)). Blue marks the saturated area. It covered 11 % of the
catchment after 3 hours and at most 15 %, and had shrunk to 5 % 12 hours after the rain stopped.*

When the same rain fell once more, two days after the first had begun, the river started to rise 1 hour earlier,
because the soil of the valleys was still moist.

### Beyond a certain amount, water suddenly comes out

On a forested slope in Georgia, USA, 147 storms were examined. Up to 55 mm of rain, hardly any water came out at the
foot of the slope. Beyond that, the amount that came out was more than 75 times as large. Hollows in the surface of
the bedrock fill first. Only when the water overflowing from the hollows had joined up did it flow to the foot of the
slope[^panola06].

The response thus has a **threshold**. Estimates of the flood of a large storm made only from records of small storms
tend to miss.

<a id="places"></a>

## 4. The main path differs from place to place

People say "rivers in Japan rise at once" and "in desert rivers the water comes suddenly". Rather than remembering
names of countries and regions, think of the following four things, and you can make a guess about land you do not
know.

| What decides | How it works |
|---|---|
| **Climate** | Intensity and amount of rain, drying between storms, snow |
| **Terrain** | Steep or gentle slopes, wide or narrow valley floors |
| **Soil and geology** | Infiltration capacity, amount of water that can be stored, whether the bedrock conducts water |
| **Plants and land use** | Infiltration capacity, amount of evapotranspiration, paths made by people (pavement, sewers, rice paddies) |

![Climate and land use, terrain and soil decide the main path](../../figs/runoff_where_en.svg)

The division in this figure is based on a classical arrangement made from observations in the United States[^tarb]. On
dry land and on land used by people, the main path is ②, rain that cannot soak in. In moist forests it is rain that
has soaked in. Among those, where slopes are steep and soils deep, it is ④, the way through the soil; where slopes are
gentle and valley floors wide, it is ③, the way over saturated soil.

### Eight kinds of land compared

![Sections of eight kinds of land, the paths of rain and the way the river rises](../../figs/runoff_lands_en.svg)

| Land | Main path | How the river rises | Nearby examples |
|---|---|---|---|
| 1 Forested mountains of Japan | Straight down through the soil, then along preferential pathways to the river (the vertical-infiltration view of [section 3](#twoviews)) | The amount of rain matters. After 100–200 mm of rain, most of the rain that follows reaches the river[^tani26] | [source_area](../../../examples/source_area/en/README.md), [vz_tani2023](../../../examples/vz_tani2023/en/README.md), [chichibu_flood](../../../examples/chichibu_flood/en/README.md) (an example with flow over the ground only) |
| 2 Young volcanoes | Inside thick bedrock | Low and long. Among 14 catchments on volcanoes in Japan, the younger the volcano, the lower the peak and the larger the usual discharge[^yt16] | "Permeable rock" of [runoff_contrast](../../../examples/runoff_contrast/en/README.md) |
| 3 Humid tropics | Depends on the kind of soil; near the surface where there is a shallow layer in which clay has collected[^els01] | Intense rain is frequent; there are fast places and slow places | — |
| 4 Dry lands | Rain that cannot soak in. It soaks in again through the beds of dry rivers | Short and sudden. The water can decrease downstream[^tarb] | [badland_storm](../../../examples/badland_storm/en/README.md), [terminal_lake](../../../examples/terminal_lake/en/README.md), [qanat](../../../examples/qanat/en/README.md) |
| 5 Snow and frozen ground | Snowmelt; over the ground where the ground is frozen | It lasts for weeks. On frozen ground, fast and high | [snowmelt_frost](../../../examples/snowmelt_frost/en/README.md), [snowpack_snotel](../../../examples/snowpack_snotel/en/README.md) |
| 6 Limestone plateaus | Cracks and caves | No river on the plateau; a distant spring rises | [karst](../../../examples/karst/en/README.md) |
| 7 Cities | Over pavement and through sewers | Fast and high | [detention_infiltration](../../../examples/detention_infiltration/en/README.md), [first_flush](../../../examples/first_flush/en/README.md) |
| 8 Rice paddies | Stored between the banks and let out little by little | Low and slow. When heavy rain fills them, they overflow | [paddy_basin](../../../examples/paddy_basin/en/README.md), [paddy_dam](../../../examples/paddy_dam/en/README.md) |

Even mountains within Japan differ this much. Rivers in mountains of old sedimentary rock rise suddenly and fall soon.
Rivers on young volcanoes rise slowly and hardly dry up in a drought[^yt16]. Within a single catchment, too, there are
forests, towns and paddies side by side. The name of a kind of land is a starting point. In the end, check with the
records of that river.

### Plants and land use

**Forests soften small and medium floods. No great effect can be expected in large floods.** The Science Council of
Japan put it this way in 2001[^scj01], because in heavy rain the catchment is saturated before the peak of the flood.
Forests also use water. In a study that compiled experiments in 94 catchments around the world, reducing the trees
increased the water that reached the river in a year[^bh82]. In a drought, a forest can reduce the water of the
river[^scj01].

**Towns make paths that carry water fast.** According to a classical compilation of observations in the United
States[^leopold68], in a catchment of 2.6 km² the flood peak of an average year becomes 2.5 times as large when
everything is paved but there are no sewers. With sewers everywhere it becomes 8 times as large. The cause is not only
that water no longer soaks in. The fast paths that have been made count as well.

**The differences between lands show most when only one of them cannot take in the rain.** In a computation that
compared mountain forest before and after it was turned into a town, the peak at the outlet became 5.9 times as large
in a small storm and 1.02 times in a large one (a trial computation;
[detention_infiltration](../../../examples/detention_infiltration/en/README.md)). Most of the small storm soaks into the
forest but cannot soak into the town. The large storm cannot soak into either. Forest soil also yields water like a
town once it is saturated or once the rain exceeds its infiltration capacity. This computation, however, uses a small
infiltration capacity of 20 mm/h for the forest, so it underestimates the difference in the large storm.

### The same rain and the same terrain, changing only the land

With the terrain of the example catchment kept as it is, only the land was changed, in five ways (a trial computation;
[example runoff_contrast](../../../examples/runoff_contrast/en/README.md)).

![Response of the five lands to the two storms](../../../examples/runoff_contrast/en/figs/hydrographs.svg)

| Land | Long, light rain (10 mm/h for 12 hours): peak ÷ rain | Half the peak is reached | Short, heavy rain (30 mm/h for 2 hours): peak ÷ rain | Half the peak is reached | Runoff two days after the long, light rain began |
|---|---|---|---|---|---|
| Steep forested mountains | 1.00 | after 4.5 h | 0.55 | after 2.2 h | 0.09 mm/h |
| Mountains that hardly let water in (up to 5 mm/h) | 1.00 | after 3.7 h | 0.85 | after 1.7 h | 0.08 mm/h |
| Mountains with the half near the river paved | 1.00 | after 3.2 h | 0.62 | after 1.3 h | 0.08 mm/h |
| Mountains whose rock also conducts water | 0.40 | after 13.0 h | 0.18 | after 2.0 h | 0.84 mm/h |
| Gentle hills (slope reduced to 1/10) | 0.80 | after 9.8 h | 0.14 | after 2.7 h | 0.51 mm/h |

*Times are measured from the start of each storm. The two storms are 36 hours apart.*

- **In the long, light rain the peaks of the three steep mountains are the same.** What differs is the time at which
  the river rises.
- **In the short, heavy rain the height of the peak differs too.** The peak of the mountains that hardly let water in
  is 1.6 times that of the forested mountains.
- **The mountains whose rock also conducts water look like a different river.** The first 100 mm or so of the first
  storm do not reach the river. Even two days after the rain began this water keeps coming out, with about 10 times the
  discharge of the other steep mountains. The computation, however, lets water enter the bedrock at up to 200 mm/h,
  which is a lot. With the value typical of forested mountains in Japan (0.1–1 mm/h), most of the rain becomes lateral
  flow in the soil and the response is close to that of the forested mountains.
- **In the lateral-flow view, the slope alone makes this much difference.** The gentle hills have the same soil and rain
  as the forested mountains. Because the speed of lateral flow is proportional to the slope, their peak in the short,
  heavy rain is a quarter of that of the forested mountains. In the vertical-infiltration view the delay inside the soil
  does not change with the slope ([section 3](#twoviews)).

The five lands are schematic settings chosen for the explanation. The delay of the water that soaked in is computed
entirely with the [lateral-flow view](#twoviews).

### What matters depends on what is compared

In a study of about 64,000 storms in 459 catchments in Austria, the share of the rain that reaches the river was well
related to the annual precipitation and to the wetness of the soil before the rain. Land use, soil and geology did not
appear as main factors[^mb09]. In 16 catchments in Luxembourg, on the other hand, what best explained the difference
of that share between summer and winter was how easily the bedrock conducts water[^pf17].

When catchments of different climate are compared, climate appears to play the leading part. When catchments of
similar climate are compared, geology does (an interpretation of this page). When you borrow "what matters" from
another place, check what was compared with what.

<a id="byhand"></a>

## 5. Estimates by hand

Before using a computer, estimate the peak discharge by hand. It lets you notice an error of an order of magnitude.

The simplest formula is the **rational formula**[^mlit].

```math
Q_p = \frac{1}{3.6}\, f\, r\, A
```

$`Q_p`$ is the peak discharge (m³/s), $`f`$ the **runoff coefficient** (which fraction of rain of the intensity $`r`$
the peak discharge corresponds to), $`r`$ the rain intensity (mm/h; the time over which it is averaged is given just
below) and $`A`$ the area of the catchment (km²).

![What the rational formula sees in a catchment: time to the outlet, duration of the rain and discharge, range of the runoff coefficient](../../figs/runoff_rational_en.svg)

While it keeps raining, water arrives at the outlet in order of distance. When the farthest water arrives, water is
arriving from the whole catchment and the discharge is at its largest. The time until then is called the **time of
concentration**. If the rain stops earlier, the discharge does not reach its maximum. That is why the mean rain
intensity during the time of concentration is used for $`r`$. (In the words of [section 3](#oldwater), what "arrives"
here is the change that it has rained. Water that passes through the soil comes out much later itself.)

> **By hand.** If 30 mm/h fall on the example catchment on average during the time of concentration and the runoff
> coefficient is 0.8, the result is 0.8 × 30 × 35 ÷ 3.6 = 233 m³/s. With a runoff coefficient of 0.3 it is 88 m³/s.

According to the technical guidelines of the Japanese government, urban catchments come closest to the assumptions of
the formula, and it is mostly used for catchments up to about 100 km²[^mlit]. It gives only the peak discharge.

### Tables of runoff coefficients differ in the rain they are meant for

Put side by side, the tables used in practice in Japan give values from 0.2 to 0.9 for the same "mountains"[^mlit].

| Table | Name of the land | Runoff coefficient |
|---|---|---|
| Regulation of development along designated urban rivers | mountains | 0.30 |
| Sewerage | gentle mountains | 0.20–0.40 |
| Sewerage | steep mountains | 0.40–0.60 |
| Rivers | undulating land and woodland | 0.50–0.75 |
| Rivers | steep mountains | 0.75–0.90 |

The tables are not wrong. The rational formula assumes that the runoff coefficient is the same for any rain[^mlit]. In
reality, the more it rains, the smaller the share of the water that stays in the soil, and the larger the runoff
coefficient. A table from the United States in the same guidelines also carries the note that the larger values are for
larger rain[^mlit]. This is probably why the values in the table for rivers, which deals with large floods, are high.

> **By hand.** When you derive a runoff coefficient from a computation or a record, take care to divide by the right
> rain. In the computation with 30 mm/h on the example catchment for 2 hours, the peak was 16.4 mm/h (a trial
> computation; the steep forested mountains of [section 4](#places)). The rain stopped before the time of concentration
> (3.3 hours in the next table). The mean rain during the time of concentration is 60 ÷ 3.3 = 18 mm/h, so the runoff
> coefficient is 16.4 ÷ 18 = 0.9. The 0.55 obtained by dividing by 30 mm/h is not a runoff coefficient. The
> coefficient is as large as 0.9 because in this computation all the rain that soaks in comes out again.

### The time of concentration also differs by a factor of two between formulas

In the example catchment it is 10.4 km from the farthest place to the outlet, with a mean slope of 0.13.

| Method | Time of concentration |
|---|---|
| Formula with the length and slope of the flow path (for natural catchments; used below 50 km²)[^mlit] | 2.2 hours |
| Formula with the area and the rain intensity (coefficient 290)[^kf76] | 4.7 hours for 10 mm/h, 3.2 hours for 30 mm/h |
| Time at which the computed discharge reached 90 % of the rain (a trial computation whose soil values were chosen to come close to the two formulas above), [source_area](../../../examples/source_area/en/README.md) | 5.3 hours for 10 mm/h, 3.3 hours for 30 mm/h |

If the time of concentration is estimated too short, a more intense rain is used and the peak comes out larger. Take
the result of a hand calculation not as one answer but as a range of about a factor of two.

<a id="models"></a>

## 6. Models differ in how they divide the land and how they choose the equations

Methods that compute the discharge of a river from rain are called **runoff models**. There are countless names. Two
questions put them in order.

1. **How finely is the catchment divided?** Is it treated as one, or divided into small squares like a checkerboard? One
   of the squares is called a **cell**, all of them together the **grid**, and the length of the side of a cell the
   **grid spacing**.
2. **What are the equations taken from?** From relations in records, from an analogy with tanks, or from the laws of
   flow?

![Map of runoff models: how the equations are chosen across, how the catchment is divided down](../../figs/runoff_models_en.svg)

### Dividing the catchment

| Name | Division | Strong point | Weak point |
|---|---|---|---|
| **Lumped** | The whole catchment is one | Few values to choose, fast; agrees well where there are records | It does not tell what happens where in the catchment |
| **Semi-distributed** | Similar places, or the areas of tributaries, are put together | Some differences between places can be included with little computation | Differences within a group are not known |
| **Distributed** | Divided into the cells of a grid | Differences of rain, terrain and land can be given place by place; depth and velocity along the way come out too | Many values to choose, long computations |

### Choosing the equations

The technical guidelines of the Japanese government distinguish the following three[^mlit].

**From relations in records (response models).** The recorded relation between rain and discharge is made into an
equation as it is. What happens inside is not asked. The rational formula belongs here. The **unit hydrograph** takes
from the records "how 1 hour of rain raises the discharge of the river" and adds it up for all the hours of
rain[^sherman32]. Lately machine learning is used a lot. In a study in which one machine-learning model learned from
531 catchments in the United States together, it did better than conventional models fitted to each catchment[^kr19].
The weak point is a situation that is not in the records. After the land has changed a great deal, or in a storm
larger than any on record, there is no way to check beforehand whether the result will be right.

**From an analogy with tanks (conceptual models).** The catchment is seen as a tank with a hole. The more water it
holds, the more comes out of the hole. The **storage function method**[^kimura61], widely used in Japan, sees the
catchment as one tank and links the stored water $`S`$ and the outflow $`q`$ by $`S = K q^P`$. $`K`$ and $`P`$ are
fitted to records. The **tank model** stacks several tanks on top of each other. **TOPMODEL** takes from the terrain
"how easily a place becomes saturated" and solves together the places that become saturated equally easily[^bk79].

**From the form of the laws of flow (physically based models).** Flow over the ground is solved with the shallow water
equations or simpler forms of them, and flow in the soil with **Darcy's law** (the rate of flow is proportional to the
drop in water pressure and height) or the **Richards equation** (Darcy's law together with the fact that drier soil
conducts water less easily). In 1969 a plan was presented for solving all the movement of water in a catchment with
physical equations[^fh69]. It became usable in practice when computers became fast. RRI, GSSHA, MIKE SHE, SHETRAN and
ParFlow, which divide the land into cells, belong here ([Comparison with other models](../comparison.md)).

The **VZ model** ([section 3](#twoviews)) belongs here too, but it divides the land differently. Places with similar
soil and rain are put together into one soil column, whose vertical infiltration is solved with the Richards equation.
Differences between places are expressed by the soil depth. The form is the same as in TOPMODEL, which groups places by
how easily they become saturated. It can be called a **semi-distributed physically based model** (an arrangement of this
page). But only vertical infiltration is solved with a law; for lateral flow, "no delay" is simply assumed.

The three are not separated by sharp lines. Models that use tanks for the soil and the equations of flow for the
rivers are common.

### Why does a simple tank agree so well?

Complicated things happen inside a mountain. Yet the equation of a single tank reproduces large floods well. The
vertical-infiltration view gives one reason for this, too. When water sinks straight down through moist soil, the
relation between the amount of water in the soil and the rate at which it leaves the base of the soil, computed with the
Richards equation, takes the form $`S = K q^P`$[^tani26]. In the example soil column of [section 3](#oldwater), too, the
amount and the rate of the water draining after the rain stopped followed this form within 2 % (a trial computation).
The equation of the tank may be more than a mere analogy: it may sum up the properties of the soil column.

There is one difference as well. In the storage function method 0.6 is often used for $`P`$. This value comes from the
equation of water running down a slope. In the vertical-infiltration view $`P`$ changes with the soil depth and with the
water retention and conductivity of the soil[^tani26]. For the example soil column it was 0.17 (with soil depths of
0.25–1 m, $`P`$ stayed almost the same; what changed was $`K`$). The smaller $`P`$ is, the more the delay shrinks in
heavy rain. With rain three times as intense, the delay becomes 0.64 times as long for 0.6 and 0.40 times for 0.17
(computed from the equation).

### One flood, or the whole year?

| | A single flood | A year or a season |
|---|---|---|
| Main movements of water | Ground surface, shallow soil, rivers | Evapotranspiration, water in soil and bedrock, snow |
| What can be left out | Evapotranspiration, almost entirely | The time of travel down the rivers need not be followed closely |
| Difficult part | The initial wetness of the soil has to be given | Small errors in the water balance add up |

### Choosing by purpose

| What you want to know | Suitable method |
|---|---|
| Only the peak discharge of a small catchment | Rational formula |
| Flood forecasts for a river with records | Storage function method, tank model, machine learning. Fast, and they agree well |
| Floods of a river without records | Difficult with any method. Borrow the values of a similar catchment and give a range |
| Differences when land use changes | A distributed model, in whose equations the change can be entered |
| Flooding, sediment, water quality | A distributed model that solves the depth and velocity on the ground |
| Where the water came from and how many days old it is | A model that tracks the water itself. Fitting the discharge is not enough ([section 7](#physical)) |

**A more complex model is not necessarily better.** In a study that compared 19 models on 429 catchments, the complex
models did better in the period used for fitting but did not beat the simple ones in the period used for
checking[^perrin01]. In a comparison of distributed models in the United States, they were about as good as a lumped
model in a few catchments and better in one[^dmip]. The technical guidelines of the Japanese government, too, write
that in general more model constants improve the reproduction but lower the robustness[^mlit]. Start from the simplest
model that gives the answer you need.

<a id="physical"></a>

## 7. How physical is a "physically based" model?

Models that solve equations in the form of the laws of flow are called "physical" or "physically based" models. That
sounds as if they were closer to reality than other models. The equations are indeed laws confirmed by experiment. The
question is what the equations are applied to.

### The size at which the law was confirmed is not the size of a cell

The law of flow in the soil (Darcy's law) was confirmed with sand packed into a cylinder. A cell of a computation is
50 m wide, sometimes 1 km. It contains a mixture of root holes, cracks in the bedrock, and places where the soil is deep
or shallow. Regarding the whole cell as uniform sand is an assumption, not reality.

The hydraulic conductivity given to a cell is therefore something other than a value measured on soil. It is an
**effective value** that says "in this cell as a whole, water moves about this much". More often than not it is fitted
to the discharge rather than measured. What is being done then closely resembles choosing the size of the hole of a
tank.

The British hydrologist Beven wrote in 1989 that most current applications of physically based models use them as
lumped conceptual models at the size of a grid cell[^beven89].

### Three models compared on the example catchment

Rain of 10 mm/h was put on the example catchment for 12 hours, twice, with two days between the starts, and computed
with three models of different content (a trial computation;
[example source_area](../../../examples/source_area/en/README.md)). All three solve equations in the form of the laws
of flow.

- **Model A (the lateral-flow view)**: the rain soaks into the soil, except where it falls on the saturated area. The
  water is regarded as reaching the base of the soil at once and flows along the slope inside the soil layer.
- **Model B (ground surface only)**: no rain soaks in. All of it flows over the ground.
- **Model C (the vertical-infiltration view)**: all the rain on the slopes soaks into the soil. The movement straight
  down through the soil is solved with the Richards equation. From the base of the soil to the river the water is taken
  to arrive without delay (the VZ model of [section 3](#twoviews)).

![Three models of different content, and discharges that almost coincide](../../figs/runoff_samefit_en.svg)

| | A: lateral-flow view | B: ground surface only | C: vertical-infiltration view |
|---|---|---|---|
| Where on the slope the delay arises | While water moves down along the slope inside the soil | While water flows over the ground | While water sinks straight down through the soil |
| Value fitted to the speed | Lateral conductivity 36,000 mm/h | Roughness of the slopes 2 | None |
| Is the value usual? | About 100 times the infiltration capacity of forest soil (hundreds of mm/h) | About 7 times that of the slopes of model A (0.3) | The values of the soil are from soil tests of another mountain (conductivity 180 mm/h). The soil depth is 0.5 m, as in A |
| Water in the catchment before the second storm | 5 mm (only the water that drains by gravity) | 2 mm | 142 mm in the soil of the slopes (including the water held by the grains) |
| Agreement of the discharge (**NSE**; 1 is a perfect match). Compared with A, first and second storm | — | 0.99 and 0.99 | 0.99 and 0.99 |

The discharges of the river almost coincided for all three (how NSE is computed is in [section 8](#fitting)). The
contents are completely different. In A nearly 90 % of the rain passed through the soil; in B all of it flowed over the
ground. **Looking at the discharge alone, you cannot tell which is right.** If sediment or water quality were computed as
well, the answers would differ greatly.

Looked at closely, there are differences. In the second storm the discharge exceeds 1 mm/h after 2.8 hours in A and
after 3.7 hours in C. Given the errors of observed rain and discharge, it would be difficult to discard one of them on
this difference alone.

### A value that is too large is a signal

For the river of model A to rise at a speed close to that of the formulas for the time of concentration
([section 5](#byhand)), a hydraulic conductivity of about 36,000 mm/h was needed. This is not peculiar to the example
catchment. Fitting to observations gives large values too. In a study that fitted a distributed model of the
lateral-flow view to the inflow of Iwaonai Dam in Hokkaido, Japan, during five large floods, 180,000–720,000 mm/h
agreed well[^yano21].

The gaps between soil grains do not conduct water that easily. Yet fitting to observations calls for such a value.
This is **circumstantial evidence that the movement down the slope is not flow through the gaps between grains**. Tani
and co-authors, who take the vertical-infiltration view, also represent the work of preferential pathways by a large
saturated conductivity in their computations[^tani26].

One more thing can be read from it. Model A puts the whole delay of the slope on the lateral flow. If part of the
delay arises while water sinks, the share of the lateral flow shrinks, and the lateral flow has to be faster still.
As long as the length of the slopes and the **effective porosity** (the fraction of gaps from which water drains by
gravity) are as in the computation, the fitted value is a **lower limit** of the speed of lateral flow. Where this leads
in the end is model C. With the delay of the lateral flow set to 0, vertical infiltration alone, with the values of soil
tests left as they are, gave the same discharge.

This is circumstantial evidence, however, not proof.

- **Some soils conduct water well.** The value Tani used for the soil of a granite mountain in Shiga Prefecture is
  6,840 mm/h[^tani23]. It differs from the value of model A by a factor of about 5, and from those of Iwaonai Dam by a
  factor of 26 or more.
- **The hydraulic conductivity is not the speed at which water advances ([Addendum A.2](#words)).** In a layer that
  stores little water, even a small value transmits quickly. The speed of the response is not decided by the hydraulic
  conductivity alone but by the ratio of the conductivity to the effective porosity. With a bedrock layer of small
  effective porosity added below the soil, 3,600 mm/h, one tenth of the value, gave storm runoff of a similar speed.
- **The slopes in the computation may be too long.** The length of the slopes of the example catchment is the distance
  to the rivers drawn on a map, with a median of 360 m. In reality, narrow valleys without names reach much farther
  up. With slopes of 100 m the value needed becomes about a quarter (estimated from the equation). That is still tens
  of times that of forest soil.
- **This value does not tell that the delay arises in vertical infiltration.** What supports that are the observations of
  [section 3](#twoviews).
- **Model C does not solve the speed of lateral flow either.** It merely assumes that there is no delay.

### Telling them apart by heavier rain and by the age of the water

Is there no way to tell them apart, then? With rain three times as intense, **only C departs from the other two** (a trial
computation).

| What is compared | A: lateral-flow view | B: ground surface only | C: vertical-infiltration view |
|---|---|---|---|
| Time until the discharge reaches 90 % of the rain intensity: rain of 10 mm/h | 5.3 hours | 6.2 hours | 4.7 hours |
| The same, rain of 30 mm/h | 3.3 hours | 4.0 hours | 2.2 hours |
| Ratio of the times (30 mm/h ÷ 10 mm/h) | 0.62 | 0.65 | 0.47 |
| NSE of the discharge (compared with A): rain of 10 mm/h | — | 0.98 | 0.99 |
| The same, rain of 30 mm/h | — | 0.98 | 0.91 |

*NSE was computed for this page over the 24 hours from the start of the first storm (in the table above and on the page
of the example, it is over the 48 hours of each storm). The run of B at 30 mm/h is an additional computation that is not
in the example.*

All three rise earlier in heavier rain. The ratio by which the time shrinks is almost the same for A and B. C shrinks
more, and it also falls earlier, because in the vertical-infiltration view the delay shrinks more the heavier the rain
is (the story of $`P`$ in [section 6](#models)). If there are records of a few floods of different size, they give a
clue to whether the vertical-infiltration view is close.

**A and B cannot be told apart by the discharge even in the heavier rain.** Telling them apart takes observations other
than the discharge.

One of them is the age of the water. In large floods most of the added water was water that had been there before
([section 3](#oldwater)). Just before the second storm the catchment holds 5 mm of water in A and 2 mm in B. That is at
most 4 % of the second flood (120 mm), which does not agree with the observations. The soil of model C holds 142 mm of
water. If this water is pushed out in order, all of the second flood is water that had been there before. Of the three,
only C seems able to explain both the sudden rise and the old water.

This, too, is not settled. If the water held tightly by the grains is taken not to move in C, old water makes up only
about 30 % of the water that left the base of the soil during the rain (a trial computation;
[example source_area](../../../examples/source_area/en/README.md#vertical-route-inside-a-wet-soil-layer)). If mixing
with the water held by the grains were added to A, it might yield old water too, but the present A does not include it.

C, too, contains things that are merely assumed. The values of the soil were not measured in this catchment. With a
soil depth of 0.35 m, NSE dropped to 0.89 and 0.95. Without knowing the soil depth, you cannot even tell whether it
agrees. In C, only vertical infiltration has the form of a law.

### Why solve the form of the laws all the same?

It does not follow that "since it is conceptual anyway, a tank will do".

1. **What has changed can be entered in the equations.** Turn forest into a town. Narrow the outlets of rice paddies.
   Change the way it rains. With the form of a law you know which value to change.
2. **Depth and velocity come out place by place.** They can be passed on to computations of flooding, sediment and
   water quality.
3. **Quantities along the way can be compared with observations.** They are the groundwater level, the moisture of the
   soil and the extent of the saturated area. They reveal errors of the content that the discharge does not show.
4. **Strange values become signals.** No size of the hole of a tank can be called strange. A hydraulic conductivity
   can be compared with measured values, and that is what lets you suspect that the path is a different one.

### How certain it is depends on the path

Even with the same "form of a law", how far it can be trusted differs with the path of the water. The following
arrangement is that of this page.

| Path of the water | Equation | Values |
|---|---|---|
| Flow of rivers | Well confirmed in experiments and in the field | Cross-sections and slopes can be measured. The roughness can be determined from recorded water levels |
| Thin flow over the ground | Agrees well on plane surfaces. For flow that threads its way between grass and stones, a single roughness has to carry all the resistance | The order of magnitude is known from experiments |
| Vertical infiltration in the soil | Agrees well for evenly packed soil columns. Water that falls ahead through root holes is not included | Can be measured by soil tests. Differences from place to place are large |
| Lateral flow along the slope | Agrees well for uniform sand. On slopes with preferential pathways, a single hydraulic conductivity has to carry their work as well | Values of soil tests cannot be used. Determined by fitting to the discharge |

**"Physical" refers to the form of the equations. It does not mean "just like reality".**

<a id="fitting"></a>

## 8. Fitting and checking

Every model has values that measurement alone cannot determine. Choosing the values so that the computation agrees
with records is called **calibration**. Agreement alone does not show that the model is right.

### Expressing the agreement as a number

The most widely used measure is the efficiency coefficient of Nash and Sutcliffe, **NSE**[^ns70]. The values in the
tables of section 7 are this number, too.

```math
\mathrm{NSE} = 1 - \frac{\sum (Q_o - Q_s)^2}{\sum (Q_o - \overline{Q_o})^2}
```

$`Q_o`$ is the observed discharge, $`Q_s`$ the computed discharge and $`\overline{Q_o}`$ the mean of the observations.
1 is a perfect match. 0 is as good as always answering with the mean discharge[^knoben19]; a negative value is worse
than that. Because squared errors are added up, it is decided almost entirely by the errors in large floods. Look
separately at how the usual discharge agrees.

### Check with the rain used for fitting and with another rain

![NSE in the rain used for fitting and in another rain, for different numbers of fitted values, and splitting a record in two](../../figs/runoff_check_en.svg)

The discharge of model A of section 7 is regarded as the "record", and the tank of the storage function method
($`S = K q^P`$; [section 6](#models)) is fitted to the rain of 10 mm/h. It is then checked with the rain of 30 mm/h (a
trial computation). The number of fitted values was changed from one to three.

| Fitted values | NSE at 10 mm/h (the rain used for fitting) | NSE at 30 mm/h (another rain) |
|---|---|---|
| $`K`$ only ($`P`$ is the usual 0.6) | 0.94 | 0.97 |
| $`K`$ and a delay | 0.97 | 0.96 |
| $`K`$ and $`P`$ | 0.95 | 0.97 |
| $`K`$, $`P`$ and a delay | 0.98 | 0.99 |

*NSE over 96 hours, both storms together. The delay is a part that always lets the rain enter the tank later by
the same time. A comparison in which the values were taken from the amount of water inside model A is in
[example source_area](../../../examples/source_area/en/README.md#relation-to-the-storage-function-method).*

In the rain used for fitting, fitting more values never makes the result worse. In another rain it can.
With only the delay added, the result improved in the rain used for fitting but became a little worse in the other
rain. The time of travel down the river is shorter in heavier rain, but the added part always delays by the same time.
With $`P`$ fitted as well, it improved in both. Which of the two happens cannot be seen from the rain used for fitting
alone.

Splitting a record into a period for fitting and a period for checking is a long-established basic rule[^klemes86].
**For the check, choose conditions close to the intended use.** If you want to predict large floods, check with a
flood larger than the one used for fitting. If you want to study a change of the land, fit before the change and check
after it.

### Several answers agree equally well

As section 7 showed, models of different content agree equally well. So do different values in the same model. In the
tank with "$`K`$ and a delay" above, lengthening the delay from 1.0 to 1.5 hours leaves NSE in the rain used for
fitting almost unchanged, at 0.96–0.97. In the other rain it drops from 0.98 to 0.93 (a trial computation).

This is called **equifinality**[^beven06]. So do not rely only on the one set of values that agreed best; compute with
several sets that agree about equally well and show the answer as a **range**. Comparing with records other than the
discharge (groundwater level, amount of snow, flooded area) reduces the sets that remain.

### Observations have errors too

The discharge of most rivers is obtained by measuring the water level and converting it with a curve that relates
water level and discharge (a rating curve)[^mlit]. At high water levels that have never been measured the curve is
extended, and the error grows. A rain gauge measures only the rain that fell into an opening 20 cm across[^jmagauge],
not the rain that fell on the whole catchment. Fitting more closely than the errors of the observations has no
meaning.

### Order of fitting

Fit one thing at a time, starting from what has the largest effect. The following order is a guide of this page (our
own).

1. **Amount of water.** Compare with the record what fraction of the rain the whole flood is. It is decided by the
   amount that soaks in, evapotranspiration and the amount of rain.
2. **Delay.** Compare the time from the rain to the rise of the river. It is decided by the speed of the flow in the
   soil and the roughness of slopes and rivers.
3. **Peak and recession.** If 1 and 2 agree, the peak should already be close. Fit the remaining difference with the
   soil depth and so on.
4. **Another flood.** Without changing the values, compute floods of another size and another season.
5. **Another place.** Compare with records upstream or on tributaries. If only the outlet agrees and upstream does
   not, the paths are different.

<a id="difficulty"></a>

## 9. What is difficult on a computer

**1. Rain differs from place to place.** An evening shower can be quite different one valley further on. No model,
however good, can make up for errors of the rain it is given.

**2. The inside of the soil cannot be seen.** The hydraulic conductivity can differ by orders of magnitude between
places close together. The soil depth, too, is unknown unless you dig.

**3. The answer changes with the grid spacing.** A coarse grid evens out valleys and makes slopes gentler. In a study that
compared grid spacings of 2–90 m, both the slopes of the terrain and the computed discharge changed with the spacing. For
many landscapes the study regards 10 m as a reasonable compromise between detail and the amount of computation[^zm94]. A
fitted roughness or hydraulic conductivity belongs together with the grid spacing. If you change the spacing, fit again.

**4. A few millimetres of water have to flow for hundreds of metres.** Flow on slopes is a few millimetres deep. Flood
computations usually set a depth below which very shallow water is regarded as "no water". If this depth is several
millimetres, the flow on the slopes stops.

**5. The time scales differ by orders of magnitude.** Floods in rivers are solved with time steps of a few seconds.
Water in soil and bedrock moves over months. A year in steps of 5 seconds takes about 6.3 million steps.

**6. The initial wetness is unknown.** The same rain makes different floods on dry and on wet soil. To make the
initial state, compute from long before the rain, or estimate it from the discharge of the river before the rain.

**7. Rivers are much narrower than the cells.** Mountain streams are a few metres wide. Drawn on a grid of 50 m they
become wide, shallow rivers.

**8. Water collects in depressions of the elevations.** Elevation data contain depressions that do not exist, caused
by errors of measurement and by bridges and trees. Water does not flow downstream until it has filled them.

**9. Vertical infiltration has to be solved finely.** At the front of the rain that has soaked in, the wetness of the
soil changes greatly within a few centimetres. The example soil column was solved with layers of 2.5 cm. Solving in
this way down to a depth of 10 m in all the 14,000 cells of the catchment takes about 5.6 million layers.

<a id="encflow"></a>

## 10. ENCflow combines a part for each path

ENCflow is not one fixed runoff model. It is more like a toolbox with a part for each path. You write only the parts
you use in the settings.

![The parts of ENCflow and the paths of rain they stand for](../../figs/runoff_encflow_en.svg)

The water on the ground and in the rivers is always solved with the [shallow water equations](shallow_water.md). Thin
flow on slopes, rivers and water that has overflowed all follow the same equations on the same grid. Everything from
the rain to the flooding is therefore one computation. The other parts are added only as far as you write them. Parts
that are not written add nothing to the computation or the memory.

| Path ([section 2](#paths)) | Part | Division of the catchment | Choice of the equations |
|---|---|---|---|
| Interception (rain held on leaves and branches), evapotranspiration (return to the air) | [`fn_intercept`](forcing.md#rainfall-interception-list_intercept), [`fn_evap`](forcing.md#evapotranspiration-list_evap) | Cells | Conceptual. The amount that returns is given or estimated from the air temperature |
| Snow collects and melts | [`fn_snow`](forcing.md#snowpack-and-snowmelt-list_snow) | Cells | Conceptual. The amount that melts is proportional to the air temperature |
| ①②③ Ground surface and rivers | Always solved | Cells | Form of physical laws. The roughness is fitted |
| Soaks into the soil | `f_gwvertical` of [`fn_gwflow`](gwflow.md) | Cells | 2: form of physical laws (the Green-Ampt equation, which regards the wet part as moving down from the top). 1: a tank without an outlet (conceptual) |
| ④ Inside the soil (lateral-flow view) | `f_gwlateral = 1` | Cells | Form of physical laws. The hydraulic conductivity is an effective value that includes the work of preferential pathways |
| ④ Inside the soil (vertical-infiltration view) | [`fn_vz`](vz.md) | Similar places are put together | Vertical infiltration has the form of physical laws. For lateral flow, "no delay" is assumed |
| ⑤ Inside the bedrock | The weathered bedrock layer, `f_gwlayer2 = 1`, together with the rate at which water enters from the soil, `gw2_infil_mmh`, and the lateral conductivity, `gw2_ksh_mmh` | Cells | Form of physical laws. Thickness and conductivity are fitted |
| Sewers | `f_gwconduit = 1` | Cells | The bundle of pipes is regarded as one layer that conducts water |
| Rice paddies | [`fn_paddy`](paddy.md) | Cells, or each single plot | By cells, the storage is a tank. By single plots, the inside of the plots is solved with the shallow water equations too. In both, the discharge of the outlet follows the hydraulic equation of the outlet structure |
| Part or all of the catchment, lumped | [`fn_sfm`](sfm.md) | One group for each zone | Conceptual. The tank of the storage function method |

On the map of [section 6](#models) a computation with ENCflow does not fit into one box. The ground and the rivers
have the form of physical laws, snowmelt is conceptual, and so on: they are mixed. Writing only "computed with
ENCflow" does not describe the model. **Write which parts you used, and with which values, together with the
results.**

### Seeing the soil through lateral flow or through vertical infiltration

For mountain catchments this is the most important choice. The two cannot be used together.

| | Lateral-flow view (`fn_gwflow`) | Vertical-infiltration view (`fn_vz`) |
|---|---|---|
| Suitable land and rain | Gentle slopes, land with wide valley floors; long computations that include the water of rivers on days without rain and evapotranspiration | Steep forested mountains; heavy rain on moist soil |
| How the values are chosen | The lateral conductivity is fitted to the discharge. It becomes much larger than the values measured on soil (section 7) | The soil depth and the values of soil tests are given. Tests of water retention and conductivity are needed |
| What you learn | Extent of the saturated area, depth of the water collected at the base of the soil, places where it comes out | Wetness and water pressure at each depth of the soil, water that goes to the river |
| What is not included | The time the water that soaked in needs to reach the base of the soil | Flow over saturated soil, the time of travel down the slope, evapotranspiration. The computation stops if it rains so hard that water collects on the ground |
| Cannot be used together with ([table of the chapter](runoff.md#features-that-cannot-be-combined)) | The vertical-infiltration view, the storage function method | The lateral-flow view, snow, changes of the terrain by sediment, water quality |

[Section 3](#twoviews) suggested that for the forested mountains of Japan the vertical-infiltration view is closer to
reality. But for most catchments there are no values of soil tests. Without values, the soil depth has to be fitted to
the discharge in the vertical-infiltration view as well. **If you are not sure, compute with both.** If two
computations fitted to the same discharge give different answers for heavier rain, at least that difference is something
we do not know.

For the other combinations, the [rainfall-runoff chapter](runoff.md) has a table for choosing and inputs that run as
they are.

### Settings of the example catchment

These are the essential parts of model A of section 7.

```
&list_geoinfo
  …
  fn_rw  = 'rw.txt'         ! channel cells (cells of the rivers)
  rn0    = 0.3              ! roughness of the slopes
  rn0_rw = 0.05             ! roughness of the channels
  sd0    = 0.5              ! soil depth (m)
  sy0    = 0.2              ! effective porosity
/
&list_gwflow
  f_gwvertical = 2          ! rain soaks into the soil
  f_gwlateral  = 1          ! water that soaked in moves down along the slope (lateral flow)
/
&list_gwflow_greenampt
  gw_ksv_mmh = 200.0        ! infiltration capacity (mm/h)
/
&list_gwflow_lateral
  gw_ksh_mmh = 36000.0      ! lateral conductivity (mm/h); gives a speed close to the formulas for the time of concentration
/
```

For model C, `fn_gwflow` is dropped and `fn_vz` is written.

```
&list_vz
  fn_vz_zone = 'vz_zone.txt'        ! map that gives a zone number to each slope cell
/
&list_vz_zone
  vz_zone_col(1) = 1                ! number of the soil column used by zone 1
  vz_out_kind(1) = 1                ! water leaving the base of the soil is moved to channel cells
  vz_out_cell(:,1,1) = 152, 39      ! a channel cell (i, j) that receives it; several can be listed
  vz_out_w(1,1)      = 0.009        ! share moved to that cell
  …
/
```

The soil depth is the same `sd0`. If the values of the soil column (`&list_vz_column`) are not written, they are those of
the forest soil in Okayama, as in the example soil column of [section 3](#oldwater). In a real study, replace them with
the values of the soil of that place.

The five lands of section 4 differ from the settings of model A only in the following places
([example runoff_contrast](../../../examples/runoff_contrast/en/README.md)).

| Land | What was changed |
|---|---|
| Mountains that hardly let water in | `gw_ksv_mmh` to 5 |
| Half paved | On the half of the slopes nearer to the river, the infiltration capacity to 0 (map `fn_gw_ksv`) and the roughness to 0.02 (map `fn_rn`) |
| Mountains whose rock also conducts water | `f_gwlayer2 = 1`. The weathered bedrock layer is 5 m thick, with an effective porosity of 0.02 and a lateral conductivity of 100 mm/h; up to 200 mm/h enters it from the soil |
| Gentle hills | Elevations to 1/10 |

### Words of this page and the settings and output of ENCflow

| Word on this page | Setting or output of ENCflow | Notes |
|---|---|---|
| rain intensity | `prval` (mm/h) of [`&list_precip`](forcing.md#precipitation-list_precip) | Times are in minutes. Rain that differs from place to place is given by distribution files |
| infiltration capacity | `gw_ksv_mmh` (mm/h) and `gw_psif` (m) | Always the same if `gw_psif` is 0. If it is positive, the capacity is larger the drier the soil |
| lateral conductivity | `gw_ksh_mmh` (mm/h) | The default is 360 |
| soil depth | `sd0` (m), or a map with `fn_sd` | |
| effective porosity | `sy0` | The soil can store `sd0` × `sy0` of water |
| initial wetness (initial saturation) | `gw_sat0` (0 to 1) | 0 is soil from which all the water that drains by gravity has gone, not bone-dry soil |
| discharge of the river | A transect of [`&list_record`](record.md#flux-transects-time-series-of-crossing-discharge) | m³/s. Multiply by 3.6 and divide by the area of the catchment (km²) to get mm/h |
| water in the soil | Output `Hg0001…` (`f_out_hg = 1`) (m) | Cells that have reached `sd0` × `sy0` are the saturated area |
| water stored in the catchment | `S_total` in the output `Log.txt` | Used to check the water balance (rain that fell = water that left + water stored) |

### How the difficulties are handled

| Difficulty of section 9 | How ENCflow handles it | Explanation |
|---|---|---|
| 1 Rain that differs from place to place | Rain distributions, for example from radar, are given as a file for each time. There is no feature that spreads the points of rain gauges over the area | [Rainfall and weather](forcing.md#series-of-distribution-files-prtype--3) |
| 2 The invisible soil | No special treatment. The soil depth and the infiltration capacity can be changed cell by cell. The lateral conductivity and the values of the weathered bedrock layer are single values for the whole area. Compute several versions and show the range | [Recommended values for groundwater](gwflow.md#recommended-values-by-pattern) |
| 3 Grid spacing | No special treatment. Compute the same catchment with two grid spacings and compare | [example chichibu_flood](../../../examples/chichibu_flood/en/README.md#grid-resolution) |
| 4 A few millimetres of water | Lower the depth regarded as no water, `dd`, and the smallest depth used in the friction term, `dv` (default 1 mm for both), to 0.1 mm. This was also done for the catchment above | [Shallow water flow](swflow.md#numerical-constants-list_sysparam) |
| 5 Time scales | The time step cannot be changed within a computation. Periods without rain advance with the same time step as the flood. Computations over a whole year are limited to small catchments or coarse grids. Starting again from a saved state allows another time step | [Time control](time.md), [using a saved state as an initial condition](restart.md#using-as-an-initial-condition-f_state_restore--2) |
| 6 Initial wetness | Give it uniformly with `gw_sat0`, or save a state computed from before the rain and start from it | [Using as an initial condition](restart.md#using-as-an-initial-condition-f_state_restore--2) |
| 7 Narrow rivers | A river width smaller than the cell is given with `fn_width` | [Channels](channel.md#subgrid-channel-width) |
| 8 Depressions of the elevations | ENCflow does not correct elevations. Fill the depressions beforehand, for example with a GIS | [Terrain preprocessing](../../../examples/chichibu_flood/en/README.md#terrain-preprocessing) |
| 9 Fineness of vertical infiltration | Cells with the same soil and the same rain share one soil column (`fn_vz`). In the example catchment one soil column of 400 layers was enough for 13,000 cells | [How VZ works](vz.md#how-it-works) |

<a id="examples"></a>

### Seeing it in examples

| Example | What changes | What it shows |
|---|---|---|
| The same catchment, changing the content of the model ([source_area](../../../examples/source_area/en/README.md)) | **An example without a difference.** With the lateral-flow view, the ground surface only and the vertical-infiltration view, the discharges almost coincide | The table of section 7. Agreement is no proof that the content is right |
| The same rain, changing the land ([runoff_contrast](../../../examples/runoff_contrast/en/README.md)) | **An example with a difference.** With 30 mm/h for 2 hours the peak is 25.6 mm/h for mountains that hardly let water in, 18.5 mm/h for half-paved mountains, 16.4 mm/h for steep forested mountains, 5.5 mm/h for mountains whose rock also conducts water and 4.1 mm/h for gentle hills | The table of section 4. In the long, light rain the peaks of the three steep mountains are the same. In the short, heavy rain the difference in infiltration capacity shows in the peak |
| Turning forest into a town and building detention ponds ([detention_infiltration](../../../examples/detention_infiltration/en/README.md)) | **An example that changes with the rain.** Turned into a town, the catchment has a peak at the outlet 5.9 times as large in a small storm and 1.02 times in a large one (the infiltration capacity of the forest is set to a small 20 mm/h, so the difference in the large storm is underestimated) | Ponds sized for one storm do not work as intended in other storms |
| Paddy field dams, which narrow the outlets of paddies to store rain ([paddy_basin](../../../examples/paddy_basin/en/README.md)) | **An example with a difference.** If all paddies take part, the peak falls by 3–4 % in a catchment with 10 % of paddies, and by 40–44 % with 60 % | The effect is decided by the fraction of paddies and by how many of them take part. With half of them it is about half |
| Snowmelt on frozen ground ([snowmelt_frost](../../../examples/snowmelt_frost/en/README.md)) | **An example with a difference.** If the ground stays frozen, 99 % of the meltwater comes out at once, with a peak 1.9 times that of unfrozen ground | The same snow makes different spring floods depending on when it was laid down |
| Vertical infiltration on forested slopes ([vz_tani2023](../../../examples/vz_tani2023/en/README.md)) | An example compared with the field. Without adjusting the soil values to the observations, the rise of the water pressure was within 4 hours of them (the slope in the USA; the rain was reduced by 20 % for evapotranspiration) | Deep in dry soil there are points where the observation is 12–58 hours earlier (the slope in Okayama) |
| Mountain snow ([snowpack_snotel](../../../examples/snowpack_snotel/en/README.md)) | An example compared with the field: 10 years of snow at 33 places in the USA. With melting starting at 2 °C it agrees at many places | With the default values too much melts in winter. One set of values does not agree at all places |

To run something for the first time, start with a case that finishes quickly.
[test/hillslope](../../../test/hillslope/en/README.md) (runoff of rain from a single slope) can be compared with the
answer of theory. [Tutorial 2](../../../tutorials/chichibu/en/README.md) is a mountain catchment of 715 km² and takes
about 40 seconds with 4 threads. To compute your own catchment, copy the closest example to a place of your own and
change one thing at a time
([Tutorial 3](../../../tutorials/new_case/en/README.md#starting-from-a-case-other-than-chichibu)).

### Limits that remain in this computation

- **There is no example yet that compares the storm runoff of a catchment with observed discharge.** Only vertical
  infiltration on forested slopes and in small catchments, and mountain snow, have been compared with observations
  ([list of verification and validation](../validation.md#2-runoff-evapotranspiration-and-snow)). The computations of
  the example catchment are not compared with observations either.
- **Preferential pathways are not held as a separate path.** The lateral-flow view includes them in a large hydraulic
  conductivity. The vertical-infiltration view assumes "no delay". What happens in rain so heavy that the pathways
  cannot carry it all cannot be computed.
- **The age of the water is not tracked.** The results do not tell how much of the water that reached the river had
  been there before.
- **The delay of vertical infiltration and the delay of lateral flow are not solved together.** For a catchment in which
  the water that has come down to the base of the soil is also delayed on its way down the slope, one of the two has to
  carry the whole delay.
- **There can be at most 2 layers below the ground.** Within a layer the properties are taken to be the same at all
  depths.

<a id="limits"></a>

## 11. Limits of this kind of computation

In computations of river discharge from rain, the following are not solved by changing the model. They are common to
all runoff computations, not only to ENCflow.

- **How certain the rain is that you give.** A computed discharge does not become more accurate than the rain.
- **Catchments without records.** Because the inside of the soil cannot be seen, values have to be borrowed from other
  catchments. Compute not one version but several, and show the range.
- **Rain beyond the records.** Fitted values are confirmed only up to the size of the rain used for fitting. In large
  storms slopes fail and the paths inside the soil change.
- **Land that changes.** Forests grow, and after fires and felling water soaks in less easily. Values that agreed last
  year do not necessarily agree next year.
- **Whether the content is right.** Even if the discharge agrees, the paths of the water do not necessarily agree
  (section 7). When you use the result for sediment, water quality or the stability of slopes, check the paths of the
  water with other observations.

<a id="summary"></a>

## 12. Summary

- Rain reaches the river over the ground, through the soil and through the bedrock. Depending on the path, the time it
  takes ranges from minutes to months.
- There are two reasons why water flows over the ground: the rain is **too intense to soak in**, or **the soil is
  already saturated**.
- In forest streams, much of the water added by heavy rain is **water that was in the catchment before**. The speed at
  which the change travels and the speed of the water itself differ.
- For steep forested mountains, this page takes the view that much of the delay **arises while water sinks straight
  down through the soil** and that preferential pathways carry it quickly down the slope. The question is not settled.
- Which path is the main one is decided by climate, terrain, soil and geology, and plants and land use. The
  differences between lands show most when only one of them cannot take in the rain.
- Models can be put in order by **how finely they divide the catchment** and **what their equations are taken from**.
  A more complex model is not necessarily better.
- **"Physical" refers to the form of the equations.** Even if the discharge agrees, the content is not necessarily
  right. When a value far from the measured value is needed, it is a signal that the paths of the water may be
  different.
- Check with a rain other than the one used for fitting, one close to the intended use. Show the answer not as one
  value but as a range.

[Back to the figure of section 2](#paths) · [Rainfall-runoff chapter](runoff.md) · [Rainfall and weather](forcing.md) · [Groundwater](gwflow.md) · [Vertical unsaturated infiltration (VZ) runoff](vz.md) · [Storage function method](sfm.md) · [Primer on shallow water flow](shallow_water.md) · [example source_area](../../../examples/source_area/en/README.md) · [example runoff_contrast](../../../examples/runoff_contrast/en/README.md)

---

<a id="words"></a>

## Addendum: similar words sorted out

### A.1 Names of runoff

Some names divide runoff by speed and others by path. Even the same word "interflow" may refer to different things
depending on who uses it.

| Word | Meaning |
|---|---|
| direct runoff, storm runoff | The part added by the rain. A name that divides by **speed**; it includes water that passed through the soil |
| baseflow | The part that also comes out on days without rain. This name, too, divides by speed |
| surface flow, overland flow | Water flowing over the ground. A name that divides by **path**. It includes the flow of ② (Hortonian) and that of ③ (saturation overland flow) |
| interflow | Water that reaches the river through shallow soil. A name that divides by path |
| groundwater runoff | Water that reaches the river through the saturated parts of soil and bedrock |

### A.2 Properties of the soil, and movements of water

Words for the properties of the soil:

| Word | Meaning | Value in the example catchment |
|---|---|---|
| soil depth | The thickness of the soil above the bedrock (the rock below the soil) | 0.5 m |
| infiltration capacity | The highest rate at which water can soak in from the ground surface (mm/h) | 200 mm/h |
| hydraulic conductivity | How easily water passes through the soil: the rate at which it flows straight down through saturated soil (mm/h) | vertical 200 mm/h, lateral 36,000 mm/h |
| porosity | Fraction of the volume of the soil that is gaps | not used |
| effective porosity, specific yield | Fraction of the volume of the soil that is gaps from which water drains by gravity. The water in the rest of the gaps is held by the soil grains and not released | 0.2 |
| water retention and conductivity | How much water the soil holds, and how easily it lets water through at each wetness. Measured by soil tests | values of a forest soil in Okayama Prefecture (model C) |
| roughness (Manning's roughness coefficient) | How rough the ground or the river bed is. The larger it is, the slower the water | slopes 0.3, river 0.05 |

The hydraulic conductivity is not the speed at which water advances. Water passes only through the gaps, so its actual
speed is the rate of flow divided by the fraction of the gaps through which it passes.

Words for the state and the movement of water:

| Word | Meaning |
|---|---|
| saturated, unsaturated | All the gaps of the soil are filled with water, or some of them still hold air. The places that are saturated are called the saturated area |
| vertical infiltration | Movement of water that has soaked in, straight down through the soil |
| lateral flow | Movement of water in the soil or the bedrock, down along the slope |
| preferential pathways | Paths that water takes first and fast, such as root holes and cracks in the bedrock. Also called preferential flow paths |
| return flow | Water that has come down through the soil and comes out onto the ground where the soil is saturated |

### A.3 Names of times

| Word | Meaning |
|---|---|
| lag time | The time from the centre or the start of the rain to, for example, the peak of the discharge. Check in each source how it is measured |
| time of concentration | The time until rain at the farthest place of the catchment shows in the discharge at the outlet. Used in the rational formula |
| residence time | The time from when water enters the catchment until it leaves. It concerns the age of the water and is much longer than the lag time |

### A.4 Runoff ratio and runoff coefficient

| Word | What is compared |
|---|---|
| runoff ratio | **Amount** of water that left ÷ **amount** of rain that fell. Taken for one flood or for one year |
| runoff coefficient (rational formula) | Peak **discharge** ÷ mean rain **intensity** during the time of concentration (multiplied by the area) |

In the computation with 30 mm/h on the example catchment for 2 hours, the runoff ratio is 1.0 and the runoff
coefficient 0.9 ([section 5](#byhand)).

### A.5 Words of models and computation

| Word | Meaning |
|---|---|
| cell, grid, grid spacing | One of the small squares into which the catchment is divided, all the squares together, and the length of the side of a square |
| soil column | A piece of soil cut out from top to bottom in the shape of a column. Vertical infiltration is solved in this column |
| NSE | A value that expresses how well two discharges agree. 1 is a perfect match |
| calibration | Choosing the values so that the computation agrees with records |
| validation | Comparing with records that were not used for fitting |
| verification | Confirming, by comparison with the answers of theory, that the computation solves the equations correctly |
| equifinality | That different values, or even different contents, agree about equally well |

### A.6 Words of this page and of the ENCflow documentation

| Name on this page | ENCflow documentation and settings |
|---|---|
| lateral-flow view | Lateral flow (`f_gwlateral`). The "process run" of the example source_area |
| vertical-infiltration view, VZ model | Vertical unsaturated infiltration (VZ) runoff (`fn_vz`). The soil column is the "shared reference column" |
| ground surface only | The run "no infiltration" of the example source_area |
| flow through the bedrock | Weathered bedrock layer (second layer, `f_gwlayer2`) |
| return flow | The groundwater chapter also calls it "exfiltration" |
| roughness of the slopes | Roughness coefficient `rn0`. A value fitted to the discharge is an "equivalent roughness" |
| NSE | The example source_area calls it the "fit" |
| depth regarded as no water | `dd`. Some pages call it the "threshold depth" or the "threshold depth of movement". It is not the critical depth of hydraulics, at which the Froude number is 1 |

## References

[^mizu]: Water Resources Department, Water and Disaster Management Bureau, Ministry of Land, Infrastructure, Transport and Tourism (MLIT), Japan: Present state of water resources in Japan, Chapter 1 (in Japanese). <https://www.mlit.go.jp/mizukokudo/mizsei/content/001521357.pdf> (averages of 1992–2021)
[^mlit]: Water and Disaster Management Bureau, MLIT, Japan: Technical criteria for river works, Survey volume, Technical data, Chapter 3, Section 2: Runoff analysis (integrated edition; in Japanese). <https://www.mlit.go.jp/river/shishin_guideline/gijutsu/gijutsukijunn/chousa/pdf/chousa_all_2025.pdf> (classification of models, rational formula and tables of runoff coefficients, formulas for the time of concentration, storage function method, separation of direct runoff; rating curves are in Chapter 2)
[^jmarain]: Japan Meteorological Agency: Intensity of rain and how it falls (in Japanese). <https://www.jma.go.jp/jma/kishou/know/yougo_hp/amehyo.html>
[^horton33]: Horton, R. E. (1933): The role of infiltration in the hydrologic cycle. *Transactions, American Geophysical Union*, 14(1), 446–460. doi:10.1029/TR014i001p00446. (the text was not checked; from secondary sources)
[^abe]: Abe, T.: Forestry with care for soil and water: about infiltration capacity (in Japanese). Forestry Research Institute, Hokkaido Research Organization. <https://www.hro.or.jp/upload/4707/181-1.pdf> (measurements with cylinders at 108 places; originally Abe and Sato (2008), *Journal of the Japanese Forest Society*, 90, 84–90)
[^db70]: Dunne, T. and Black, R. D. (1970): Partial area contributions to storm runoff in a small New England watershed. *Water Resources Research*, 6(5), 1296–1311. doi:10.1029/WR006i005p01296. (from the abstract)
[^bg82]: Beven, K. and Germann, P. (1982): Macropores and water flow in soils. *Water Resources Research*, 18, 1311–1325. doi:10.1029/WR018i005p01311. (from the abstract)
[^wien09]: Wienhöfer, J., Germer, K., Lindenmaier, F., Färber, A. and Zehe, E. (2009): Applied tracers for the observation of subsurface stormflow at the hillslope scale. *Hydrology and Earth System Sciences*, 13, 1145–1161. doi:10.5194/hess-13-1145-2009. (the speeds are from the discussion version, *HESSD*, 6, 2961–3006: 0.002–0.01 m/s)
[^and97]: Anderson, S. P., Dietrich, W. E., Montgomery, D. R., Torres, R., Conrad, M. E. and Loague, K. (1997): Subsurface flow paths in a steep, unchanneled catchment. *Water Resources Research*, 33(12), 2637–2653. doi:10.1029/97WR02595. (from the abstract; the speed of the tracer in the rock is about 1 mm/s)
[^km13]: Klaus, J. and McDonnell, J. J. (2013): Hydrograph separation using stable isotopes: Review and evaluation. *Journal of Hydrology*, 505, 47–64. doi:10.1016/j.jhydrol.2013.09.006.
[^tani23]: Tani, M. (2023): Reevaluating the runoff mechanisms of small mountainous catchments by applying a new storm-runoff model based on the vertical unsaturated flow (in Japanese with English abstract). *Journal of Japan Society of Hydrology and Water Resources*, 36(1), 20–51. doi:10.3178/jjshwr.36.1741.
[^md02]: Montgomery, D. R. and Dietrich, W. E. (2002): Runoff generation in a steep, soil-mantled landscape. *Water Resources Research*, 38(9). doi:10.1029/2001WR000822. (from the abstract)
[^tani26]: Tani, M., Sidle, R. C., Sayama, T., Matsushi, Y. and Kojima, N. (2026): Vertical unsaturated flow governs storm runoff responses: observational and theoretical foundations. *Hydrological Processes*, 40, e70627. doi:10.1002/hyp.70627.
[^tarb]: Tarboton, D. G.: Rainfall-Runoff Processes, Chapter 3. Utah State University. <https://hydrology.usu.edu/RRP/pdfs/ch3.pdf> (the arrangement of Dunne and Leopold (1978), the variable source area and rivers of dry lands)
[^panola06]: Tromp-van Meerveld, H. J. and McDonnell, J. J. (2006): Threshold relations in subsurface stormflow: 2. The fill and spill hypothesis. *Water Resources Research*, 42, W02411. doi:10.1029/2004WR003800. (the 147 storms and the 55 mm are also in the abstract of part 1 in the same issue, doi:10.1029/2004WR003778)
[^yt16]: Yoshida, T. and Troch, P. A. (2016): Coevolution of volcanic catchments in Japan. *Hydrology and Earth System Sciences*, 20, 1133–1150. doi:10.5194/hess-20-1133-2016. (The comparison with mountains of old sedimentary rock is what its introduction reports from Mushiake et al. (1981).)
[^els01]: Elsenbeer, H. (2001): Hydrologic flowpaths in tropical rainforest soilscapes — a review. *Hydrological Processes*, 15(10), 1751–1759. doi:10.1002/hyp.237. (from the abstract)
[^scj01]: Science Council of Japan (2001): Evaluation of the multiple functions of agriculture and forests for the global environment and human life (report; in Japanese). (as quoted in a document of the Shikoku Regional Development Bureau, MLIT, <https://www.skr.mlit.go.jp/kikaku/mizu/pdf/03_sinrin.pdf>)
[^bh82]: Bosch, J. M. and Hewlett, J. D. (1982): A review of catchment experiments to determine the effect of vegetation changes on water yield and evapotranspiration. *Journal of Hydrology*, 55, 3–23. doi:10.1016/0022-1694(82)90117-2. (from the abstract)
[^leopold68]: Leopold, L. B. (1968): *Hydrology for Urban Land Planning — A Guidebook on the Hydrologic Effects of Urban Land Use*. U.S. Geological Survey Circular 554. <https://pubs.usgs.gov/circ/1968/0554/report.pdf>
[^mb09]: Merz, R. and Blöschl, G. (2009): A regional analysis of event runoff coefficients with respect to climate and catchment characteristics in Austria. *Water Resources Research*, 45, W01405. doi:10.1029/2008WR007163.
[^pf17]: Pfister, L., Martínez-Carreras, N., Hissler, C., Klaus, J., Carrer, G. E., Stewart, M. K. and McDonnell, J. J. (2017): Bedrock geology controls on catchment storage, mixing, and release: A comparative analysis of 16 nested catchments. *Hydrological Processes*, 31(10), 1828–1845. doi:10.1002/hyp.11134.
[^kf76]: Kadoya, M. and Fukushima, A. (1976): Time of concentration of floods in medium and small rivers (in Japanese). *Annuals of the Disaster Prevention Research Institute, Kyoto University*, 19(B-2), 143–152. (the text was not checked; the formula and the coefficient are from secondary sources)
[^sherman32]: Sherman, L. K. (1932): Streamflow from rainfall by the unit-graph method. *Engineering News-Record*, issue of 7 April 1932. (the text was not checked; the bibliographic data are as cited in another paper of the same author)
[^kr19]: Kratzert, F., Klotz, D., Shalev, G., Klambauer, G., Hochreiter, S. and Nearing, G. (2019): Towards learning universal, regional, and local hydrological behaviors via machine learning applied to large-sample datasets. *Hydrology and Earth System Sciences*, 23, 5089–5110. doi:10.5194/hess-23-5089-2019.
[^kimura61]: Kimura, T. (1961): Flood runoff routing by the storage function method (in Japanese). Public Works Research Institute, Ministry of Construction. (the original was not checked)
[^bk79]: Beven, K. J. and Kirkby, M. J. (1979): A physically based, variable contributing area model of basin hydrology. *Hydrological Sciences Bulletin*, 24(1), 43–69. doi:10.1080/02626667909491834. (from the abstract)
[^fh69]: Freeze, R. A. and Harlan, R. L. (1969): Blueprint for a physically-based, digitally-simulated hydrologic response model. *Journal of Hydrology*, 9(3), 237–258. doi:10.1016/0022-1694(69)90020-1. (from the abstract)
[^perrin01]: Perrin, C., Michel, C. and Andréassian, V. (2001): Does a large number of parameters enhance model performance? Comparative assessment of common catchment model structures on 429 catchments. *Journal of Hydrology*, 242, 275–301. doi:10.1016/S0022-1694(00)00393-0. (from the abstract)
[^dmip]: Smith, M. B., Koren, V., Reed, S. et al. (2012): The distributed model intercomparison project — Phase 2: Motivation and design of the Oklahoma experiments. *Journal of Hydrology*, 418–419, 3–16. doi:10.1016/j.jhydrol.2011.08.055. (from the abstract; summary of the results of phase 1)
[^beven89]: Beven, K. (1989): Changing ideas in hydrology — The case of physically-based models. *Journal of Hydrology*, 105, 157–172. doi:10.1016/0022-1694(89)90101-7. (from the abstract)
[^yano21]: Yano, M. and Igo, A. (2021): Improving the reproducibility of runoff prediction by the RRI model at Iwaonai Dam (in Japanese). Proceedings of the 65th Hokkaido Development Technical Research Presentation Meeting (fiscal 2021). <https://www.hkd.mlit.go.jp/ky/jg/gijyutu/slo5pa000000f2ny-att/slo5pa000000f2tj.pdf> (with one set of values for the whole catchment, the sets whose mean NSE over 5 floods exceeded 0.7 had a lateral saturated conductivity of 0.05–0.20 m/s and a soil depth of 0.9–1.2 m)
[^ns70]: Nash, J. E. and Sutcliffe, J. V. (1970): River flow forecasting through conceptual models part I — A discussion of principles. *Journal of Hydrology*, 10(3), 282–290. doi:10.1016/0022-1694(70)90255-6. (the text was not checked; the formula is as given in Knoben et al., the next reference)
[^knoben19]: Knoben, W. J. M., Freer, J. E. and Woods, R. A. (2019): Technical note: Inherent benchmark or not? Comparing Nash–Sutcliffe and Kling–Gupta efficiency scores. *Hydrology and Earth System Sciences*, 23, 4323–4331. doi:10.5194/hess-23-4323-2019.
[^klemes86]: Klemeš, V. (1986): Operational testing of hydrological simulation models. *Hydrological Sciences Journal*, 31(1), 13–24. doi:10.1080/02626668609491024. (from the abstract)
[^beven06]: Beven, K. (2006): A manifesto for the equifinality thesis. *Journal of Hydrology*, 320, 18–36. doi:10.1016/j.jhydrol.2005.07.007.
[^jmagauge]: Sendai Regional Headquarters, Japan Meteorological Agency: Instruments for measuring precipitation (in Japanese). <https://www.data.jma.go.jp/sendai/knowledge/sokki/detail_sokki5.html> (tipping-bucket rain gauge with an opening of 20 cm in diameter)
[^zm94]: Zhang, W. and Montgomery, D. R. (1994): Digital elevation model grid size, landscape representation, and hydrologic simulations. *Water Resources Research*, 30(4), 1019–1028. doi:10.1029/93WR03553. (from the abstract)
