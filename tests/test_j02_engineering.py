from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"

def load(name):
    with (DOCS / "j02" / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def ids(name):
    return {r["id"] for r in load(name)}

def refs(s):
    return set(s.split(";"))

def test_j02_documents_exist():
    for name in ("item_definition", "HARA", "TARA", "SOTIF", "FMEA", "FTA", "safety_requirements", "functional_safety_concept", "traceability", "references", "jalon_02"):
        assert (DOCS / (name + ".md")).stat().st_size > 200

def test_j02_unique_ids():
    for name in ("hara", "tara", "sotif", "goals", "requirements", "fmea", "tests_plan"):
        rows = load(name)
        assert rows and len(ids(name)) == len(rows)
        assert all(all(str(v).strip() for v in row.values()) for row in rows)

def test_j02_hara_conditional_asil():
    # Lookup for all combinations occurring in our academic HARA.
    matrix = {("S3", "E4", "C3"): "D", ("S3", "E3", "C3"): "C", ("S3", "E3", "C2"): "B"}
    for row in load("hara"):
        assert matrix[(row["severity"], row["exposure"], row["controllability"])] == row["asil_provisoire"]

def test_j02_hazards_link_to_goals():
    goals = {r["id"]: r for r in load("goals")}
    order = "ABCD"
    for row in load("hara"):
        goal = goals[row["goal"]]
        assert row["id"] in refs(goal["sources"])
        assert order.index(goal["asil_provisoire"]) >= order.index(row["asil_provisoire"])
    for goal in goals.values():
        if goal["id"].startswith("SG-"):
            matching = [r["asil_provisoire"] for r in load("hara") if r["goal"] == goal["id"]]
            assert goal["asil_provisoire"] == max(matching, key=order.index)

def test_j02_cyber_links():
    goals = {r["id"]: r for r in load("goals")}
    for row in load("tara"):
        assert refs(row["impact_safety"]) <= ids("hara")
        assert row["id"] in refs(goals[row["goal"]]["sources"])

def test_j02_sotif_links():
    goals = {r["id"]: r for r in load("goals")}
    for row in load("sotif"):
        assert row["id"] in refs(goals[row["goal"]]["sources"])

def test_j02_goals_have_requirements():
    goal_ids = ids("goals")
    linked = set()
    for row in load("requirements"):
        linked |= refs(row["goals"])
    assert linked == goal_ids

def test_j02_requirements_have_tests():
    tests = {r["id"]: r for r in load("tests_plan")}
    for row in load("requirements"):
        assert row["test"] in tests
        assert row["jalon"] == tests[row["test"]]["jalon"]
    assert {r["test"] for r in load("requirements")} == set(tests)

def test_j02_fmea_links():
    for row in load("fmea"):
        assert refs(row["hazards"]) <= ids("hara")
        assert refs(row["requirements"]) <= ids("requirements")

def test_j02_traceability_exact():
    expected = {(r["id"], r["goals"], r["test"], r["jalon"]) for r in load("requirements")}
    rows = load("traceability")
    actual = {(r["requirement"], r["goals"], r["test"], r["jalon"]) for r in rows}
    assert expected == actual and len(rows) == len(expected)
    assert all(r["status"] == "PLANNED" for r in rows)
