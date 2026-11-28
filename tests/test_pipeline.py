"""Tests run on small hand-built frames and on the SYNTHETIC fixture only."""

import json

import pandas as pd
import pytest

from synergy import capital, fetch, om, pipeline, synthetic
from synergy.config import Paths, load_settings
from synergy.identify import identify_utilities


@pytest.fixture(scope="session")
def demo(tmp_path_factory):
    root = tmp_path_factory.mktemp("syn")
    p = Paths(root / "data", root / "out").ensure()
    synthetic.write_fixture(p)
    fetch.extract_evergy(p)
    fetch.extract_peers(p)
    meta = pipeline.run(p, synthetic=True)
    return p, meta


def test_identify_follows_renames_and_skips_decoys():
    df = pd.DataFrame({
        "report_year": [2017, 2020, 2017, 2020],
        "utility_id_ferc1": [1, 1, 9, 9],
        "utility_name_ferc1": ["Westar Energy (KPL)", "Evergy Kansas Central, Inc.",
                               "Other Power Co", "Other Power Co"],
    })
    out = identify_utilities(df, load_settings()["utilities"])
    assert set(out["utility_id_ferc1"]) == {1}
    assert set(out["utility_name_ferc1"]) == {"Westar Energy (KPL)", "Evergy Kansas Central, Inc."}


def test_nonfuel_production_excludes_fuel_and_purchased_power():
    wide = pd.DataFrame(
        {"power_production_expenses": [100e6], "fuel_steam_power_generation": [30e6],
         "purchased_power": [20e6], "administrative_and_general_expenses": [10e6]},
        index=pd.MultiIndex.from_tuples([("westar", 2017)], names=["company", "report_year"]))
    f = om.function_om(wide)
    row = f[(f["company"] == "westar") & (f["function"] == "production_nonfuel")]
    assert row["musd"].iloc[0] == pytest.approx(50.0)


def test_cpi_flat_counterfactual_holds_real_baseline():
    s = load_settings()
    nfom = pd.Series({2016: 100.0, 2017: 100.0 * s["cpi_u"][2017] / s["cpi_u"][2016], 2020: 0.0})
    cf = om.counterfactuals(nfom, None, s)
    assert cf.loc[2020, "cpi_flat"] == pytest.approx(100.0 * s["cpi_u"][2020] / s["cpi_u"][2016])


def test_demo_excludes_decoy_utility(demo):
    p, _ = demo
    ids = pd.read_csv(p.interim / "utility_identification.csv")
    assert set(ids["company"]) == {"westar", "kge", "kcpl", "gmo"}
    assert not ids["utility_name_ferc1"].str.contains("Decoy").any()


def test_demo_catches_planted_defects(demo):
    p, _ = demo
    dq = pd.read_csv(p.output_dir / "data_quality_log.csv")
    rec = dq[dq["check"] == "reconciliation"]
    assert ((rec["company"] == "kcpl") & (rec["report_year"] == 2020)).any()
    miss = dq[dq["check"] == "missing_line"]
    assert ((miss["company"] == "gmo") & (miss["report_year"] == 2015)).any()


def test_demo_outputs_are_marked_synthetic(demo):
    p, meta = demo
    assert meta["synthetic"] is True
    assert json.loads((p.output_dir / "summary.json").read_text())["synthetic"] is True
    assert (p.output_dir / "findings.md").read_text().startswith("> **SYNTHETIC TEST DATA")
    for chart in ("target_vs_implied.png", "savings_by_function.png", "nfom_actual_vs_counterfactual.png"):
        assert (p.output_dir / "charts" / chart).exists()


def test_demo_savings_appear_after_close(demo):
    p, _ = demo
    by = pd.read_csv(p.output_dir / "synergy_by_year.csv").set_index("report_year")
    assert abs(by.loc[2017, "implied_mid"]) < 25          # baseline year ~ 0
    assert by.loc[2021, "implied_low"] > 0               # fixture builds in savings
    assert by.loc[2022, "target_nfom"] == pytest.approx(146.3)


def test_peer_extract_excludes_evergy_and_decoy(demo):
    p, _ = demo
    ids = pd.read_csv(p.interim / "peers_identification.csv")
    ev = pd.read_csv(p.interim / "utility_identification.csv")
    assert not set(ids["utility_id_ferc1"]) & set(ev["utility_id_ferc1"])
    assert not ids["utility_name_ferc1"].str.contains("Decoy").any()
    assert ids["company"].nunique() == 6


def test_peer_counterfactual_is_a_fourth_method(demo):
    p, meta = demo
    by = pd.read_csv(p.output_dir / "synergy_by_year.csv").set_index("report_year")
    assert by["peer_index"].notna().all()
    assert by.loc[2021, "implied_peer_index"] > 0
    assert meta["peers"]["trend_check"]["mean_abs_gap_pct"] < 5   # fixture peers track Evergy pre-merger


def test_placebo_ranks_evergy_and_catches_peer_program(demo):
    p, meta = demo
    pl = pd.read_csv(p.output_dir / "peer_placebo.csv")
    assert meta["peers"]["evergy_placebo_rank"] == 1
    others = pl[~pl["is_evergy"]].set_index("company")["implied_pct_of_baseline"]
    assert others.idxmax() == "sps"   # the fixture's peer-level cost program stands out among peers


def test_capital_additions_groups():
    plant = pd.DataFrame([
        {"company": "a", "report_year": 2017, "ferc_account_label": lab, "additions": v * 1e6,
         "plant_status": "in_service", "utility_type": "electric"}
        for lab, v in [("distribution_plant", 10), ("general_plant", 2), ("intangible_plant", 1),
                       ("production_plant", 50), ("electric_plant_in_service", 70)]])
    a = capital.additions(plant).set_index("group")["additions_musd"]
    assert a["delivery_support"] == pytest.approx(13)
    assert a["production"] == pytest.approx(50)


def test_demo_capital_and_bills_outputs(demo):
    p, meta = demo
    cap = pd.read_csv(p.output_dir / "capital_shift.csv")
    assert set(cap["group"]) == {"delivery_support", "transmission", "production", "total"}
    assert meta["capital"]["has_peers"] is True
    # fixture: Evergy and peers grow plant at the same rates, so excess should be small vs. additions
    g = meta["capital"]["delivery_support"]
    assert abs(g["cumulative_excess_musd"]) < 0.25 * g["cumulative_actual_musd"]
    bt = pd.read_csv(p.output_dir / "customer_bills.csv")
    assert bt["evergy_cents_per_kwh"].notna().all()
    assert meta["bills"]["has_peers"] is True
    for chart in ("capital_shift.png", "customer_bills.png"):
        assert (p.output_dir / "charts" / chart).exists()
    assert not (p.output_dir / "harmonization_gaps.csv").exists()
