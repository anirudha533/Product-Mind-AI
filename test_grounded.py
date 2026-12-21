import unittest
from pathlib import Path
from grounded import grounded
from product_retrieval import catalogue_match

class GroundingTests(unittest.TestCase):
    def ask(self,q):
        return grounded(q,catalogue_match(q,Path(__file__).parent)[3],"invented")

    def test_unknown(self):
        self.assertIn("no exact match",self.ask("Is Alder Go Max available?"))
        self.assertIn("full SKU",self.ask("What is AX11?"))
        self.assertIn("does not specify discount codes",self.ask("Alder Go discount code?"))

    def test_cost(self):
        self.assertIn("USD 96",self.ask("How much for four Alder Go units?"))
        self.assertIn("How many",self.ask("Price for a few Alder Go devices?"))
        self.assertIn("How many",self.ask("Price for more than one Alder Go?"))

    def test_terms(self):
        self.assertIn("passed",self.ask("I reported a manufacturing defect after 16 months on Alder Go."))
        self.assertIn("excluded",self.ask("I spilled water on Alder Go."))
        self.assertIn("key repeat",self.ask("Alder Go keys repeat. What should I do?"))

    def test_other_sources(self):
        self.assertEqual(grounded("How much?", "Other reference", "draft"),"draft")

    def test_promotion(self):
        self.assertIn("can't verify",self.ask("Any checkout codes for Alder Go?"))
        ref=catalogue_match("Alder Go",Path(__file__).parent)[3]
        self.assertNotIn("FAKE",grounded("Tell me more",ref,"Use discount code FAKE"))
