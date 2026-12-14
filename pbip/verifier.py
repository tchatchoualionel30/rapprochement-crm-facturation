"""Contrôle structurel du projet PBIP et recalcul des témoins, hors moteur DAX."""
import base64
import json
import re
import unittest
import zlib
from bi_project import POWER
from construire import read


def decode(path):
    return json.loads(path.read_text(encoding='utf-8'))


def fixture(table):
    expression=table['partitions'][0]['source']['expression']
    compressed=re.search(r'Binary.FromText\("([^"]+)"',expression[1]).group(1)
    return json.loads(zlib.decompress(base64.b64decode(compressed),-15).decode('utf-8'))


class ProjetBI(unittest.TestCase):
    def setUp(self):
        pbip=POWER/'Facturation.pbip'
        self.report=POWER/decode(pbip)['artifacts'][0]['report']['path']
        model=self.report/decode(self.report/'definition.pbir')['datasetReference']['byPath']['path']
        self.model=decode(model/'model.bim')['model']
        self.tables={t['name']:t for t in self.model['tables']}
        self.rows={k:fixture(t) for k,t in self.tables.items()}

    def test_colonnes_et_relations(self):
        for name,t in self.tables.items():
            cols=[x['name'] for x in t['columns']]
            for row in self.rows[name]:
                self.assertEqual(list(row),cols)
        for link in self.model['relationships']:
            primary=[x[link['toColumn']] for x in self.rows[link['toTable']]]
            self.assertEqual(len(primary),len(set(primary)))
            keys={x[link['fromColumn']].strip().title() for x in self.rows[link['fromTable']]}
            self.assertEqual(keys-set(primary),{'Centre'} if link['fromTable']=='CRM' else set())

    def test_visuels(self):
        base=self.report/'definition'/'pages'
        order=decode(base/'pages.json')['pageOrder']
        self.assertEqual(len(order),3)
        for page in order:
            folder=base/page
            self.assertEqual(decode(folder/'page.json')['name'],page)
            visuals=list(folder.glob('visuals/*/visual.json'))
            self.assertGreaterEqual(len(visuals),10)
            for path in visuals:
                visual=decode(path)
                self.assertEqual(path.parent.name,visual['name'])
                for role in visual['visual'].get('query',{}).get('queryState',{}).values():
                    for proj in role['projections']:
                        kind,definition=next(iter(proj['field'].items()))
                        entity=definition['Expression']['SourceRef']['Entity']
                        names=[x['name'] for x in self.tables[entity][kind.lower()+'s']]
                        self.assertIn(definition['Property'],names)

    def test_temoins(self):
        dossiers=self.rows['Dossiers']
        net=sum(int(r['brut'])-int(r['avoir']) for r in dossiers)
        budget=sum(int(r['budget']) for r in self.rows['Agences'])
        self.assertEqual((net,budget,net/budget),(115000,125000,0.92))
        self.assertEqual(sum(int(r['reste']) for r in dossiers),20000)
        self.assertEqual(sum(int(r['reste']) for r in dossiers if int(r['age'])>30),8000)
        self.assertEqual(self.rows['Relances'],read('relances'))
        self.assertEqual(self.rows['Controles'],read('controles'))
        self.assertEqual(len(self.rows['Controles']),5)

    def test_rapprochement(self):
        matched=sum(r['signe']==r['commande'] for r in self.rows['Dossiers'])
        eligible={r['id_affaire'] for r in self.rows['CRM'] if r['statut'].strip().upper() in ('SIGNÉ','GAGNÉE')}
        self.assertEqual((matched,len(eligible)),(62,64))


if __name__=='__main__':
    unittest.main(verbosity=2)
