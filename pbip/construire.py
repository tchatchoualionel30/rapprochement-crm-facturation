"""Créer une copie autonome du reporting à partir du rapprochement local."""
from pathlib import Path
import csv
from bi_project import Project

ROOT=Path(__file__).resolve().parent.parent
EURO='#,0 "€"'
RATE='0.0%'
NUMBER='#,0'


def read(name,source='exports'):
    with (ROOT/source/f'{name}.csv').open(encoding='utf-8-sig',newline='') as fp:
        return list(csv.DictReader(fp,delimiter=';'))


def build():
    dossiers=read('dossiers')
    agences=[{k:r[k] for k in ('code','agence','budget')} for r in read('agences')]
    incidents=read('controles')
    crm=read('crm_affaires','data')
    for r in dossiers:
        r['tranche']='Plus de 30 jours' if int(r['age'])>30 else '16 à 30 jours' if int(r['age'])>15 else '0 à 15 jours'
        r['statut']='À facturer' if int(r['reste']) else 'Soldé'
    model=Project('Facturation','#134857')
    model.table('Agences',agences,integers=['budget'],measures=[('Budget HT','SUM(Agences[budget])',EURO)])
    model.table('Dossiers',dossiers,integers=['signe','nb_cmd','commande','brut_cumul','brut','avoir','net','reste','age','du_mois'],
        measures=[
            ('Signé du mois','CALCULATE(SUM(Dossiers[signe]), Dossiers[du_mois]=1)',EURO),
            ('Factures brutes','SUM(Dossiers[brut])',EURO),
            ('Avoirs','SUM(Dossiers[avoir])',EURO),
            ('Facturé net','[Factures brutes]-[Avoirs]',EURO),
            ('Réalisation','DIVIDE([Facturé net],[Budget HT])',RATE),
            ('Écart au budget','[Facturé net]-[Budget HT]',EURO),
            ('À facturer','SUM(Dossiers[reste])',EURO),
            ('Plus de 30 jours','CALCULATE([À facturer],Dossiers[age]>30)',EURO),
            ('Affaires ouvertes','COUNTROWS(FILTER(Dossiers,Dossiers[reste]>0))',NUMBER),
            ('Âge maximum','MAXX(FILTER(Dossiers,Dossiers[reste]>0),Dossiers[age])',NUMBER),
            ('Clés rapprochées','COUNTROWS(FILTER(Dossiers,Dossiers[signe]=Dossiers[commande]))',NUMBER),
            ('Taux de rapprochement','DIVIDE([Clés rapprochées],[Clés signées])',RATE)])
    model.table('CRM',crm,integers=['montant_ht'],measures=[
        ('Clés signées','CALCULATE(DISTINCTCOUNT(CRM[id_affaire]),CRM[statut]="Signé")',NUMBER)])
    # Même règle de nettoyage que la variante sur CSV. Préserver les clés inconnues pour le contrôle global.
    expr=model.tables[-1]['partitions'][0]['source']['expression']
    expr[3]=expr[3]+','
    expr[4:]=['  Normalise = Table.TransformColumns(Types, {',
        '    {"agence", each Text.Proper(Text.Trim(_), "fr-FR"), type text},',
        '    {"statut", each if List.Contains({"SIGNÉ","GAGNÉE"}, Text.Upper(Text.Trim(_),"fr-FR")) then "Signé" else Text.Proper(Text.Trim(_)),type text}',
        '  })','in','  Normalise']
    model.table('Controles',incidents,measures=[('Anomalies','COUNTROWS(Controles)',NUMBER)])
    model.table('Relances',read('relances'),integers=['Âge (jours)','Montant HT'],
        measures=[('Montant en attente','SUM(Relances[Montant HT])',EURO)])
    for name in ['Dossiers','CRM','Relances']:
        model.relate(name,'Agence' if name=='Relances' else 'agence','Agences','agence')
    # Les trois tables de faits sont filtrées par une seule dimension Agences.
    model.page('01 · Pilotage','Pilotage commercial   /   Du contrat à la facture',
        'Novembre 2026 fictif. Le réalisé net déduit les avoirs du brut. Un budget nul ne donne aucun taux.',
        ['Agences.agence'],
        ['Dossiers.Signé du mois','Dossiers.Facturé net','Agences.Budget HT','Dossiers.Réalisation'],
        [('Facturé net et budget par agence','Agences.agence',['Dossiers.Facturé net','Agences.Budget HT']),
         ('Écart au budget HT','Agences.agence',['Dossiers.Écart au budget'])],
        ('Détail en euros HT',['Agences.agence','Dossiers.Signé du mois','Dossiers.Factures brutes','Dossiers.Avoirs',
           'Dossiers.Facturé net','Agences.Budget HT','Dossiers.Réalisation','Dossiers.Écart au budget']))
    model.page('02 · Relances','Relances ADV   /   Affaires à facturer',
        'Situation fictive au 30 novembre. Le reste à facturer inclut les affaires des mois précédents. L’âge commence à la signature.',
        ['Agences.agence'],
        ['Dossiers.À facturer','Dossiers.Plus de 30 jours','Dossiers.Affaires ouvertes','Dossiers.Âge maximum'],
        [('Montants par ancienneté','Dossiers.tranche',['Dossiers.À facturer']),
         ('Relances par agence','Agences.agence',['Dossiers.À facturer','Dossiers.Plus de 30 jours'])],
        ('Dossiers en attente de facturation',['Relances.Affaire','Relances.Agence','Relances.Âge (jours)','Relances.Montant en attente']))
    model.page('03 · Qualité','Contrôles du lot   /   Du CRM aux pièces comptables',
        'Simulation. Les filtres de la file de contrôle restent indépendants des trois indicateurs globaux de couverture CRM.',
        ['Controles.Source','Controles.Motif'],
        ['Dossiers.Clés rapprochées','CRM.Clés signées','Dossiers.Taux de rapprochement','Controles.Anomalies'],
        [('Anomalies par source','Controles.Source',['Controles.Anomalies']),
         ('Répartition par motif','Controles.Motif',['Controles.Anomalies'])],
        ('Corrections à instruire',['Controles.ID','Controles.Source','Controles.Motif','Controles.Action','Controles.Anomalies']))
    model.save()


if __name__=='__main__':
    build()
