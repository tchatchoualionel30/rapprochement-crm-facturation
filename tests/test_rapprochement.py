from ventes import generer, analyser, DATA, lignes, csv_out
from tempfile import TemporaryDirectory
import unittest
from pathlib import Path


class TestADV(unittest.TestCase):
    def setUp(self):
        self.resultat = analyser()
        self.a = self.resultat["agences"]
        self.d = self.resultat["dossiers"]

    def test_budget(self):
        self.assertEqual(
            [sum(a[col] for a in self.a) for col in ["brut", "avoir", "net", "budget"]],
            [120000, 5000, 115000, 125000],
        )
        self.assertEqual(
            sum(a["net"] for a in self.a) / sum(a["budget"] for a in self.a), 0.92
        )
        self.assertIsNone(self.a[-1]["taux"])

    def test_reste(self):
        self.assertEqual(sum(r["reste"] for r in self.d), 20000)
        self.assertEqual(sum(a["ancien"] for a in self.a), 8000)
        self.assertEqual(sum(r["signe"] * r["du_mois"] for r in self.d), 132000)
        self.assertTrue(all(not r["reste"] for r in self.d if r["avoir"]))

    def test_grain(self):
        self.assertEqual(len(set(d["id"] for d in self.d)), len(self.d))
        self.assertEqual(len(self.d), 63)
        r = next(d for d in self.d if d["id"] == "A001")
        self.assertEqual((r["nb_cmd"], r["net"], r["signe"]), (2, 2000, 2000))
        for a in self.a:
            for k in ["net", "reste", "avoir", "brut"]:
                self.assertEqual(
                    sum(r[k] for r in self.d if r["agence"] == a["agence"]), a[k]
                )

    def test_rejets(self):
        self.assertEqual(
            sorted(r[1] for r in self.resultat["controles"]),
            ["A001", "A018", "F001-1-1", "X001", "X002"],
        )
        self.assertEqual(self.resultat["rapproches"], 62)
        self.assertEqual(self.resultat["eligibles"], 64)

    def test_rejeu(self):
        with TemporaryDirectory() as folder:
            p = Path(folder)
            generer(p)
            a = analyser(p)
            self.assertEqual(a, self.resultat)
            items = lignes(p, "factures")
            csv_out(
                p / "factures.csv",
                [list(items[0])] + [list(r.values()) for r in items * 2],
            )
            self.assertEqual(analyser(p)["dossiers"], self.d)

    def test_signe_avoir(self):
        with TemporaryDirectory() as folder:
            p = Path(folder)
            generer(p)
            items = lignes(p, "factures")
            for r in items:
                if r["id_piece"] == "AV1":
                    r["montant_ht"] = "2000"
            csv_out(
                p / "factures.csv", [list(items[0])] + [list(r.values()) for r in items]
            )
            a = analyser(p)
            self.assertIn("Signe incohérent", [r[2] for r in a["controles"]])
            self.assertEqual(sum(r["net"] for r in a["agences"]), 117000)
