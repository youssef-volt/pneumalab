"""Every number in the README, computed here: python3 bench.py rewrites the tables and the page."""
import json
import math
import pathlib

from pneumalab import air as A

HERE = pathlib.Path(__file__).resolve().parent
RES = HERE / "results"
DOCS = HERE / "docs"

PRESSURES_BAR = (2.0, 4.0, 6.0, 8.0)
MASSES_KG = (1.0, 5.0, 20.0)
DOWNSTREAM_BAR = (1.0, 2.0, 3.0, 4.5, 5.5)


def force_rows(pressures_bar=PRESSURES_BAR, bore_m=A.BORE_M, rod_m=A.ROD_M):
    a_full = A.piston_area_m2(bore_m, 0.0)
    a_ann = A.piston_area_m2(bore_m, rod_m)
    return [{"pressure_bar": p, "area_cm2": 1e4 * a_full,
             "push_n": A.force_n(p * 1e5, a_full), "pull_n": A.force_n(p * 1e5, a_ann)}
            for p in pressures_bar]


def force_markdown(rows) -> str:
    out = ["| supply | bore area | push | pull | rod costs |", "| ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.0f bar | %.2f cm2 | %.0f N | %.0f N | %.0f%% |" % (
            r["pressure_bar"], r["area_cm2"], r["push_n"], r["pull_n"],
            100.0 * (1.0 - r["pull_n"] / r["push_n"])))
    return "\n".join(out)


def spring_rows(pressures_bar=PRESSURES_BAR, masses_kg=MASSES_KG, bore_m=A.BORE_M, rod_m=A.ROD_M):
    a = A.piston_area_m2(bore_m, rod_m)
    v = a * (A.STROKE_M + A.DEAD_M)
    rows = []
    for p in pressures_bar:
        k = A.stiffness_n_per_m(a, v, p * 1e5)
        rows.append({"pressure_bar": p, "bulk_bar": A.bulk_modulus_pa(p * 1e5) / 1e5,
                     "stiffness_n_m": k,
                     "hz": {m: A.natural_hz(k, m) for m in masses_kg}})
    return rows


def spring_markdown(rows, masses_kg=MASSES_KG) -> str:
    head = "| supply | air bulk modulus | gas spring | " + " | ".join("%.0f kg" % m for m in masses_kg) + " |"
    out = [head, "| ---: | ---: | ---: | " + " | ".join("---:" for _ in masses_kg) + " |"]
    for r in rows:
        out.append("| %.0f bar | %.1f bar | %.0f N/m | %s |" % (
            r["pressure_bar"], r["bulk_bar"], r["stiffness_n_m"],
            " | ".join("%.1f Hz" % r["hz"][m] for m in masses_kg)))
    return "\n".join(out)


HOSE_LENGTHS = (0.0, 0.5, 1.0, 2.0, 5.0)


def hose_rows(lengths=HOSE_LENGTHS, pressure_bar=6.0, mass_kg=20.0, bore_m=A.BORE_M,
              rod_m=A.ROD_M, stroke_m=A.STROKE_M, dead_m=A.DEAD_M,
              hose_bore_m=A.HOSE_BORE_M):
    """The line's volume against the cylinder's: what it costs in spring, in frequency, and in air.

    The Limits say the volume of the hose is absent. It is the cheapest of the missing pieces: the gas
    spring is gamma p A^2 / V, so the hose enters V and nothing else, and the row at zero length has to
    reproduce the spring table's 6 bar row for the section to be about the same cylinder.
    """
    a = A.piston_area_m2(bore_m, rod_m)
    v = a * (stroke_m + dead_m)
    p = pressure_bar * 1e5
    k_bare = A.stiffness_n_per_m(a, v, p)
    rows = []
    for length in lengths:
        v_hose = A.hose_volume_m3(length, hose_bore_m)
        k = A.stiffness_n_per_m(a, v + v_hose, p)
        rows.append({"length_m": length, "hose_cm3": 1e6 * v_hose,
                     "of_the_air": v_hose / (v + v_hose),
                     "stiffness_n_m": k, "over_bare": k / k_bare,
                     "hz": A.natural_hz(k, mass_kg),
                     "air_j": v_hose * A.specific_energy_j_per_m3(p),
                     "chamber_j": v * A.specific_energy_j_per_m3(p)})
    return rows


def hose_markdown(rows) -> str:
    out = ["| hose length | the line's air | of the trapped air | gas spring | of the bare spring | frequency, 20 kg | air to fill it, each cycle |",
           "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.1f m | %.1f cm3 | %.1f%% | %.0f N/m | %.3f | %.2f Hz | %.0f J |" % (
            r["length_m"], r["hose_cm3"], 100.0 * r["of_the_air"], r["stiffness_n_m"],
            r["over_bare"], r["hz"], r["air_j"]))
    return "\n".join(out)


def flow_rows(downstream_bar=DOWNSTREAM_BAR, supply_pa=A.SUPPLY_PA, valve_mm2=1.0,
              bore_m=A.BORE_M, rod_m=A.ROD_M):
    a = A.piston_area_m2(bore_m, rod_m)
    valve_area = valve_mm2 * 1e-6
    rows = []
    for p2 in downstream_bar:
        ratio = p2 * 1e5 / supply_pa
        rows.append({"downstream_bar": p2, "ratio": ratio, "choked": ratio <= A.CRITICAL_RATIO,
                     "mdot_g_s": 1000.0 * A.valve_mass_flow_kg_s(supply_pa, p2 * 1e5, valve_area),
                     "speed_mm_s": 1000.0 * A.piston_speed_m_s(supply_pa, p2 * 1e5, valve_area, a)})
    return rows


def flow_markdown(rows) -> str:
    out = ["| downstream | pressure ratio | regime | mass flow | piston speed |",
           "| ---: | ---: | --- | ---: | ---: |"]
    for r in rows:
        out.append("| %.1f bar | %.2f | %s | %.2f g/s | %.0f mm/s |" % (
            r["downstream_bar"], r["ratio"], "choked" if r["choked"] else "subsonic",
            r["mdot_g_s"], r["speed_mm_s"]))
    return "\n".join(out)


def valve_gain_rows(downstream_bar=DOWNSTREAM_BAR, supply_pa=A.SUPPLY_PA,
                    valve_mm2=1.0, step_mm2=1e-3):
    """The valve's incremental gain, which is flat until the chamber comes up to the supply.

    The flow through an orifice is exactly linear in its area while the flow is choked, so below a
    pressure ratio of 0.53 the gain from spool area to mass flow is one number and the actuator's
    speed is proportional to the command. Above it the same orifice is subsonic and the gain falls as
    the chamber pressure approaches the supply - which is where a pneumatic axis stops being linear,
    and it is the half of "nothing about control" that needs no loop to state: a loop whose gain was
    set at the low end of the stroke is hot at the top of it, and the ratio between the two ends is
    what this table is.
    """
    a = valve_mm2 * 1e-6
    d = step_mm2 * 1e-6
    rows = []
    choked_gain = None
    for p2 in downstream_bar:
        lo = A.valve_mass_flow_kg_s(supply_pa, p2 * 1e5, a)
        hi = A.valve_mass_flow_kg_s(supply_pa, p2 * 1e5, a + d)
        gain = (hi - lo) / d
        if choked_gain is None:
            choked_gain = gain
        rows.append({"downstream_bar": p2, "ratio": p2 * 1e5 / supply_pa,
                     "choked": p2 * 1e5 / supply_pa <= A.CRITICAL_RATIO,
                     "gain_kg_s_per_m2": gain,
                     "relative": gain / choked_gain if choked_gain else 1.0})
    return rows


def valve_gain_markdown(rows) -> str:
    import textwrap
    out = ["| chamber pressure | pressure ratio | regime | the valve's gain | against the choked gain |",
           "| ---: | ---: | --- | ---: | ---: |"]
    for r in rows:
        out.append("| %.1f bar | %.2f | %s | %.0f kg/s per m2 | %.2fx |" % (
            r["downstream_bar"], r["ratio"], "choked" if r["choked"] else "subsonic",
            r["gain_kg_s_per_m2"], r["relative"]))
    out.append("")
    choked = [r for r in rows if r["choked"]]
    sub = [r for r in rows if not r["choked"]]
    worst = min(sub, key=lambda r: r["relative"]) if sub else None
    out.append(textwrap.fill(
        "The choked rows are one number to the digit - %.0f kg/s per square metre of valve, the same "
        "at %.1f bar in the chamber as at %.1f - because a choked orifice's flow is linear in its "
        "area and the downstream pressure does not enter it. That is the half of the stroke a fixed "
        "gain is right on. Above the 0.53 ratio the flow becomes subsonic and the gain falls away: "
        "%.2fx at %.1f bar and %.2fx at %.1f bar against the choked value, because the orifice is "
        "being asked to pass air into a chamber that is nearly at the supply. So the same spool "
        "movement that gives one speed at the bottom of the stroke gives %.2f of it at the top, and a "
        "controller with one gain is either slow at the bottom or hot at the top. What this file "
        "still does not have is the loop itself - this is the plant's gain, not a tuned axis." % (
            choked[0]["gain_kg_s_per_m2"] if choked else 0.0,
            choked[0]["downstream_bar"] if choked else 0.0,
            choked[-1]["downstream_bar"] if choked else 0.0,
            sub[0]["relative"] if sub else 1.0, sub[0]["downstream_bar"] if sub else 0.0,
            worst["relative"] if worst else 1.0, worst["downstream_bar"] if worst else 0.0,
            worst["relative"] if worst else 1.0),
        width=92))
    return "\n".join(out)


def energy_rows(pressures_bar=PRESSURES_BAR, litres=(1.0, 10.0, 100.0)):
    rows = []
    for p in pressures_bar:
        per_m3 = A.specific_energy_j_per_m3(p * 1e5)
        rows.append({"pressure_bar": p, "j_per_m3": per_m3,
                     "kwh_per_m3": per_m3 / 3.6e6,
                     "j_per_litre": per_m3 / 1000.0})
    return rows


def energy_markdown(rows) -> str:
    out = ["| supply | per m3 at that pressure | per litre | in kWh |",
           "| ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.0f bar | %.1f kJ | %.1f J | %.4f |" % (
            r["pressure_bar"], r["j_per_m3"] / 1000.0, r["j_per_litre"], r["kwh_per_m3"]))
    return "\n".join(out)


#: radial clearances a worn seal could leave, micrometres
CLEARANCES_UM = (2, 5, 10, 20)
#: supply pressures the leak table walks, bar
LEAK_BARS = (1, 4, 8)


def leak_rows(clearances_um=CLEARANCES_UM, pressures_bar=LEAK_BARS, seal_length_m=0.010,
              bore_m=None, travel_mm=10.0) -> list[dict]:
    """What a shut cylinder does about holding a position, when the seal is a clearance.

    The Limits say two things that meet here. "What is still absent is the other half of holding a
    position - leakage past the piston seal, which is what makes a shut cylinder drift rather than
    hold", and "it cannot do that without closing the valve, because both chambers are compressible
    and the load is free to move". Both are true, and together they are not enough: closing the valve
    is the only thing a pneumatic axis can do about position, and the seal then decides how long the
    position lasts. The clearance is a plain annulus - which is an upper bound, because a real lip
    seal is not one - and the leak is cubic in it.
    """
    from pneumalab import air as A
    bore = bore_m if bore_m is not None else A.BORE_M
    area = math.pi * (bore / 2.0) ** 2
    rows = []
    for h_um in clearances_um:
        for bar in pressures_bar:
            q = A.seal_leak_m3_s(bore, h_um * 1e-6, seal_length_m, bar * 1e5)
            drift = A.drift_mm_per_h(q, area)
            rows.append({"clearance_um": h_um, "pressure_bar": bar,
                         "leak_mm3_s": q * 1e9, "drift_mm_per_h": drift,
                         "seconds_per_10mm": 3600.0 * travel_mm / drift if drift else float("inf")})
    return rows


def leak_table(rows) -> str:
    out = ["| radial clearance | pressure | leak | drift | seconds to move 10 mm |",
           "| ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %d um | %d bar | %.0f mm3/s | %.0f mm/h | %.1f s |" % (
            r["clearance_um"], r["pressure_bar"], r["leak_mm3_s"], r["drift_mm_per_h"],
            r["seconds_per_10mm"]))
    return "\n".join(out)


def leak_note(rows) -> str:
    import textwrap
    tight = [r for r in rows if r["clearance_um"] == 2 and r["pressure_bar"] == 4][0]
    wide = [r for r in rows if r["clearance_um"] == 20 and r["pressure_bar"] == 4][0]
    return textwrap.fill(
        "The leak is cubic in the clearance, so the table is not a gentle one: a 2 um gap at 4 bar "
        "drifts %.0f mm/h and covers 10 mm in %.0f seconds, and a 20 um gap - a worn seal, not a "
        "failed one - covers the same 10 mm in %.1f seconds. The 5 um row at 8 bar and the 10 um row "
        "at 1 bar are the same number, which is the cube showing itself: eight times the clearance is "
        "eight times the leak at a eighth of the pressure. Closing the valve fixes the pressure and "
        "the seal then empties the cylinder anyway, which is the answer to the Limits' second "
        "sentence: a pneumatic axis does not hold a position with a shut valve, it holds it for as "
        "long as the seal allows. That this is a plain annulus makes every number here an upper "
        "bound - a lip seal is not one, and its leak is smaller by orders of magnitude - but the "
        "shape of the answer does not depend on the coefficient." % (
            tight["drift_mm_per_h"], tight["seconds_per_10mm"], wide["seconds_per_10mm"]), width=92)


def leak_markdown(rows) -> str:
    """The table and the paragraph under it, which is what the README block carries."""
    return leak_table(rows) + "\n\n" + leak_note(rows)


def friction_rows(pressures_bar=(0.5, 1.0, 2.0, 4.0, 6.0, 8.0), coulomb_n=20.0,
                  seal_fraction=0.05, bore_m=A.BORE_M, rod_m=A.ROD_M) -> list[dict]:
    """What the seal costs the force, and the pressure below which the cylinder cannot move at all.

    The Limits say there is no friction and that a real air cylinder's friction is a large fraction
    of its force at low pressure. It is a fraction at every pressure, which is the point: a seal has
    a breakaway force that does not care how hard the cylinder is pushing plus a part that grows with
    the pressure it is holding, so the useful force is ``F - (coulomb + fraction F)`` and there is a
    supply below which nothing is left. That supply is ``coulomb / (A (1 - fraction))``, and it does
    not depend on the load.
    """
    # the push side, which is the bore alone: the force table above is the push side, and a friction
    # table against the annulus would not be the same cylinder
    area = A.piston_area_m2(bore_m)
    rows = []
    for p_bar in pressures_bar:
        p = p_bar * 1e5
        theory = A.force_n(p, area)
        friction = coulomb_n + seal_fraction * theory
        useful = theory - friction
        rows.append({"pressure_bar": p_bar, "area_m2": area, "theoretical_n": theory,
                     "friction_n": friction, "useful_n": useful,
                     "delivered": (useful / theory) if theory else None})
    return rows


def friction_table(rows) -> str:
    out = ["| supply | theoretical push | seal friction | useful push | delivered |",
           "| ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.1f bar | %.0f N | %.0f N | %.0f N | %.0f%% |" % (
            r["pressure_bar"], r["theoretical_n"], r["friction_n"], r["useful_n"],
            100.0 * r["delivered"] if r["delivered"] is not None else 0.0))
    return "\n".join(out)


def friction_note(rows, coulomb_n=20.0, seal_fraction=0.05) -> str:
    area = rows[0]["area_m2"]
    p_min = coulomb_n / (area * (1.0 - seal_fraction))
    return ("A seal of %.0f N of breakaway plus %.0f%% of the force it is holding leaves nothing "
            "below %.2f bar, whatever the load is: %.0f N against an area of %.2f cm2."
            % (coulomb_n, 100.0 * seal_fraction, p_min / 1e5, coulomb_n, 1e4 * area))


def friction_markdown(rows, coulomb_n=20.0, seal_fraction=0.05) -> str:
    """The table and the line under it, which is what the README block carries."""
    return friction_table(rows) + "\n\n" + friction_note(rows, coulomb_n, seal_fraction)


EXPONENTS = (1.0, 1.1, 1.2, 1.3, 1.4)


def polytropic_rows(exponents=EXPONENTS, pressure_bar=6.0, mass_kg=20.0,
                    bore_m=A.BORE_M, dead_m=A.DEAD_M, stroke_m=A.STROKE_M,
                    start_fraction=0.5) -> list[dict]:
    """The exponent between the two cases the Limits name, on the cylinder's own numbers.

    The Limits say the model is isothermal, that a real cylinder sits somewhere between isothermal and
    adiabatic, and which way the two cases err. The gas spring is `n p A^2 / V` with `n` the exponent,
    so it is a straight line in `n`; the work of expanding a trapped volume and the work of making the
    air are not, and they are what the claim is about.

    The trapped volume starts at `start_fraction` of the stroke and the rod runs to the end of it, and
    the compression cost is per cubic metre of free air at atmospheric, single stage, no intercooling.
    """
    area = A.piston_area_m2(bore_m)
    p_atm = 1.01325e5
    p = pressure_bar * 1e5
    v0 = area * (dead_m + start_fraction * stroke_m)
    v1 = area * (dead_m + stroke_m)
    rows = []
    for n in exponents:
        k = A.stiffness_n_per_m(area, v0, p, gamma=n)
        if abs(n - 1.0) < 1e-12:
            work = p * v0 * math.log(v1 / v0)
            cost = p_atm * math.log(p / p_atm)
        else:
            work = p * v0 / (n - 1.0) * (1.0 - (v0 / v1) ** (n - 1.0))
            cost = p_atm * n / (n - 1.0) * ((p / p_atm) ** ((n - 1.0) / n) - 1.0)
        rows.append({"exponent": n, "stiffness_n_per_m": k,
                     "frequency_hz": A.natural_hz(k, mass_kg),
                     "expansion_j": work, "cost_j_per_m3_free": cost})
    return rows


def polytropic_markdown(rows) -> str:
    out = ["| exponent n | gas spring | frequency, 20 kg | work from one expansion | work to make the air |",
           "| ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.1f%s | %.1f kN/m | %.1f Hz | %.1f J | %.0f kJ/m3 |" % (
            r["exponent"], " (isothermal)" if abs(r["exponent"] - 1.0) < 1e-12
            else (" (adiabatic)" if abs(r["exponent"] - 1.4) < 1e-12 else ""),
            r["stiffness_n_per_m"] / 1e3, r["frequency_hz"], r["expansion_j"],
            r["cost_j_per_m3_free"] / 1e3))
    return "\n".join(out)


TWO_CHAMBER_BAR = ((6.0, 6.0), (3.0, 3.0), (6.0, 1.0), (6.0, 0.5))


def two_chamber_rows(states_bar=TWO_CHAMBER_BAR, mass_kg=20.0, load_n=100.0,
                     bore_m=A.BORE_M, rod_m=A.ROD_M, stroke_m=A.STROKE_M, dead_m=A.DEAD_M,
                     fraction=0.5) -> list[dict]:
    """Both chambers of a double-acting cylinder, with both ports shut, at mid-stroke.

    The Limits say one volume and one pressure. There are two, and with the ports shut they are springs
    in parallel: the piston moving one way compresses one and stretches the other, and both push back.
    The row that matters is the top one, both chambers at the supply, against the single-chamber number
    the spring table carries - and the second thing the table says is that a pneumatic holds a position
    to about a centimetre and only while nothing is pushing it.
    """
    a_bore = A.piston_area_m2(bore_m, 0.0)
    a_ann = A.piston_area_m2(bore_m, rod_m)
    v_bore = a_bore * (fraction * stroke_m + dead_m)
    v_ann = a_ann * (fraction * stroke_m + dead_m)
    one = A.stiffness_n_per_m(a_ann, a_ann * (stroke_m + dead_m), A.SUPPLY_PA)
    rows = []
    for p_bore, p_ann in states_bar:
        k = A.two_chamber_stiffness_n_per_m(a_bore, v_bore, p_bore * 1e5,
                                           a_ann, v_ann, p_ann * 1e5)
        rows.append({"pressure_bore_bar": p_bore, "pressure_ann_bar": p_ann,
                     "stiffness_n_m": k, "frequency_hz": A.natural_hz(k, mass_kg),
                     "deflection_mm": 1000.0 * load_n / k, "over_one_chamber": k / one,
                     "one_chamber_n_m": one})
    return rows


def two_chamber_markdown(rows) -> str:
    out = ["| the two chambers | gas spring | frequency, 20 kg | 100 N of extra load moves it | over the one-chamber figure |",
           "| --- | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.1f / %.1f bar | %.1f kN/m | %.1f Hz | %.1f mm | %.2f |" % (
            r["pressure_bore_bar"], r["pressure_ann_bar"], r["stiffness_n_m"] / 1e3,
            r["frequency_hz"], r["deflection_mm"], r["over_one_chamber"]))
    return "\n".join(out)


def replace_block(name, text):
    path = HERE / "README.md"
    if not path.exists():
        return
    src = path.read_text()
    start, end = "<!-- %s:start -->" % name, "<!-- %s:end -->" % name
    if start not in src or end not in src:
        raise KeyError("no %s markers in README.md - a block that silently writes nothing "
                       "cannot pass" % name)
    i = src.index(start) + len(start)
    j = src.index(end)
    path.write_text(src[:i] + "\n" + text.strip() + "\n" + src[j:])


def to_html(md):
    #: the table ends at the first line that is not a row: a paragraph after it is prose for the
    #: README, and letting it through puts paragraphs into the page as table rows - which the check
    #: that every <tr> has more than one cell catches, and caught here on 26 December
    rows = []
    for line in md.strip().splitlines():
        if not line.strip():
            continue
        if not line.startswith("|"):
            break
        rows.append(line)
    out = ["<table><thead><tr>"]
    for cell in rows[0].strip("|").split("|"):
        out.append("<th>%s</th>" % cell.strip())
    out.append("</tr></thead><tbody>")
    for row in rows[2:]:
        out.append("<tr>")
        for cell in row.strip("|").split("|"):
            out.append("<td>%s</td>" % cell.strip())
        out.append("</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def page(force, spring, hose, flow, energy, fric, poly, two, leak, build=None, diff=None):
    DOCS.mkdir(exist_ok=True)
    css = ("body{font-family:system-ui,sans-serif;max-width:48rem;margin:2rem auto;padding:0 1rem;"
           "line-height:1.5;color:#16181d}h1{font-size:1.6rem}h2{font-size:1.1rem;margin-top:2rem}"
           "table{border-collapse:collapse;width:100%;font-size:.9rem;margin:1rem 0}"
           "th,td{border-bottom:1px solid #e3e5ea;padding:.35rem .5rem;text-align:right}"
           "th:first-child,td:first-child{text-align:left}")
    html = ["<!doctype html><meta charset='utf-8'><title>Pneumalab</title><style>%s</style>" % css,
            "<h1>Pneumalab</h1>",
            "<p>An air cylinder and the valve that feeds it: the force is the same as any fluid's, "
            "and nothing else is. The air's spring is the pressure it is at, the valve chokes above a "
            "pressure ratio of 0.53, and the air itself is the expensive part.</p>",
            "<h2>Force</h2>", to_html(force_markdown(force)),
            "<h2>The gas spring, which is the pressure</h2>", to_html(spring_markdown(spring)),
            "<h2>The hose is volume, before it is anything else</h2>", to_html(hose_markdown(hose)),
            "<h2>The valve chokes</h2>", to_html(flow_markdown(flow)),
            "<h2>What the air costs</h2>", to_html(energy_markdown(energy)),
            "<h2>What the seal costs</h2>", to_html(friction_table(fric)),
            "<h2>The exponent between isothermal and adiabatic</h2>", to_html(polytropic_markdown(poly)),
            "<h2>Two chambers, and the spring that is only there with the valve shut</h2>",
            to_html(two_chamber_markdown(two)),
            "<h2>What a shut cylinder does about holding a position</h2>",
            to_html(leak_table(leak)),
            "<h2>The cushion, which is a compression ratio before it is a bleed setting</h2>",
            to_html(A.cushion_markdown(A.cushion_rows())),
            "<h2>Whether the pocket builds that pressure in time</h2>",
            to_html(A.cushion_build_table(build if build is not None else A.cushion_build_rows()))]
    if diff:
        html.append("<h2>A single rod, which makes the cylinder two cylinders</h2>")
        html.append(to_html(A.differential_markdown(diff)))
    (DOCS / "index.html").write_text("\n".join(html) + "\n")


#: silencer areas, as a multiple of the valve's own area: None is no silencer at all, which is the
#: control every row is read against
SILENCER_RATIOS = (None, 4.0, 2.0, 1.0, 0.5, 0.25)


def silencer_rows(valve_areas_mm2=(1.0, 2.0, 4.0), ratios=SILENCER_RATIOS) -> list[dict]:
    """What a silencer on the exhaust costs, which is the Limits' one line about the exhaust.

    The Limits say there is no silencer on the exhaust. A silencer is an orifice in series with the
    valve, and two orifices in series are not one area: the same mass flow goes through both, so the
    intermediate pressure settles where the two agree, and either of them may be choked while the other
    is not. That is why a silencer the same size as the valve costs nothing - the valve is the
    bottleneck and the silencer only has to pass what the valve already limits - and why one a quarter
    of the size does not cost three quarters of the speed but rather the number in the table.

    ``ratios`` is the silencer's area as a multiple of the valve's, so the same table holds for every
    valve size. The bare valve is the control: at ``None`` the two columns must be the same number.
    """
    a_piston = A.piston_area_m2()
    rows = []
    for ratio in ratios:
        row = {"ratio": ratio}
        for va in valve_areas_mm2:
            bare = A.piston_speed_m_s(A.SUPPLY_PA, 1.013e5, va * 1e-6, a_piston)
            if ratio is None:
                speed = bare
            else:
                speed = A.silencer_speed_m_s(va * 1e-6, va * ratio * 1e-6, piston_area=a_piston)
            row["valve_%.1f" % va] = {"bare_m_s": bare, "speed_m_s": speed,
                                      "fraction": speed / bare if bare > 0.0 else 0.0}
        rows.append(row)
    return rows


def silencer_markdown(rows, valve_areas_mm2=(1.0, 2.0, 4.0)) -> str:
    import textwrap
    head = "| silencer, as a multiple of the valve's area | " + " | ".join(
        "%.1f mm2 valve" % va for va in valve_areas_mm2) + " |"
    out = [head, "| ---: | " + " | ".join("---:" for _ in valve_areas_mm2) + " |"]
    for r in rows:
        cells = []
        for va in valve_areas_mm2:
            c = r["valve_%.1f" % va]
            cells.append("%.3f m/s (%.0f%%)" % (c["speed_m_s"], 100.0 * c["fraction"]))
        label = "none" if r["ratio"] is None else "%.2fx" % r["ratio"]
        out.append("| %s | %s |" % (label, " | ".join(cells)))
    out.append("")
    big = rows[1]
    same = [r for r in rows if r["ratio"] == 1.0][0]
    small = rows[-1]
    worst = max(valve_areas_mm2)
    out.append(textwrap.fill(
        "A silencer four times the valve's area costs nothing - %.0f%% of the bare valve's speed - "
        "because the valve is choked and the silencer only has to pass what the valve already limits. "
        "Once the silencer is within a factor of a few of the valve it bites, and the column is the "
        "same number on every valve size: %.0f%% at parity, %.0f%% at half the area and %.0f%% at a "
        "quarter. That is the scaling result and it is not obvious: the loss is a function of the area "
        "ratio alone, because the two orifices share the same gas and the same discharge coefficient, "
        "so the intermediate pressure scales with the upstream pressure and the valve's size cancels. A "
        "silencer is therefore chosen against the valve's area and not against the flow. The bare "
        "valve is the control in the first row, and it has to reproduce the single-orifice formula to "
        "the digit - which is what the bisection on the intermediate pressure is checked on before any "
        "of the rest of the table means anything."
        % (100.0 * big["valve_%.1f" % valve_areas_mm2[0]]["fraction"],
           100.0 * same["valve_%.1f" % valve_areas_mm2[0]]["fraction"],
           100.0 * [r for r in rows if r["ratio"] == 0.5][0]["valve_%.1f" % valve_areas_mm2[0]]["fraction"],
           100.0 * small["valve_%.1f" % valve_areas_mm2[0]]["fraction"]), width=92))
    return "\n".join(out)


def main():
    RES.mkdir(exist_ok=True)
    force = force_rows()
    spring = spring_rows()
    flow = flow_rows()
    energy = energy_rows()
    replace_block("force", force_markdown(force))
    replace_block("spring", spring_markdown(spring))
    hose = hose_rows()
    replace_block("hose", hose_markdown(hose))
    replace_block("flow", flow_markdown(flow))
    replace_block("valve_gain", valve_gain_markdown(valve_gain_rows()))
    sil = silencer_rows()
    replace_block("silencer", silencer_markdown(sil))
    replace_block("energy", energy_markdown(energy))
    fric = friction_rows()
    replace_block("friction", friction_markdown(fric))
    poly = polytropic_rows()
    replace_block("polytropic", polytropic_markdown(poly))
    two = two_chamber_rows()
    replace_block("two_chamber", two_chamber_markdown(two))
    leak = leak_rows()
    replace_block("leak", leak_markdown(leak))
    cushion = A.cushion_rows()
    replace_block("cushion", A.cushion_markdown(cushion))
    build = A.cushion_build_rows()
    replace_block("cushion_build", A.cushion_build_markdown(build))
    cushion_energy = A.cushion_energy_rows()
    replace_block("cushion_energy", A.cushion_energy_markdown(cushion_energy))
    hold = A.hold_band_rows()
    replace_block("hold_band", A.hold_band_markdown(hold))
    (RES / "bench.json").write_text(json.dumps(
        {"force": force, "spring": spring, "flow": flow, "energy": energy,
         "friction": fric, "polytropic": poly, "two_chamber": two, "silencer": sil,
         "hold_band": hold,
         "cushion_build": build, "cushion_energy": cushion_energy}, indent=1))
    diff = A.differential_rows()
    replace_block("differential", A.differential_markdown(diff))
    page(force, spring, hose, flow, energy, fric, poly, two, leak, build, diff)
    print(force_markdown(force)); print(); print(spring_markdown(spring)); print()
    print(flow_markdown(flow)); print(); print(energy_markdown(energy)); print()
    print(A.cushion_build_markdown(build)); print(); print(A.cushion_energy_markdown(cushion_energy)); print()
    print(friction_markdown(fric)); print(); print(polytropic_markdown(poly)); print()
    print(two_chamber_markdown(two))


if __name__ == "__main__":
    main()
