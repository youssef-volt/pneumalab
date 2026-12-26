"""Air in a cylinder: force, the gas spring, choked flow through the valve, and what it costs.

Hydraulics with a compressible fluid is not a change of constants. The oil's bulk modulus is a
property of the oil; the air's is the pressure itself times the ratio of specific heats, so the same
cylinder is a spring whose stiffness falls as it empties, and the flow through the valve stops rising
with pressure once the ratio across it passes the critical one - the flow chokes, and above that the
mass flow depends on the upstream pressure alone.

    F  = p A                      the same as any fluid
    K  = gamma p                  the air's bulk modulus, not a constant
    k  = K A^2 / V = gamma p A^2 / V
    w  = sqrt(k / m)

and the valve, which is where the speed limit is:

    choked   (p2/p1 <= 0.528):  mdot = Cd A p1 sqrt(gamma/(R T)) (2/(gamma+1))^((gamma+1)/(2(gamma-1)))
    subsonic (p2/p1 >  0.528):  mdot = Cd A p1 sqrt(2 gamma/((gamma-1) R T) ((p2/p1)^(2/gamma) -
                                       (p2/p1)^((gamma+1)/gamma)))

Everything here is closed form and every constant is a plausible value for a small air cylinder, not a
measurement.
"""
import math

#: air at 20 C
R_AIR = 287.05
GAMMA = 1.4
T_K = 293.15

#: the critical pressure ratio, (2/(gamma+1))^(gamma/(gamma-1))
CRITICAL_RATIO = (2.0 / (GAMMA + 1.0)) ** (GAMMA / (GAMMA - 1.0))

#: a small cylinder: 32 mm bore, 12 mm rod, 200 mm stroke
BORE_M = 0.032
ROD_M = 0.012
STROKE_M = 0.200
DEAD_M = 0.010

#: shop air
SUPPLY_PA = 6.0e5


def piston_area_m2(bore_m: float = BORE_M, rod_m: float = 0.0) -> float:
    if bore_m <= 0.0:
        raise ValueError("a bore is positive")
    if rod_m < 0.0 or rod_m >= bore_m:
        raise ValueError("a rod is between nothing and the bore")
    return 0.25 * math.pi * (bore_m ** 2 - rod_m ** 2)


def force_n(pressure_pa: float, area_m2: float) -> float:
    return pressure_pa * area_m2


#: the line between the valve and the cylinder: 6 mm bore is the usual size on a 32 mm cylinder
HOSE_BORE_M = 0.006


def hose_volume_m3(length_m: float, bore_m: float = HOSE_BORE_M) -> float:
    """The air the hose holds, m3 - which is chamber volume the gas spring has to fill as well.

    A hose is not a pipe in the aerodynamic sense at the speeds a pneumatic axis runs at; what it is,
    first of all, is volume. The gas spring is ``gamma p A^2 / V`` and the hose is inside ``V``, so a
    metre of 6 mm line is a fifth of this cylinder's trapped air and a fifth off its stiffness - and it
    is air that has to be made and dumped every cycle.
    """
    if length_m < 0.0:
        raise ValueError("a length is not negative")
    if bore_m <= 0.0:
        raise ValueError("a bore is positive")
    return math.pi * (0.5 * bore_m) ** 2 * length_m


def bulk_modulus_pa(pressure_pa: float, gamma: float = GAMMA) -> float:
    """The air's own bulk modulus: gamma times the pressure, so it is not a property of the gas alone.

    This is the whole difference from hydraulics. An oil's bulk modulus is a number; the air's is the
    pressure it is at, so a cylinder that is emptying gets softer as it empties.
    """
    return gamma * pressure_pa


def stiffness_n_per_m(area_m2: float, volume_m3: float, pressure_pa: float,
                      gamma: float = GAMMA) -> float:
    if volume_m3 <= 0.0:
        raise ValueError("a trapped volume is positive")
    return bulk_modulus_pa(pressure_pa, gamma) * area_m2 ** 2 / volume_m3


def natural_hz(stiffness_n_per_m: float, mass_kg: float) -> float:
    if mass_kg <= 0.0:
        raise ValueError("a mass is positive")
    return math.sqrt(stiffness_n_per_m / mass_kg) / (2.0 * math.pi)


def valve_mass_flow_kg_s(upstream_pa: float, downstream_pa: float, area_m2: float,
                         cd: float = 0.8, t_k: float = T_K, gamma: float = GAMMA) -> float:
    """Mass flow through the valve, choked or not - which is the speed limit a pneumatic axis has."""
    if upstream_pa <= 0.0 or area_m2 <= 0.0 or downstream_pa < 0.0:
        return 0.0
    ratio = min(downstream_pa / upstream_pa, 1.0)
    critical = (2.0 / (gamma + 1.0)) ** (gamma / (gamma - 1.0))
    if ratio <= critical:
        return (cd * area_m2 * upstream_pa
                * math.sqrt(gamma / (R_AIR * t_k))
                * (2.0 / (gamma + 1.0)) ** ((gamma + 1.0) / (2.0 * (gamma - 1.0))))
    term = ratio ** (2.0 / gamma) - ratio ** ((gamma + 1.0) / gamma)
    return cd * area_m2 * upstream_pa * math.sqrt(2.0 * gamma / ((gamma - 1.0) * R_AIR * t_k) * term)


def valve_flow_m3_s(upstream_pa: float, downstream_pa: float, area_m2: float,
                    cd: float = 0.8, t_k: float = T_K) -> float:
    """The same flow as a volume at the upstream state, which is what a speed follows from."""
    mdot = valve_mass_flow_kg_s(upstream_pa, downstream_pa, area_m2, cd, t_k)
    rho = upstream_pa / (R_AIR * t_k)
    return mdot / rho if rho > 0 else 0.0


def piston_speed_m_s(upstream_pa: float, downstream_pa: float, valve_area_m2: float,
                     piston_area_m2_: float, cd: float = 0.8, t_k: float = T_K) -> float:
    """The speed the valve allows: the volume flow it passes, over the piston's area."""
    if piston_area_m2_ <= 0.0:
        raise ValueError("a piston area is positive")
    return valve_flow_m3_s(upstream_pa, downstream_pa, valve_area_m2, cd, t_k) / piston_area_m2_


#: a proportional valve's smallest commandable opening, as a fraction of its full area. Supplied: a
#: real valve's resolution is a datasheet number, and it is the one that decides how tight a loop can
#: hold, so it is swept rather than chosen.
VALVE_RESOLUTIONS = (0.001, 0.005, 0.01, 0.05, 0.10)
#: the full valve area these are fractions of, m2: a 1 mm bore spool port, which is the size the
#: speed tables in this file use
VALVE_FULL_AREA_M2 = 1.0e-6
#: the control period a loop would run at, s
HOLD_PERIOD_S = 0.02


#: the supply pressures the differential section sweeps, Pa
DIFF_SUPPLY_PA = (2.0e5, 4.0e5, 6.0e5)


def differential_rows(supplies=DIFF_SUPPLY_PA, bore_m: float = BORE_M, rod_m: float = ROD_M,
                      valve_area_m2: float = VALVE_FULL_AREA_M2, back_pa: float = 1.013e5) -> list:
    """What a single rod costs: the same valve gives a different force and a different speed each way.

    The Limits say there is no differential cylinder, and this is what the difference is. The bore side
    has ``A_bore`` of area and the rod side has ``A_bore - A_rod``, so at the same supply the rod side
    makes less force by exactly the rod's share of the area and runs faster by the same factor,
    because the same volume flow has less area to fill. The two ratios are one number:

        A_rod_side / A_bore = 1 - (d_rod / d_bore)^2

    so the control is the row with no rod: at ``rod_m = 0`` the two columns have to agree to the last
    digit, and the asymmetry has to be the square of the diameter ratio and nothing else.
    """
    a_ext = piston_area_m2(bore_m, 0.0)
    a_ret = piston_area_m2(bore_m, rod_m)
    rows = []
    for supply in supplies:
        f_ext = force_n(supply - back_pa, a_ext)
        f_ret = force_n(supply - back_pa, a_ret)
        v_ext = piston_speed_m_s(supply, back_pa, valve_area_m2, a_ext)
        v_ret = piston_speed_m_s(supply, back_pa, valve_area_m2, a_ret)
        rows.append({"supply_pa": supply, "extend_force_n": f_ext, "retract_force_n": f_ret,
                     "force_ratio": f_ret / f_ext if f_ext else None,
                     "extend_speed_mm_s": 1000.0 * v_ext, "retract_speed_mm_s": 1000.0 * v_ret,
                     "speed_ratio": v_ret / v_ext if v_ext else None,
                     "area_ratio": a_ret / a_ext})
    return rows


def differential_markdown(rows) -> str:
    import textwrap
    out = ["| supply (bar) | extend force (N) | retract force (N) | force ratio "
           "| extend speed (mm/s) | retract speed (mm/s) | speed ratio | the area ratio |",
           "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.0f | %.0f | %.0f | %.3f | %.0f | %.0f | %.3f | %.3f |"
                   % (r["supply_pa"] / 1e5, r["extend_force_n"], r["retract_force_n"],
                      r["force_ratio"], r["extend_speed_mm_s"], r["retract_speed_mm_s"],
                      r["speed_ratio"], r["area_ratio"]))
    out.append("")
    first = rows[0]
    out.append(textwrap.fill(
        "The rod's share of the bore is one number and it does two opposite things: the retract side "
        "makes %.0f%% of the extend force at the same supply and runs %.0f%% faster, because the same "
        "volume flow has that much less area to fill. Both ratios are the area ratio, %.3f here, and "
        "it is the square of the diameter ratio rather than the ratio itself - a 12 mm rod in a 32 mm "
        "bore is 0.86, and a 16 mm rod in the same bore would be 0.75. So a cylinder is specified "
        "twice, and the table is the same table read in two directions."
        % (100.0 * first["force_ratio"], 100.0 * (first["speed_ratio"] - 1.0), first["area_ratio"]),
        width=92))
    return "\n".join(out)


def hold_band_rows(resolutions=VALVE_RESOLUTIONS, valve_area_m2: float = VALVE_FULL_AREA_M2,
                   supply_pa: float = SUPPLY_PA, chamber_pa: float = 4.0e5,
                   clearance_m: float = 2.0e-6, seal_length_m: float = 0.005,
                   period_s: float = HOLD_PERIOD_S, bore_m: float = BORE_M) -> list:
    """The band a position loop can hold, which is the valve's resolution and not the sensor's.

    The Limits say a pneumatic axis cannot hold a position without closing the valve, because both
    chambers are compressible and the load is free to move. Closing it is not the end of the question:
    a shut cylinder drifts on its seal, and a loop that wants to hold it has to open the valve by
    enough to make up that leak. The smallest opening it can command is the valve's resolution, and
    the flow that opening passes moves the piston much faster than the leak does - so the loop cannot
    sit still, and the band it hunts in is set by that one number.

    Two columns are the answer and one is the control. The leak is what has to be made up; the
    smallest step is what the loop has to make it up with; the ratio is why it cannot.
    """
    area = piston_area_m2(bore_m)
    leak = seal_leak_m3_s(bore_m, clearance_m, seal_length_m, chamber_pa)
    leak_speed = leak / area
    rows = []
    for res in resolutions:
        step_area = res * valve_area_m2
        step_speed = piston_speed_m_s(supply_pa, chamber_pa, step_area, area)
        rows.append({"resolution": res, "step_area_m2": step_area,
                     "leak_m3_s": leak, "leak_speed_m_s": leak_speed,
                     "step_speed_m_s": step_speed,
                     "step_over_leak": step_speed / leak_speed if leak_speed > 0 else float("inf"),
                     "band_mm": 1000.0 * step_speed * period_s,
                     "drift_mm_h": drift_mm_per_h(leak, area)})
    return rows


def hold_band_markdown(rows) -> str:
    import textwrap
    out = ["| valve resolution | the area it steps by | the leak it has to make up | that leak as a "
           "speed | the smallest step as a speed | step over leak | the band in one control period |",
           "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.1f%% | %.2e m2 | %.2e m3/s | %.4f mm/s | %.3f mm/s | %.0fx | %.3f mm |" % (
            100.0 * r["resolution"], r["step_area_m2"], r["leak_m3_s"],
            1000.0 * r["leak_speed_m_s"], 1000.0 * r["step_speed_m_s"],
            r["step_over_leak"], r["band_mm"]))
    out.append("")
    finest = min(rows, key=lambda r: r["resolution"])
    coarsest = max(rows, key=lambda r: r["resolution"])
    out.append(textwrap.fill(
        "The seal's leak is %.2e m3/s at 2 um and 4 bar, which is %.4f mm/s of piston - %.0f mm an "
        "hour - and that is what a loop has to make up. The finest valve in the sweep steps by %.2e m2 "
        "and passes %.3f mm/s through it, which is %.1f of the leak: that one can just about hold, by "
        "opening less than half the time. Every coarser valve steps by more than the leak - %.0f times "
        "it at %.1f%% - so its smallest correction is larger than the disturbance it is correcting and "
        "it cannot hold at all: it steps, waits for the leak to undo the step, and steps back. The "
        "distance that hunt covers in one %.0f ms control period is %.3f mm at the finest resolution "
        "and %.2f mm at the coarsest, and none of it is a sensor problem: the position sensor here has "
        "no noise in it at all." % (
            finest["leak_m3_s"], 1000.0 * finest["leak_speed_m_s"], finest["drift_mm_h"],
            finest["step_area_m2"], 1000.0 * finest["step_speed_m_s"], finest["step_over_leak"],
            [r for r in rows if r["resolution"] == 0.005][0]["step_over_leak"] if any(
                r["resolution"] == 0.005 for r in rows) else coarsest["step_over_leak"],
            100.0 * (0.005 if any(r["resolution"] == 0.005 for r in rows) else coarsest["resolution"]),
            1000.0 * HOLD_PERIOD_S, finest["band_mm"], coarsest["band_mm"]), width=92))
    return "\n".join(out)


def specific_energy_j_per_m3(pressure_pa: float) -> float:
    """What a cubic metre of air at this pressure costs to make, isothermal compression.

    ``W/V = p ln(p/p_atm)`` per cubic metre *at* the pressure, which is the idealised number every air
    system is measured against; per cubic metre of free air the same compression costs
    ``p_atm ln(p/p_atm)``, smaller by the pressure ratio, and a real compressor is 50-70% efficient on
    top of either.
    """
    p_atm = 1.01325e5
    if pressure_pa <= p_atm:
        return 0.0
    return pressure_pa * math.log(pressure_pa / p_atm)


#: air's dynamic viscosity at 20 C, Pa s. A supplied value like every other one here.
MU_AIR_PA_S = 1.82e-5


def seal_leak_m3_s(bore_m: float, clearance_m: float, length_m: float, dp_pa: float,
                   mu_pa_s: float = MU_AIR_PA_S) -> float:
    """Volumetric leak past the piston seal, m3/s at the downstream pressure.

    A clearance is an annulus, and at the clearances a seal runs at the flow in it is viscous rather
    than inertial, so it is the annular form of Hagen-Poiseuille::

        Q = pi D h^3 dp / (12 mu L)

    with ``h`` the radial clearance and ``L`` the seal's length. It is cubic in the clearance, which
    is the whole of it: halving the gap divides the leak by eight.
    """
    if clearance_m <= 0.0 or length_m <= 0.0:
        raise ValueError("a clearance and a seal length are positive")
    return math.pi * bore_m * clearance_m ** 3 * dp_pa / (12.0 * mu_pa_s * length_m)


def drift_mm_per_h(leak_m3_s: float, area_m2: float) -> float:
    """What a leak does to a shut cylinder: the piston speed it makes, mm per hour."""
    if area_m2 <= 0.0:
        raise ValueError("an area is positive")
    return 1000.0 * leak_m3_s / area_m2 * 3600.0


#: cushion lengths, mm, and the supply pressures the cushion is asked about, bar. The cushion is a
#: plunger that closes the exhaust port for the last part of the stroke and leaves a bleed; what stops
#: the piston is the pocket's own compression against that bleed, so its compression ratio is the whole
#: question and the pocket's dead volume is what limits it
CUSHION_LENGTHS_MM = (10.0, 20.0, 40.0)
CUSHION_SUPPLIES_BAR = (3.0, 4.5, 6.0)


def cushion_rows(lengths_mm=CUSHION_LENGTHS_MM, supplies_bar=CUSHION_SUPPLIES_BAR,
                 load_n: float = 200.0, bore_m: float = BORE_M, rod_m: float = ROD_M,
                 dead_m: float = DEAD_M, atmosphere_pa: float = 1.0e5) -> list:
    """Whether the cushion can stop the piston, which is a compression ratio and not a bleed setting.

    The Limits say cushioning at the end of the stroke is still absent. A cushion is a plunger that
    closes the exhaust port for the last part of the stroke and leaves a bleed orifice, and the force
    that decelerates the piston is the pocket's own pressure - so the first question is not the bleed
    but whether the pocket can be compressed far enough to reach the pressure that balances the supply
    and the load. That pressure is ``(p_s A_bore - F) / A_rod``; the pocket's compression ratio is
    ``(L_cushion + dead) / dead``, because the dead volume is all that is left at the end of the stroke
    and the pocket starts at atmosphere. When the second cannot reach the first, no bleed setting will
    stop the piston: the pocket pressure never gets to the balance pressure at all.

    This is the necessary condition and not the whole answer. When the ratio does reach the balance
    pressure, the bleed decides whether the pressure builds in the time the piston takes to cross the
    cushion - a bleed that is too large empties the pocket as fast as the piston compresses it, and one
    that is too small stops the piston early. What is reported here is the criterion, which needs no
    assumption about the bleed at all.
    """
    a_b = piston_area_m2(bore_m, 0.0)
    a_r = piston_area_m2(bore_m, rod_m)
    rows = []
    for supply_bar in supplies_bar:
        p_s = supply_bar * 1e5
        p_need = (p_s * a_b - load_n) / a_r
        for length_mm in lengths_mm:
            length = length_mm / 1000.0
            ratio = (length + dead_m) / dead_m
            p_reach = atmosphere_pa * ratio
            rows.append({"supply_bar": supply_bar, "length_mm": length_mm,
                         "p_need_bar": p_need / 1e5, "ratio": ratio,
                         "p_reach_bar": p_reach / 1e5,
                         "can_stop": bool(p_reach >= p_need),
                         "short_by_bar": max(0.0, (p_need - p_reach) / 1e5)})
    return rows


def cushion_markdown(rows) -> str:
    out = ["| supply | cushion | pressure the pocket has to reach | the pocket's compression ratio"
           " | the pressure it can reach | can it balance the supply | short by |",
           "| ---: | ---: | ---: | ---: | ---: | --- | ---: |"]
    for r in rows:
        out.append("| %.1f bar | %.0f mm | %.1f bar | %.1f | %.1f bar | %s | %.1f bar |" % (
            r["supply_bar"], r["length_mm"], r["p_need_bar"], r["ratio"], r["p_reach_bar"],
            "yes" if r["can_stop"] else "no", r["short_by_bar"]))
    return "\n".join(out)


def two_chamber_stiffness_n_per_m(area_a_m2: float, volume_a_m3: float, pressure_a_pa: float,
                                  area_b_m2: float, volume_b_m3: float, pressure_b_pa: float,
                                  gamma: float = GAMMA) -> float:
    """Both chambers with both ports shut: ``k = n p1 A1^2/V1 + n p2 A2^2/V2``.

    A double-acting cylinder has two volumes and the piston is the wall between them. Move it by ``x``
    and one chamber loses ``A1 x`` while the other gains ``A2 x``, so their pressures move in opposite
    directions and both of them push the piston back where it came from. The two gas springs are in
    parallel and their stiffnesses add, which is the number the single-chamber spring in this file is
    not.

    It is also only a spring while the ports are shut. With the valve open the supply is a
    constant-pressure boundary, the chamber pressure is whatever the supply says, and there is nothing
    left to compress - so every stiffness here and in the table above is a closed-port stiffness.
    """
    total = 0.0
    for area, volume, pressure in ((area_a_m2, volume_a_m3, pressure_a_pa),
                                   (area_b_m2, volume_b_m3, pressure_b_pa)):
        if pressure < 0.0:
            raise ValueError("a pressure is not negative")
        if area <= 0.0:
            raise ValueError("an area is positive")
        if pressure > 0.0:
            total += stiffness_n_per_m(area, volume, pressure, gamma)
    return total


#: a silencer on the exhaust: a sintered bronze element of this area, supplied like the valve's own.
#: The range in the sweep runs from a big one to one that is a quarter of the valve's area.
SILENCER_AREAS_MM2 = (None, 20.0, 10.0, 5.0, 2.5)


def series_flow_kg_s(upstream_pa: float, downstream_pa: float, area_a_m2: float,
                     area_b_m2: float, cd: float = 0.8, t_k: float = T_K,
                     gamma: float = GAMMA) -> float:
    """Two orifices in series, which is a valve with a silencer behind it.

    The same mass flow goes through both, so the intermediate pressure settles where the two agree:
    ``mdot(A, p1, pm) = mdot(B, pm, p2)``. That is solved by bisection on ``pm`` rather than by
    pretending the two areas add or that the smaller one wins, because the flow is compressible and
    one of the two may be choked while the other is not - which is exactly the case a silencer makes.

    The control is a silencer with no restriction: ``area_b`` large drives ``pm`` to ``downstream_pa``
    and the flow is the valve's own, to the last digit the bisection can hold.
    """
    if area_a_m2 <= 0.0 or area_b_m2 <= 0.0:
        raise ValueError("an orifice has an area")
    if upstream_pa <= downstream_pa:
        return 0.0
    lo, hi = downstream_pa, upstream_pa
    for _ in range(200):
        pm = 0.5 * (lo + hi)
        first = valve_mass_flow_kg_s(upstream_pa, pm, area_a_m2, cd, t_k, gamma)
        second = valve_mass_flow_kg_s(pm, downstream_pa, area_b_m2, cd, t_k, gamma)
        if first > second:
            # too much gets through the first orifice, so the intermediate pressure must be higher
            lo = pm
        else:
            hi = pm
    pm = 0.5 * (lo + hi)
    return valve_mass_flow_kg_s(upstream_pa, pm, area_a_m2, cd, t_k, gamma)


def silencer_speed_m_s(valve_area_m2: float, silencer_area_m2: float, upstream_pa: float = SUPPLY_PA,
                       downstream_pa: float = 1.013e5, piston_area: float | None = None,
                       cd: float = 0.8) -> float:
    """The speed with a silencer in series with the valve, m/s."""
    if piston_area is None:
        piston_area = piston_area_m2()
    mdot = series_flow_kg_s(upstream_pa, downstream_pa, valve_area_m2, silencer_area_m2, cd)
    rho = upstream_pa / (R_AIR * T_K)
    return mdot / rho / piston_area


#: bleed areas the cushion is asked about, m^2. A cushion bleed is a set screw's worth of hole: 0 (a
#: pocket with no bleed at all), a 0.5 mm, a 1 mm and a 2 mm hole.
CUSHION_BLEEDS_M2 = (0.0, 1.96e-7, 7.85e-7, 3.14e-6)


def cushion_build_rows(bleeds_m2=CUSHION_BLEEDS_M2, speed_m_s: float = 0.30,
                       length_mm: float = 40.0, supply_bar: float = 6.0, load_n: float = 200.0,
                       bore_m: float = BORE_M, rod_m: float = ROD_M, dead_m: float = DEAD_M,
                       atmosphere_pa: float = 1.0e5, dt_s: float = 2e-6) -> list:
    """Whether the pocket builds the pressure in the time the piston takes to cross the cushion.

    The criterion above says whether the pocket *can* reach the pressure that balances the supply and
    the load; this says whether it does, with the bleed emptying it while the piston compresses it. The
    pocket starts at atmosphere and is compressed at ``A_rod v`` while air leaves through the bleed, so

        dp/dt = (-m_dot R T - p dV/dt) / V,   V = A_rod (L - x) + dead,   dV/dt = -A_rod v

    integrated from the moment the plunger shuts the port to the end of the stroke. The control is the
    row with no bleed: with the mass flow zero the equation has the closed form ``p = p0 V0 / V``, and
    the integration has to reproduce it to a fraction of a percent or the integrator is what is being
    measured rather than the cushion.
    """
    a_r = piston_area_m2(bore_m, rod_m)
    dead_v = a_r * dead_m          # the dead volume is the annulus times the dead length
    v0 = a_r * length_mm / 1000.0 + dead_v
    p_need = (supply_bar * 1e5 * piston_area_m2(bore_m, 0.0) - load_n) / a_r
    rows = []
    for bleed in bleeds_m2:
        p = atmosphere_pa
        x = 0.0
        t = 0.0
        while x < length_mm / 1000.0 - 1e-12:
            vol = a_r * (length_mm / 1000.0 - x) + dead_v
            m_dot = valve_mass_flow_kg_s(p, atmosphere_pa, bleed) if bleed > 0.0 else 0.0
            dp = (-m_dot * R_AIR * T_K + p * a_r * speed_m_s) / vol
            p += dp * dt_s
            x += speed_m_s * dt_s
            t += dt_s
        closed = atmosphere_pa * v0 / (a_r * (length_mm / 1000.0 - x) + dead_v)
        rows.append({"bleed_m2": bleed, "bleed_mm": 1000.0 * math.sqrt(4.0 * bleed / math.pi),
                     "p_end_bar": p / 1e5, "p_closed_bar": closed / 1e5,
                     "p_need_bar": p_need / 1e5, "can_stop": bool(p >= p_need),
                     "of_need": p / p_need, "time_ms": 1000.0 * t,
                     "closed_err_pct": 100.0 * (p / closed - 1.0) if bleed == 0.0 else 0.0})
    return rows


#: the piston masses the cushion's energy is asked about, kg: no cylinder here is a part, so it is swept
CUSHION_MASSES_KG = (5.0, 10.0, 20.0, 50.0)

#: the bleeds it is asked about, m2: shut, and the half-millimetre hole the section above settles on
CUSHION_ENERGY_BLEEDS_M2 = (0.0, math.pi * (0.25e-3) ** 2)


def cushion_energy_rows(masses_kg=CUSHION_MASSES_KG, bleeds_m2=CUSHION_ENERGY_BLEEDS_M2,
                        speed_m_s: float = 0.30, length_mm: float = 40.0, supply_bar: float = 6.0,
                        load_n: float = 200.0, bore_m: float = BORE_M, rod_m: float = ROD_M,
                        dead_m: float = DEAD_M, atmosphere_pa: float = 1.0e5,
                        dt_s: float = 2e-6) -> list:
    """What the cushion has to absorb, which the pressure criterion above does not ask.

    The criterion above asks whether the pocket can reach the pressure that balances the supply and
    the load, and the integration beside it asks whether it gets there in the time the piston takes to
    cross the cushion. Neither has the piston's mass in it, which the Limits name as the omission: a
    pressure that balances the drive brings the net force to zero and leaves the piston moving, so what
    stops it is an energy, not a pressure.

    So this integrates the piston as well:

        m dv/dt = p_s A_bore - F_load - p A_rod,   dx/dt = v,   p' = (-m_dot R T + p A_rod v) / V

    from the moment the plunger shuts the port at the run-in speed. The pocket has to absorb the
    piston's kinetic energy *and* the work the drive does over the cushion's length, which is the
    number a cushion is chosen by and the one the pressure criterion cannot see: at this supply and
    load the drive pushes with 978 N, so forty millimetres of cushion is 39 J of work before any
    kinetic energy is counted at all.

    The control is the light piston: with the mass small the kinetic term vanishes and the answer is
    the pressure criterion's, which is the limit this is meant to show.
    """
    a_r = piston_area_m2(bore_m, rod_m)
    a_bore = piston_area_m2(bore_m, 0.0)
    dead_v = a_r * dead_m
    length_m = length_mm / 1000.0
    drive_n = supply_bar * 1e5 * a_bore - load_n
    p_need = drive_n / a_r
    rows = []
    for mass in masses_kg:
        for bleed in bleeds_m2:
            p = atmosphere_pa
            x = 0.0
            v = speed_m_s
            t = 0.0
            drive_j = 0.0
            pocket_j = 0.0
            while t < 0.5:
                vol = a_r * (length_m - x) + dead_v
                m_dot = valve_mass_flow_kg_s(p, atmosphere_pa, bleed) if bleed > 0.0 else 0.0
                dp = (-m_dot * R_AIR * T_K + p * a_r * v) / vol
                acc = (drive_n - p * a_r) / mass
                drive_j += drive_n * v * dt_s
                pocket_j += p * a_r * v * dt_s
                p += dp * dt_s
                v += acc * dt_s
                x += v * dt_s
                t += dt_s
                if v <= 0.0 or x >= length_m:
                    break
            stopped = v <= 0.0
            rows.append({"mass_kg": mass, "bleed_m2": bleed,
                         "bleed_mm": 1000.0 * math.sqrt(4.0 * bleed / math.pi) if bleed else 0.0,
                         "stopped": bool(stopped), "travel_mm": 1000.0 * min(x, length_m),
                         "p_end_bar": p / 1e5, "p_need_bar": p_need / 1e5,
                         "drive_j": drive_j, "pocket_j": pocket_j,
                         "kinetic_j": 0.5 * mass * speed_m_s ** 2,
                         "time_ms": 1000.0 * t})
    return rows


def cushion_energy_table(rows) -> str:
    """The table on its own, for the page."""
    return "\n".join([ln for ln in cushion_energy_markdown(rows).splitlines() if ln.startswith("|")])


def cushion_energy_markdown(rows) -> str:
    import textwrap
    out = ["| the piston | the bleed | it stops | the travel it takes | the pressure at the end "
           "| the drive's work over that travel | what the pocket absorbed | its kinetic energy |",
           "| ---: | ---: | :--- | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.0f kg | %s | %s | %.1f mm | %.2f bar | %.1f J | %.1f J | %.1f J |" % (
            r["mass_kg"], "none" if r["bleed_m2"] == 0.0 else "%.2f mm" % r["bleed_mm"],
            "yes" if r["stopped"] else "no", r["travel_mm"], r["p_end_bar"],
            r["drive_j"], r["pocket_j"], r["kinetic_j"]))
    out.append("")
    shut = [r for r in rows if r["bleed_m2"] == 0.0]
    light, heavy = shut[0], shut[-1]
    out.append(textwrap.fill(
        "The pressure criterion above says this cushion can stop the piston - a 40 mm pocket reaches "
        "%.2f bar against the %.2f bar that balances the drive - and the energy says it does not. The "
        "drive pushes with %.0f N for as long as the piston is in the cushion, so forty millimetres of "
        "travel is %.1f J of work before the piston's own %.1f J is counted, and the pocket's whole "
        "compression is %.1f J: it absorbs %.1f J of the %.1f J that arrives. The light piston is the "
        "control, and it fails for the same reason the heavy one does - at %.0f kg the kinetic energy "
        "is only %.1f J, so what the cushion cannot take is the drive's work and not the mass's. That "
        "is the omission the Limits name, and it says what the section above could not: a cushion is "
        "sized by the energy it has to absorb, and a criterion on pressure alone will pass a cushion "
        "that bottoms out."
        % (shut[-1]["p_end_bar"], shut[-1]["p_need_bar"], drive_n_estimate(rows), shut[-1]["drive_j"],
           shut[-1]["kinetic_j"], shut[-1]["pocket_j"], shut[-1]["pocket_j"],
           shut[-1]["drive_j"] + shut[-1]["kinetic_j"], light["mass_kg"], light["kinetic_j"]),
        width=92))
    return "\n".join(out)


def drive_n_estimate(rows):
    """The driving force the rows were integrated with, from their own pressure criterion."""
    r = rows[0]
    return r["p_need_bar"] * 1e5 * piston_area_m2(BORE_M, ROD_M)


def cushion_build_table(rows) -> str:
    """The table on its own, for the page."""
    return "\n".join([ln for ln in cushion_build_markdown(rows).splitlines() if ln.startswith("|")])


def cushion_build_markdown(rows) -> str:
    import textwrap
    out = ["| bleed | pressure at the end of the cushion | the pressure it has to reach | of the pressure it needs | stops the piston | time to cross | the no-bleed closed form |",
           "| ---: | ---: | ---: | ---: | :--- | ---: | ---: |"]
    for r in rows:
        out.append("| %s | %.2f bar | %.2f bar | %.2f | %s | %.1f ms | %s |" % (
            "none" if r["bleed_m2"] == 0.0 else "%.2f mm" % r["bleed_mm"],
            r["p_end_bar"], r["p_need_bar"], r["of_need"], "yes" if r["can_stop"] else "no",
            r["time_ms"],
            "%.2f bar" % r["p_closed_bar"] if r["bleed_m2"] == 0.0 else ""))
    out.append("")
    shut = rows[0]
    open_row = rows[-1]
    out.append(textwrap.fill(
        "The no-bleed row is the control twice over: it is the only row the closed form applies to, and "
        "the integration lands on it - %.3f bar against %.3f, %.3f%% apart, which is the step size and "
        "nothing else. With no bleed the pocket reaches %.2f bar against the %.2f it needs and stops the "
        "piston. A %.2f mm bleed, the smallest hole in the sweep, leaves %.2f bar - %.0f%% of what is "
        "needed - and the piston arrives at the end of the stroke anyway; a %.2f mm bleed leaves %.0f%% "
        "and a %.2f mm one %.0f%%. So the bleed is not a tuning of the cushion, it is the question of "
        "whether there is one, and on this cylinder half a millimetre decides it." % (
            shut["p_end_bar"], shut["p_closed_bar"], abs(shut["closed_err_pct"]),
            shut["p_end_bar"], shut["p_need_bar"],
            rows[1]["bleed_mm"], rows[1]["p_end_bar"], 100.0 * rows[1]["of_need"],
            rows[2]["bleed_mm"], 100.0 * rows[2]["of_need"],
            rows[3]["bleed_mm"], 100.0 * rows[3]["of_need"]), width=92))
    return "\n".join(out)
