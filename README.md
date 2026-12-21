# Pneumalab

An air cylinder and the valve that feeds it. The force is the same as any fluid's and nothing else is:
the air's spring is the pressure it happens to be at, the valve chokes above a pressure ratio of 0.53,
and the air itself is the expensive part of the machine. Nothing here was measured - the bore, the
stroke, the supply and the valve's area are plausible values for a small air cylinder, and every one
of them is a number you supply.

```bash
python3 bench.py                       # every table below, and the page
python3 tests/test_pneumalab.py        # 41 checks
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

## Limits

- **A model, not a machine.** No cylinder, valve or compressor was measured. The bore, rod, stroke,
  supply pressure, temperature and valve area are all supplied values.
- **Isothermal, ideal gas.** The cylinder is treated as being at one temperature throughout, so the
  compression and expansion are isothermal rather than adiabatic - which is the optimistic case for the
  force and the pessimistic one for the energy, and a real cylinder is somewhere between the two.
- **One volume, one pressure.** No differential cylinder, no cushioning, no hose volume, no leakage
  past the seal, and no friction - and a real air cylinder's friction is a large fraction of its force
  at low pressure.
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
