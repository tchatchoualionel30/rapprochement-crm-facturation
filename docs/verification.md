# Contrôles de la démonstration

Vérification locale du jeu de démonstration sous Python 3.13. La commande `python run.py` reproduit le calcul et les contrôles. La commande python pbip/verifier.py ajoute quatre tests du projet Power BI.

```text
$ python run.py
test_budget (test_rapprochement.TestADV.test_budget) ... ok
test_grain (test_rapprochement.TestADV.test_grain) ... ok
test_rejets (test_rapprochement.TestADV.test_rejets) ... ok
test_rejeu (test_rapprochement.TestADV.test_rejeu) ... ok
test_reste (test_rapprochement.TestADV.test_reste) ... ok
test_signe_avoir (test_rapprochement.TestADV.test_signe_avoir) ... ok
Ran 6 tests in 0.227s
OK
$ python pbip/verifier.py
test_colonnes_et_relations (__main__.ProjetBI.test_colonnes_et_relations) ... ok
test_rapprochement (__main__.ProjetBI.test_rapprochement) ... ok
test_temoins (__main__.ProjetBI.test_temoins) ... ok
test_visuels (__main__.ProjetBI.test_visuels) ... ok
Ran 4 tests in 0.041s
OK
```

[Retour à la présentation](../README.md)
