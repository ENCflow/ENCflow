# delaware_tide — The tide travelling up the Delaware River, compared with the harmonic constants of NOAA stations

> English mirror of examples/delaware_tide/README.md. The Japanese file is the master copy.

[日本語](../README.md)

When the ocean tide enters a narrow river from a wide bay, it changes shape as it travels upstream. Where the river narrows, the range grows;
friction at the bed reduces it; and the tide arrives later the farther upstream one goes. In shallow water the wave also deforms, and out of
the tide of about 12 hours grow parts with half (6 hours) and a third (4 hours) of its period. They give the tide in a river its typical
shape, with a quick rise and a long fall.

On the Delaware River in the eastern United States the tide travels up to Trenton, 214 km from the mouth of the bay[^drbc], and the range at
the upper end is larger than in the bay. Stations of the National Oceanic and Atmospheric Administration (NOAA) line the river, and the tide
separated into parts of fixed period (tidal constituents) is published for each of them.

This example gives only the tide of a station in the upper bay, computes the tide over the 150 km of river above it, and compares the
constituents with the stations upstream. The question is **how well the amplification, the lag and the parts that grow in shallow water are
reproduced without tuning the roughness, and what causes the differences**. The roughness is a single value chosen beforehand from the
literature (0.025); it was not changed after seeing the results. Runs with 0.020 and 0.030 show how much the roughness matters.

**Summary of the results**:

- @@

**Contents**

- [The river and the stations](#the-river-and-the-stations)
- [How the input is made](#how-the-input-is-made)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Causes of the differences](#causes-of-the-differences)
- [Comparison with other models](#comparison-with-other-models)
- [Points to note when computing the tide in a river](#points-to-note-when-computing-the-tide-in-a-river)
- [What the model does not represent, and limits of accuracy](#what-the-model-does-not-represent-and-limits-of-accuracy)
- [Sources and terms of use of the data](#sources-and-terms-of-use-of-the-data)
- [Related documents](#related-documents)
- [References](#references)

## The river and the stations

![The computed area and the stations, and the width and depth along the river](figs/setup.webp)

In the figure, (a) is the computed area, and (b) and (c) are the width and the depth along the distance from the downstream boundary. The
width shrinks from 11 km at the boundary to 0.8 km at Philadelphia, 100 km upstream, and to 0.4 km at the upper end (two cells of the 200 m
grid). The depth changes little, because a navigation channel is dredged.

**Tidal constituents** are the single waves of fixed period whose sum is the tide. Each is given by two numbers (harmonic constants): its
amplitude and its lag behind a fixed time. This example uses the following seven.

| Constituent | Period (h) | Origin |
|---|---:|---|
| M2 | 12.42 | Semidiurnal tide of the Moon; most of the tide in this river |
| S2, N2 | 12.00, 12.66 | Semidiurnal tides of the Sun and of the changing distance of the Moon |
| K1, O1 | 23.93, 25.82 | Diurnal tides |
| M4 | 6.21 | Grows out of M2 in shallow water, mainly because the depth and the width change with the tide[^dong] |
| M6 | 4.14 | Grows out of M2 in shallow water, mainly because friction is proportional to the square of the velocity[^dong] |

Nine stations are compared. The constants of the stations come from different periods.

| Station | Distance from the boundary (km) | Period of the constants | M2 amplitude (m) | M2 lag (h) | M4 (m) | M6 (m) | Mean sea level (m) |
|---|---:|---|---:|---:|---:|---:|---:|
| Ship John Shoal (boundary) | 0 | 2016–2020 | 0.813 | 0 | 0.034 | 0.020 | — |
| Reedy Point | 35 | 2016–2020 | 0.761 | 1.3 | 0.052 | 0.031 | −0.015 |
| Delaware City | 37 | 2016–2020 | 0.767 | 1.4 | 0.063 | 0.033 | — |
| Marcus Hook | 67 | 2010–2014 | 0.778 | 2.6 | 0.091 | 0.036 | 0.050 |
| Philadelphia | 97 | 2016–2020 | 0.826 | 3.9 | 0.083 | 0.050 | 0.118 |
| Bridesburg | 105 | 2016–2020 | 0.860 | 4.2 | 0.074 | 0.050 | — |
| Tacony-Palmyra | 110 | 2002–2003 (12 months) | 0.887 | 4.4 | 0.078 | 0.049 | — |
| Burlington | 127 | 2016–2020 | 0.999 | 4.9 | 0.117 | 0.030 | — |
| Newbold | 140 | 2016–2020 | 1.078 | 5.1 | 0.149 | 0.065 | — |
| Trenton | 149 | 1987–1991 | 1.120 | 5.1 | 0.175 | 0.090 | 0.188 |

The lag is measured from the station at the boundary. The mean sea level is that of 1983–2001, above the vertical datum NAVD88 (— where it is
not published). The figures also show, with a different mark, three stations whose constants are old or come from records of 29 days
(Paulsboro 1978, Pier 11 1955, Fieldsboro 1984). They are left out of the averages of the ratios.

@@@
