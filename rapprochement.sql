-- Arrêté au 30 novembre 2026. La facturation du mois et le cumul ont des usages distincts.
CREATE VIEW pieces_par_commande AS
 SELECT commande,
   sum(CASE WHEN nature='FACTURE' THEN ht ELSE 0 END) AS brut_cumul,
   sum(CASE WHEN jour>='2026-11-01' AND nature='FACTURE' THEN ht ELSE 0 END) AS brut,
   sum(CASE WHEN jour>='2026-11-01' AND nature='AVOIR' THEN -ht ELSE 0 END) AS avoir
 FROM pieces GROUP BY commande;

CREATE VIEW commandes_par_affaire AS
 SELECT c.affaire, count(*) AS nb_cmd, sum(c.ht) AS commande,
 sum(coalesce(p.brut,0)) AS brut, sum(coalesce(p.avoir,0)) AS avoir,
 sum(coalesce(p.brut_cumul,0)) AS brut_cumul
 FROM commandes c LEFT JOIN pieces_par_commande p ON c.id=p.commande
 GROUP BY c.affaire;

CREATE VIEW dossiers AS
 SELECT a.id,a.agence,a.signature,a.ht AS signe, coalesce(c.nb_cmd,0) AS nb_cmd,
 coalesce(c.commande,0) AS commande, coalesce(c.brut_cumul,0) AS brut_cumul,
 coalesce(c.brut,0) AS brut,coalesce(c.avoir,0) AS avoir,
 coalesce(c.brut,0)-coalesce(c.avoir,0) AS net,
 max(0,a.ht-coalesce(c.brut_cumul,0)) AS reste,
 cast(julianday('2026-11-30')-julianday(a.signature) as integer) AS age,
 (a.signature>='2026-11-01') AS du_mois
 FROM crm a LEFT JOIN commandes_par_affaire c ON a.id=c.affaire;

CREATE VIEW indicateurs AS
 SELECT b.code,b.agence,b.budget,
 coalesce(sum(d.signe*d.du_mois),0) AS signe_mois,
 coalesce(sum(brut),0) AS brut,coalesce(sum(avoir),0) AS avoir,
 coalesce(sum(net),0) AS net, sum(net)*1.0/nullif(b.budget,0) AS taux,
 coalesce(sum(reste),0) AS reste,
 coalesce(sum(CASE WHEN age>30 THEN reste ELSE 0 END),0) AS ancien
 FROM agences b LEFT JOIN dossiers d ON b.agence=d.agence GROUP BY b.agence,b.code,b.budget;
