import json
import unittest
from ventes import ROOT, generer, analyser, csv_out


def build():
    generer()
    d = analyser()
    tests = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    if not unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful():
        raise SystemExit(1)
    out = ROOT / "exports"
    out.mkdir(exist_ok=True)
    for k in ["dossiers", "agences"]:
        csv_out(out / f"{k}.csv", [list(d[k][0])] + [list(v.values()) for v in d[k]])
    csv_out(
        out / "controles.csv", [["Source", "ID", "Motif", "Action"], *d["controles"]]
    )
    csv_out(
        out / "relances.csv",
        [["Affaire", "Agence", "Âge (jours)", "Montant HT"]]
        + [
            [v["id"], v["agence"], v["age"], v["reste"]]
            for v in d["dossiers"]
            if v["reste"] > 0
        ],
    )
    page = (
        (ROOT / "modele.html")
        .read_text("utf8")
        .replace(
            "__RESULTATS__", json.dumps(d, ensure_ascii=False).replace("<", "\\u003c")
        )
    )
    (ROOT / "index.html").write_text(page, "utf8")
    print(d["agences"], d["controles"])


if __name__ == "__main__":
    build()
