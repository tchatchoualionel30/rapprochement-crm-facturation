# Règles de gestion et modèle

## Grain des fichiers

Les montants sont des euros HT entiers. Les dates ont le format ISO. La simulation (graine 42) est arrêtée au 30 novembre 2026. Aucun patient, identifiant personnel ou règlement n’est représenté.

| Source | Grain et mesure |
|---|---|
| crm_affaires.csv | Une affaire par ID après contrôle. Agence, statut, montant signé et date de signature. Les prospects n’entrent pas dans le signé. |
| commandes.csv | Commande, ID affaire et montant contractuel. Une affaire peut comporter plusieurs commandes. |
| factures.csv | Pièce, commande, date, nature et montant signé. Un avoir est négatif dans le fichier brut. |
| objectifs.csv | Une ligne par agence et mois, avec le budget du mois. |
| référentiel_agences.csv | Code et libellé de l’agence. |
| dossiers.csv | Une ligne par affaire valide, avec nombre de commandes, brut cumulé, net du mois, reste, âge et indicateur de signature dans le mois. |

## Rapprochement

La comparaison porte sur les montants comptables du mois et le budget du même mois. Le taux consolidé est le quotient des sommes. Un budget nul donne N/D. Les doublons stricts ne comptent qu’une fois et les collisions de clé sont écartées. Un signe incohérent, une agence non reconnue ou une commande introuvable bloque l’intégration de la ligne concernée. L’écart entre commande et contrat est signalé indépendamment du net facturé.

La couverture mesure les affaires signées dont le montant rejoint la somme des commandes, rapportées aux clés signées du CRM dédupliqué, agence inconnue incluse. On obtient 62/64. A018 est à vérifier et X001 reste sans agence. Le dossier A001 comprend deux commandes et quatre factures distinctes. La copie supplémentaire de F001-1-1 ne gonfle pas le montant.

Le reste est la partie positive du signé moins les factures brutes cumulées. Un avoir réduit le net du mois. Une nouvelle facturation après avoir nécessite une décision explicite et ne s’ajoute pas automatiquement au reste. L’âge commence à la signature. L’arriéré comprend les signatures plus anciennes que le mois du rapport. Il ne s’agit pas d’un suivi d’impayés.

## Reprise facultative dans Power BI Desktop

1. Créer un paramètre texte **Racine** pointant sur le dossier extrait, sans barre finale. Charger le contenu de **bi/CRM.pq** dans l’éditeur avancé d’une requête vide nommée CRM. Contrôler les occurrences de A001 et la clé absente de X001.
2. Créer la fonction **Exports** avec **bi/Exports.pq**. Créer deux requêtes `= Exports("agences")` et `= Exports("dossiers")`, nommées Agences et Dossiers. Créer deux relations un-à-plusieurs depuis Agences[agence] vers Dossiers[agence] et CRM[agence], à sens unique.
3. Ajouter séparément les mesures de **bi/mesures.dax**. Mettre Réalisation et Taux de rapprochement en pourcentage. Utiliser Agences[agence] en filtre et Dossiers[id] pour le détail. Le contrôle qualité global s'évalue sans filtre d'agence.
4. Comparer les résultats au CSV des agences, y compris Ouest sans budget. Les fichiers Power Query et DAX sont des sources à valider dans Desktop. La voie de référence hors ligne repose sur le SQL et le navigateur.
