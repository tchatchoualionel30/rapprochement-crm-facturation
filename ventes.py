"""Contrôle commercial mensuel. Les montants des fichiers sont des euros HT entiers."""

from pathlib import Path
import csv, random, sqlite3
from collections import Counter, defaultdict
from datetime import date

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
ARRETE = date(2026, 11, 30)


def csv_out(file, rows):
    with open(file, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerows(rows)


def generer(folder=DATA):
    folder.mkdir(exist_ok=True)
    rng = random.Random(42)
    agences = ["Nord", "Est", "Sud", "Ouest"]
    crm, cmd, fac = [], [], []
    for idx, (agence, total, avoir) in enumerate(
        zip(agences, [48000, 39000, 33000], [2000, 2000, 1000]), 1
    ):
        for j in range(20):
            num = (idx - 1) * 20 + j + 1
            id = f"A{num:03}"
            # Vingt affaires, une dispersion symétrique, somme exacte par agence.
            ht = (
                total // 20 + (j % 10 - 4) * 100
                if j < 10
                else total // 20 - ((j - 10) % 10 - 4) * 100
            )
            crm.append(
                [
                    id,
                    " " + agence.lower() + " " if j % 2 else agence.upper(),
                    "GAGNÉE" if j % 3 else "signé",
                    ht,
                    f"2026-11-{1 + j:02}",
                ]
            )
            morceaux = [ht // 2, ht - ht // 2] if j % 4 == 0 else [ht]
            for k, part in enumerate(morceaux):
                key = f"C{num:03}-{k + 1}"
                cmd.append([key, id, part + (100 if num == 18 and not k else 0)])
                montants = [part // 4, part - part // 4] if j % 3 == 0 else [part]
                for n, m in enumerate(montants):
                    fac.append(
                        [
                            f"F{num:03}-{k + 1}-{n + 1}",
                            key,
                            f"2026-11-{j + 5 + n:02}",
                            "FACTURE",
                            m,
                        ]
                    )
            if j == 9:
                fac.append([f"AV{idx}", key, "2026-11-29", "AVOIR", -avoir])
    for n, (ag, ht, jour) in enumerate(
        [
            ("Nord", 8000, "2026-10-12"),
            ("Est", 7000, "2026-11-09"),
            ("Sud", 5000, "2026-11-25"),
        ],
        61,
    ):
        crm.append([f"A{n:03}", ag, "SIGNÉ", ht, jour])
        cmd.append([f"C{n:03}-1", f"A{n:03}", ht])
    for j in range(12):
        crm.append(
            [
                f"P{j:03}",
                rng.choice(agences),
                "prospect",
                rng.randrange(1, 20) * 300,
                "",
            ]
        )
    crm.extend([crm[0].copy(), ["X001", "Centre", "signé", 6300, "2026-10-30"]])
    fac.extend([fac[0].copy(), ["X002", "C999", "2026-11-14", "FACTURE", 970]])
    for name, cols, rows in [
        ("crm_affaires", "id_affaire agence statut montant_ht date_signature", crm),
        ("commandes", "id_commande id_affaire montant_ht", cmd),
        ("factures", "id_piece id_commande jour type montant_ht", fac),
        (
            "objectifs",
            "agence mois budget",
            [(a, "2026-11", v) for a, v in zip(agences, [50000, 40000, 35000, 0])],
        ),
        (
            "référentiel_agences",
            "code agence",
            [(f"B{i + 1}", a) for i, a in enumerate(agences)],
        ),
    ]:
        csv_out(folder / (name + ".csv"), [cols.split(), *rows])


def lignes(folder, file):
    with (folder / (file + ".csv")).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))


def unique(rows, key, issues, origin):
    groups = defaultdict(list)
    for r in rows:
        groups[r[key]].append(r)
    for ident, items in groups.items():
        if not ident or any(r != items[0] for r in items):
            issues.append(
                [
                    origin,
                    ident,
                    "Clé absente ou contradictoire",
                    "Confirmer la clé avant intégration",
                ]
            )
            continue
        if len(items) > 1:
            issues.append([origin, ident, "Doublon exact", "Conserver une occurrence"])
        yield items[0]


def analyser(folder=DATA):
    issues = []
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript("""
      CREATE TABLE agences(code text unique,agence text primary key,budget int);
      CREATE TABLE crm(id text primary key,agence text,ht int,signature text);
      CREATE TABLE commandes(id text primary key,affaire text,ht int);
      CREATE TABLE pieces(id text primary key,commande text,jour text,nature text,ht int);
    """)
    norm = lambda v: v.strip().title()
    refs = {norm(r["agence"]): r["code"] for r in lignes(folder, "référentiel_agences")}
    budgets = [
        (refs[norm(r["agence"])], norm(r["agence"]), int(r["budget"]))
        for r in lignes(folder, "objectifs")
        if r["mois"] == ARRETE.isoformat()[:7]
    ]
    if len(budgets) != len(refs):
        raise ValueError("Budget manquant")
    db.executemany("insert into agences values(?,?,?)", budgets)
    crmraw = lignes(folder, "crm_affaires")
    valid = {}
    eligibles = set()
    for r in unique(crmraw, "id_affaire", issues, "CRM"):
        id = r["id_affaire"]
        statut = r["statut"].strip().upper()
        if statut == "PROSPECT":
            continue
        eligibles.add(id)
        if statut not in ("SIGNÉ", "GAGNÉE"):
            issues.append(["CRM", id, "Statut inconnu", "Faire préciser le statut"])
            continue
        ag = norm(r["agence"])
        if ag not in refs:
            issues.append(
                ["CRM", id, "Agence inconnue", "Obtenir une correspondance agence"]
            )
            continue
        if date.fromisoformat(r["date_signature"]) > ARRETE:
            continue
        valid[id] = (ag, int(r["montant_ht"]), r["date_signature"])
        db.execute("insert into crm values(?,?,?,?)", (id, *valid[id]))
    cmds = {}
    for r in unique(lignes(folder, "commandes"), "id_commande", issues, "Commandes"):
        id = r["id_commande"]
        if r["id_affaire"] not in valid:
            issues.append(["Commandes", id, "Affaire inconnue", "Rétablir la clé CRM"])
            continue
        cmds[id] = r["id_affaire"]
        db.execute(
            "insert into commandes values(?,?,?)", (id, cmds[id], int(r["montant_ht"]))
        )
    ref = Counter()
    for r in unique(lignes(folder, "factures"), "id_piece", issues, "Facturation"):
        id, key, ht = r["id_piece"], r["id_commande"], int(r["montant_ht"])
        if key not in cmds:
            issues.append(
                ["Facturation", id, "Commande inconnue", "Retrouver le bon de commande"]
            )
            continue
        if (
            (r["type"] == "AVOIR" and ht >= 0)
            or (r["type"] == "FACTURE" and ht <= 0)
            or r["type"] not in ("AVOIR", "FACTURE")
        ):
            issues.append(
                ["Facturation", id, "Signe incohérent", "Faire vérifier la pièce"]
            )
            continue
        if date.fromisoformat(r["jour"]) > ARRETE:
            continue
        db.execute(
            "insert into pieces values(?,?,?,?,?)", (id, key, r["jour"], r["type"], ht)
        )
        if r["jour"][:7] == ARRETE.isoformat()[:7]:
            ref[valid[cmds[key]][0]] += ht
    db.executescript((ROOT / "rapprochement.sql").read_text("utf8"))

    def extraire(sql):
        return [dict(row) for row in db.execute(sql)]

    affaires = extraire("select * from dossiers order by reste desc,id")
    agences = extraire("select * from indicateurs order by code")
    for d in affaires:
        if d["commande"] != d["signe"]:
            issues.append(
                [
                    "Commandes",
                    d["id"],
                    "Montant divergent",
                    f"Contrôler l’écart de {d['commande'] - d['signe']} €",
                ]
            )
        if d["brut_cumul"] > d["signe"]:
            issues.append(
                ["Facturation", d["id"], "Surfacturation", "Justifier le supplément"]
            )
    if any(a["net"] != ref[a["agence"]] for a in agences):
        raise ValueError("Écart avec la somme témoin Python")
    db.close()
    return dict(
        agences=agences,
        dossiers=affaires,
        controles=issues,
        eligibles=len(eligibles),
        rapproches=sum(d["commande"] == d["signe"] for d in affaires),
        arrete=str(ARRETE),
    )
