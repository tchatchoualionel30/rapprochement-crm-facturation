# Du contrat à la facture

**Quelles affaires faut-il relancer quand une agence est en retrait sur son budget ?** Ce prototype de suivi commercial rapproche les contrats du CRM avec les commandes, les factures et les avoirs. Toutes les lignes sont fictives. Il ne contient aucune donnée de santé.

<!-- guide-start -->
[Guide de démonstration de deux pages](docs/guide.pdf) · [Vue détaillée en HD](docs/detail.png) · [Résultats des 10 tests](docs/verification.md)

[![Du contrat à la facture](docs/synthese.png)](docs/synthese.png)
<!-- guide-end -->

## Démonstration en 90 secondes

Télécharger et extraire le dépôt puis ouvrir **index.html** dans un navigateur. Aucun serveur requis.

1. Lire le résultat de novembre 2026. Les 120 000 € de factures moins 5 000 € d’avoirs donnent **115 000 € nets**, soit **92 %** des 125 000 € budgétés. Filtrer Ouest pour vérifier le traitement du budget nul.
2. Revenir à toutes les agences et ouvrir **Relances ADV**. Sur 20 000 € restant à facturer, l’affaire A061 représente 8 000 € et attend depuis 49 jours. Les 132 000 € signés en novembre excluent ce contrat d’octobre.
3. Dans **Contrôles du lot**, exporter les cinq points à examiner. La commande A018 diffère de 100 € du montant signé. Une facture orpheline de 970 € est isolée des totaux.

## Reproduire et vérifier

Avec Python 3.11 ou plus récent, lancer `python run.py` depuis la racine du dépôt. La bibliothèque standard suffit. Le script régénère les sources de démonstration et la page, puis produit [les indicateurs](exports/agences.csv), [les dossiers](exports/dossiers.csv), [les relances](exports/relances.csv) et [les anomalies](exports/controles.csv). Pour exécuter les six tests indépendamment, lancer `python -m unittest discover -s tests -v`.

Le modèle SQLite consolide d’abord les pièces par commande, puis les commandes par affaire. Python recalcule indépendamment le net de chaque agence au fil des pièces. La comparaison interrompt la production des fichiers au moindre écart.

[Hypothèses et dictionnaire](docs/methode.md) · [SQL](rapprochement.sql) · [Sources Power Query et DAX](bi/)

La démo locale n’est reliée à aucun CRM ou logiciel comptable. Les sources Power BI sont fournies pour import manuel. Les calculs SQL et Python et la vue navigateur sont ceux testés sur le jeu synthétique.

## Projet Power BI autonome

Une seconde option permet de consulter directement le modèle embarqué. Extraire tout le dépôt dans un chemin court, conserver le dossier [pbip](pbip/) complet, puis ouvrir [Facturation.pbip](pbip/Facturation.pbip) dans Power BI Desktop avec prise en charge des projets PBIP et PBIR. Demander une actualisation. Les partitions Power Query embarquent les données d’exemple et ne dépendent d’aucun chemin sur le poste.

1. **Pilotage** rapproche le signé, les factures, les avoirs et le budget. Vérifier les 92 % consolidés puis filtrer Ouest pour observer le budget nul.
2. **Relances** affiche le reste à facturer et les trois dossiers à examiner, dont A061 avec 49 jours d’ancienneté.
3. **Qualité** compare 62 clés rapprochées à 64 signatures distinctes. Les filtres de la file des anomalies permettent d’isoler A018 ou X001 sans modifier le taux global.

Pour reconstruire la copie embarquée après le calcul SQL, fermer le projet et préserver les modifications manuelles éventuelles avant de lancer ces commandes depuis la racine.

~~~sh
python pbip/construire.py
python pbip/verifier.py
~~~

Quatre tests complémentaires vérifient les partitions, les relations, les références des visuels et les résultats témoins. Les définitions PBIP et PBIR ont été contrôlées avec les schémas JSON Microsoft. Le projet a été ouvert et actualisé dans Power BI Desktop. À la première ouverture, choisir **Accueil → Actualiser** pour charger les données embarquées. Les trois pages présentent 132 k€ signés dans le mois, 115 k€ nets sur 125 k€ budgétés et 20 k€ à facturer, dont 8 k€ au-delà de trente jours. Le contrôle retrouve 62 clés rapprochées sur 64 et cinq alertes. Les scripts du dossier [bi](bi/) restent disponibles pour une connexion manuelle aux CSV.
