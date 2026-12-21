"""Offline tests of the live catalogue path, with no test answers as input."""
import json
import unittest
from unittest.mock import patch

import ask_novatech as app
from product_retrieval import catalogue_match


class ProductRetrieval(unittest.TestCase):
    def match(self, query):
        return catalogue_match(query,app.ROOT)

    def test_all_names_and_skus(self):
        items=json.loads((app.ROOT/'knowledge/accessory-service-catalogue.json').read_text())
        for i, item in enumerate(items):
            for phrase in (item['name'].lower(),item['sku'].lower(),item['sku'].replace('-',' ')):
                with self.subTest(phrase=phrase):
                    _,_,source,body=self.match('What is the price of '+phrase+'?')
                    self.assertIn(f'$[{i}]',source)
                    self.assertEqual(json.loads(body.splitlines()[0]),item)
                    self.assertIn('accessory-service-terms.md',source)

    def test_both_products(self):
        _,_,source,body=self.match('Compare Zephyr Studio and Zephyr Go. How heavy is AX30-1?')
        self.assertEqual([json.loads(l)['sku'] for l in body.splitlines() if l.startswith('{')],['AX30-3','AX30-1'])
        self.assertIn('AX30-3',source)
        self.assertIn('AX30-1',source)

    def test_unknown_and_prefix(self):
        for q in ['Zephyr Go Max','AX30-10','AX99-4']:
            answer=self.match(q)[3]
            self.assertIn('No exact',answer)
            self.assertNotIn('price_usd',answer)
        self.assertIn('Incomplete SKU',self.match('I only know AX29.')[3])
        self.assertIn('AX29-1',self.match('I only know AX29. Now I found AX29-1.')[3])
        self.assertIsNone(self.match('Willow Desktops'))

    def test_semantic_fallback(self):
        with patch.object(app,'local_rank',return_value=[]) as semantic:
            app.rank_documents('Which documents describe our trade-in programme?',[],None)
            app.rank_documents('What is the price of Willow Desk?',[],None)
            self.assertEqual(semantic.call_count,1)
