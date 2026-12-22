# Pneumalab

An air cylinder and the valve that feeds it. The force is the same as any fluid's and nothing else is:
the air's spring is the pressure it happens to be at, the valve chokes above a pressure ratio of 0.53,
and the air itself is the expensive part of the machine. Nothing here was measured - the bore, the
stroke, the supply and the valve's area are plausible values for a small air cylinder, and every one
of them is a number you supply.

```bash
python3 bench.py                       # every table below, and the page
python3 tests/test_pneumalab.py        # 49 checks
```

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

## Limits

- **A model, not a machine.** No cylinder, valve or compressor was measured. The bore, rod, stroke,
  supply pressure, temperature and valve area are all supplied values.
- **Isothermal, ideal gas.** The cylinder is treated as being at one temperature throughout, so the
  compression and expansion are isothermal rather than adiabatic, and a real cylinder is somewhere
  between the two. The exponent is priced now (`polytropic_rows`, the section above), and it corrects
  what this bullet used to claim: isothermal is optimistic for the force *and* for the energy. Going
  to `n = 1.4` stiffens the gas spring 38% (4.4 to 6.1 kN/m, 2.4 to 2.8 Hz on 20 kg), takes 12% off
  the work one expansion delivers, and adds 30% to the cost of making the air.
- **One volume, one pressure.** No differential cylinder, no cushioning, no hose volume and no
  leakage past the seal. Friction is in now (`friction_rows`, the section above), as a breakaway
  force plus a fraction of the force being held: the cylinder delivers 45% of its theoretical force at
  half a bar and 92% at eight, and below 0.26 bar it delivers none of it whatever the load is. Both
  coefficients are supplied values, and a real seal's friction falls as it beds in and rises as it
  wears, which nothing here does.
- **Steady flow through the valve.** Choked and subsonic orifice flow with a constant discharge
  coefficient; no spool dynamics, no lap or dead band, no silencer on the exhaust, and no temperature
  change across the valve.
- **Nothing about control.** No valve command, no position loop, and no statement about how a
  pneumatic axis holds a position - which it cannot do without closing the valve, because both
  chambers are compressible and the load is free to move.

## Layout

```
pneumalab/air.py       the closed forms: force, the gas spring, choked flow, the energy
bench.py               every table in this file, and the page
tests/test_pneumalab.py the checks, no pytest needed
docs/index.html        the page bench.py writes
```
