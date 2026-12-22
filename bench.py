"""Every number in the README, computed here: python3 bench.py rewrites the tables and the page."""
import json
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


def friction_markdown(rows, coulomb_n=20.0, seal_fraction=0.05) -> str:
    out = ["| supply | theoretical push | seal friction | useful push | delivered |",
           "| ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.1f bar | %.0f N | %.0f N | %.0f N | %.0f%% |" % (
            r["pressure_bar"], r["theoretical_n"], r["friction_n"], r["useful_n"],
            100.0 * r["delivered"] if r["delivered"] is not None else 0.0))
    out.append("")
    area = rows[0]["area_m2"]
    p_min = coulomb_n / (area * (1.0 - seal_fraction))
    out.append("A seal of %.0f N of breakaway plus %.0f%% of the force it is holding leaves nothing "
               "below %.2f bar, whatever the load is: %.0f N against an area of %.2f cm2."
               % (coulomb_n, 100.0 * seal_fraction, p_min / 1e5, coulomb_n, 1e4 * area))
    return "\n".join(out)


def replace_block(name, text):
    path = HERE / "README.md"
    if not path.exists():
        return
    src = path.read_text()
    start, end = "<!-- %s:start -->" % name, "<!-- %s:end -->" % name
    if start not in src or end not in src:
        return
    i = src.index(start) + len(start)
    j = src.index(end)
    path.write_text(src[:i] + "\n" + text.strip() + "\n" + src[j:])


def to_html(md):
    rows = [l for l in md.strip().splitlines() if l.strip()]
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


def page(force, spring, flow, energy):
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
            "<h2>The valve chokes</h2>", to_html(flow_markdown(flow)),
            "<h2>What the air costs</h2>", to_html(energy_markdown(energy))]
    (DOCS / "index.html").write_text("\n".join(html) + "\n")


def main():
    RES.mkdir(exist_ok=True)
    force = force_rows()
    spring = spring_rows()
    flow = flow_rows()
    energy = energy_rows()
    replace_block("force", force_markdown(force))
    replace_block("spring", spring_markdown(spring))
    replace_block("flow", flow_markdown(flow))
    replace_block("energy", energy_markdown(energy))
    fric = friction_rows()
    replace_block("friction", friction_markdown(fric))
    (RES / "bench.json").write_text(json.dumps(
        {"force": force, "spring": spring, "flow": flow, "energy": energy}, indent=1))
    page(force, spring, flow, energy)
    print(force_markdown(force)); print(); print(spring_markdown(spring)); print()
    print(flow_markdown(flow)); print(); print(energy_markdown(energy))


if __name__ == "__main__":
    main()
