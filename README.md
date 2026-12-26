# Pneumalab

<p align="center">
  <img alt="ci" src="https://github.com/youssef-volt/pneumalab/actions/workflows/ci.yml/badge.svg">
</p>

An air cylinder and the valve that feeds it. The force is the same as any fluid's and nothing else is:
the air's spring is the pressure it happens to be at, the valve chokes above a pressure ratio of 0.53,
and the air itself is the expensive part of the machine. Nothing here was measured - the bore, the
stroke, the supply and the valve's area are plausible values for a small air cylinder, and every one
of them is a number you supply.

```bash
python3 bench.py                       # every table below, and the page
python3 tests/test_pneumalab.py        # 105 checks
```

The workflow in `.github/workflows/ci.yml` runs both of those on every push: it deletes `results/` and
`docs/`, rebuilds them, requires the README and the page back byte for byte and `results/bench.json`
back to a relative 1e-9, then runs the 105 checks. The badge above is that run. Nothing to install:
standard library only.

## Force

`F = p A`, and the rod costs the retract direction its area - 14% of the force here, which is why a
32 mm cylinder pulls 414 N where it pushes 483.

```bash
python3 -c "import bench; print(bench.force_markdown(bench.force_rows()))"
```
```
<!-- force:start -->
| supply | bore area | push | pull | rod costs |
| ---: | ---: | ---: | ---: | ---: |
| 2 bar | 8.04 cm2 | 161 N | 138 N | 14% |
| 4 bar | 8.04 cm2 | 322 N | 276 N | 14% |
| 6 bar | 8.04 cm2 | 483 N | 415 N | 14% |
| 8 bar | 8.04 cm2 | 643 N | 553 N | 14% |
<!-- force:end -->
```

## The gas spring is the pressure

An oil's bulk modulus is a property of the oil. Air's is `gamma p`, so the same cylinder is a spring
whose stiffness is the supply pressure times the area squared over the volume - and a cylinder that is
emptying gets softer as it empties. This is the whole reason a pneumatic axis is a soft one.

```bash
python3 -c "import bench; print(bench.spring_markdown(bench.spring_rows()))"
```
```
<!-- spring:start -->
| supply | air bulk modulus | gas spring | 1 kg | 5 kg | 20 kg |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 bar | 2.8 bar | 922 N/m | 4.8 Hz | 2.2 Hz | 1.1 Hz |
| 4 bar | 5.6 bar | 1843 N/m | 6.8 Hz | 3.1 Hz | 1.5 Hz |
| 6 bar | 8.4 bar | 2765 N/m | 8.4 Hz | 3.7 Hz | 1.9 Hz |
| 8 bar | 11.2 bar | 3686 N/m | 9.7 Hz | 4.3 Hz | 2.2 Hz |
<!-- spring:end -->
```

## The hose is volume, before it is anything else

The gas spring is `gamma p A^2 / V`, so the first thing a line between the valve and the cylinder does
is add to `V`. A metre of 6 mm hose holds 28.3 cm3 against this cylinder's 145, so it is 16% of the air
the piston is squeezing, 16% off the spring and 8% off the frequency - and it is air that has to be
made and dumped on every cycle, 30 J of it at 6 bar against the chamber's 155.

```bash
python3 -c "import bench; print(bench.hose_markdown(bench.hose_rows()))"
```
```
<!-- hose:start -->
| hose length | the line's air | of the trapped air | gas spring | of the bare spring | frequency, 20 kg | air to fill it, each cycle |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.0 m | 0.0 cm3 | 0.0% | 2765 N/m | 1.000 | 1.87 Hz | 0 J |
| 0.5 m | 14.1 cm3 | 8.9% | 2519 N/m | 0.911 | 1.79 Hz | 15 J |
| 1.0 m | 28.3 cm3 | 16.3% | 2314 N/m | 0.837 | 1.71 Hz | 30 J |
| 2.0 m | 56.5 cm3 | 28.0% | 1989 N/m | 0.720 | 1.59 Hz | 60 J |
| 5.0 m | 141.4 cm3 | 49.3% | 1400 N/m | 0.507 | 1.33 Hz | 151 J |
<!-- hose:end -->
```

Five metres of line halves the spring, 2765 to 1400 N/m, and takes the frequency from 1.9 to 1.3 Hz on
20 kg - the difference between a stiff little axis and a soft one, bought with nothing but the length
of the plumbing. The row at zero length is the spring table's 6 bar row, which is the check that this
is the same cylinder and not a second one.

What the volume does not do is slow the air down. This is a lumped volume, and the wave that travels in
a line is a separate question: the quarter wave of a metre of air is 86 Hz at 343 m/s, forty-six times
this axis's frequency, so the lumped volume is the right model at these speeds - but it is a model, and
the line's own inertia is not in it. Cushioning at the end of the stroke is still absent.

## The valve chokes, and that is the speed limit

Below a pressure ratio of `(2/(gamma+1))^(gamma/(gamma-1))` = 0.528 the flow through the valve stops
depending on the downstream pressure at all: the throat is at sonic velocity and the mass flow is set
by the upstream pressure alone. Above it the flow falls away as the downstream pressure approaches the
supply. So a cylinder exhausting to atmosphere is choked and its speed does not depend on how hard it
is working, while one working against a rising back-pressure slows down as that pressure comes up.

```bash
python3 -c "import bench; print(bench.flow_markdown(bench.flow_rows()))"
```
```
<!-- flow:start -->
| downstream | pressure ratio | regime | mass flow | piston speed |
| ---: | ---: | --- | ---: | ---: |
| 1.0 bar | 0.17 | choked | 1.13 g/s | 230 mm/s |
| 2.0 bar | 0.33 | choked | 1.13 g/s | 230 mm/s |
| 3.0 bar | 0.50 | choked | 1.13 g/s | 230 mm/s |
| 4.5 bar | 0.75 | subsonic | 1.00 g/s | 203 mm/s |
| 5.5 bar | 0.92 | subsonic | 0.64 g/s | 131 mm/s |
<!-- flow:end -->
```

## The valve's gain, which is flat until the chamber comes up to the supply

The flow table says the speed is the same at 1 bar in the chamber as at 3. That is a statement about
the flow; the statement about a controller is its derivative. An orifice's flow is exactly linear in
its area while it is choked, so the gain from spool movement to mass flow is one number over the
whole choked half of the stroke - and then it is not, because the same orifice is subsonic once the
chamber is above 0.53 of the supply.

```bash
python3 -c "import bench; print(bench.valve_gain_markdown(bench.valve_gain_rows()))"
```
```
<!-- valve_gain:start -->
| chamber pressure | pressure ratio | regime | the valve's gain | against the choked gain |
| ---: | ---: | --- | ---: | ---: |
| 1.0 bar | 0.17 | choked | 1133 kg/s per m2 | 1.00x |
| 2.0 bar | 0.33 | choked | 1133 kg/s per m2 | 1.00x |
| 3.0 bar | 0.50 | choked | 1133 kg/s per m2 | 1.00x |
| 4.5 bar | 0.75 | subsonic | 1001 kg/s per m2 | 0.88x |
| 5.5 bar | 0.92 | subsonic | 645 kg/s per m2 | 0.57x |

The choked rows are one number to the digit - 1133 kg/s per square metre of valve, the same
at 1.0 bar in the chamber as at 3.0 - because a choked orifice's flow is linear in its area
and the downstream pressure does not enter it. That is the half of the stroke a fixed gain
is right on. Above the 0.53 ratio the flow becomes subsonic and the gain falls away: 0.88x
at 4.5 bar and 0.57x at 5.5 bar against the choked value, because the orifice is being asked
to pass air into a chamber that is nearly at the supply. So the same spool movement that
gives one speed at the bottom of the stroke gives 0.57 of it at the top, and a controller
with one gain is either slow at the bottom or hot at the top. What this file still does not
have is the loop itself - this is the plant's gain, not a tuned axis.
<!-- valve_gain:end -->
```

This is the half of the Limits' "nothing about control" that needs no loop to state. A pneumatic axis
that spends its stroke between 1 bar and 5.5 bar asks its valve for the same command and gets 57% of
the flow at the top of the stroke that it got at the bottom, so a controller with one gain is either
slow at the bottom or hot at the top - and that is before any of the other things that vary, the
trapped volume growing as the piston moves and the air's bulk modulus being its own pressure. What is
still absent is the loop: this is the plant's gain, not a tuned axis, and the file still has no valve
command, no position feedback and nothing to say about how such an axis would hold a position.

## The silencer on the exhaust, which is an orifice in series with the valve

The Limits say there is no silencer on the exhaust. A silencer is a restriction, and a restriction
behind a valve is not one area: the same mass flow goes through both, so the pressure between them
settles where the two agree, and either one may be choked while the other is not. That is why the
answer is neither "the smaller orifice wins" nor "half the area, half the speed".

```bash
python3 -c "import bench; print(bench.silencer_markdown(bench.silencer_rows()))"
```
```
<!-- silencer:start -->
| silencer, as a multiple of the valve's area | 1.0 mm2 valve | 2.0 mm2 valve | 4.0 mm2 valve |
| ---: | ---: | ---: | ---: |
| none | 0.198 m/s (100%) | 0.395 m/s (100%) | 0.790 m/s (100%) |
| 4.00x | 0.198 m/s (100%) | 0.395 m/s (100%) | 0.790 m/s (100%) |
| 2.00x | 0.198 m/s (100%) | 0.395 m/s (100%) | 0.790 m/s (100%) |
| 1.00x | 0.160 m/s (81%) | 0.319 m/s (81%) | 0.638 m/s (81%) |
| 0.50x | 0.093 m/s (47%) | 0.187 m/s (47%) | 0.373 m/s (47%) |
| 0.25x | 0.049 m/s (25%) | 0.097 m/s (25%) | 0.195 m/s (25%) |

A silencer four times the valve's area costs nothing - 100% of the bare valve's speed -
because the valve is choked and the silencer only has to pass what the valve already limits.
Once the silencer is within a factor of a few of the valve it bites, and the column is the
same number on every valve size: 81% at parity, 47% at half the area and 25% at a quarter.
That is the scaling result and it is not obvious: the loss is a function of the area ratio
alone, because the two orifices share the same gas and the same discharge coefficient, so
the intermediate pressure scales with the upstream pressure and the valve's size cancels. A
silencer is therefore chosen against the valve's area and not against the flow. The bare
valve is the control in the first row, and it has to reproduce the single-orifice formula to
the digit - which is what the bisection on the intermediate pressure is checked on before
any of the rest of the table means anything.
<!-- silencer:end -->
```

So a silencer is specified against the valve's own area rather than against the flow, and the rule is
that it costs nothing until it is within a factor of a few of the valve and then costs a great deal: at
parity the axis keeps 81% of its speed, at half the area 47%, at a quarter 25%. The Limits entry for
the valve now says the silencer is priced and that what is still absent is a real element's flow curve,
which is a manufacturer's measurement and not an orifice.

## What the air costs

Compressing air is the part of a pneumatic system nobody puts on the drawing. Isothermal compression
of a cubic metre to a pressure takes `p ln(p/p_atm)`, which is 1.07 MJ at 6 bar - and a real
compressor is 50 to 70% efficient on top of that, so the number below is the floor.

```bash
python3 -c "import bench; print(bench.energy_markdown(bench.energy_rows()))"
```
```
<!-- energy:start -->
| supply | per m3 at that pressure | per litre | in kWh |
| ---: | ---: | ---: | ---: |
| 2 bar | 136.0 kJ | 136.0 J | 0.0378 |
| 4 bar | 549.3 kJ | 549.3 J | 0.1526 |
| 6 bar | 1067.2 kJ | 1067.2 J | 0.2964 |
| 8 bar | 1653.0 kJ | 1653.0 J | 0.4592 |
<!-- energy:end -->
```

## What the seal costs, and the pressure below which the cylinder does not move

The Limits say there is no friction and that a real air cylinder's friction is a large fraction of
its force at low pressure. It is a fraction at every pressure, and that is the point: a seal has a
breakaway force that does not care how hard the cylinder is pushing, plus a part that grows with the
force it is holding. So the useful force is `F - (coulomb + fraction F)`, and there is a supply below
which nothing is left at all.

```bash
python3 -c "import bench; print(bench.friction_markdown(bench.friction_rows()))"
```
```
<!-- friction:start -->
| supply | theoretical push | seal friction | useful push | delivered |
| ---: | ---: | ---: | ---: | ---: |
| 0.5 bar | 40 N | 22 N | 18 N | 45% |
| 1.0 bar | 80 N | 24 N | 56 N | 70% |
| 2.0 bar | 161 N | 28 N | 133 N | 83% |
| 4.0 bar | 322 N | 36 N | 286 N | 89% |
| 6.0 bar | 483 N | 44 N | 438 N | 91% |
| 8.0 bar | 643 N | 52 N | 591 N | 92% |

A seal of 20 N of breakaway plus 5% of the force it is holding leaves nothing below 0.26 bar, whatever the load is: 20 N against an area of 8.04 cm2.
<!-- friction:end -->
```

The two coefficients are supplied, like everything else here: 20 N of breakaway and 5% of the force
being held. What follows from them does not depend on their exact values in kind. The fraction the
cylinder actually delivers climbs with pressure - 45% at half a bar, 83% at two, 92% at eight - so a
cylinder chosen on its theoretical force is over-sized by a factor that depends entirely on the
pressure it runs at. And the pressure where the delivered force reaches zero is
`coulomb / (A (1 - fraction))`, 0.26 bar here, which is a property of the seal and the bore and not of
the load: no amount of load, and no amount of air, makes a cylinder move below it.

## The exponent between the two cases, and which way they err

The Limits call the model isothermal, say a real cylinder sits between isothermal and adiabatic, and
claim that isothermal is the optimistic case for the force and the pessimistic one for the energy. The
first half is right and the second is not, and this is the table that says so. The gas spring is
`n p A^2 / V` with `n` the polytropic exponent, so it is a straight line in `n`; the work of expanding
a trapped volume and the work of making the air are not.

<!-- polytropic:start -->
| exponent n | gas spring | frequency, 20 kg | work from one expansion | work to make the air |
| ---: | ---: | ---: | ---: | ---: |
| 1.0 (isothermal) | 4.4 kN/m | 2.4 Hz | 34.3 J | 180 kJ/m3 |
| 1.1 | 4.8 kN/m | 2.5 Hz | 33.2 J | 196 kJ/m3 |
| 1.2 | 5.3 kN/m | 2.6 Hz | 32.2 J | 210 kJ/m3 |
| 1.3 | 5.7 kN/m | 2.7 Hz | 31.2 J | 223 kJ/m3 |
| 1.4 (adiabatic) | 6.1 kN/m | 2.8 Hz | 30.2 J | 235 kJ/m3 |
<!-- polytropic:end -->

The spring goes up 38% from one end to the other - 4.4 to 6.1 kN/m, 2.4 to 2.8 Hz on 20 kg - and that
is the optimistic-for-force half: at `n = 1` the chamber the piston is compressing pushes back less
than a real one does, so the model flatters the useful force. The energy goes the other way from what
the Limits say. One expansion of the last half-stroke delivers 34.3 J at `n = 1` and 30.2 J at
`n = 1.4`, and making the air costs 180 kJ per cubic metre of free air isothermally against 235
adiabatically: in both cases the isothermal column is the *larger* work out and the *smaller* cost in,
so the isothermal model is optimistic for the energy as well, not pessimistic. A real cylinder sits
between the two rows, which means its spring is up to 38% stiffer than this file's, its expansion
delivers up to 12% less, and its air costs up to 30% more to make.

The last column is per cubic metre of free air at atmospheric, single stage with no intercooling,
which is the number compressor datasheets are quoted in; the energy section's table is per cubic metre
at pressure, so the two differ by the pressure ratio and are not to be compared directly.

## Two chambers, and the spring that is only there with the valve shut

Every stiffness above is one chamber's. A double-acting cylinder has two, and the piston is the wall
between them: move it by `x` and one chamber loses `A1 x` while the other gains `A2 x`, so their
pressures move in opposite directions and both of them push the piston back. The two gas springs are
in parallel and they add,

```
k = n p1 A1^2 / V1 + n p2 A2^2 / V2
```

which is `two_chamber_stiffness_n_per_m`. The table is both ports shut, at mid-stroke, on this
cylinder: 32 mm bore, 12 mm rod, 200 mm stroke, 88 cm3 on the bore side and 76 cm3 on the rod side.

```bash
python3 -c "import bench; print(bench.two_chamber_markdown(bench.two_chamber_rows()))"
```
```
<!-- two_chamber:start -->
| the two chambers | gas spring | frequency, 20 kg | 100 N of extra load moves it | over the one-chamber figure |
| --- | ---: | ---: | ---: | ---: |
| 6.0 / 6.0 bar | 11.4 kN/m | 3.8 Hz | 8.8 mm | 4.13 |
| 3.0 / 3.0 bar | 5.7 kN/m | 2.7 Hz | 17.5 mm | 2.07 |
| 6.0 / 1.0 bar | 7.0 kN/m | 3.0 Hz | 14.2 mm | 2.54 |
| 6.0 / 0.5 bar | 6.6 kN/m | 2.9 Hz | 15.2 mm | 2.38 |
<!-- two_chamber:end -->
```

Both chambers at the supply is 11.4 kN/m, four times the 2.77 kN/m the spring table carries, and the
factor splits in half: 2.2 of it is the volume being half the stroke instead of all of it, and 1.9 of
it is the second chamber. On 20 kg that is 3.8 Hz instead of 1.9.

What that buys, and does not, is the position question the Limits raised. A hundred newtons of extra
load moves the piston 8.8 mm at that stiffness and 17.5 mm with both chambers at 3 bar, so a
pneumatic holds a position to about a centimetre rather than to nothing - and that is with the ports
shut and no leakage, which is the other half of the question and is not in here.

The conditional matters more than the number. With the valve open the supply is a constant-pressure
boundary: the chamber pressure is whatever the supply says, moving the piston does not change it, and
there is no gas spring at all. Every stiffness in this file, the spring table included, is a
closed-port stiffness. An axis holding position with its valve open is held by the valve's flow
resistance and the friction in the seal, not by the air, which is why the Limits' claim that a
pneumatic cannot hold a position without closing the valve is a statement about exactly this
difference: 11.4 kN/m against nothing.

## What a shut cylinder does about holding a position

Two sentences in the Limits meet here. One says leakage past the piston seal is absent, "which is what
makes a shut cylinder drift rather than hold". The other says a pneumatic axis "cannot do that without
closing the valve, because both chambers are compressible and the load is free to move". Both are true,
and together they are not enough: closing the valve is the only thing a pneumatic axis can do about
position, and the seal then decides how long the position lasts.

A clearance is an annulus, and at the clearances a seal runs at the flow in it is viscous rather than
inertial, so it is the annular Hagen-Poiseuille form,

```
Q = pi D h^3 dp / (12 mu L)
```

with `h` the radial clearance, `L` the seal's length and `mu` air's viscosity, 1.82e-5 Pa s at 20 C.
It is cubic in the clearance, which is the whole of the table.

<!-- leak:start -->
| radial clearance | pressure | leak | drift | seconds to move 10 mm |
| ---: | ---: | ---: | ---: | ---: |
| 2 um | 1 bar | 37 mm3/s | 165 mm/h | 218.4 s |
| 2 um | 4 bar | 147 mm3/s | 659 mm/h | 54.6 s |
| 2 um | 8 bar | 295 mm3/s | 1319 mm/h | 27.3 s |
| 5 um | 1 bar | 575 mm3/s | 2576 mm/h | 14.0 s |
| 5 um | 4 bar | 2302 mm3/s | 10302 mm/h | 3.5 s |
| 5 um | 8 bar | 4603 mm3/s | 20604 mm/h | 1.7 s |
| 10 um | 1 bar | 4603 mm3/s | 20604 mm/h | 1.7 s |
| 10 um | 4 bar | 18412 mm3/s | 82418 mm/h | 0.4 s |
| 10 um | 8 bar | 36825 mm3/s | 164835 mm/h | 0.2 s |
| 20 um | 1 bar | 36825 mm3/s | 164835 mm/h | 0.2 s |
| 20 um | 4 bar | 147298 mm3/s | 659341 mm/h | 0.1 s |
| 20 um | 8 bar | 294596 mm3/s | 1318681 mm/h | 0.0 s |

The leak is cubic in the clearance, so the table is not a gentle one: a 2 um gap at 4 bar
drifts 659 mm/h and covers 10 mm in 55 seconds, and a 20 um gap - a worn seal, not a failed
one - covers the same 10 mm in 0.1 seconds. The 5 um row at 8 bar and the 10 um row at 1 bar
are the same number, which is the cube showing itself: eight times the clearance is eight
times the leak at a eighth of the pressure. Closing the valve fixes the pressure and the
seal then empties the cylinder anyway, which is the answer to the Limits' second sentence: a
pneumatic axis does not hold a position with a shut valve, it holds it for as long as the
seal allows. That this is a plain annulus makes every number here an upper bound - a lip
seal is not one, and its leak is smaller by orders of magnitude - but the shape of the
answer does not depend on the coefficient.
<!-- leak:end -->

## The cushion, which is a compression ratio before it is a bleed setting

The Limits say cushioning at the end of the stroke is still absent, and an earlier attempt at it was
thrown away: a sealed pocket cannot balance the supply, and the numbers that came out of it were
absurd. Throwing it away was right and leaving it as an absence was not, because the question it was
asking has an arithmetic answer. A cushion is a plunger that closes the exhaust port for the last part
of the stroke and leaves a bleed; the force that decelerates the piston is the pocket's own pressure,
and the pocket can only reach the pressure its compression ratio gives it - `(L_cushion + dead) / dead`,
since the dead volume is all that is left at the end of the stroke.

```bash
python3 -c "from pneumalab import air; print(air.cushion_markdown(air.cushion_rows()))"
```
```
<!-- cushion:start -->
| supply | cushion | pressure the pocket has to reach | the pocket's compression ratio | the pressure it can reach | can it balance the supply | short by |
| ---: | ---: | ---: | ---: | ---: | --- | ---: |
| 3.0 bar | 10 mm | 0.6 bar | 2.0 | 2.0 bar | yes | 0.0 bar |
| 3.0 bar | 20 mm | 0.6 bar | 3.0 | 3.0 bar | yes | 0.0 bar |
| 3.0 bar | 40 mm | 0.6 bar | 5.0 | 5.0 bar | yes | 0.0 bar |
| 4.5 bar | 10 mm | 2.3 bar | 2.0 | 2.0 bar | no | 0.3 bar |
| 4.5 bar | 20 mm | 2.3 bar | 3.0 | 3.0 bar | yes | 0.0 bar |
| 4.5 bar | 40 mm | 2.3 bar | 5.0 | 5.0 bar | yes | 0.0 bar |
| 6.0 bar | 10 mm | 4.1 bar | 2.0 | 2.0 bar | no | 2.1 bar |
| 6.0 bar | 20 mm | 4.1 bar | 3.0 | 3.0 bar | no | 1.1 bar |
| 6.0 bar | 40 mm | 4.1 bar | 5.0 | 5.0 bar | yes | 0.0 bar |
<!-- cushion:end -->
```

The pressure the pocket has to reach is `(p_s A_bore - F) / A_rod`, which at 6 bar and 200 N is 4.1 bar
on the rod side, and the pressure it can reach is its compression ratio times atmosphere - 2, 3 and 5
bar for a 10, 20 and 40 mm cushion on this cylinder's 10 mm of dead volume. So at 6 bar only the 40 mm
cushion can balance the supply at all, and a 20 mm one is 1.1 bar short; no bleed setting fixes that,
because the pocket never reaches a pressure that would decelerate anything. At 3 bar the balance pressure
is 0.6 bar, below atmosphere, so at this load the cylinder does not need a cushion at all - the pocket
is already over the balance pressure before the plunger closes - and the same cushion on the same
cylinder at 6 bar is 1.1 bar short. That is the whole point of the table: the cushion's job is set by
the supply and the load, not by the cylinder.

What this is not: the whole answer. It is the necessary condition. When the ratio does reach the
balance pressure the bleed decides whether the pressure builds in the time the piston takes to cross
the cushion - too large and the pocket empties as fast as the piston compresses it, too small and the
piston stops early - and that is a dynamic question with the piston's mass in it, which is the next
piece rather than this one.


## Whether the pocket builds that pressure in time

The criterion above is the necessary condition and it says so: the pocket can reach the balance
pressure, but whether it does depends on the bleed emptying it while the piston compresses it. That is
a differential equation rather than an inequality, and it is small enough to integrate: the pocket
starts at atmosphere, is compressed at `A_rod v`, and loses air through the bleed at the orifice's
choked or subsonic rate,

```
dp/dt = (-m_dot R T - p dV/dt) / V,   V = A_rod (L - x) + A_rod dead,   dV/dt = -A_rod v
```

from the moment the plunger shuts the port to the end of the stroke. The bleed is swept from a pocket
with none at all to a 2 mm hole, at the cushion length and speed the criterion above passes.

```bash
python3 -c "from pneumalab import air; print(air.cushion_build_markdown(air.cushion_build_rows()))"
```
```
<!-- cushion_build:start -->
| bleed | pressure at the end of the cushion | the pressure it has to reach | of the pressure it needs | stops the piston | time to cross | the no-bleed closed form |
| ---: | ---: | ---: | ---: | :--- | ---: | ---: |
| none | 5.00 bar | 4.09 bar | 1.22 | yes | 133.3 ms | 5.00 bar |
| 0.50 mm | 4.00 bar | 4.09 bar | 0.98 | no | 133.3 ms |  |
| 1.00 mm | 2.12 bar | 4.09 bar | 0.52 | no | 133.3 ms |  |
| 2.00 mm | 1.04 bar | 4.09 bar | 0.26 | no | 133.3 ms |  |

The no-bleed row is the control twice over: it is the only row the closed form applies to,
and the integration lands on it - 5.000 bar against 5.000, 0.005% apart, which is the step
size and nothing else. With no bleed the pocket reaches 5.00 bar against the 4.09 it needs
and stops the piston. A 0.50 mm bleed, the smallest hole in the sweep, leaves 4.00 bar - 98%
of what is needed - and the piston arrives at the end of the stroke anyway; a 1.00 mm bleed
leaves 52% and a 2.00 mm one 26%. So the bleed is not a tuning of the cushion, it is the
question of whether there is one, and on this cylinder half a millimetre decides it.
<!-- cushion_build:end -->
```

The no-bleed row is the control twice over: it is the only row the closed form `p = p0 V0 / V` applies
to, and the integration has to land on it. It does, to 0.005%, which is the step size and nothing else.
Everything else in the table is the bleed, and the answer is not a gentle one: half a millimetre of
hole takes the pocket from 122% of the pressure it needs to 98%, which is the difference between a
cushion and no cushion at all. What is still absent is the piston's mass: this integrates the pocket
against a piston held at constant speed, so it says whether the pressure arrives in time, not how much
of the kinetic energy it absorbs when it does.

## What the cushion has to absorb, which the pressure criterion does not ask

The criterion above asks whether the pocket can reach the pressure that balances the supply and the
load, and the integration beside it asks whether it gets there in time. Neither has the piston's mass
in it, which the Limits name as the omission, and the omission matters because a pressure that
balances the drive brings the net force to zero and leaves the piston moving. What stops a piston is
an energy, not a pressure: the pocket has to absorb the piston's kinetic energy *and* the work the
drive does over the cushion's length, and on this cylinder the second of those is the larger.

```bash
python3 -c "from pneumalab import air as A; print(A.cushion_energy_markdown(A.cushion_energy_rows()))"
```
```
<!-- cushion_energy:start -->
| the piston | the bleed | it stops | the travel it takes | the pressure at the end | the drive's work over that travel | what the pocket absorbed | its kinetic energy |
| ---: | ---: | :--- | ---: | ---: | ---: | ---: | ---: |
| 5 kg | none | no | 40.0 mm | 5.00 bar | 11.3 J | 5.6 J | 0.2 J |
| 5 kg | 0.50 mm | no | 40.0 mm | 4.75 bar | 11.3 J | 5.4 J | 0.2 J |
| 10 kg | none | no | 40.0 mm | 5.00 bar | 11.3 J | 5.6 J | 0.4 J |
| 10 kg | 0.50 mm | no | 40.0 mm | 4.66 bar | 11.3 J | 5.4 J | 0.4 J |
| 20 kg | none | no | 40.0 mm | 5.00 bar | 11.3 J | 5.6 J | 0.9 J |
| 20 kg | 0.50 mm | no | 40.0 mm | 4.55 bar | 11.3 J | 5.3 J | 0.9 J |
| 50 kg | none | no | 40.0 mm | 5.00 bar | 11.3 J | 5.6 J | 2.2 J |
| 50 kg | 0.50 mm | no | 40.0 mm | 4.39 bar | 11.3 J | 5.2 J | 2.2 J |

The pressure criterion above says this cushion can stop the piston - a 40 mm pocket reaches
5.00 bar against the 4.09 bar that balances the drive - and the energy says it does not. The
drive pushes with 283 N for as long as the piston is in the cushion, so forty millimetres of
travel is 11.3 J of work before the piston's own 2.2 J is counted, and the pocket's whole
compression is 5.6 J: it absorbs 5.6 J of the 13.6 J that arrives. The light piston is the
control, and it fails for the same reason the heavy one does - at 5 kg the kinetic energy is
only 0.2 J, so what the cushion cannot take is the drive's work and not the mass's. That is
the omission the Limits name, and it says what the section above could not: a cushion is
sized by the energy it has to absorb, and a criterion on pressure alone will pass a cushion
that bottoms out.
<!-- cushion_energy:end -->
```

The rows say something the pressure criterion cannot: the 40 mm pocket reaches 5.00 bar against the
4.09 bar that balances the drive, which the section above reads as a cushion that works, and the
energy says it does not work at any of these masses. The drive pushes with 283 N for the whole 40 mm,
which is 11.3 J before the piston's own kinetic energy is counted, and the pocket's whole compression
is 5.6 J - so 13.6 J arrives and 5.6 J is absorbed, and the piston reaches the end of the cushion
every time. The light piston is the control: at 5 kg its kinetic energy is 0.2 J, so what the cushion
cannot take is the drive's work and not the mass's, and a criterion on pressure alone passes a cushion
that bottoms out. The bleed rows are the other half of it: opening the bleed lowers the pressure the
pocket reaches (5.00 to 4.75 bar at half a millimetre) and takes a tenth of a joule off what it
absorbs, so the bleed softens the piston and does not size the cushion.

## What holding a position costs, which is the valve's resolution

The Limits end with the one thing this file has nothing about: no valve command, no position loop,
and no statement about how a pneumatic axis holds a position - which it cannot do without closing the
valve, because both chambers are compressible and the load is free to move.

Closing the valve is not the end of it. A shut cylinder drifts on its seal, which the section above
prices at 1319 mm an hour at a 2 um gap, and a loop that wants to hold the piston has to open the
valve by enough to make up that leak. The smallest opening it can command is the valve's resolution,
and the flow that opening passes is a piston speed - so the question is whether the loop's smallest
correction is smaller than the disturbance. It usually is not.

```bash
python3 -c "from pneumalab import air as A; print(A.hold_band_markdown(A.hold_band_rows()))"
```
```
<!-- hold_band:start -->
| valve resolution | the area it steps by | the leak it has to make up | that leak as a speed | the smallest step as a speed | step over leak | the band in one control period |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.1% | 1.00e-09 m2 | 2.95e-07 m3/s | 0.3663 mm/s | 0.189 mm/s | 1x | 0.004 mm |
| 0.5% | 5.00e-09 m2 | 2.95e-07 m3/s | 0.3663 mm/s | 0.945 mm/s | 3x | 0.019 mm |
| 1.0% | 1.00e-08 m2 | 2.95e-07 m3/s | 0.3663 mm/s | 1.890 mm/s | 5x | 0.038 mm |
| 5.0% | 5.00e-08 m2 | 2.95e-07 m3/s | 0.3663 mm/s | 9.450 mm/s | 26x | 0.189 mm |
| 10.0% | 1.00e-07 m2 | 2.95e-07 m3/s | 0.3663 mm/s | 18.901 mm/s | 52x | 0.378 mm |

The seal's leak is 2.95e-07 m3/s at 2 um and 4 bar, which is 0.3663 mm/s of piston - 1319 mm
an hour - and that is what a loop has to make up. The finest valve in the sweep steps by
1.00e-09 m2 and passes 0.189 mm/s through it, which is 0.5 of the leak: that one can just
about hold, by opening less than half the time. Every coarser valve steps by more than the
leak - 3 times it at 0.5% - so its smallest correction is larger than the disturbance it is
correcting and it cannot hold at all: it steps, waits for the leak to undo the step, and
steps back. The distance that hunt covers in one 20 ms control period is 0.004 mm at the
finest resolution and 0.38 mm at the coarsest, and none of it is a sensor problem: the
position sensor here has no noise in it at all.
<!-- hold_band:end -->
```

The finest valve in the sweep - a tenth of a percent of a 1 mm port - passes half the leak, so it can
just about hold by opening less than half the time. Every coarser one steps by more than the leak: 3
times it at half a percent, 52 times at ten. That loop cannot hold at all; it steps, waits for the
leak to undo the step, and steps back, and the distance the hunt covers in one control period is the
band. None of it is a sensor problem - the position sensor here has no noise in it at all - and none
of it is the seal either: a tighter seal lowers the leak and leaves the step where it is.

What it does not do. The resolution and the full valve area are supplied, and the band is the smallest
move rather than a simulated limit cycle: there is no spool dynamics, no dead band, no friction
hysteresis and no controller in this file, so the number to read is the ratio of the step to the leak
and not the shape of the oscillation.

## A single rod, which makes the cylinder two cylinders

The Limits say there is no differential cylinder. The rod takes its share of the bore out of the
retract side, so the same valve gives less force and more speed in one direction than the other, and
both changes are the same number - the area ratio, which is the square of the diameter ratio:

    A_rod_side / A_bore = 1 - (d_rod / d_bore)^2

```bash
python3 -c "from pneumalab import air; print(air.differential_markdown(air.differential_rows()))"
```
```
<!-- differential:start -->
| supply (bar) | extend force (N) | retract force (N) | force ratio | extend speed (mm/s) | retract speed (mm/s) | speed ratio | the area ratio |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 79 | 68 | 0.859 | 198 | 230 | 1.164 | 0.859 |
| 4 | 240 | 206 | 0.859 | 198 | 230 | 1.164 | 0.859 |
| 6 | 401 | 345 | 0.859 | 198 | 230 | 1.164 | 0.859 |

The rod's share of the bore is one number and it does two opposite things: the retract side
makes 86% of the extend force at the same supply and runs 16% faster, because the same
volume flow has that much less area to fill. Both ratios are the area ratio, 0.859 here, and
it is the square of the diameter ratio rather than the ratio itself - a 12 mm rod in a 32 mm
bore is 0.86, and a 16 mm rod in the same bore would be 0.75. So a cylinder is specified
twice, and the table is the same table read in two directions.
<!-- differential:end -->
```

## Limits

- **A model, not a machine.** No cylinder, valve or compressor was measured. The bore, rod, stroke,
  supply pressure, temperature and valve area are all supplied values.
- **Isothermal, ideal gas.** The cylinder is treated as being at one temperature throughout, so the
  compression and expansion are isothermal rather than adiabatic, and a real cylinder is somewhere
  between the two. The exponent is priced now (`polytropic_rows`, the section above), and it corrects
  what this bullet used to claim: isothermal is optimistic for the force *and* for the energy. Going
  to `n = 1.4` stiffens the gas spring 38% (4.4 to 6.1 kN/m, 2.4 to 2.8 Hz on 20 kg), takes 12% off
  the work one expansion delivers, and adds 30% to the cost of making the air.
- **Two volumes, and a spring only with the ports shut.** Both chambers are in now
  (`two_chamber_stiffness_n_per_m`, the section above), with both ports shut: they are springs in
  parallel, 11.4 kN/m at the supply against the single-chamber 2.77, and a hundred newtons of extra
  load moves the piston 8.8 mm. Leakage past the piston seal is in now (`seal_leak_m3_s`, the section
  below): a 2 um gap at 4 bar drifts 659 mm/h and covers 10 mm in 55 s, and the leak is cubic in the
  clearance - so a shut cylinder holds a position for as long as its seal allows and no longer. Cushioning is a criterion now rather than an absence
  (`cushion_rows`, the section above): the pocket's compression ratio `(L_cushion + dead) / dead` sets
  the pressure it can reach, and the balance pressure is `(p_s A_bore - F) / A_rod`, so at 6 bar and
  200 N the rod side needs 4.1 bar and only a 40 mm cushion on this cylinder's 10 mm of dead volume
  reaches it - a 20 mm one is 1.1 bar short, and no bleed setting fixes that. The other half is in now
  (`cushion_build_rows`, the section below): the pocket is integrated against the bleed while the
  piston compresses it, and half a millimetre of hole takes it from 122% of the pressure it needs to
  98% - the difference between a cushion and none. The piston's mass is in now
  (`cushion_energy_rows`, the section below), and it changes the answer: the pressure criterion passes
  this cushion (5.00 bar against the 4.09 the drive needs) while the energy says it bottoms out, because
  the drive does 11.3 J of work over the 40 mm and the pocket's whole compression is 5.6 J. So what
  stops a piston is an energy and not a pressure, and a cushion sized on pressure alone is a cushion
  that reaches the end of its stroke. The volume of the hose is in now
  (`hose_volume_m3`, the section above): a metre of 6 mm line is 16% of the trapped air, which is 16%
  off the gas spring and 8% off the frequency, and 30 J of air per cycle - so the spring table's numbers
  are the bare cylinder's and every real one is softer. It is a lumped volume with no line inertia in
  it, and the clearance
  here is a plain annulus rather than a lip seal, which makes every number an upper bound. And every stiffness here is a
  closed-port one: with the valve open the supply fixes the chamber pressure and there is no gas
  spring left. No differential cylinder. Friction is in (`friction_rows`, the section above), as a
  breakaway force plus a fraction of the force being held: the cylinder delivers 45% of its
  theoretical force at half a bar and 92% at eight, and below 0.26 bar it delivers none of it
  whatever the load is. Both coefficients are supplied values, and a real seal's friction falls as it
  beds in and rises as it wears, which nothing here does.
- **Steady flow through the valve.** Choked and subsonic orifice flow with a constant discharge
  coefficient; no spool dynamics, no lap or dead band, and no temperature change across the valve. A
  silencer on the exhaust is in now (`series_flow_kg_s`, `silencer_rows`, the section above), as a
  second orifice solved for the pressure between the two: it costs nothing until it is within a factor
  of a few of the valve's own area and then costs 19% of the speed at parity, 53% at half the area and
  75% at a quarter - the same numbers on every valve size, because the loss is a function of the area
  ratio alone. What is still absent is a real element's flow curve, which is a measurement and not an
  orifice.
- **Nothing about control, except what holding one costs.** No valve command and no position loop -
  but the section above says what a loop would be up against (`hold_band_rows`): a shut cylinder
  drifts on its seal, so the loop has to open the valve by enough to make up the leak, and the smallest
  opening it can command moves the piston faster than the leak does unless the valve resolves to a
  tenth of a percent. The band that leaves is 0.004 mm at that resolution and 0.38 mm at ten percent,
  and it is the valve's number and not the sensor's. What is still absent is any dynamics: no spool,
  no dead band, no controller, so the limit cycle is not simulated, only the step that sets it.

## Layout

```
pneumalab/air.py       the closed forms: force, the gas spring, choked flow, the energy
bench.py               every table in this file, and the page
tests/test_pneumalab.py the checks, no pytest needed
docs/index.html        the page bench.py writes
```

## Licence

MIT, see [LICENSE](LICENSE).
