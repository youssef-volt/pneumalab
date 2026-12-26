"""Every check this repository runs. No pytest: python3 tests/test_pneumalab.py"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bench
from pneumalab import air as A

ran = [0]


def check(name, cond, detail=""):
    ran[0] += 1
    if not cond:
        raise SystemExit("FAIL %s %s" % (name, detail))
    print("ok  ", name)


readme = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "README.md")).read()

# --- the same two multiplications as any fluid
a_full = A.piston_area_m2(0.032, 0.0)
a_ann = A.piston_area_m2(0.032, 0.012)
check("the bore area is pi d^2/4 and the annulus is that less the rod",
      abs(a_full - math.pi * 0.032 ** 2 / 4.0) < 1e-15
      and abs(a_ann - (a_full - math.pi * 0.012 ** 2 / 4.0)) < 1e-15)
check("force is pressure times area, exactly", abs(A.force_n(6e5, a_full) - 6e5 * a_full) < 1e-12)
try:
    A.piston_area_m2(0.032, 0.032)
    check("a rod as wide as the bore is refused", False)
except ValueError:
    check("a rod as wide as the bore is refused", True)

# --- the gas spring, which is the pressure
check("the bulk modulus is gamma p, so it is the pressure and not a property of the gas",
      abs(A.bulk_modulus_pa(6e5) - 1.4 * 6e5) < 1e-9)
check("and the stiffness follows it: twice the pressure is twice the spring",
      abs(A.stiffness_n_per_m(a_full, 1e-4, 12e5) / A.stiffness_n_per_m(a_full, 1e-4, 6e5) - 2.0)
      < 1e-12)
check("the frequency is sqrt(k/m)/2pi, so twice the mass is 1/sqrt(2) the frequency",
      abs(A.natural_hz(1000.0, 2.0) / A.natural_hz(1000.0, 1.0) - 1.0 / math.sqrt(2.0)) < 1e-12)
check("and the air spring is far softer than the same cylinder of oil",
      A.stiffness_n_per_m(a_full, 1e-4, 6e5) < 1.6e9 * a_full ** 2 / 1e-4 / 100.0)

# --- choked flow: the whole point of the section
check("the critical ratio is the isentropic one, 0.528",
      abs(A.CRITICAL_RATIO - (2.0 / 2.4) ** (1.4 / 0.4)) < 1e-15
      and abs(A.CRITICAL_RATIO - 0.5283) < 1e-3)
_choked = [A.valve_mass_flow_kg_s(6e5, p, 1e-6) for p in (1e5, 2e5, 3e5)]
check("below the critical ratio the flow does not depend on the downstream pressure at all",
      max(_choked) - min(_choked) < 1e-15, _choked)
check("and above it the flow falls as the downstream pressure comes up",
      A.valve_mass_flow_kg_s(6e5, 4.5e5, 1e-6) < _choked[0]
      and A.valve_mass_flow_kg_s(6e5, 5.5e5, 1e-6) < A.valve_mass_flow_kg_s(6e5, 4.5e5, 1e-6))
check("a choked valve passes twice the flow of half the area, and twice for twice the supply",
      abs(A.valve_mass_flow_kg_s(6e5, 1e5, 2e-6) / A.valve_mass_flow_kg_s(6e5, 1e5, 1e-6) - 2.0) < 1e-12
      and abs(A.valve_mass_flow_kg_s(12e5, 1e5, 1e-6) / A.valve_mass_flow_kg_s(6e5, 1e5, 1e-6) - 2.0)
      < 1e-12)
check("no supply, no area or no pressure difference passes nothing",
      A.valve_mass_flow_kg_s(0.0, 0.0, 1e-6) == 0.0
      and A.valve_mass_flow_kg_s(6e5, 1e5, 0.0) == 0.0
      and A.valve_mass_flow_kg_s(6e5, 6e5, 1e-6) == 0.0)
check("the piston speed is the valve's volume flow over the piston's area",
      abs(A.piston_speed_m_s(6e5, 1e5, 1e-6, a_full)
          - A.valve_flow_m3_s(6e5, 1e5, 1e-6) / a_full) < 1e-15)

# --- the energy
check("the compression energy is p ln(p/p_atm) per cubic metre, and nothing at atmospheric",
      abs(A.specific_energy_j_per_m3(6e5) - 6e5 * math.log(6e5 / 1.01325e5)) < 1e-9
      and A.specific_energy_j_per_m3(1.0e5) == 0.0)
check("it grows faster than the pressure does, which is why shop air is priced by the cubic metre",
      A.specific_energy_j_per_m3(12e5) > 2.0 * A.specific_energy_j_per_m3(6e5))

# --- the README carries the tables the code produces
for _name, _block in (("force", bench.force_markdown(bench.force_rows())),
                      ("spring", bench.spring_markdown(bench.spring_rows())),
                      ("flow", bench.flow_markdown(bench.flow_rows())),
                      ("energy", bench.energy_markdown(bench.energy_rows()))):
    for _line in _block.splitlines():
        if _line.startswith("|"):
            check("the README quotes the %s table" % _name, _line in readme, _line)

# --- the valve's gain, which is the flow table differentiated ------------------------------
_vg = bench.valve_gain_rows()
_choked = [r for r in _vg if r["choked"]]
_sub = [r for r in _vg if not r["choked"]]
check("a choked orifice's gain is one number, whatever the chamber pressure is",
      len(_choked) >= 3 and all(abs(r["gain_kg_s_per_m2"] - _choked[0]["gain_kg_s_per_m2"]) < 1e-9
                                for r in _choked),
      [round(r["gain_kg_s_per_m2"], 3) for r in _choked])
check("and it falls as the chamber comes up to the supply, monotonically",
      len(_sub) >= 2 and all(b["gain_kg_s_per_m2"] < a["gain_kg_s_per_m2"]
                             for a, b in zip(_sub, _sub[1:]))
      and all(r["gain_kg_s_per_m2"] < _choked[0]["gain_kg_s_per_m2"] for r in _sub),
      [round(r["relative"], 3) for r in _sub])
check("the gain the table reports is the flow table's flow differentiated, not a second model",
      all(abs((bench.valve_gain_rows(downstream_bar=(r["downstream_bar"],))[0]["gain_kg_s_per_m2"]
               * 1e-6) - (A.valve_mass_flow_kg_s(A.SUPPLY_PA, r["downstream_bar"] * 1e5, 1.001e-6)
                           - A.valve_mass_flow_kg_s(A.SUPPLY_PA, r["downstream_bar"] * 1e5, 1.0e-6))
              / 1e-3) < 1e-6 for r in _vg))
for _line in bench.valve_gain_markdown(_vg).splitlines():
    if _line.startswith("|"):
        check("the README quotes the valve-gain table", _line in readme, _line)

# --- what the seal costs, and the pressure below which nothing moves ----------------------
_fr = bench.friction_rows()
check("the push area is the force table's, so the two tables are the same cylinder",
      abs(_fr[0]["theoretical_n"] - A.force_n(0.5e5, A.piston_area_m2(A.BORE_M))) < 1e-9
      and abs([r for r in _fr if r["pressure_bar"] == 6.0][0]["theoretical_n"] - 483.0) < 1.0,
      _fr[0]["theoretical_n"])
check("the fraction the cylinder delivers climbs with the pressure",
      all(b["delivered"] > a["delivered"] for a, b in zip(_fr, _fr[1:])),
      [round(r["delivered"], 3) for r in _fr])
check("and there is a pressure below which it delivers nothing, from the seal alone",
      abs(20.0 / (_fr[0]["area_m2"] * 0.95) - 0.26e5) < 0.01e5, _fr[0]["area_m2"])
check("the README quotes the friction table",
      all(line in open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                    "README.md")).read()
          for line in bench.friction_markdown(_fr).splitlines() if line.startswith("|")))

_poly = bench.polytropic_rows()
check("the gas spring is linear in the exponent: adiabatic is exactly gamma times isothermal",
      abs(_poly[-1]["stiffness_n_per_m"] / _poly[0]["stiffness_n_per_m"] - 1.4) < 1e-12,
      _poly[-1]["stiffness_n_per_m"] / _poly[0]["stiffness_n_per_m"])
check("but the work is not: one expansion delivers less as the exponent rises, and the air costs "
      "more to make - so isothermal is optimistic for the energy too",
      all(a["expansion_j"] > b["expansion_j"] and a["cost_j_per_m3_free"] < b["cost_j_per_m3_free"]
          for a, b in zip(_poly, _poly[1:])),
      [(r["expansion_j"], r["cost_j_per_m3_free"]) for r in _poly])
check("the isothermal row is p V ln(V1/V0) and the adiabatic cost is the textbook single-stage one",
      abs(_poly[0]["expansion_j"] - 6e5 * 8.042e-4 * 0.110 * math.log(0.210 / 0.110)) < 0.05
      and abs(_poly[-1]["cost_j_per_m3_free"] - 1.01325e5 * 3.5 * ((6e5 / 1.01325e5) ** (0.4 / 1.4)
                                                                  - 1.0)) < 200.0,
      (_poly[0]["expansion_j"], _poly[-1]["cost_j_per_m3_free"]))
check("the README quotes the polytropic table",
      all(line in readme for line in bench.polytropic_markdown(_poly).splitlines()
          if line.startswith("|")))

_two = bench.two_chamber_rows()
_a_bore = A.piston_area_m2(A.BORE_M, 0.0)
_a_ann = A.piston_area_m2(A.BORE_M, A.ROD_M)
_v_bore = _a_bore * (0.5 * A.STROKE_M + A.DEAD_M)
_v_ann = _a_ann * (0.5 * A.STROKE_M + A.DEAD_M)
check("the two chambers add: with one port at nothing the pair is exactly the other chamber alone",
      abs(A.two_chamber_stiffness_n_per_m(_a_bore, _v_bore, 6e5, _a_ann, _v_ann, 0.0)
          - A.stiffness_n_per_m(_a_bore, _v_bore, 6e5)) < 1e-12
      and abs(A.two_chamber_stiffness_n_per_m(_a_bore, _v_bore, 6e5, _a_ann, _v_ann, 6e5)
              - A.stiffness_n_per_m(_a_bore, _v_bore, 6e5)
              - A.stiffness_n_per_m(_a_ann, _v_ann, 6e5)) < 1e-9)
check("two identical chambers are exactly twice one, which is what in parallel means",
      abs(A.two_chamber_stiffness_n_per_m(_a_bore, _v_bore, 3e5, _a_bore, _v_bore, 3e5)
          / A.stiffness_n_per_m(_a_bore, _v_bore, 3e5) - 2.0) < 1e-12)
check("and at the supply the pair is four times the single-chamber figure in the spring table: "
      "half of it the volume being half the stroke, half of it the second chamber",
      abs(_two[0]["over_one_chamber"] - 4.13) < 0.02
      and abs(A.stiffness_n_per_m(_a_bore, _v_bore, A.SUPPLY_PA) / _two[0]["one_chamber_n_m"] - 2.22) < 0.02
      and abs(_two[0]["stiffness_n_m"] / A.stiffness_n_per_m(_a_bore, _v_bore, A.SUPPLY_PA) - 1.86) < 0.02,
      _two[0]["over_one_chamber"])
check("a hundred newtons of load moves it a centimetre, and less pressure moves it further: the "
      "deflection is the load over the stiffness and nothing else",
      abs(_two[0]["deflection_mm"] - 100.0 / _two[0]["stiffness_n_m"] * 1000.0) < 1e-9
      and _two[0]["deflection_mm"] < 10.0 < _two[1]["deflection_mm"] < 20.0
      # both chambers at the supply is the stiffest row and both at half of it the softest; the
      # mixed rows sit between, and 6/1 is stiffer than 3/3 because the big chamber is the one at 6
      and _two[0]["stiffness_n_m"] > _two[2]["stiffness_n_m"] > _two[3]["stiffness_n_m"]
      > _two[1]["stiffness_n_m"],
      [_two[i]["stiffness_n_m"] for i in (0, 2, 3, 1)])
try:
    A.two_chamber_stiffness_n_per_m(_a_bore, _v_bore, -1.0, _a_ann, _v_ann, 6e5)
    check("a negative pressure is refused", False)
except ValueError:
    check("a negative pressure is refused", True)
check("the README quotes the two-chamber table",
      all(line in readme for line in bench.two_chamber_markdown(_two).splitlines()
          if line.startswith("|")))

# --- what a shut cylinder does about holding a position -------------------------------------
_leak = bench.leak_rows()
check("the leak is cubic in the clearance: eight times the gap is eight times the leak at the same dp",
      abs(_leak[2]["leak_mm3_s"] / _leak[0]["leak_mm3_s"] - 8.0) < 1e-9,
      _leak[2]["leak_mm3_s"] / _leak[0]["leak_mm3_s"])
check("and linear in the pressure",
      abs(_leak[1]["leak_mm3_s"] / _leak[0]["leak_mm3_s"] - 4.0) < 1e-9,
      _leak[1]["leak_mm3_s"] / _leak[0]["leak_mm3_s"])
check("the 5 um row at 8 bar and the 10 um row at 1 bar are the same leak",
      abs([r for r in _leak if r["clearance_um"] == 5 and r["pressure_bar"] == 8][0]["leak_mm3_s"]
          - [r for r in _leak if r["clearance_um"] == 10 and r["pressure_bar"] == 1][0]["leak_mm3_s"]) < 1e-6)
check("a 2 um gap at 4 bar covers 10 mm in under a minute",
      [r for r in _leak if r["clearance_um"] == 2 and r["pressure_bar"] == 4][0]["seconds_per_10mm"] < 60.0,
      [r for r in _leak if r["clearance_um"] == 2 and r["pressure_bar"] == 4][0]["seconds_per_10mm"])
check("every row drifts, which is the point: a shut valve does not hold a position",
      all(r["drift_mm_per_h"] > 0.0 for r in _leak))
check("the README quotes the leak table, row for row",
      all(ln in open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                  "README.md")).read()
          for ln in bench.leak_markdown(_leak).splitlines() if ln.startswith("|")))

# the hose is volume and nothing else: the spring is gamma p A^2 / V, so k V has to be constant
_hose = bench.hose_rows()
_v_bare = A.piston_area_m2(A.BORE_M, A.ROD_M) * (A.STROKE_M + A.DEAD_M)
check("a hose of no length is the bare cylinder the spring table already carries",
      abs(_hose[0]["stiffness_n_m"]
          - [r for r in bench.spring_rows() if r["pressure_bar"] == 6.0][0]["stiffness_n_m"]) < 1e-9,
      _hose[0]["stiffness_n_m"])
check("the gas spring times the trapped volume is the same at every hose length",
      all(abs(r["stiffness_n_m"] * (_v_bare + A.hose_volume_m3(r["length_m"]))
              - _hose[0]["stiffness_n_m"] * _v_bare) < 1e-6 for r in _hose))
check("the air to fill the line is the line's volume at the supply's energy density",
      all(abs(r["air_j"] - A.hose_volume_m3(r["length_m"]) * A.specific_energy_j_per_m3(6.0e5)) < 1e-9
          for r in _hose))
check("the README quotes the hose table",
      all(line in readme for line in bench.hose_markdown(_hose).splitlines() if line.startswith("|")))
_page = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "docs", "index.html")).read()
check("every row on the page is a row of a table, not a paragraph that landed in one",
      all(w > 1 for w in [r.count("<td>") + r.count("<th>") for r in _page.split("<tr>")[1:]]),
      sorted({r.count("<td>") + r.count("<th>") for r in _page.split("<tr>")[1:]}))

# --- the silencer on the exhaust ---------------------------------------------------------------
_sil = bench.silencer_rows()
check("with no silencer the table is the bare valve, and the series solver reproduces it",
      abs(A.silencer_speed_m_s(2e-6, 1.0, piston_area=A.piston_area_m2())
          - A.piston_speed_m_s(A.SUPPLY_PA, 1.013e5, 2e-6, A.piston_area_m2())) < 1e-12,
      (A.silencer_speed_m_s(2e-6, 1.0, piston_area=A.piston_area_m2()),
       A.piston_speed_m_s(A.SUPPLY_PA, 1.013e5, 2e-6, A.piston_area_m2())))
check("the first row is the control: no silencer is 100% of the bare valve on every size",
      all(abs(c["fraction"] - 1.0) < 1e-12 for r in _sil[:1] for k, c in r.items() if k != "ratio"))
check("and a silencer four times the valve's area still costs nothing",
      all(abs(c["fraction"] - 1.0) < 1e-9 for k, c in _sil[1].items() if k != "ratio"))
check("the speed falls monotonically as the silencer closes",
      all(_sil[i]["valve_2.0"]["speed_m_s"] > _sil[i + 1]["valve_2.0"]["speed_m_s"]
          for i in range(2, len(_sil) - 1)),
      [round(r["valve_2.0"]["speed_m_s"], 4) for r in _sil])
check("the loss is a function of the area ratio alone, so every valve size gives the same fraction",
      all(abs(r["valve_1.0"]["fraction"] - r["valve_4.0"]["fraction"]) < 1e-9 for r in _sil),
      [(r["ratio"], round(r["valve_1.0"]["fraction"], 6), round(r["valve_4.0"]["fraction"], 6))
       for r in _sil])
check("the README quotes the silencer table and the paragraph that reads it",
      bench.silencer_markdown(_sil) in readme)

# --- the cushion at the end of the stroke -------------------------------------------------------
_cu = A.cushion_rows()
check("the balance pressure is the closed form (p_s A_bore - F) / A_rod on every row",
      all(abs(r["p_need_bar"] - (r["supply_bar"] * 1e5 * A.piston_area_m2()
          - 200.0) / A.piston_area_m2(A.BORE_M, A.ROD_M) / 1e5) < 1e-12 for r in _cu),
      [(r["supply_bar"], round(r["p_need_bar"], 4)) for r in _cu[::3]])
check("the reachable pressure is atmosphere times (L + dead) / dead, which is the compression ratio",
      all(abs(r["p_reach_bar"] - 1.0 * r["ratio"]) < 1e-12
          and abs(r["ratio"] - (r["length_mm"] / 1000.0 + A.DEAD_M) / A.DEAD_M) < 1e-12
          for r in _cu),
      [(r["length_mm"], round(r["ratio"], 3), round(r["p_reach_bar"], 3)) for r in _cu[::3]])
check("the control: with no cushion the pocket is at atmosphere, which balances 3 bar and not 6",
      all(abs(r["p_reach_bar"] - 1.0) < 1e-12 for r in A.cushion_rows(lengths_mm=(0.0,)))
      and A.cushion_rows(lengths_mm=(0.0,), supplies_bar=(3.0,))[0]["can_stop"]
      and not A.cushion_rows(lengths_mm=(0.0,), supplies_bar=(6.0,))[0]["can_stop"],
      [round(r["p_need_bar"], 3) for r in A.cushion_rows(lengths_mm=(0.0,))])
check("can_stop is exactly the comparison, and the shortfall is the gap when it fails",
      all((r["can_stop"] == (r["p_reach_bar"] >= r["p_need_bar"]))
          and abs(r["short_by_bar"] - max(0.0, r["p_need_bar"] - r["p_reach_bar"])) < 1e-12
          for r in _cu))
check("the pressure the pocket has to reach rises with the supply and the one it can reach with length",
      all(_cu[i]["p_need_bar"] < _cu[i + 3]["p_need_bar"] for i in range(0, 6))
      and all(_cu[i]["p_reach_bar"] < _cu[i + 1]["p_reach_bar"] for i in (0, 1, 3, 4, 6, 7)))
check("at 3 bar a 10 mm cushion balances and at 6 bar a 20 mm one does not - the table's own point",
      A.cushion_rows(supplies_bar=(3.0,), lengths_mm=(10.0,))[0]["can_stop"]
      and not A.cushion_rows(supplies_bar=(6.0,), lengths_mm=(20.0,))[0]["can_stop"],
      (A.cushion_rows(supplies_bar=(6.0,), lengths_mm=(20.0,))[0]["short_by_bar"]))
check("the README quotes the cushion table",
      A.cushion_markdown(_cu) in readme)

_cb = A.cushion_build_rows()
check("the no-bleed pocket reproduces the isothermal closed form",
      abs(_cb[0]["p_end_bar"] / _cb[0]["p_closed_bar"] - 1.0) < 1e-3, _cb[0])
check("a bleed that is large enough loses the cushion, and a shut pocket does not",
      _cb[0]["can_stop"] and not _cb[-1]["can_stop"], [_cb[0]["can_stop"], _cb[-1]["can_stop"]])
check("the pocket pressure falls monotonically as the bleed opens",
      all(_cb[k]["p_end_bar"] > _cb[k + 1]["p_end_bar"] for k in range(len(_cb) - 1)),
      [round(r["p_end_bar"], 3) for r in _cb])
check("the bleed that just fails is the half-millimetre one",
      0.4 < _cb[1]["bleed_mm"] < 0.6 and _cb[1]["of_need"] < 1.0, _cb[1])
check("the README quotes the cushion-build table",
      all(ln in readme for ln in A.cushion_build_table(_cb).splitlines()))

_ce = A.cushion_energy_rows()
_shut = [r for r in _ce if r["bleed_m2"] == 0.0]
_bleed = [r for r in _ce if r["bleed_m2"] > 0.0]
check("the shut pocket absorbs the isothermal compression work and nothing else",
      all(abs(r["pocket_j"]
              - 1e5 * A.piston_area_m2(A.BORE_M, A.ROD_M) * (0.040 + A.DEAD_M)
              * math.log(r["p_end_bar"] / 1.0)) < 0.25 for r in _shut),
      [(round(r["pocket_j"], 2), r["p_end_bar"]) for r in _shut])
check("and the pressure criterion passes a cushion the energy says bottoms out",
      all(r["p_end_bar"] > r["p_need_bar"] for r in _shut)
      and not any(r["stopped"] for r in _ce)
      and all(r["drive_j"] > r["pocket_j"] for r in _ce),
      [(r["mass_kg"], round(r["drive_j"], 1), round(r["pocket_j"], 1)) for r in _shut])
check("the light piston is the control: its kinetic energy is a tenth of the drive's work",
      _shut[0]["kinetic_j"] < 0.1 * _shut[0]["drive_j"]
      and _shut[-1]["kinetic_j"] > 4.0 * _shut[0]["kinetic_j"],
      [(r["mass_kg"], r["kinetic_j"]) for r in _shut])
check("and the bleed softens the piston by lowering what the pocket reaches, not by absorbing more",
      all(b["p_end_bar"] < s["p_end_bar"] for b, s in zip(_bleed, _shut))
      and all(b["pocket_j"] < s["pocket_j"] for b, s in zip(_bleed, _shut)),
      [(round(b["p_end_bar"], 2), round(s["p_end_bar"], 2)) for b, s in zip(_bleed, _shut)])
check("the README quotes the cushion-energy table and the paragraph that reads it",
      A.cushion_energy_markdown(A.cushion_energy_rows()) in readme)

_hold = A.hold_band_rows()
_by_res = {r["resolution"]: r for r in _hold}
check("the finest valve in the hold sweep is the only one that steps by less than the leak",
      _by_res[0.001]["step_over_leak"] < 1.0
      and all(r["step_over_leak"] > 1.0 for r in _hold if r["resolution"] > 0.001),
      [(r["resolution"], round(r["step_over_leak"], 2)) for r in _hold])
check("the step is linear in the valve's resolution and the leak does not move",
      len({round(r["leak_m3_s"], 20) for r in _hold}) == 1
      and abs(_by_res[0.01]["step_speed_m_s"] / _by_res[0.001]["step_speed_m_s"] - 10.0) < 1e-9,
      [_by_res[r]["step_speed_m_s"] for r in (0.001, 0.01)])
check("the README quotes the hold-band table and the paragraph that reads it",
      A.hold_band_markdown(_hold).splitlines()[0] in readme
      and A.hold_band_markdown(_hold).splitlines()[-1] in readme)

print("all %d checks passed" % ran[0])

_same = A.differential_rows(rod_m=0.0)
check("no rod means no difference: the two directions agree to the last digit",
      all(abs(r["force_ratio"] - 1.0) < 1e-12 and abs(r["speed_ratio"] - 1.0) < 1e-12 for r in _same))
_diff = A.differential_rows()
_expected = 1.0 - (A.ROD_M / A.BORE_M) ** 2
check("the differential is the diameter ratio squared, in force and as its inverse in speed",
      all(abs(r["area_ratio"] - _expected) < 1e-12
          and abs(r["force_ratio"] - _expected) < 1e-12
          and abs(r["speed_ratio"] - 1.0 / _expected) < 1e-9 for r in _diff), _diff[0])
check("the README quotes the differential table, row for row",
      all(line in readme for line in A.differential_markdown(_diff).splitlines()
          if line.startswith("|")))

#: the count guard is the last thing in the file on purpose: above the last check it counts only what
#: has already run, and three checks added below it on 26 December went uncounted until it moved.
check("the README states the number of checks this file runs",
      ("%d checks" % (ran[0] + 1)) in readme, ran[0] + 1)
print("all %d checks passed" % ran[0])
