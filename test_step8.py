import unittest
from unittest.mock import patch
import ask_novatech as app
from conversation import chat_turn
from grounded import grounded

class StepEight(unittest.TestCase):
    def test_quotes(self):
        def ask(q):
            result=app.rank_documents(q,[],None)
            return grounded(q,result[0][3],"invented")
        self.assertIn("USD 218",ask("If I buy two Reed Studio readers and one Quartz Go, what is the combined subtotal?"))
        self.assertIn("USD 360",ask("Quartz Flex. We only have five workstations now. Revise the subtotal to five units."))
        self.assertIn("USD 152",ask("How much for a pair of Orchid Studio units?"))
        self.assertIn("How many",ask("Total for 2 Alder Go and Birch Flex?"))
        self.assertIn("How many",ask("Total for 0 Alder Go plus 5 Birch Flex?"))
        self.assertIn("USD 100",ask("Total for 2 Alder Go plus 2 Birch Go?"))
        self.assertIn("no exact",ask("Price of Alder Go Plus?"))

    def test_sources(self):
        for question,label,fact in [
            ("Where is the recycling desk?","recycling.txt","Room 12"),
            ("My NovaBook battery shows zero charge even when plugged in.","Battery","working wall outlet"),
            ("How should I reconnect a NovaBook to Wi-Fi if the wireless connection fails?","Wi-Fi","airplane mode"),
            ("My NovaDock Duo only detects one monitor.","detects only one monitor","Detect displays"),
            ("A known-working cable and monitor work on only one NovaDock Duo output.","Testing cables and ports","which output failed"),
            ("Which NovaLink cable is documented as compatible with NovaBook Air and what is its length?","accessories.csv","1.8 metres")]:
            with self.subTest(q=question):
                rank=app.rank_documents(question,[],None)[0]
                self.assertIn(label,rank[2])
                self.assertIn(fact,rank[3])

    @patch('ask_novatech.routed_answer',side_effect=lambda q,c,s:('stub',grounded(q,c,'')))
    def test_followup(self,_):
        _,state=chat_turn("Compare Elm Go versus Elm Flex on price and mass",{})
        self.assertIn("USD 500",chat_turn("Price ten of the heavier one please.",state)[0])
