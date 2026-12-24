# Choosing the drag of trees and forests (supplement to geographic information)

> English mirror of docs/users_guide/vegetation.md. The Japanese file is the master copy.

[Back to the geographic information chapter](geoinfo.md) | [Back to the user's guide index](../users_guide.md)

This page gives the steps to set the values of the drag of trees and forests (`fn_vegdrag1`–`3`,
`fn_vegtop1`–`3`, `f_vegsub`) of the [geographic information chapter](geoinfo.md#drag-of-trees-and-forests)
from the stand data of the trees (stem density, diameter at breast height, tree height, crown base height and so
on). It has in mind flood-defence forests, riparian forests in channels, and coastal forests against tsunamis. The
implementation is in `src/m_vegdrag.f90` and `src/m_geoinfo.f90`; the design history is in developer.md §188 (in
Japanese).

**Contents**

1. [What it represents](#1-what-it-represents)
2. [Making C_D·a from stand data](#2-making-c_da-from-stand-data)
3. [Layer heights](#3-layer-heights)
4. [Choosing the drag coefficient C_D](#4-choosing-the-drag-coefficient-c_d)
5. [Conversion from the tree-group permeability coefficient K](#5-conversion-from-the-tree-group-permeability-coefficient-k)
6. [Submerged vegetation](#6-submerged-vegetation)
7. [Porosity](#7-porosity)
8. [Roughness of the forest floor](#8-roughness-of-the-forest-floor)
9. [Typical values](#9-typical-values)
10. [Combination with driftwood](#10-combination-with-driftwood)
11. [Limitations and accuracy](#11-limitations-and-accuracy)
12. [Verification cases](#12-verification-cases)

## 1. What it represents

The form drag of groups of rigid trees (the drag from the pressure difference behind trunks, branches, leaves and
roots) is represented by the **drag density** $`C_D a`$ (1/m) of up to three layers divided by the height above
the ground. $`a`$ is the frontal area per unit volume (the area facing the flow; m²/m³), and $`C_D`$ is the drag
coefficient. Layer $`k`$ occupies the heights $`z_{k-1} < z \le z_k`$ above the ground ($`z_0 = 0`$). The drag
integrated over a water column of depth $`h`$ is

```math
D(h) = \sum_{k} (C_D a)_k \,\max\bigl(0,\ \min(h, z_k) - z_{k-1}\bigr)
```

and a term $`-R(h)\,\lvert V\rvert\,V`$ enters the velocity equation. While the water surface is below the top
$`z_\mathrm{top}`$ of the highest layer with drag, the coefficient is

```math
R(h) = \frac{D(h)}{2h} \quad (\mathrm{1/m})
```

(for fully submerged vegetation see [6](#6-submerged-vegetation)). In uniform flow through a forest whose trunks
emerge from the water, without porosity, the balance is

```math
g S = \frac{g n^2 V^2}{h^{4/3}} + \frac{1}{2} C_D a V^2
```

which is the same as the drag formula for flow in vegetation (Nepf 2012[^nepf12]). The drag is computed per edge
as the average of $`R`$ of the two cells of the edge at the edge depth. An edge at the margin of a forest gets half
the resistance of an inner edge (half of the control volume of the edge lies in the forest). Set $`C_D a`$ to 0 in
cells without trees.

There are four ways to represent trees, to be used according to the target.

| Representation | Suited to | Input |
|---|---|---|
| Include them in the roughness (Manning's n) | when only the size of the resistance matters, regardless of its change with depth | fn_rn |
| Drag of trees and forests (this page) | forest belts, riparian forests in channels, coastal forests and others whose resistance changes with depth, with a vertical structure of crowns or roots | fn_vegdrag1–3, fn_vegtop1–3 |
| Drag of building clusters | buildings (a volume impermeable to water that reduces the storage) | fn_gv, fn_bb |
| Put them outside the domain mask | dense forests through which hardly any water flows (such as dense bamboo groves) | fn_mask |

- Included in the roughness, the resistance decreases with depth as $`h^{-4/3}`$. The drag of trees does not depend
  on the depth (a forest of trunks only) or increases when the water enters the crowns, so the trend is opposite in
  computations over a wide range of depths.
- It is added independently of the drag of building clusters. When buildings and forest share a cell, give both.
  The porosity does not multiply the drag of trees and forests ([7](#7-porosity)).
- The extent of the trees is represented in units of raster cells. Give a forest belt narrower than a cell as the
  average $`C_D a`$ over the cell (the value times the fraction of the cell covered by forest). A check on grids on
  which the forest is little more than one cell along the flow is in "Coarse grids that do not resolve the houses" of
  the [breach_forest example](../../../examples/breach_forest/en/README.md#coarse-grids-that-do-not-resolve-the-houses).

## 2. Making C_D·a from stand data

The $`C_D a`$ rasters are made in preprocessing (the model has no function to make the values from species or
stand age). There are three ways.

**From the trunks** (the trunk layer; the most basic form)

```math
a = \sum_i N_i D_i
```

$`N_i`$ is the stem density of diameter class $`i`$ (stems/m²) and $`D_i`$ the trunk diameter (m); use the
diameter at breast height. Multiply by $`C_D`$ to get $`C_D a`$ ([4](#4-choosing-the-drag-coefficient-c_d)). For
example, a 50-year-old Japanese black pine stand (0.3 stems/m², diameter at breast height 0.15 m; Table 1 of
Harada and Kawata 2005[^harada05]) has $`a = 0.045`$ 1/m and, with $`C_D = 1`$, $`C_D a = 0.045`$ 1/m (computed
for this guide).

**From the drag coefficient of a single tree** (layers including branches and leaves)

Tanaka et al. (2007) expressed the drag of a single tree by a coefficient based on the diameter at breast height
$`b_\mathrm{ref}`$

```math
C_{D\text{-}all} = C_{D\text{-}ref}\,\frac{1}{h}\int_0^h \frac{b(z)}{b_\mathrm{ref}}\,\frac{C_D(z)}{C_{D\text{-}ref}}\,dz = C_{D\text{-}ref}\,\alpha\,\beta
```

($`b(z)`$ is the frontal width at height $`z`$, $`\alpha`$ the effect of the branches and $`\beta`$ that of the
leaves; as given in PWRI Technical Memorandum No. 4177[^pwri10]). With one layer up to the depth $`h`$,
$`C_D a = C_{D\text{-}ref}\,\alpha\beta\,N\,b_\mathrm{ref}`$. For tsunamis 3–5 m high, $`\alpha\beta`$ is 1.3 for
Casuarina, 2 for cashew, 3 for mangrove (Rhizophora) and 3.5 for Pandanus (Tanaka 2011[^tanaka11]).
$`\alpha\beta`$ changes with depth, so use the value at the expected depth.

**From a calibrated tree-group permeability coefficient K** ($`C_D a = 2g/K^2`$;
[5](#5-conversion-from-the-tree-group-permeability-coefficient-k))

**Roots, understory and bamboo**

- The prop roots of mangroves (Rhizophora) take most of the frontal area, and the $`C_D a`$ of the layer up to the
  root height is larger than that of the trunk layer. Estimate the frontal area at each height from the number and
  diameter of the roots. The model of Tomiczek et al. (2020)[^tomiczek20] has roots attached around the trunk, with
  the height and spread of the roots taken from field surveys. The procedure that makes $`C_D a`$ of each layer from
  the root shape of this model is in the [tsunami_mangrove example](../../../examples/tsunami_mangrove/en/README.md).
- For understory trees and shrubs, make a lower layer from the number and diameter of the stems (or the fraction of
  frontal area of the shrub community).
- For bamboo groves dense with branches and leaves from the ground, increase $`C_D a`$ of the lower layer, or put
  them outside the domain mask if hardly any water flows through them.

**Sources of stand data**

- Forest registers and forest inventory records (species, stand age, stem number, diameter at breast height, tree
  height)
- The National Census on River Environments (vegetation maps, extents of communities) and surveys of trees in
  channels
- Canopy height from airborne laser scanning (the difference of the surface and terrain models), usable for the top
  of the tree-height layer
- Field tree-by-tree surveys (stem number, diameter at breast height, crown base height)

## 3. Layer heights

There are up to three layers, and $`C_D a`$ is constant within a layer. Divide them according to the vertical
structure.

| Forest | Layer 1 | Layer 2 | Layer 3 |
|---|---|---|---|
| Pine forest (coastal forest, flood-defence forest) | trunks (ground to crown base) | crowns (crown base to tree height) | — |
| Mangrove | prop roots (ground to root height) | trunks | crowns |
| Riparian forest (willows and others) | understory and shrubs | trunks | crowns |
| Forest counted by trunks only (water not reaching the crown base) | trunks (top omitted) | — | — |

- The top of layer $`k`$ is given by `fn_vegtop<k>` (height above the ground; m). The bottom of layer $`k`$ is the
  top of layer $`k-1`$.
- The top of the highest layer can be omitted. That layer is then infinitely tall and never submerged (the default
  form for a forest of trunks only).
- Guide values for crown base and tree height: in willows in channels, the crown base is about 0.4 of the tree
  height (read from a figure of Hokkaido Regional Development Bureau 2011[^hkd11]). The crown base of Japanese black
  pine stands is 0.5–2.5 m (stand age 10–50 years; Harada and Kawata 2005[^harada05]).
- At the start of the computation, cells in the domain are checked for $`C_D a \ge 0`$ and for layer tops up to
  the highest layer with drag that are not below 0 and do not decrease in layer order (a layer with drag is higher
  than the top of the layer below); otherwise the computation stops. Missing values (−9999 and the like) left in a
  top raster stop it here. Give values for the top of a layer without drag too, as it is the bottom of the layer
  above.

**When the crowns are much denser than the trunks**

When the $`C_D a`$ of the crown layer is more than 3 times that of the trunk layer, the friction slope at a fixed
discharge (the water-surface slope balancing the resistance) increases with depth once the water surface enters the
crowns (the condition without the bed friction; derived for this guide). The same discharge can then have two or
more uniform-flow depths, and the computation settles on one of them depending on the history of discharge and depth
(a property of the equations; the layer configuration of [test/vegdrag](../../../test/vegdrag/en/README.md) avoids
this with crowns 2 times the trunks).

A disturbance of the downstream water level (a backwater rise or a drawdown) decays upstream by $`1/e`$ over a
distance of about $`(1 - F_r^2)/\lvert\partial S_f/\partial h\rvert`$ ($`F_r`$ is the Froude number and $`S_f`$ the
friction slope at the same discharge). For flow through a forest with uniform drag it is $`(1 - F_r^2)\,h/(2S)`$,
5/3 times that of flow with bed friction only at the same depth and slope ($`(1 - F_r^2)\,3h/(10S)`$) (without the
bed friction; derived for this guide). When the water surface enters crowns denser than the trunks, the friction
slope changes little with depth and this distance becomes longer still (without bound as the crowns approach
3 times the trunks). The influence of the downstream boundary then reaches far upstream and the flow takes longer
to become steady, so extend the computational domain from the reach of interest to the downstream end by several
times this distance or more.

## 4. Choosing the drag coefficient C_D

| Target | C_D | Source |
|---|---|---|
| trunks in the field (Re = 10⁴–10⁵) | 1.0–1.2 | 1.2 in the simple formula of the river-channel planning manual[^shokusei12]; $`C_{D\text{-}ref}`$ of Tanaka et al. is 1.0[^pwri10] |
| a single tree with branches and leaves (based on the diameter at breast height) | $`C_{D\text{-}ref}\,\alpha\beta`$ = 1.3–3.5 | Tanaka 2011[^tanaka11] (tsunamis 3–5 m high) |
| dense laboratory cylinder arrays | 1–4.5 (depends on porosity and Re) | Tanino and Nepf 2008[^tanino08], Cheng and Nguyen 2011[^cheng11], Sonnenwald et al. 2019[^sonnenwald19] |
| broken or fallen trees | about 0.2 | Tanaka 2012[^tanaka12] (comparison with inundation marks on the Sendai plain in 2011) |

- To reproduce an experiment, use the values given in the paper of that experiment. Fits for laboratory arrays can
  be dimensional formulas containing the diameter (Sonnenwald et al. 2019) and cannot be extrapolated to the
  thickness of trunks in the field.
- The $`C_D a`$ of a crown layer is fixed together with the way the frontal area is estimated (the total leaf area
  or the projected area of the crown). Use a $`C_D`$ obtained with the same estimate.
- For a sensitivity computation of $`C_D`$, multiply the rasters by a constant in preprocessing.

## 5. Conversion from the tree-group permeability coefficient K

Japanese river-channel planning uses the tree-group permeability coefficient $`K`$ (m/s), which expresses the
velocity in a forest as $`u = K\sqrt{I}`$ (the simple formula of the river-channel planning manual[^tebiki02],
$`K = \sqrt{2g/(C_d a_w)}`$, $`a_w = N D_m`$, $`C_d = 1.2`$; as quoted in the river vegetation management
report[^shokusei12]). This is the drag balance of a forest with emergent trunks, $`gI = \tfrac{1}{2} C_d a_w u^2`$,
itself, and converts as

```math
C_D a = \frac{2g}{K^2}
```

| K (m/s) | 10 | 20 | 40 | 80 |
|---|---|---|---|---|
| C_D·a (1/m) | 0.196 | 0.049 | 0.012 | 0.0031 |

- A calibrated $`K`$ is an average over a reach. Examples are 10–80 m/s in the Tone River (Fukuoka et al.
  2007[^fukuoka07]), 40–65 m/s in the Edo River and 10–30 m/s in the Watarase and Omoi Rivers (Nakai et al.
  2010[^nakai10]).
- Two-dimensional computation in practice (Fukuoka et al. 2007, Nays2DH of iRIC) counts the drag as
  $`\tfrac{1}{2} C_D a \min(h, h_v)\,\lvert u\rvert u`$ ($`h_v`$ is the tree height). To reproduce a computation
  that gives $`K`$ for one layer including the crowns, set the top of layer 1 to the tree height and
  `f_vegsub = 0` ([6](#6-submerged-vegetation)).
- The quasi-two-dimensional equivalent roughness of the manual treats the crowns as a dead zone (removed from the
  flow section) once the depth exceeds the crown base (as quoted in the river vegetation management
  report[^shokusei12]). ENCflow represents the crowns by drag with a crown layer (not as a dead zone).

## 6. Submerged vegetation

When all layers are submerged ($`h > z_\mathrm{top}`$), fast flow passes over the canopy. `f_vegsub` selects how
this is treated in the depth-averaged equations.

**f_vegsub = 1 (default; Baptist et al. 2007[^baptist07])**

```math
C_r = \frac{1}{\sqrt{1/C_b^2 + D(z_\mathrm{top})/(2g)}} + \frac{\sqrt{g}}{\kappa}\ln\frac{h}{z_\mathrm{top}},
\qquad R(h) = \frac{\max\bigl(0,\ g/C_r^2 - g/C_b^2\bigr)}{h}
```

$`C_b = h^{1/6}/n`$ is the Chézy coefficient of the bed and $`\kappa = 0.41`$. It includes the logarithmic flow
above the canopy and joins the formula for emergent vegetation at $`h = z_\mathrm{top}`$. It is one of the
vegetation formulas of Delft3D (trachytope 153; checked in the Delft3D-FLOW manual[^delft3d]). In a comparison of
vegetation resistance formulas (Vargas-Luna 2016[^vargasluna16]), the formulas of Baptist, Klopstra and van Velzen
behaved similarly, and that of Stone and Shen fitted worst. Making $`C_b`$ from Manning's $`n`$ is our own
combination (Delft3D gives $`C_b`$ as a constant). When the vegetation part is negative ($`C_r`$ exceeds $`C_b`$ in
sparse, deeply submerged vegetation), it is set to 0.

**f_vegsub = 0 (drag up to the vegetation top)**

```math
R(h) = \frac{D(z_\mathrm{top})}{2h}
```

The same treatment as $`\min(h, h_v)`$ in Japanese two-dimensional practice (Fukuoka et al. 2007, Nays2DH). It
counts the drag inside the canopy with the depth-averaged velocity, so it overestimates the resistance more, the
deeper the submergence.

The ratio of the uniform-flow velocities of the two formulas (Baptist / drag up to the vegetation top; slope 1/1000,
n = 0.03, vegetation height 1 m; computed for this guide) is as follows.

| C_D·a (1/m) | h = 1.5 m | 2 m | 3 m | 5 m |
|---|---|---|---|---|
| 1.0 | 1.70 | 2.20 | 2.91 | 3.79 |
| 0.2 | 1.32 | 1.55 | 1.87 | 2.27 |
| 0.05 | 1.18 | 1.30 | 1.47 | 1.68 |

They differ only above the vegetation height, which matters for low vegetation (reeds, shrubs, young trees) and for
large floods that submerge the crowns.

## 7. Porosity

The volume fraction of the trunks is $`\phi = \sum_i N_i \pi D_i^2/4`$. In forests $`\phi`$ is 0.001–0.01 (0.0053
for the black pine stand above), and its effect on the storage and the passage ratio of edges is below 1 %, so no
porosity is given.

- For dense arrays ($`\phi > 0.01`$; laboratory cylinder arrays, dense prop roots), give $`1 - \phi`$ in `fn_gv`. Do
  not give `fn_bb` (so that no building drag is added).
- With `fn_gv`, the velocity is the velocity between the trunks (the pore velocity), and the uniform-flow balance is
  $`(1-\phi)\,g S = (1-\phi)\,g n^2 V^2/h^{4/3} + \tfrac{1}{2} C_D a V^2`$. A $`C_D`$ defined with the pore
  velocity (Tanino and Nepf 2008) can be used as it is. The added mass enters through the same coefficient as for
  buildings, `cm` ([ENC grid](encgrid.md) §5). `cm` is uniform over the domain; the potential-flow value of an
  isolated cylinder is 1.
- Without `fn_gv`, the velocity is $`q/h`$. Read a $`C_D`$ defined with the pore velocity as $`C_D/(1-\phi)^3`$
  (1.37 times at $`\phi = 0.1`$; our own derivation).

A forest of trunks can also be represented by the building mechanism alone (`fn_gv` = $`1-\phi`$,
`fn_bb` = $`\phi/a`$, `cd` = $`C_D`$, `kk` = 1). In uniform flow this gives the same equation as above, which
configuration house of [test/vegdrag](../../../test/vegdrag/en/README.md) checks. It cannot, however, represent the
change with depth (crowns, submergence), and `cd` and `kk` are uniform over the domain.

## 8. Roughness of the forest floor

Set Manning's n of cells with the drag of trees and forests to the value of the forest floor. The forest-floor
roughness $`n_b`$ of the river-channel planning manual is 0.03 without undergrowth and 0.04 with undergrowth (as
quoted in the river vegetation management report[^shokusei12]). The "forest 0.1–0.15" of the
[roughness guide of the geographic information chapter](geoinfo.md#roughness-manning-coefficient) includes the
resistance of the trees in n, and using it together with the drag of trees and forests counts the trees twice.

- Low vegetation such as grass and reeds can be included in n or given as a layer about 1 m high. For low
  vegetation that gets submerged, a layer brings in the formulas of [6](#6-submerged-vegetation).
- Giving the same vegetation both here and in the vegetation establishment of landform change (the dynamic roughness
  of the [sediment chapter](geomorph.md)) counts it twice.
- In runs in which the sand of the forest floor moves, give the shear that the turbulence in the trunk wakes adds to the sand
  as `fn_vegturb` (&list_geomorph), a raster of the coefficient computed from the same stand data (N, D, $`C_D`$)
  ([sediment-transport explanation](sediment.md#turbulence-in-the-wakes-of-stems-fn_vegturb)). The resistance of the flow
  does not change. In a forest whose floor is protected by grass, litter and roots and cannot be scoured, set the soil depth
  `sd` to 0.

## 9. Typical values

| Forest or experiment | Stem density N (stems/m²) | Diameter D (m) | a (1/m) | φ | Source |
|---|---|---|---|---|---|
| Japanese black pine coastal forest (stand age 50 years) | 0.3 | 0.15 | 0.045 | 0.0053 | Table 1 of Harada and Kawata 2005[^harada05] |
| Mangokurin (mainly Japanese red pine; about 500 trees with girth ≥ 60 cm at eye height, about 15 ha) | 0.0033 | 0.3–0.4 (assumed) | 0.0010–0.0013 | — | description by the Kofu River and National Highway Office[^mangoku] |
| cylinder array on the floodplain of a field-scale channel | 5.56 | 0.05 | 0.278 | 0.0109 | Ji et al. 2026[^ji26] |
| model of a flood-defence forest (flood-flow experiment) | 115 | 0.01 | 1.15 | 0.0091 | Shigeeda et al. 2002[^shigeeda02] |
| mangrove model (1/16 scale; trunks only) | 31 | 0.013 | 0.40 | 0.0041 | Tomiczek et al. 2020[^tomiczek20] |

- The values of a and φ were computed for this guide from N and D of the sources (a and φ of Shigeeda et al. 2002
  and φ of Ji et al. 2026 are the values of the sources).
- N of Mangokurin is computed from the number of trees and the area, and the diameter is an illustration assuming
  0.3–0.4 m for trees with girth ≥ 60 cm. Counting the large pines only gives a small $`a`$: with $`C_D = 1.2`$,
  $`K`$ is 110–130 m/s and the equivalent n of the trees at a depth of 2 m stays at 0.012–0.014 (combined with the n
  of the floor as a root sum of squares; computed for this guide). The understory and shrubs and the effect of the
  landforms such as the open levees may be larger, which cannot be settled without a stand survey.
- N of the mangrove model is computed from the spacing given in the paper (0.17 m cross-shore and 0.19 m alongshore,
  staggered; the 43 trees/m² in the text of the paper does not agree with this spacing). The prop roots take most of
  the frontal area, and $`a`$ of the trunks only is part of the resistance. The
  [tsunami_mangrove example](../../../examples/tsunami_mangrove/en/README.md) estimates the frontal area of the roots
  as parabolas and sets $`C_D a`$ of three layers up to 0.076 m, 0.152 m and 0.26 m above the ground to 2.29, 1.55 and
  0.40 /m ($`C_D = 1`$).
- The array of cylinders in the field-scale flume is computed by the
  [floodplain_forest example](../../../examples/floodplain_forest/en/README.md) with $`C_D a = 0.278`$ /m (one
  layer, $`C_D = 1`$), comparing the water levels and the lateral distributions of velocity with the measurements.
- The model of a flood-defence forest is computed by the
  [breach_forest example](../../../examples/breach_forest/en/README.md) with $`C_D a = 1.49`$ /m (one layer,
  $`C_D = 1.29`$ of the paper), comparing the spread of the flooded area and the depths and velocities with the
  measurements.

## 10. Combination with driftwood

- Capture of driftwood by a forest is given by `fn_dwtrap` (the distribution of the capture ratio) of the
  [driftwood chapter](driftwood.md#capture-and-jamming-at-structures-fn_dwtrap). It is an input separate from
  the drag of trees and forests.
- The source of driftwood (the standing volume `wst`) is also a separate input. To use the same forest both as drag
  and as a source of driftwood, make both rasters.
- The loss of trees by scour of the forest floor or by the force of the flow, with the weaker drag and the wood that becomes
  driftwood, is computed by [Trees washed out and overturned](vegloss.md) (`fn_vegloss`). Without it the drag remains even in
  cells whose standing trees were carried away by the rules of the driftwood chapter.

## 11. Limitations and accuracy

- **Mixing at the forest margin**: the momentum exchange by large eddies in the shear layer between a forest and the
  main channel is represented only weakly by the zero-equation eddy viscosity of the
  [diffusion term](diffusion.md). The tendency is to overestimate the velocity in the main channel and underestimate
  that in the forest. In the [floodplain_forest example](../../../examples/floodplain_forest/en/README.md), raising
  the eddy-viscosity coefficient α from the default 0.068 to 0.3 brings the lateral distribution of velocity in the
  main channel upstream of the forest closer to the measurements, and makes the velocity in the forest and the fall
  of the water level larger.
- **Checks of the resistance set from stand data**: for the forest of cylinders on the floodplain of a field-scale
  flume (the [floodplain_forest example](../../../examples/floodplain_forest/en/README.md)), $`C_D a`$ set from the
  dimensions of the cylinders with $`C_D = 1`$ gives 3 times the measured velocity in the forest. $`C_D`$ that fits
  the measured water surface slope and velocity in the forest is 2.6 to 15, and the cause cannot be decided from the
  data ("Mismatch of the velocity in the forest" of the example). In the flume experiment of model
  mangroves and a tsunami (the [tsunami_mangrove example](../../../examples/tsunami_mangrove/en/README.md)), the
  values set from the dimensions give a time variation of the depth behind the forest that agrees with the
  measurements, with the maximum depth 6 to 17 % smaller. In the experiment with a levee-breach flood flow and a
  model flood-defence forest (the [breach_forest example](../../../examples/breach_forest/en/README.md)),
  $`C_D a`$ of the paper reproduces the delay of the tip of the flooded area and the reduction of the velocity
  downstream of the forest caused by the forest (with $`C_D = 1`$ of a single cylinder they are about 20 % smaller,
  and with $`C_D a`$ doubled 1.5 to 1.7 times as large). It does not reproduce the increase of the depth downstream of
  the forest or the flow spreading sideways near the gate. On 10 and 25 cm grids with the houses represented by porosity, the delay of
  the tip and the reduction of the velocity still appear, but the effects of the forest on the flow away from it
  hardly appear.
- **Vertical structure**: the flow beneath the crowns (flow with velocities separated in the vertical) and the vertical
  mixing by the turbulence of the trunk wakes are not represented.
- **Sediment in submerged vegetation**: the bed shear is computed with the depth-averaged velocity, so it is
  overestimated inside submerged vegetation. The vegetation drag does not enter the bed shear (as for buildings).
- **Sediment inside a forest**: the effect of the turbulence of the trunk wakes, which makes the sand of the bed move more
  easily, enters only when `fn_vegturb` is given. In a forest with a trunk diameter of 20 cm and 0.1 trees/m² the shear on
  the sand (computed with a grain roughness of 0.012) becomes about 5 times as large at a depth of 3 m, so a run without it
  underestimates the erosion of a forest floor of bare sand and overestimates the reduction of the sand by the forest (the
  [tsunami_deposit example](../../../examples/tsunami_deposit/en/README.md), a coastal section with a tsunami). The formula
  is an extrapolation of flume experiments with thin cylinders; the local scour around single trunks and the protection of
  the sand by roots and undergrowth are not included ([limits](sediment.md#turbulence-in-the-wakes-of-stems-fn_vegturb)).
- **Flexible vegetation**: the reduction of resistance by the bending of reeds and willow branches (a decrease with
  a power of the velocity) is not included. The resistance is overestimated in floods with high velocities.
- **Variation of C_D**: the variation of $`C_D`$ with Re and porosity is represented by the values given.
- **Failure of trees**: without `fn_vegloss` trees never fall, and the resistance is overestimated in large tsunamis and
  floods (the [tsunami_treeloss example](../../../examples/tsunami_treeloss/en/README.md) puts runs with and without the loss
  of trees side by side). The limits with it are in the chapter
  [Trees washed out and overturned](vegloss.md#what-it-cannot-do-and-the-limits-of-accuracy).
- **Waves**: the damping of wind waves and swell by vegetation is not treated (outside the
  [coastal wave field chapter](wavefield.md)).
- **Impact and inertia**: the impact pressure of breaking waves and the unsteady inertia force are outside the
  shallow water equations (the added mass enters only when `fn_gv` is given).
- **Grid**: the extent of a forest is represented in units of cells. When a forest belt is only a few cells wide,
  the half resistance of the margin edges affects the result.
- **Grid system**: not available with STG (`f_gridsystem = 1`); the computation stops at startup.
- **Output**: the vegetation rasters are not written (check the input rasters in GIS).

## 12. Verification cases

- [test/vegdrag](../../../test/vegdrag/en/README.md): a test comparing the uniform flow in a vegetated channel with
  the balance solution of the momentum equation (one trunk layer, trunks and crowns, the two formulas for
  submerged vegetation, combination with porosity, agreement with the building mechanism), and the backwater of a
  forest belt of finite length with the solution of the one-dimensional gradually varied flow equation (two grids).

## References

[^nepf12]: Nepf, H. M. (2012): Flow and transport in regions with aquatic vegetation. *Annual Review of Fluid Mechanics*, 44, 123–142. doi:10.1146/annurev-fluid-120710-101048.
[^tanino08]: Tanino, Y. and Nepf, H. M. (2008): Laboratory investigation of mean drag in a random array of rigid, emergent cylinders. *Journal of Hydraulic Engineering*, 134(1), 34–41.
[^cheng11]: Cheng, N.-S. and Nguyen, H. T. (2011): Hydraulic radius for evaluating resistance induced by simulated emergent vegetation in open-channel flows. *Journal of Hydraulic Engineering*, 137(9), 995–1004.
[^sonnenwald19]: Sonnenwald, F., Stovin, V. and Guymer, I. (2019): Estimating drag coefficient for arrays of rigid cylinders representing emergent vegetation. *Journal of Hydraulic Research*, 57(4), 591–597.
[^baptist07]: Baptist, M. J., Babovic, V., Rodríguez Uthurburu, J., Keijzer, M., Uittenbogaard, R. E., Mynett, A. and Verwey, A. (2007): On inducing equations for vegetation resistance. *Journal of Hydraulic Research*, 45(4), 435–450. (Not read in full; the formula was checked against the Delft3D-FLOW manual and Vargas-Luna 2016.)
[^delft3d]: Deltares: Delft3D-FLOW User Manual, version 4.07.03, §9.11.2 (trachytope 153).
[^vargasluna16]: Vargas-Luna, A. (2016): PhD thesis, TU Delft, Appendix A (comparison of vegetation resistance formulas).
[^tebiki02]: Japan Institute of Construction Engineering (ed.) (2002): 河道計画検討の手引き (manual for river-channel planning). Sankaido. (In Japanese. Not read in full; the simple formula for K, the forest-floor roughness and the equivalent roughness with the crowns as a dead zone were checked through quotations in the river vegetation management report of 2012.)
[^shokusei12]: River Environment Research Institute (2012): 河川植生管理論 (river vegetation management). Report No. 31, pp. 52, 61–62. (In Japanese. The forest roughness method, typical stem densities and diameters.)
[^fukuoka07]: Fukuoka, Fujisawa and Onuma (2007): Advances in River Engineering (河川技術論文集), 13. (In Japanese. The drag term of tree groups in two dimensions and the calibrated K of 10–80 m/s in the Tone River.)
[^nakai10]: Nakai et al. (2010): Advances in River Engineering (河川技術論文集), 16, 431. (In Japanese. The tree-group permeability coefficient K of several rivers.)
[^harada05]: Harada and Kawata (2005): Annuals of Disas. Prev. Res. Inst., Kyoto Univ., 48C. (In Japanese. Stand tables of Japanese black pine by stand age and the equivalent roughness.)
[^hkd11]: Hokkaido Regional Development Bureau (2011): guideline for trees in river channels (in Japanese; figure 5-4 of stem density, diameter at breast height and crown base of willow forests).
[^pwri10]: International Centre for Water Hazard and Risk Management, Public Works Research Institute (2010): Technical Memorandum of PWRI No. 4177 (guideline for coastal forests that attenuate tsunamis; in English). (The definition of C_D-all and α β of Tanaka et al. 2007, C_D-ref = 1.0.)
[^tanaka11]: Tanaka, N. (2011): a chapter in an InTech book (α β of tropical species; tsunamis 3–5 m high).
[^tanaka12]: Tanaka, N. (2012): Effectiveness and limitations of coastal forest in large tsunami: Conditions of Japanese pine trees on coastal sand dunes in tsunami caused by Great East Japan Earthquake. *Journal of Japan Society of Civil Engineers, Ser. B1 (Hydraulic Engineering)*, 68(4), II_7–II_15. doi:10.2208/jscejhe.68.II_7 (coastal forests on the Sendai plain in 2011, C_d = 0.2 of broken trees)
[^tseng21]: Tseng, C.-Y. and Tinoco, R. O. (2021): A two-layer turbulence-based model to predict suspended sediment concentration in flows with aquatic vegetation. *Geophysical Research Letters*, 48(3), e2020GL091255. doi:10.1029/2020GL091255. (Eqs. (25) and (27). Eq. (25) is from Tanino, Y. and Nepf, H. M. (2008): *Journal of Fluid Mechanics*, 600, 339–371. Checked in the accepted manuscript.)
[^mangoku]: Kofu River and National Highway Office, Kanto Regional Development Bureau, MLIT: description page and booklet of Mangokurin (in Japanese; about 500 trees, about 15 ha).
[^ji26]: Ji et al. (2026): data of vegetation experiments in a field-scale compound channel of KICT. Zenodo, doi:10.5281/zenodo.19063367 (CC BY 4.0; the paper is under review).
[^shigeeda02]: Shigeeda, M., Akiyama, J. and Kobayashi, T. (2002): Control of flood flows by placing flood retarding plantations. Advances in River Engineering (河川技術論文集), 8, 133–138. doi:10.11532/river.8.0_133 (In Japanese.)
[^tomiczek20]: Tomiczek, T., Wargula, A., Lomonaco, P., Goodwin, S., Cox, D., Kennedy, A. and Lynett, P. (2020): Physical model investigation of mid-scale mangrove effects on flow hydrodynamics and pressures and loads in the built environment. *Coastal Engineering*, 162, 103791. doi:10.1016/j.coastaleng.2020.103791. (Data: DesignSafe PRJ-3218, doi:10.17603/ds2-j0j1-5827.)
