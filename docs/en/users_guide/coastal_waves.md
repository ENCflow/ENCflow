# Waves and currents on the coast (primer on wind waves, tides, storm surges and tsunamis)

> English mirror of docs/users_guide/coastal_waves.md. The Japanese file is the master copy.

[Back to the coastal wave field chapter](wavefield.md) | [Back to the user's guide index](../users_guide.md) | [Primer on shallow water flow](shallow_water.md) | [Primer on sediment on coasts and at river mouths](coastal_sediment.md)

**"Where and how do the waves of the sea change, and how do they and the flows of rivers and tides affect each other?"
We sort this out with one key: the ratio of the water depth to the wavelength.**

This page is a primer for people who want to compute flooding and currents on coasts, in harbours and at river mouths.
A wave that was 1 m high offshore grows higher near the shore and breaks. Tides and tsunamis travel many kilometres up
a river. When a storm surge meets a river in flood, the river has trouble draining into the sea. The page explains, in
order, what words such as "deep-water wave", "long wave", "setup", "longshore current", "rip current" and "secondary
undulation" refer to, where each matters, and how each is handled on a computer. At the end we look at how ENCflow
computes them.

The equations that describe the flow are explained in the [primer on shallow water flow](shallow_water.md), and the sand
that waves and currents carry in the [primer on sediment on coasts and at river mouths](coastal_sediment.md). How to
write the settings is described in the chapters [Coastal wave field](wavefield.md), [Tide and sea surface](tide.md) and
[Boundary conditions](boundary.md). The equations of the waves and the basis of the default values are in the
[explanation of the wave field models](wavefield_models.md).

If you are in a hurry, [the figure of section 1](#scales), [the table of section 2](#deep-shallow),
[section 7](#interaction) and [section 10](#encflow) are enough. Words you do not know can be
looked up in the [glossary](../glossary.md).

**Contents**

1. [The waves of the sea are sorted by their period](#1-the-waves-of-the-sea-are-sorted-by-their-period)
2. [The ratio of depth to wavelength separates deep-water, intermediate and long waves](#2-the-ratio-of-depth-to-wavelength-separates-deep-water-intermediate-and-long-waves)
3. [Near the shore, wind waves shorten, turn and break](#3-near-the-shore-wind-waves-shorten-turn-and-break)
4. [Broken waves raise the water level and drive currents](#4-broken-waves-raise-the-water-level-and-drive-currents)
5. [Long waves move the whole depth of the sea](#5-long-waves-move-the-whole-depth-of-the-sea)
6. [At a river mouth, river and sea change each other](#6-at-a-river-mouth-river-and-sea-change-each-other)
7. [What happens together is not the sum of the parts](#7-what-happens-together-is-not-the-sum-of-the-parts)
8. [Three ways to compute waves](#8-three-ways-to-compute-waves)
9. [What is difficult on a computer](#9-what-is-difficult-on-a-computer)
10. [ENCflow solves the long waves and adds the short waves as averages](#10-encflow-solves-the-long-waves-and-adds-the-short-waves-as-averages)
11. [Limits of this kind of computation](#11-limits-of-this-kind-of-computation)
12. [Summary](#12-summary)
- [Addendum: similar words sorted out](#addendum-similar-words-sorted-out)

<a id="scales"></a>

## 1. The waves of the sea are sorted by their period

The surface of the sea is always rising and falling. The time that one rise and fall takes is called the **period**. The
periods of the waves of the sea range from 1 second for small wind waves to 1 day for the tide, a factor of about
100,000. What made the wave, and how the water moves under it, are almost entirely decided by the period.

![The kinds of sea waves, the range of their periods, and their wavelengths in 10 m of water](../../figs/coastwave_spectrum_en.svg)

| Wave | Typical period | What it does at the shore | Section |
|---|---|---|---|
| wind waves, swell | 1 to 20 s | break, and turn into spray, run-up and currents near the shore | [3](#nearshore), [4](#surf) |
| infragravity waves | 30 s to 5 min | move the water's edge slowly to and fro, rock the ships in a harbour | [4](#surf) |
| oscillations of bays and harbours (secondary undulations) | 5 min to 1.5 h | make the sea at the head of the bay rise and fall again and again | [5](#long) |
| tsunamis | 5 min to 1 h | run onto the land, keep flowing for many minutes, then draw back | [5](#long) |
| storm surges | 3 h to 1 day | keep the sea high for hours | [5](#long) |
| tides | about half a day and about 1 day | rise and fall every day | [5](#long) |

The ranges are only typical. The limits at 30 seconds and 5 minutes follow a classic way of sorting sea waves by their
period.[^munk50] **Wind waves** are waves that the wind on the spot is still building up. **Swell** is waves that grew in
a distant storm and have crossed a sea without wind. The surface of the sea on a stormy day is all of these at once: a
storm surge rides on the tide, and the wind waves travel on top of both.

### Words that describe a wave

| Word | Meaning |
|---|---|
| wave height | the height from the trough of a wave to its crest. A wave 1 m high rises roughly 0.5 m above the calm surface and falls 0.5 m below it |
| period | the time from when one crest passes a point until the next crest passes it |
| wavelength | the length from one crest to the next |
| wave speed | the speed at which a crest advances: wavelength ÷ period. It is not the speed of the water ([addendum A.2](#words)) |

**The period does not change when the depth changes.** Waves that come every 8 seconds offshore also come every 8
seconds at the shore. What changes is the wavelength, the speed and the height. This property is the starting point for
all the changes we are going to look at.

The waves of the real sea have all sorts of heights and periods. So we pick the highest third of the waves and describe
them by their mean height (the **significant wave height**). "Waves 3 m high" on this page means a significant wave
height of 3 m. The highest of 100 waves is about 1.5 times that, and the highest of 1,000 waves nearly twice.[^jmawave]

This page uses the following beach and river mouth as its examples. The values are for explanation and do not belong to
real places.

> **The example beach**: a straight beach where the water gets 1 m deeper for every 50 m offshore (a slope of 1/50). The
> usual waves are 1 m high with a period of 8 seconds. On stormy days the waves are 3 m high with a period of 10 seconds.
>
> **The example river mouth**: a river 100 m wide flows into the sea across this beach. At the mouth the river bed is 2 m
> below the usual sea level, and it rises by 1 m for every 2 km upstream. On a flood day 400 m³ of water flow past every
> second. On a stormy day the storm surge raises the sea by 1.5 m.

<a id="deep-shallow"></a>

## 2. The ratio of depth to wavelength separates deep-water, intermediate and long waves

When a wave passes, the water itself hardly moves forward. During one period each particle of water draws a loop on the
spot and returns. The shape of the loop is completely different depending on whether the water is deep or shallow
compared with the wavelength.

![Movement of the water under deep-water, intermediate and long waves, and the depths at which each occurs](../../figs/coastwave_orbits_en.svg)

| Class | Depth ÷ wavelength | Movement of the water | What decides the wave speed |
|---|---|---|---|
| **deep-water waves** | larger than 1/2 | draws circles. The deeper, the smaller; at a depth of half the wavelength, 4 % of those at the surface | the period alone |
| **intermediate waves** | 1/2 to 1/20 | the circles are flattened, and the water at the bed moves to and fro as well | period and depth |
| **long waves** (shallow-water waves) | smaller than 1/20 | moves to and fro by the same distance from the bed to the surface | the depth alone |

For a deep-water wave the sea bed might as well not be there. A long wave moves the whole of the water, from the bottom
up.

The limits are not lines that exist in nature. They are conventions, set where the error of a simple formula becomes
small. When the depth is 1/20 of the wavelength, the speed from the long-wave formula below is off by 2 %. Some books put
the limit for long waves at 1/20,[^cem] others at 1/25.[^sumi24]

### "Deep" and "shallow" are words that compare with the wavelength

For a tsunami even the Pacific Ocean, 4,000 m deep, is a shallow sea. A tsunami with a period of 20 minutes has a
wavelength of 240 km, and the depth is only 1/60 of that. Conversely, a harbour 10 m deep is a deep sea for waves with a
period of 3 seconds, because their wavelength is only 14 m. The same place can be a deep sea or a shallow sea, depending
on the wave that arrives.

| Wave that arrives in 10 m of water | Wavelength | Depth ÷ wavelength | Class |
|---|---|---|---|
| wind waves with a period of 3 s | 14 m | 0.7 | deep-water wave |
| waves with a period of 8 s | 71 m | 0.14 | intermediate wave |
| tsunami with a period of 20 min | 12 km | 0.0008 | long wave |
| the half-daily tide | 440 km | 0.00002 | long wave |

### The formula for the wave speed

The wave speed $`c`$ (m/s) is decided by the wavelength $`L`$ (m) and the depth $`h`$ (m).[^dd91]

```math
c = \sqrt{\frac{g L}{2\pi}\,\tanh\frac{2\pi h}{L}}
```

$`g`$ is the acceleration of gravity (9.8 m/s²). $`\tanh`$ is a function that becomes 1 when its argument is large and
nearly equals its argument when that is small. That is why the formulas for deep-water waves and for long waves become
simple.

| | Deep-water waves | Long waves |
|---|---|---|
| speed $`c`$ (m/s) | $`gT/2\pi`$, that is, period × 1.56 | $`\sqrt{gh}`$ |
| wavelength $`L`$ (m) | $`gT^2/2\pi`$, that is, period × period × 1.56 | $`T\sqrt{gh}`$ |

$`T`$ is the period (s). Both speeds can be read as "the square root of $`g`$ × the thickness of the water that the wave
moves". A long wave moves the whole depth. A deep-water wave moves the water from the surface down to about 1/6 of the
wavelength (the wavelength divided by $`2\pi`$). That is why the depth does not appear in the speed of deep-water waves.

> **A calculation by hand.** In deep water, waves with a period of 8 seconds have a wavelength of 1.56 × 8 × 8 = 100 m and
> a speed of 1.56 × 8 = 12.5 m/s (45 km/h). A long wave in 10 m of water travels at the square root of 9.8 × 10, or
> 9.9 m/s (36 km/h). A tsunami with a period of 20 minutes (1,200 seconds) then has a wavelength of 9.9 × 1,200 =
> 12,000 m.

![Wave speed against depth, and the three classes on a map of period and depth](../../figs/coastwave_speed_en.svg)

The usual waves of the example beach (period 8 seconds) shorten and slow down as they approach the shore (trial
calculation).

| Depth | Wavelength | Speed | Ratio to the speed of the long-wave formula |
|---|---|---|---|
| 50 m | 100 m | 12.4 m/s | 0.56 |
| 20 m | 89 m | 11.1 m/s | 0.79 |
| 10 m | 71 m | 8.9 m/s | 0.89 |
| 5 m | 53 m | 6.6 m/s | 0.95 |
| 2 m | 35 m | 4.3 m/s | 0.98 |

### Longer waves are faster: swell arrives before the storm

In deep water, waves with a longer period travel faster. This property, a speed that depends on the wavelength, is called
**dispersion**. Under a storm, waves of many periods are mixed. On their way to distant places the long waves run ahead,
and the waves arrive as swell with a uniform period.

The speed at which a group of waves advances differs from the speed of the single waves. In deep water it is half of it.
The energy of the waves is carried at this speed of the group (the **group speed**). For long waves both speeds are the
same $`\sqrt{gh}`$, and there is no dispersion.

> **A calculation by hand.** In swell with a period of 15 seconds, the single waves travel at 1.56 × 15 = 23.4 m/s and
> the group at half of that, 11.7 m/s (42 km/h). From a storm 2,000 km away it arrives in 2,000 ÷ 42 = 48 hours, that is,
> 2 days.

When a typhoon moves slowly over the ocean far to the south of Japan, its swell sometimes arrives days before the typhoon.
These are the **doyo-nami**, the high waves of late summer.[^jmawave]

Dispersion will later divide the ways of computing waves, because the long-wave equations have none
([section 8](#methods)).

<a id="nearshore"></a>

## 3. Near the shore, wind waves shorten, turn and break

Waves from offshore start to feel the sea bed where the depth is less than half the wavelength. On the example beach this
begins at a depth of 50 m for the usual waves and 78 m for the storm waves.

![Six things that happen to wind waves on a coast seen from above](../../figs/coastwave_nearshore_en.svg)

### They shorten and grow higher (shoaling)

The period stays the same while the speed drops, so the wavelength shrinks. The energy that the waves carry in a second
hardly changes until they break. When the group speed drops, the energy piles up there and the waves grow higher. It is
the same as cars closing up when the traffic slows down in a jam.

| Depth | Height of the usual waves (period 8 s) | Height of the storm waves (period 10 s) |
|---|---|---|
| offshore | 1.00 m | 3.00 m |
| 50 m | 0.99 m | 2.87 m |
| 20 m | 0.92 m | 2.75 m |
| 10 m | 0.93 m | 2.95 m |
| 5 m | 1.02 m | 3.33 m |
| where they break | 1.4 m (depth 1.8 m) | 3.7 m (depth 4.8 m) |

The values are a trial calculation for waves that come straight at the shore. The last row follows a formula for the
breaking height whose coefficient was fitted to measurements[^kg72] (depth = height ÷ 0.78). Just before breaking the crest
sharpens, so the height is above what the rows before it would suggest.

The waves first become about 10 % lower and then grow higher, because where the waves have only just begun to feel the bed,
the group speed rises a little although the single waves slow down.

### They turn (refraction)

Within one and the same wave, the part that has entered shallow water falls behind, while the part still in deep water
runs ahead. The crest changes its direction, and the wave turns to face the shore. Waves that came at an angle of 30°
offshore have turned to about 10° where they break on the example beach (trial calculation). They seem to come almost
straight in, but the angle does not become 0°. The angle that remains drives the current along the shore
([section 4](#surf)).

Waves bend towards the shallower side. They gather on a headland that juts out into the sea and grow higher there, and
they spread out and become lower at the head of a bay.

### They break (breaking)

When its height reaches about 80 % of the depth, a wave can no longer hold its shape and breaks. The zone from where the
waves start to break to the water's edge is called the **surf zone**. On the example beach the usual waves break 90 m from
the shoreline (the line where the sea meets the beach), the storm waves 240 m from it.

After breaking, the height of the waves is decided not by the waves offshore but **by the depth on the spot**. Where the
example beach is 1 m deep, the waves that arrive are 0.8 m high on a usual day and still less than 0.9 m on a stormy day,
when the waves offshore are three times as high (trial calculation with waves of mixed heights). Shallow water protects
the shore from high waves. Conversely, when the water gets deeper, higher waves reach the shore. That is why high waves do
more damage on the day of a storm surge ([section 7](#interaction)).

### They bend around obstacles (diffraction) and bounce back (reflection)

Waves also bend around into the shelter of a breakwater, growing weaker as they go. This is **diffraction**. Refraction is
the turning caused by differences in depth; diffraction is energy passing sideways from where the waves are high to where
they are low. They are different mechanisms.

An upright wall throws the waves back (**reflection**). The incoming and the reflected waves add up, and the waves in
front of the wall are nearly twice as high as before.[^jmawave] On a gently sloping beach most of the energy is lost in
breaking, and little is reflected.

<a id="surf"></a>

## 4. Broken waves raise the water level and drive currents

Waves push the water in the direction in which they travel. This push (the **radiation stress**) is proportional to the
square of the wave height.[^lhs64] As long as the wave height stays the same, the push from the front and from the back
is equal and nothing happens. When the waves break and become lower, the push weakens towards the shore, and the
difference drives the water shoreward.

![Height of the storm waves and mean water level; current along the shore and return flow offshore](../../figs/coastwave_surf_en.svg)

Panels (a) and (b) are a trial calculation that averages over waves of mixed heights. The highest waves break first, so the
wave height starts to drop at a depth of about 7 m (360 m from the shoreline).

### The mean water level rises (setup)

The water pushed shoreward raises the surface at the water's edge. It rises until the slope of the surface balances the
difference of the radiation stress. This rise of the water level, averaged over dozens of waves, is called **setup**
(wave setup).

On the example beach the level at the water's edge rises by 0.17 m with the usual waves and by 0.43 m with the storm waves
(trial calculation). Seaward of where the waves start to break it falls slightly instead (by 2 cm with the storm waves).
Measurements on a natural beach found a rise at the water's edge of 0.17 times the significant wave height offshore.[^gt81]
For waves of 3 m offshore that is 0.5 m.

Setup arises only where waves break. It hardly shows in the tide gauge of a deep harbour where no waves break.

### Currents along the shore, and currents back offshore

When waves that arrive at an angle break, they also push the water along the shore. A current along the shore (the
**longshore current**) forms inside the surf zone, at the speed at which this push balances the friction of the
bed.[^lh70]

| Waves arriving at the example beach | Angle 10° | Angle 30° | Where it is fastest |
|---|---|---|---|
| usual (height 1 m, period 8 s) | 0.2 m/s | 0.6 m/s | 70 m from the shoreline |
| storm (height 3 m, period 10 s) | 0.7 m/s | 1.4 m/s | 200 m from the shoreline |

Heights and angles are those at a depth of 12 m (trial calculation). The angle is 0° for waves that come straight at the
shore.

The water pushed shoreward returns offshore. It does so in two ways.

- **The return flow** (undertow). The water carried shoreward near the surface goes back offshore close to the bed. Every
  beach has it; on the example beach it is about 0.2 m/s when averaged over the depth (trial calculation).
- **Rip currents**. Where a sandbar offshore has a gap, the returning water gathers there into a narrow, fast current. The
  gap is deep, so the waves break less and the water level rises less there. Water flows into the gap from the higher
  water on both sides. The speed is usually 0.3 to 0.6 m/s, and up to 2.4 m/s.[^nws]

### Run-up at the water's edge, and infragravity waves

Broken waves rush up the slope at the water's edge and draw back (**run-up**). The storm waves of the example reach 0.9 m
above the calm sea on a beach with a slope of 1/50, and 2.0 m on a steep beach with a slope of 1/10. These heights include
the setup and are exceeded by only 2 % of the run-ups (trial calculation with a formula made from measurements on many
beaches[^stockdon06]). With the same waves offshore, the water climbs higher on steep beaches and revetments.

Stretches of high waves and stretches of low waves take turns every few tens of seconds to minutes. This alternation makes
the water level rise and fall slowly, with periods of 30 seconds to a few minutes. These are the **infragravity waves**.
They matter for the erosion and overwash of dunes in storms, and in harbours they can resonate and rock the
ships.[^bertin18]

<a id="long"></a>

## 5. Long waves move the whole depth of the sea

Tides, storm surges, tsunamis and the oscillations of bays are all long waves. The water moves together from the bed to the
surface, so the amount of water that one crest carries is of a different order from that of a wind wave.

![How tsunamis, storm surges and the oscillations of bays arise](../../figs/coastwave_long_en.svg)

### Tides

The rise and fall of the sea caused by the pull of the moon and the sun. On many coasts high tide comes about every 12
hours and 25 minutes. The difference between high and low tide is 1 to 2 m on the Pacific coast of Japan and more than 3 m
in the Seto Inland Sea and the Ariake Sea. The flow of water that comes and goes with the tide is called the **tidal
current**; it becomes fast in narrow straits and at river mouths.

### Storm surges

Typhoons and deep low-pressure systems raise the sea in two ways.

- **Suction by the low pressure**. When the air pressure is 1 hPa lower, the sea rises by about 1 cm. If a typhoon of
  950 hPa arrives over a sea at 1000 hPa, that is about 50 cm.[^jmatyph]
- **Piling up by the wind**. Wind that blows from the sea to the land drives the water against the shore. The rise is
  proportional to the square of the wind speed.[^jmataka]

The size of the piling up can be estimated from the balance between the drag of the wind on the surface and the slope of
the surface. The shallower the sea, the steeper the surface becomes under the same drag.

| Wind speed | Depth of the sea | Rise at the shore when the wind blows over a stretch of 50 km |
|---|---|---|
| 30 m/s | 50 m | 0.3 m |
| 30 m/s | 20 m | 0.7 m |
| 30 m/s | 10 m | 1.4 m |
| 40 m/s | 20 m | 1.2 m |

This is a trial calculation that takes the drag coefficient of the wind on the sea as 0.0025. Over a wide shallow sea, and
at the head of a bay that opens towards the wind, the same typhoon makes a larger surge. In Typhoon Jebi of 2018 the sea
at Osaka stood 2.77 m above the level of the tide alone.[^jmatyph]

### Tsunamis

When an earthquake or a submarine landslide lifts or lowers the sea bed, the surface above moves in the same way. The
mound of water spreads out as long waves. That is a tsunami.

It travels at 710 km/h in an ocean 4,000 m deep and slows down to 36 km/h in 10 m of water. The front slows down and the
rear catches up, so the wavelength shrinks and the wave grows higher. If no energy is lost on the way and the wave neither
spreads nor narrows, the height doubles each time the depth falls to 1/16 (**Green's law**). A tsunami that is 1 m high in
4,000 m of water is 4.5 m high in 10 m. Where the width narrows, as towards the head of a bay, it grows still higher. The
tsunami of 2011 ran up the land to a height of up to 40.1 m.[^jmafaq]

Even with the same height of 1 m, a tsunami and a wind wave are different things.

> **A calculation by hand.** We compare the water above the mean sea level, per metre of coastline, in 5 m of water. A wave
> 1 m high with a period of 8 seconds has a wavelength of 53 m, so one crest holds 8 m³. A tsunami 1 m high with a period
> of 20 minutes has a wavelength of 8.4 km, so it holds 1,300 m³. The tsunami pushes in 160 times as much water, and takes
> 10 minutes to do so.

A tsunami comes again and again. Later waves can be higher than the first, and it can go on for more than a day.[^jmafaq]

### Oscillations of bays and harbours (secondary undulations)

The water of a bay or harbour sways with a fixed period, like the water in a washbasin. In a bay that is open at one end,
the longest period is the time in which a long wave runs the length of the bay four times.

```math
T_b = \frac{4\,\ell}{\sqrt{g h}}
```

$`T_b`$ is the period of the oscillation (s), $`\ell`$ the length of the bay (m) and $`h`$ its depth (m). A bay 5 km long
and 10 m deep has a period of 34 minutes, 10 km and 20 m give 48 minutes, and 50 km and 20 m give 4 hours (trial
calculation). When the period of the waves from outside is close to this, the oscillation grows, as on a swing that is
pushed in time (**resonance**).

In Nagasaki Bay a wave in the air pressure of only about 3 hPa, travelling over the East China Sea, once made the sea rise
and fall by up to 2.78 m with a period of about 35 minutes. The local name for this is "abiki".[^jmaabiki] During tsunamis
and storm surges, too, this oscillation adds to the water level in bays whose period fits.

<a id="estuary"></a>

## 6. At a river mouth, river and sea change each other

Where a river meets the sea, the things we have looked at one by one all happen in the same water.

![Eight things that happen at a river mouth, in a section along the river and seen from above](../../figs/coastwave_compound_en.svg)

This section looks at items 1, 3, 4 and 8 of the figure, and at the setup at a river mouth. Items 2 and 5 to 7 are cases in
which two or more things coincide; we look at them in [section 7](#interaction).

### Tides travel up a river

When the rising tide lifts the sea above the river, the water runs up the river. The stretch in which the level or the flow
changes with the tide is called the **tidal reach**. It is much longer than the stretch that salt water reaches, and in
some rivers it extends hundreds of kilometres inland.[^hoitink16]

Two effects change the size of a tide that travels up a river. The friction of the river bed and the river's own flow
towards the sea weaken it. Where the river narrows upstream, the water gathers and strengthens it. Depending on which one
wins, there are rivers in which the tidal range shrinks upstream and rivers in which it grows.

### Heavy sea water slides under the river water (salt wedge)

Sea water is about 2.5 % heavier than river water, so it slides upstream along the river bed. At river mouths with a strong
river flow and weak tides, fresh and salt water separate into an upper and a lower layer, and the sea water stays on the
bed in the shape of a wedge (the **salt wedge**). At river mouths with strong tidal currents the layers mix, and the
salinity changes little by little along the river.[^noaaest] The less water the river carries, the further the sea water
gets in, and water supplies and irrigation can run into trouble.

### Tsunamis travel up a river

A river has no buildings or woods to stop a tsunami, and its bed is flat, so a tsunami reaches further inland along a river
than over the land. In the Kitakami River the tsunami of 2011 passed over a weir 17 km from the mouth and reached
49 km.[^tolkova16] The distance corresponds well to the slope of the river bed.[^tanaka14] Water can spill from the river
even in towns far from the sea.

The crest of a tsunami is in deeper water, so it travels faster than the shallower water in front of it, and the front
steepens. The wall of water that forms in this way is called a **bore**. In the tsunami of the 1983 Nihonkai-Chubu
earthquake, bores travelled up many rivers. Some were followed by a train of short waves, others were not.[^tsuji91]

### Waves raise the level at the river mouth

At a river mouth, too, the water level rises when waves break. The rise passes on into the river. Measurements at eight
river mouths found 10 to 15 % of the wave height offshore at narrow, shallow mouths and 2 to 4 % at deep, wide
ones.[^nguyen07] The deeper the mouth, the more waves enter without breaking, and the smaller the rise.

### Currents along the shore bend the river water

Where there is a longshore or tidal current, the water that leaves the river is bent sideways. This also changes where the
sand and mud of the river go ([sand at river mouths](coastal_sediment.md#delta)).

<a id="interaction"></a>

## 7. What happens together is not the sum of the parts

Typhoons and low-pressure systems bring rain, river floods, storm surges and high waves one after another. Flooding caused
by two or more of them together is called **compound flooding**. In the main coastal cities of the United States, storm
surges and heavy rain have coincided more and more often over the past 100 years.[^wahl15]

Computing each one alone and adding the results does not give the right answer. When the depth changes, the resistance to
the flow, the speed of the waves and the place where they break all change as well.

| What coincides | What happens | Compared with the sum |
|---|---|---|
| river flood and storm surge | the high sea makes the river deeper, and the same water can flow with a gentler slope | the river level is **lower**, but higher than with either one alone |
| storm surge and high waves | the sea gets deeper, and higher waves reach the shore unbroken | the waves at the shore are **higher** |
| river flow or ebb tide against the waves | the waves shorten, grow higher and steeper. If the current is fast, they cannot advance | the waves are **higher** |
| heavy rain and storm surge | the outfalls are closed, and the rain cannot leave the town | the flooding is **larger** |
| tsunami with high tide or a river flood | the deeper the river, the less the tsunami weakens and the further it goes | the level upstream is **higher** |
| tide and storm surge | the depth changes, and the peak of the surge shifts in time | differs from place to place and hour to hour |

![River level when a flood and a storm surge coincide, and wave heights on an opposing current](../../figs/coastwave_sum_en.svg)

### River flood and storm surge: lower than the sum

Suppose a flood comes to the example river mouth on a day when the sea is 1.5 m high. Once the flow has settled, the river
stands as follows (panel (a) of the figure; trial calculation).

| Distance from the mouth | Flood only | Surge only | Sum of the two | Together |
|---|---|---|---|---|
| 0 km | 0.0 m | 1.5 m | 1.5 m | 1.5 m |
| 1 km | 0.8 m | 1.5 m | 2.3 m | 1.7 m |
| 2 km | 1.4 m | 1.5 m | 2.9 m | 1.9 m |
| 3 km | 1.9 m | 1.5 m | 3.4 m | 2.2 m |

> **A calculation by hand.** The slope of the surface that is needed to move the same amount of water is inversely
> proportional to the 10/3 power of the depth ([Manning's formula](shallow_water.md#terms)). When the surge raises the
> depth at the mouth from 2.0 m to 3.5 m, it is 1.75 times as deep. 1.75 to the power of 10/3 is 6.5, so 1/6.5 of the
> slope is enough.

The sum overestimates the level. On the other hand, trusting the calculation with the flood alone underestimates it by
0.9 m at 1 km upstream.

### Storm surge and high waves: shallow water no longer protects the shore

The height of the waves that reach the shore is decided by the depth ([section 3](#nearshore)). In front of a revetment in
1 m of water, the waves are no higher than 0.8 m. When a surge makes the water 2.5 m deep, waves of 2.0 m arrive. The
energy of a wave is proportional to the square of its height, so this is 6 times as much.

The setup at a river mouth, in contrast, becomes smaller, because the mouth gets deeper and the waves break less
([trial calculation of section 10](#mouth)).

### Waves against a current: highest just before they can no longer advance

At the outlet of a river, and at the mouth of a bay when the tide goes out, waves and current meet head-on. Waves that run
against a current slow down and shorten, their energy piles up and they grow higher, for the same reason as waves that
approach the shore. When the speed of the current comes close to the speed at which a group of the waves travels on still
water, the waves can go no further.

| Opposing current (depth 3 m) | Waves with a period of 3 s | Waves with a period of 5 s | Waves with a period of 8 s |
|---|---|---|---|
| 0.5 m/s | 1.3 times | 1.2 times | 1.1 times |
| 1.0 m/s | 2.5 times | 1.4 times | 1.3 times |
| 1.5 m/s | cannot advance | 2.0 times | 1.5 times |
| 2.0 m/s | cannot advance | cannot advance | 2.0 times |

The values are ratios to the wave height where there is no current (trial calculation in which the waves do not break;
panel (b) of the figure). In reality, waves that have become too steep break on the way. The shorter the waves, the weaker
the current that stops them. When the current runs in the direction of the waves, they become longer and lower (0.7 to 0.8
times at 1 m/s).

At the example river mouth, the flood flows at 400 ÷ (100 × 2) = 2.0 m/s. Short wind waves cannot enter the river. When the
storm surge comes on top, the mouth is 3.5 m deep and the flow drops to 1.1 m/s, so waves can enter the river more easily.
The flood lowers the waves that enter the river, and the surge makes them higher. **When all three coincide, runs with two at a
time do not tell which of the two effects wins** ([trial calculation of section 10](#mouth)).

### Heavy rain and storm surge: the town floods although the sea does not overtop the dike

Rain that falls on a low-lying town by the sea runs off to the sea through sewers and channels. Once the sea is higher than
the ground of the town, the water can no longer leave by itself. The gates at the outfalls close to keep the sea water out,
and only as much leaves as the pumps can lift. The rest of the rain collects in the low parts of the town. A town that does
not flood on a day with rain alone, or with a surge alone, floods when the two coincide. How much water collects depends on
the difference in time between the peak of the rain and the peak of the surge ([examples of section 10](#examples)).

### Tsunami with tide or river flood: the deeper the river, the further it goes

A tsunami travels up a river while the friction of the bed weakens it. The shallower the water, the stronger the friction
acts. At high tide, or when the river carries much water, the tsunami goes further without weakening. The tsunami of 2011
travelled more than 100 km up the Columbia River in the United States, and how it did so depended strongly on the
tide.[^tolkova13] Adding the level of the tide or the flood to the height of a tsunami in the usual river underestimates
the level upstream ([trial calculation of section 10](#mouth)).

### Tide and storm surge: the peaks shift in time

The size of a storm surge is usually expressed as the observed level minus the level of the tide alone (the **surge
residual**). Tide and surge act on each other through the depth, so the peak of the residual tends to avoid high tide. On
the North Sea coast of Britain the peak of the residual comes most often 3 to 5 hours before high tide.[^hw07] Adding the
largest residual to the level of high tide can therefore overestimate the total.

<a id="methods"></a>

## 8. Three ways to compute waves

Computations of waves and currents in the sea fall into three broad groups, depending on how they treat the short waves.
All three divide the sea into small pieces and find the depth or the wave height for each piece. When the sea is divided
into squares like a checkerboard, one of the squares is called a **cell**, all of them together the **grid**, and the
length of the side of a cell the **grid spacing**.

| | Solve the long-wave equations | Solve every single wave (phase-resolving) | Solve averaged waves (phase-averaged) |
|---|---|---|---|
| What is computed | the depth, and the flow averaged over the depth | in addition, the pressure made by the vertical movement of the water | the height and direction of the waves |
| Dispersion | none | yes | through the formula for the wave speed |
| Suited to | tides, storm surges, tsunamis, floods | wind waves, shorter tsunamis | wind waves |
| Grid spacing | set by the terrain and the depth | about 1/20 of the wavelength | set by the terrain and the width of the surf zone |
| Good at | the spread of flooding, the connection of rivers and sea | run-up, overtopping, diffraction, reflection | wave heights over a wide area, the radiation stress |
| Bad at | wind waves | wide areas, long times | the surface of single waves, run-up |
| Example models | many computations of floods, surges and tsunamis | SWASH,[^zijlema11] FUNWAVE-TVD[^shi12] | SWAN,[^swan] the wave part of XBeach[^xbeach] |

The long-wave equations assume that the water moves together from the bed to the surface; they are the same as the [shallow
water equations](shallow_water.md). They are enough for floods, tides, storm surges and most tsunamis. But they cannot be
used for wind waves. Solving waves with a period of 8 seconds in 20 m of water with the long-wave equations makes them 26 %
too fast ([table of section 2](#deep-shallow)).

Solving every single wave gives run-up and overtopping as well, but takes time. Solving the example beach with a grid
spacing of 2 m takes 125 times the work of solving the same area with 10 m: there are 25 times as many cells, and the
time step shrinks to 1/5.

The phase-averaged way gives up knowing where the crests are and follows only the strength and the direction of the
waves. Combined with the long-wave equations, it can compute the water levels and currents made by broken waves
([section 4](#surf)) over a wide area. The wave computation passes the radiation stress to the flow, and the flow
computation returns the depth and the velocity to the waves (**two-way coupling**). This combination is widely used to
compute currents on coasts and the movement of sand.[^xbeach]

<a id="difficulty"></a>

## 9. What is difficult on a computer

**1. The lengths of the waves differ by orders of magnitude.** Wind waves are tens of metres long, tides hundreds of
kilometres. Drawing the crests and troughs of both on the same grid would need fine cells over an absurdly wide area.

**2. The long-wave equations have no dispersion.** For ordinary tsunamis they are enough. But the front of a tsunami that
has travelled far over a shallow sea, or up a river, can split into a train of short waves. In 1983 a train of waves with a
period of about 10 seconds was caught on film.[^shuto09] The long-wave equations turn this into a single steep wall.

**3. The sea has to be cut off somewhere.** The seaward edge of the area to be computed is a line drawn by people. It has to
let waves from outside in and waves from inside out. If they bounce back at the edge, they keep running to and fro inside
the area. The side edges, where the coast is cut across, raise the same question: a wall there stops the current along the
shore.

**4. The surf zone is narrow.** The changes that raise the water level and drive the currents happen in a surf zone some
tens to hundreds of metres wide. On a coarse grid, both the place of breaking and the speed of the currents are off.

**5. Waves and currents change each other.** Waves make currents, and currents change the height and direction of waves.
Neither can be settled first, so the two are computed in turn until they balance. Near the places where a current stops the
waves, the answer is slow to settle. And when the waves are solved again only at long intervals, waves and currents can swing
to and fro from one solution to the next, so that a swaying grows that does not exist in reality.

**6. The first disturbance lingers.** If the sea is raised or the river released suddenly at the start of the computation,
the water of the bay or the river starts to sway with a fixed period. Cutting out the first 1.7 km of the example river
(mean depth 3.1 m) gives a period of 21 minutes. If the values are read before the swaying has died out, they are values in
the middle of a sway.

**7. Land and sea change places.** Tidal flats and beaches appear and disappear with every tide and every wave. The thin
water has to be followed without breaks, and without changing its amount.

**8. There are few records of days when things coincided.** It is hard to measure the currents in the surf zone or the waves
at a river mouth in the middle of a storm. Computations have to be checked against single phenomena or against experiments
in tanks.

<a id="encflow"></a>

## 10. ENCflow solves the long waves and adds the short waves as averages

ENCflow combines the first and the third way of [section 8](#methods) on the same grid.

![How ENCflow combines long and short waves, what is given from outside, and the features that use the same flow](../../figs/coastwave_encflow_en.svg)

- **Long waves and currents** are always solved with the same shallow water equations. Floods, tides, storm surges, tsunamis
  and the currents made by waves are not split into separate models. The water of the river and of the sea push against each
  other on the same grid, and the "not the sum of the parts" of section 7 comes out without any special setting.
- **Short waves** are added by writing [`fn_wavefield`](wavefield.md). It computes the height and direction averaged over
  many waves and passes the radiation stress of the waves to the flow (`wf_flow = 2`). The effect of the current on the
  waves can be included too (`f_wf_current = 1`).
- **Shorter long waves** (a tsunami whose front splits into a train of waves, waves made by landslides) need dispersion,
  which [`f_nonhydrostatic = 1`](nonhydrostatic.md) adds (**non-hydrostatic correction**).

The features for rain, sewers, groundwater, salt water, sediment, buildings, trees and debris use the same depth and
velocity. "The sewers on the day of a storm surge" or "trees swept away by a tsunami" become one computation when the
features that are needed are written side by side. Features that are not used add nothing to the computing time or the
memory.

### There are two ways to represent the sea

Before writing the settings, decide how to represent the sea, because the other settings depend on it.

| | A sea that only gives a level (sea mask) | A sea that is solved (ordinary cells) |
|---|---|---|
| How it is written | mark the sea cells with [`fn_sw`](geoinfo.md) and give the level with [`fn_tide`](tide.md) | put the height of the sea bed into the terrain and fill it with water up to the sea level with [`f_htype = 2`](initial.md) and `e0` |
| Flow inside the sea | not solved | solved |
| Suited to | flooding by storm surges and tides, tides that travel up a river, drainage of rain from a town | tsunamis, wind waves, currents on coasts and in harbours, sand on the sea bed |
| Seaward edge | not needed | a side that lets long waves out (**long-wave radiation**; [`f_bc_*` = 2](boundary.md#edge-boundaries-list_bound_edge)), or a line of cells whose level follows a time series (**prescribed water level cells**; [`&list_bound_stage`](boundary.md#prescribed-water-level-cells-list_bound_stage)) |
| Side edges, across the shore | walls (the default) will do | to let the current along the shore pass, use sides where "the same coast goes on outside" for both the flow and the waves (lateral Neumann; `f_bc_*` = 3 and `wf_bc_side` = 2), or join the north and south sides (**periodic boundary**; 4 for both). [How to choose](boundary.md#periodic-boundary-f_bc_n--f_bc_s--4) |
| Wind waves (`fn_wavefield`) | cells of the sea mask do not let waves pass | can be used |

**To compute a storm surge and high waves together, use a sea that is solved.** Give the level of the surge to the line of
cells along the seaward edge ([example below](#mouth)).

### Choosing the settings

| What you want to see | Sea | Main settings |
|---|---|---|
| flooding by storm surges and tides, tides that travel up a river | sea mask | [`fn_tide`](tide.md) with a time series of the tide plus the surge |
| rain in a town on the day of a storm surge | sea mask | `fn_tide`, rain [`fn_precip`](forcing.md), [sewers and their outfalls](gwflow.md), [pumps](structure.md) |
| salt wedge, salt water moving upstream | sea mask | `fn_tide` and [`fn_salt`](salt.md) |
| run-up of tsunamis (also in rivers) | solved | the source is a shape of the surface ([`f_htype = 3`](initial.md)), a movement of the sea bed ([`fn_bedmotion`](bedmotion.md)) or a time series of the level at the seaward edge. If the waveform near the coast is already known, it can also be given as a tide level to a sea mask |
| tsunamis that split into trains of short waves, waves made by landslides | solved | add [`f_nonhydrostatic = 1`](nonhydrostatic.md) to the above |
| wave heights and directions on a coast, shelter behind breakwaters | solved | [`fn_wavefield`](wavefield.md) |
| setup, longshore currents, rip currents | solved | add `wf_flow = 2` to the above. With walls at the side edges, no longshore current flows (table above) |
| waves on river mouths, tidal currents and rip currents | solved | add `f_wf_current = 1` to the above |
| sand carried by waves and currents | solved | the three routes of the [primer on sediment on coasts and at river mouths](coastal_sediment.md#encflow) |

### Symbols, settings and output

| Word on this page | Setting or output of ENCflow | Note |
|---|---|---|
| height of the waves offshore | `wf_hm0` (m) | the significant wave height on the seaward side of the grid, after the change by shoaling up to the depth there |
| period | `wf_trep` (s) | one representative period. If only the peak period is known, divide it by 1.1 |
| direction of the waves | `wf_dir` (degrees) | the direction **towards** which the waves travel. East is 0, north is 90 |
| spread of the direction | `wf_spread` (degrees) | default 20 |
| waves that change with time | `wf_val` | the time is in minutes |
| tide level, level of the surge | `tival` (sea mask), `fn_stage_val` (line of cells along the edge of a solved sea) | the time is in minutes in both |
| wave height | output `Wh0001…` | written when `fn_wavefield` is set |
| mean water level | output `E0001…` (`f_out_e = 1`) | the setup is read as the difference from a run without waves |
| current | output `u0001…`, `v0001…` (`f_out_u`, `f_out_v`) | with `wf_flow = 2`, the speed at which water is transported. It differs from what a current meter measures by the part that the waves carry |
| waves stopped by a current | `blocked` in the ledger `wavefield.csv` | with `f_wf_current = 1` |

<a id="mouth"></a>

### Overlapping everything at the example river mouth

At the example river mouth of [section 1](#scales) we overlap a flood of 400 m³/s, a storm surge of 1.5 m and waves 3 m high
with a period of 10 seconds. The sea (12 m deep) is to the west, the land to the east, and the river enters from the eastern
edge. The complete input is in the [example estuary_compound](../../../examples/estuary_compound/en/README.md) and can be run as
it is. The essential settings are these.

```
&list_sysparam
  dt = 0.5                       ! time step for a grid spacing of 10 m (s)
  tt = 5400                      ! 90 minutes
  fn_geoinfo   = '-'             ! terrain: sea bed, beach and river in one map of heights
  fn_initial   = '-'             ! reads &list_initial below
  fn_enc       = '-'             ! reads &list_enc below
  fn_boundary  = '-'             ! reads &list_bound_stage and &list_bound_inflow below
  fn_wavefield = '-'             ! reads &list_wavefield below
  f_out_e = 1                    ! write the water level
  …
/
&list_initial
  f_htype = 2
  e0      = 1.5                  ! start with the sea already at the level of the surge
/
&list_bound_stage
  fn_stage_cell(1) = 'cells_sea_dx10.txt'            ! cells "i j" of the column along the seaward edge
  stage_eta(1)     = 1.5                             ! sea level raised by the surge (m)
/
&list_bound_inflow
  fn_inflow_cell(1) = 'cells_river_storm_dx10.txt'   ! cells "i j" at the upstream end of the river
  inflow_val(:,1,1) =  0,   0.0                      ! flood: time (min) and discharge (m³/s)
  inflow_val(:,2,1) = 10, 400.0
/
&list_wavefield
  wf_bc_side   = 1, 0, 2, 2      ! west: waves come in / east: absorbing / north, south: the coast goes on
  wf_hm0       = 3.0
  wf_trep      = 10.0
  wf_dir       = 0.0             ! towards the east
  wf_flow      = 2               ! pass the radiation stress to the flow
  f_wf_current = 1               ! the current changes the waves
  dt_wave      = 60              ! interval at which the waves are solved again (s)
/
&list_enc
  wf_break_visc    = 1.0         ! the turbulence of breaking waves mixes the flow sideways
  f_diffusion_term = 2           ! the small eddy viscosity needed when waves and flow act on each other
  p_diffusion_nu   = 0.05
/
```

We compare this with runs in which one forcing after another is taken out. The river stands as follows (height above the usual
sea level, mean of the last 20 minutes).

| Forcing | At the mouth | 0.5 km upstream | 1 km upstream | 1.5 km upstream |
|---|---|---|---|---|
| flood only | 0.02 m | 0.46 m | 0.80 m | 1.11 m |
| high waves only | 0.25 m | 0.26 m | 0.26 m | 0.26 m |
| flood and high waves | 0.30 m | 0.63 m | 0.91 m | 1.18 m |
| flood and surge | 1.50 m | 1.57 m | 1.66 m | 1.77 m |
| surge and high waves | 1.64 m | 1.71 m | 1.71 m | 1.71 m |
| **all three** | **1.68 m** | **1.82 m** | **1.90 m** | **1.99 m** |
| sum of the three | 1.77 m | 2.22 m | 2.57 m | 2.87 m |

- **The river stands lower than the sum.** 1.5 km upstream it is 0.9 m lower. The rows "flood only" and "flood and
  surge" agree within 0.02 m with the levels from the formula used for the table of section 7.
- **The setup at the mouth is 8 % of the wave height offshore** (0.25 m). When the surge makes the mouth
  deeper, it drops to 5 % (0.14 m). Both are within the range of the measurements of section 6 (2 to 15 %).

![Wave height and flow around the river mouth: high waves only, flood and high waves, surge and high waves, all three](../../../examples/estuary_compound/en/figs/waves.webp)

*The colours are the wave height, the arrows the flow. The dashed line is the usual shoreline.*

| Forcing | Wave height on the beach (50 m seaward of the usual shoreline) | Wave height at the mouth | Wave height in the river (100 m upstream of the mouth) |
|---|---|---|---|
| high waves only | 1.0 m | 1.3 m | 0.9 m |
| flood and high waves | 1.0 m | 1.1 m | 0.6 m |
| surge and high waves | 1.8 m | 2.0 m | 1.5 m |
| **all three** | **1.8 m** | **2.0 m** | **1.4 m** |

- **The surge lets high waves onto the beach and into the river.** The wave height nearly doubled both on the beach and in
  the river.
- **The flood lowers the waves that enter the river,** because the waves steepen in front of the mouth and break there. When all
  three coincide, the surge wins: the waves in the river are 1.6 times as high as with high waves alone.

We try a tsunami on the same river. The level at the seaward edge is raised by 2 m and lowered again within 10 minutes, and we
read how far the river rises above the level just before the tsunami. In the river the front of the tsunami turns into a steep
step (a bore). With the default settings the error of the computation raises a spike in the first few cells of the step, and the
highest level comes out too high. These runs therefore have a viscosity that acts only at the front (`f_bore_visc = 1`, used
together with `f_adaptive_runge = 0`;
[ENC grid §6.5](encgrid.md#65-the-spike-at-the-front-of-a-bore-and-a-viscosity-that-acts-only-there)).

| River before the tsunami | 1 km upstream | 3 km upstream | 5 km upstream |
|---|---|---|---|
| no flow, sea at its usual level | 1.8 m | 0.9 m | does not arrive |
| flood (400 m³/s) | 1.9 m | 1.2 m | 0.4 m |
| sea 1 m higher (high tide) | 2.0 m | 1.3 m | 0.8 m |
| flood, and the sea 1 m higher | 2.2 m | 1.7 m | 1.1 m |

- **The deeper the river, the less the tsunami weakens on its way.** When flood and high tide coincide, the rise 3 km upstream is
  1.8 times as large, and even 5 km upstream, where the tsunami does not arrive otherwise, the river rises by 1 m.
- **Here the result is higher than the sum.** The highest level 3 km upstream is 3.8 m. Adding the rise in the
  river without flow (0.95 m) to the level on the day of the flood and the high tide (2.05 m) gives only 3.0 m.

A sum can overestimate and it can underestimate. Which way it goes has to be found out by computing the overlap.

**Add the pieces one at a time,** so that you can tell which one causes trouble.

1. Run the river flood alone and compare the level with a calculation by hand or with a one-dimensional formula.
2. Add the storm surge and check that the level at the seaward edge is the one you gave.
3. Run the high waves alone and compare the setup at the water's edge and the height at which they break with the values of
   [section 4](#surf).
4. Overlap everything and put it next to the runs in which one forcing is taken out.

**At the end, look at the time series of the water level.** With the two-way coupling of waves and currents, a
swaying that does not exist in reality can grow if the interval at which the waves are solved again (`dt_wave`) is long. At
the river mouth above, with the waves solved again every 300 seconds, the level at the mouth swayed with a period of 10
minutes and eddies lined up beside the jet. With 60 seconds it settled in about 40 minutes.

![Water level at the mouth against time for two intervals at which the waves are solved again](../../../examples/estuary_compound/en/figs/sway.svg)

*Water level at the mouth in the runs with all three. The swaying of the first 30 minutes comes from the waves and the flood that set in
at the start of the run, and it dies out little by little, as a real one would. The later swaying of the orange line has twice the
interval as its period and does not die out. It is made by the way of computing.*

### How the difficulties are dealt with

| Difficulty of section 9 | What ENCflow does | Explanation |
|---|---|---|
| 1 lengths that differ by orders of magnitude | only the long waves are drawn on the grid; the short waves are solved as averaged heights and directions | [explanation of the wave field](wavefield_models.md#1-position-and-overall-structure) |
| 2 no dispersion | added by `f_nonhydrostatic = 1`. For waves longer than 3 times the depth the error of the speed is within 3 %. The grid spacing has to be half the depth or smaller, and the computation takes 1.1 to 2.5 times as long | [non-hydrostatic correction](nonhydrostatic.md) |
| 3 the seaward edge | the long-wave radiation side (`f_bc_*` = 2) passes waves that hit it squarely. Part of the waves that hit it at an angle bounces back (17 % at 45°). Prescribed water level cells reflect the outgoing waves too. Either way, keep the edge away from what you want to see. For the side edges, see the table in [two ways to represent the sea](#there-are-two-ways-to-represent-the-sea) | [limits of the boundary conditions](boundary.md#what-it-cannot-do-and-the-limits-of-accuracy) |
| 4 a narrow surf zone | no special treatment. Take at least 10 cells across the surf zone as a rule of thumb (our own) and compare with a run at half the grid spacing. At the river mouth above, the river level differed by no more than 0.01 m between grids of 10 m and 20 m | — |
| 5 waves and currents | the waves are solved again every `dt_wave` seconds with the depth and the velocity of that time. With two-way coupling, shorten the interval from its default of 3600 s to about 60 s. A small eddy viscosity (`p_diffusion_nu`) and the mixing by breaking waves (`wf_break_visc`) hold back ripples of the size of a cell | [two-way coupling](wavefield.md#change-of-waves-by-currents-f_wf_current) |
| 6 the first disturbance | start from a surface close to the settled state (`e0`, or `f_htype = 3`). The radiation stress is built up over `wf_tramp` seconds. Check with a time series that the swaying has gone | [ramp-up of the force](wavefield.md#ramp-up-of-the-force-wf_tramp) |
| 7 land and sea that change places | thin water is treated in the same way as in a river flood | [primer on shallow water flow](shallow_water.md) |
| 8 few records | each phenomenon is compared with theory, experiments and field data, and what does not agree is shown as well. No comparison has been made yet with a day on which a surge, a flood and high waves coincided | [list of verifications and validations](../validation.md) |

<a id="examples"></a>

### Seeing it in the examples

![Highest water level, rise and time series 3 km upstream when a tsunami travels up the river](../../../examples/estuary_compound/en/figs/tsunami.svg)

*The tsunami computation above ([examples/estuary_compound](../../../examples/estuary_compound/en/README.md)). In (a) the solid
lines are the highest levels and the dashed lines the levels just before the tsunami.*

| Example | What is changed | What it shows |
|---|---|---|
| flood, storm surge, high waves and tsunami at a river mouth ([estuary_compound](../../../examples/estuary_compound/en/README.md)) | **Shows the difference.** One forcing after another is taken out | the three tables above: the river stands lower than the sum, and the tsunami goes higher than the sum |
| rain and storm surge in a low-lying town by the sea ([coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md)) | **Shows the difference.** With rain alone, or with the surge alone, the town does not flood. With both, 1.7 ha are flooded to a depth of 0.1 m or more, and 7.0 ha when the water table is high as well | the town floods although the sea does not overtop the dike. If the peak of the rain is 3 hours or more away from the peak of the surge, it does not flood |
| rip current at a gap in a bar ([rip_current](../../../examples/rip_current/en/README.md)) | **Shows the difference.** When the current is allowed to change the waves, the largest speed of the rip current drops from 0.89 m/s to 0.49 m/s | waves 1 m high offshore grow to 1.58 m on the rip current, break, and push it back |
| tide travelling up a river ([delaware_tide](../../../examples/delaware_tide/en/README.md)) | compared with the field. For the tide that reaches 214 km upstream from the mouth of the bay, the half-daily part is on average 0.94 times that observed at 9 stations (0.86 times with the default settings) | the main tide agrees. The 4-hourly part, which grows in shallow water, is too large (1.47 times) |
| basin experiments on longshore and rip currents ([longshore_lab](../../../examples/longshore_lab/en/README.md), [rip_current_lab](../../../examples/rip_current_lab/en/README.md)) | compared with experiments. The longshore current in the surf zone is 0.82 to 1.06 times the measurements, the rip current 60 to 89 % | the longshore current agrees, the rip current comes out weak |
| flume experiments of bores running up a river ([tsunami_meander](../../../examples/tsunami_meander/en/README.md)) | compared with experiments. The height of a bore whose front breaks agrees within 4 % with the long-wave equations | for a bore followed by a train of waves, the long-wave equations give no train, and with dispersion added the first wave comes out too high |
| the tsunami of 1993 at Okushiri Island ([okushiri_tsunami](../../../examples/okushiri_tsunami/en/README.md)) | compared with the field. The ratio of the run-up heights is 1.02 on average | the mean agrees, but single places scatter by a factor of about 1.5. In the valley with the highest run-up, 31.7 m, the computation gives only 19.3 m |

If this is your first run, start with those that finish quickly. [test/wfshoal](../../../test/wfshoal/en/README.md) (waves that grow in
shallow water) takes 20 seconds, [tsunami_town](../../../examples/tsunami_town/en/README.md) (a tsunami flowing into a town) 20 seconds with
4 threads, and [coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md) about 2 minutes per case with 4 threads.
To compute a coast or a river mouth of your own, copy the nearest example to a place of your own and change one thing at a time
([Tutorial 3](../../../tutorials/new_case/en/README.md#starting-from-a-case-other-than-chichibu)).

### Limits that remain in this computation

- **Single waves are not solved.** There is no run-up, no overtopping and no bending of waves into the shadow of a breakwater
  (diffraction). If the amount of water that comes over a revetment is known from another formula or an experiment, give it as a
  [source](boundary.md#internal-sources-list_bound_source) at that place.
- **There is one representative wave period.** Wind waves and swell cannot be told apart. When a current stops the waves, it stops
  all of them at once instead of the short ones first.
- **The wind does not build up waves.** The waves on the seaward side are given from observations or from a computation of the waves
  of the open sea.
- **The air pressure and the wind of a typhoon are not included.** The storm surge is given as a sea level. The part that the wind
  piles up inside the computed area does not appear.
- **The weakening of the waves by bed friction is not included unless you write it** (the default of `wf_fw` is 0). Waves that have
  entered the river travel on without weakening.
- **There is no example and no verification of the wave computation together with the dispersion correction** (`fn_wavefield` and
  `f_nonhydrostatic`). Writing both does not stop the run.
- **The river-mouth computation above has not been compared with an experiment or with the field.** It has been compared only with
  the theory of the river level under a flood and a surge, and with the range of the measured setup at river mouths.

<a id="limits"></a>

## 11. Limits of this kind of computation

As long as the flow is averaged over the depth and the waves are averaged, the following cannot be represented. This holds for
every computation of this kind, not only for ENCflow.

- **Single waves.** The force on a revetment, spray, run-up and overtopping are found with formulas made from experiments, with
  computations that solve every single wave, or with experiments in a tank.
- **The calmness inside a harbour.** It is decided by waves that bend into the shadow of the breakwaters and by waves that bounce to and
  fro between the quays.
- **Differences of the flow over the depth.** The return flow along the bed, the layers of fresh and salt water and the vertical
  circulation driven by the wind are supplied by formulas, or need a three-dimensional computation.
- **The ocean and wide seas.** For tsunamis that cross an ocean and for storm surges over a wide sea, the rotation and the curvature of
  the Earth, the air pressure and the wind matter. The result of a computation of the wide sea is taken over as the level at the
  seaward edge.
- **Where a rip current appears.** The bars and gaps of the sea bed move with every storm. The computation tells only the currents on the
  bed that was given.
- **The certainty of the waves and levels that are given.** People give the waves offshore, the tide, the source of the tsunami and the
  discharge of the river. The computation does not reduce their errors. Give not one but several cases, and show the result as a range.

<a id="summary"></a>

## 12. Summary

- The kind of a wave is decided by **the ratio of the depth to the wavelength**. Deeper than 1/2 it is a deep-water wave, shallower than
  1/20 a long wave, and in between an intermediate wave. For a tsunami even the Pacific Ocean is a shallow sea.
- Near the shore, wind waves shorten, turn, grow higher and break. After breaking, their height is decided by **the depth at that place**.
- Broken waves raise the water level at the shore (**setup**) and drive currents along the shore and back out to sea.
- Tides, storm surges and tsunamis are **long waves**, in which the water moves together from the bed to the surface. They move
  incomparably more water than wind waves.
- At a river mouth, the river flow, the tide, the waves and the tsunami change each other in the same water.
- **What happens together is not the sum of the parts.** The level under a flood and a surge was lower than the sum, and the tsunami going
  up the river was higher than the sum.
- ENCflow solves the long waves with the shallow water equations and adds the short waves as averages. Floods, storm surges, tsunamis and
  high waves can be combined with rain, sewers, groundwater, salt water and sand **on the same depth and velocity**.
- Run-up, overtopping, diffraction and the growth of waves by the wind are not included.

[Back to the figure of section 1](#scales) · [Primer on shallow water flow](shallow_water.md) · [Primer on sediment on coasts and at river mouths](coastal_sediment.md) · [Coastal wave field](wavefield.md) · [Tide and sea surface](tide.md) · [Boundary conditions](boundary.md) · [Example estuary_compound](../../../examples/estuary_compound/en/README.md) · [Example coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md)

---

<a id="words"></a>

## Addendum: similar words sorted out

### A.1 Different uses of "shallow"

| Word | Meaning |
|---|---|
| intermediate wave | a wave in water between 1/2 and 1/20 of its wavelength deep, between deep-water waves and long waves. In Japanese it is called *senkai-ha*, literally "shallow-sea wave" |
| long wave (shallow-water wave) | a wave in water shallower than 1/20 of its wavelength. The Japanese "shallow-sea wave" is not the English "shallow-water wave", which is easily confused when reading books in both languages |
| shallow water equations | the equations of long waves. "Shallow" means shallow compared with the wavelength, so they can be used for a tsunami that crosses a sea 4,000 m deep |
| shoaling | the change of the height and length of a wave when the depth changes |

### A.2 The speed of the wave and the speed of the water

The speed of a wave is the speed at which the crest advances. The water itself usually moves much more slowly. In a long wave it is about
the wave speed times "rise of the sea surface ÷ depth".

| Tsunami | Speed of the wave | Speed of the water |
|---|---|---|
| sea 1 m higher in 4,000 m of water | 200 m/s | 0.05 m/s |
| sea 3 m higher in 10 m of water | 10 m/s | 3 m/s |

A ship offshore hardly notices a tsunami that passes. Near the shore the water itself flows as fast as a river in flood.

### A.3 What the water level is made of

| Word | Meaning |
|---|---|
| astronomical tide | the level computed from the tide alone |
| surge residual | the observed level minus the astronomical tide: the size of a storm surge or a tsunami |
| setup | the part by which broken waves raise the mean level near the shore |
| run-up height (of waves) | the height to which waves run up a slope, measured from the calm sea level and including the setup |
| run-up height (of a tsunami) | the height of the highest place that a tsunami reached on land |
| inundation depth | the height from the ground to the water surface |

At a revetment on the day of a storm surge, the astronomical tide, the residual, the setup and the run-up lie on top of each other. As
[section 7](#interaction) shows, when one of them changes, the others change as well.

### A.4 Bores and trains of waves

| Word | Meaning |
|---|---|
| bore | a front at which the level rises suddenly like a step |
| breaking bore | a bore whose front advances while breaking |
| undular bore | a bore whose front is followed by a train of short waves |
| soliton fission | the splitting of the front of a tsunami into a train of short waves. It happens when the tsunami travels far over a gently sloping shallow sea |

The long-wave equations give only the step. The train of waves needs dispersion ([section 8](#methods)).

### A.5 Names of slow oscillations

| Word | Meaning |
|---|---|
| infragravity waves | waves with periods of 30 seconds to a few minutes made by the strong and weak groups of wind waves |
| secondary undulation | an oscillation of the water of a bay or harbour with a period of a few to some tens of minutes. The tide is taken as the main oscillation, hence "secondary" |
| seiche | the oscillation of the water of a lake or bay with a period set by its shape. Many secondary undulations are this oscillation, built up by waves from outside |

### A.6 Names for wave height, period and the currents near the shore

The significant wave height and the peak period, the direction of waves, the differences between longshore current, return flow, rip
current and tidal current, and the surf zone and the swash zone are explained in the
[addendum of the primer on sediment on coasts and at river mouths](coastal_sediment.md#words).

### A.7 Words of this page and of the ENCflow documents

| Word on this page | Documents and settings of ENCflow |
|---|---|
| computation that averages the waves (phase-averaged) | wave field (`fn_wavefield`) |
| speed at which water is transported, speed that a current meter measures | Lagrangian mean velocity, Eulerian mean velocity |
| two-way coupling of waves and currents | wave–current coupling (`wf_flow` ≥ 1 and `f_wf_current = 1`) |
| cells where the water of the river comes in | segment inflow (`&list_bound_inflow`) |
| sea that only gives a level, sea that is solved | cells of the sea mask (`sw = 1`), ordinary cells |

## References

[^munk50]: Munk, W. H. (1950): Origin and generation of waves. *Proceedings of the 1st Conference on Coastal Engineering*, 1–4. doi:10.9753/icce.v1.1. (ocean waves sorted by period, with limits at 30 s, 5 min, 12 h and 24 h)
[^jmawave]: Japan Meteorological Agency: About waves (in Japanese). <https://www.data.jma.go.jp/kaiyou/db/wave/comment/elmknwl.html> (highest of 100 and of 1,000 waves, wave height in front of a wall, swell from distant typhoons)
[^cem]: US Army Corps of Engineers (2002): *Coastal Engineering Manual*. EM 1110-2-1100, Part II, Chapter 1. (Table II-1-1; the limit of long waves is depth ÷ wavelength = 1/20)
[^sumi24]: Sumi, H., Arita, M., Takemura, T. and Nakamura, T. (2024): [Easy coastal environmental engineering] (in Japanese). Rikotosho, Tokyo. (Section 2.1.2; the limit of long waves is depth ÷ wavelength = 1/25)
[^dd91]: Dean, R. G. and Dalrymple, R. A. (1991): *Water Wave Mechanics for Engineers and Scientists*. World Scientific, Singapore. (formula of the wave speed and its simple forms for deep-water and long waves)
[^kg72]: Komar, P. D. and Gaughan, M. K. (1972): Airy wave theory and breaker height prediction. *Proceedings of the 13th International Conference on Coastal Engineering*, 405–418. doi:10.9753/icce.v13.20. (formula of the breaker height; the coefficient 0.39 comes from three sets of laboratory data and one set from a beach)
[^lhs64]: Longuet-Higgins, M. S. and Stewart, R. W. (1964): Radiation stresses in water waves; a physical discussion, with applications. *Deep-Sea Research*, 11, 529–562.
[^gt81]: Guza, R. T. and Thornton, E. B. (1981): Wave set-up on a natural beach. *Journal of Geophysical Research*, 86(C5), 4133–4137. doi:10.1029/JC086iC05p04133. (from the abstract)
[^lh70]: Longuet-Higgins, M. S. (1970): Longshore currents generated by obliquely incident sea waves: 1. *Journal of Geophysical Research*, 75(33), 6778–6789. doi:10.1029/JC075i033p06778. (from the abstract)
[^nws]: National Weather Service: Rip Current Science. <https://www.weather.gov/safety/ripcurrent-science> (typically 1 to 2 feet per second, up to 8 feet per second)
[^stockdon06]: Stockdon, H. F., Holman, R. A., Howd, P. A. and Sallenger, A. H. Jr. (2006): Empirical parameterization of setup, swash, and runup. *Coastal Engineering*, 53, 573–588. doi:10.1016/j.coastaleng.2005.12.005.
[^bertin18]: Bertin, X., de Bakker, A., van Dongeren, A. et al. (2018): Infragravity waves: from driving mechanisms to impacts. *Earth-Science Reviews*, 177, 774–799. doi:10.1016/j.earscirev.2018.01.002. (from the abstract)
[^jmatyph]: Japan Meteorological Agency: Storm surges caused by typhoons (in Japanese). <https://www.jma.go.jp/jma/kishou/know/typhoon/4-1.html> (rise due to low pressure, sea level at Osaka on 4 September 2018)
[^jmataka]: Japan Meteorological Agency: Storm surges (in Japanese). <https://www.data.jma.go.jp/kaiyou/db/tide/knowledge/tide/takashio.html> (the wind set-up grows as the square of the wind speed)
[^jmafaq]: Japan Meteorological Agency: Frequently asked questions about tsunamis (in Japanese). <https://www.jma.go.jp/jma/kishou/know/faq/faq26.html> (tsunamis come again and again; run-up of 40.1 m in 2011)
[^jmaabiki]: Nagasaki Local Meteorological Observatory: Abiki (secondary undulations) (in Japanese). <https://www.data.jma.go.jp/nagasaki-c/shosai/knowledge/abiki/abiki.html> (the seiche of Nagasaki Bay on 31 March 1979)
[^hoitink16]: Hoitink, A. J. F. and Jay, D. A. (2016): Tidal river dynamics: implications for deltas. *Reviews of Geophysics*, 54(1), 240–272. doi:10.1002/2015RG000507. (from the abstract)
[^noaaest]: NOAA National Ocean Service: Classifying Estuaries: By Water Circulation. <https://oceanservice.noaa.gov/education/tutorial_estuaries/est05_circulation.html>
[^tolkova16]: Tolkova, E. and Tanaka, H. (2016): Tsunami bores in Kitakami River. *Pure and Applied Geophysics*, 173(12), 4039–4054. doi:10.1007/s00024-016-1351-7.
[^tanaka14]: Tanaka, H., Kayane, K., Adityawan, M. B., Roh, M. and Farid, M. (2014): Study on the relation of river morphology and tsunami propagation in rivers. *Ocean Dynamics*, 64, 1319–1332. doi:10.1007/s10236-014-0749-y. (from the abstract)
[^tsuji91]: Tsuji, Y., Yanuma, T., Murata, I. and Fujiwara, C. (1991): Tsunami ascending in rivers as an undular bore. *Natural Hazards*, 4, 257–266. doi:10.1007/BF00162791. (from the abstract)
[^nguyen07]: Nguyen, X. T., Tanaka, H. and Nagabayashi, H. (2007): Wave setup at river and inlet entrances during the low pressure system in 2006. *Proceedings of Coastal Engineering, JSCE*, 54, 321–325. doi:10.2208/proce1989.54.321. (from the abstract)
[^wahl15]: Wahl, T., Jain, S., Bender, J., Meyers, S. D. and Luther, M. E. (2015): Increasing risk of compound flooding from storm surge and rainfall for major US cities. *Nature Climate Change*, 5, 1093–1097. doi:10.1038/nclimate2736.
[^tolkova13]: Tolkova, E. (2013): Tide–tsunami interaction in Columbia River, as implied by historical data and numerical simulations. *Pure and Applied Geophysics*, 170, 1115–1126. doi:10.1007/s00024-012-0518-0. (from the abstract)
[^hw07]: Horsburgh, K. J. and Wilson, C. (2007): Tide–surge interaction and its role in the distribution of surge residuals in the North Sea. *Journal of Geophysical Research*, 112(C8), C08003. doi:10.1029/2006JC004033. (from the abstract)
[^zijlema11]: Zijlema, M., Stelling, G. and Smit, P. (2011): SWASH: an operational public domain code for simulating wave fields and rapidly varied flows in coastal waters. *Coastal Engineering*, 58, 992–1012.
[^shi12]: Shi, F., Kirby, J. T., Harris, J. C., Geiman, J. D. and Grilli, S. T. (2012): A high-order adaptive time-stepping TVD solver for Boussinesq modeling of breaking waves and coastal inundation. *Ocean Modelling*, 43–44, 36–51.
[^swan]: Booij, N., Ris, R. C. and Holthuijsen, L. H. (1999): A third-generation wave model for coastal regions: 1. Model description and validation. *Journal of Geophysical Research*, 104(C4), 7649–7666.
[^xbeach]: Roelvink, D., Reniers, A., van Dongeren, A., van Thiel de Vries, J., McCall, R. and Lescinski, J. (2009): Modelling storm impacts on beaches, dunes and barrier islands. *Coastal Engineering*, 56, 1133–1152.
[^shuto09]: Shuto, N. and Fujima, K. (2009): A short history of tsunami research and countermeasures in Japan. *Proceedings of the Japan Academy, Series B*, 85(8), 267–275. doi:10.2183/pjab.85.267. (the train of waves at the front, filmed during the tsunami of the 1983 Sea of Japan earthquake)
