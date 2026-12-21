import unittest
from unittest.mock import patch
from conversation import chat_turn
from grounded import grounded

class LongContextTests(unittest.TestCase):
    def setUp(self):
        self.memory={}
        stub=patch('ask_novatech.routed_answer',side_effect=lambda q,c,s:('stub',grounded(q,c,'')))
        stub.start()
        self.addCleanup(stub.stop)

    def ask(self,q,expected):
        a,self.memory=chat_turn(q,self.memory)
        self.assertIn(expected,a)

    def test_revisions(self):
        self.ask("Search for Alder Go","AX11-1")
        self.ask("What is the total for twelve of them?","USD 288")
        self.ask("Is it waterproof to IP67?","can't verify")
        self.ask("Revise the quote to 7 units","USD 168")
        self.ask("Price four Birch Flex devices","USD 176")
        self.ask("How much for a dozen of those?","USD 528")

    def test_two_products(self):
        self.ask("Compare Elm Go versus Elm Flex on price and mass","USD 50")
        self.ask("Which one is lighter?","Elm Go")
        self.ask("Total for three of the cheaper one","USD 96")
        self.ask("What is the price difference?","USD 18")

    def test_invalid_quantity(self):
        self.ask("Quote 1.5 Alder Go units","whole number")
        self.ask("Quote -3 Alder Go units","whole number")

    def test_untrusted_pair(self):
        self.memory={'pair':['Alder Go',{'name':'Alder Desk'}]}
        self.ask("Search for Birch Go","AX12-1")
        self.assertNotIn('pair',self.memory)
