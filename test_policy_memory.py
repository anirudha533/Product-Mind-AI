"""English customer conversations. No model downloads or network calls."""

import unittest
from conversation import chat_turn


class PolicyMemory(unittest.TestCase):
    def setUp(self):
        self.state = {}

    def ask(self, question, *expected):
        answer, self.state = chat_turn(question, self.state)
        for term in expected:
            self.assertIn(term, answer, question)
        return answer

    def test_roadmap_watch(self):
        self.ask("Can I return my smartwatch after 20 days?", "Which product")
        self.ask(
            "NovaWatch Fit",
            "20 days",
            "outside",
            "delivery or purchase",
            "return-policy.md",
        )
        self.ask("From delivery.", "No, outside", "20 days ago")

    def test_purchase_is_not_delivery(self):
        self.ask(
            "I bought my NovaWatch Fit 20 days ago. Can I return it?", "How many days"
        )
        self.ask("10 days ago.", "Yes, within")
        self.ask("Actually it was delivered 16 days ago.", "No, outside")
        self.ask("It was delivered 14 days ago.", "Yes, within")

    def test_delivery_before_model(self):
        self.ask("Can I return it? It arrived 20 days ago.", "Which product")
        self.ask("My model is NovaWatch Fit.", "No, outside")
        self.ask("Can I return my NovaBook Air?", "don't have a documented")

    def test_purchase_and_delivery(self):
        self.ask(
            "I ordered a NovaWatch Fit 20 days ago. It arrived 8 days ago. Can I return it?",
            "Yes, within",
            "8 days ago",
        )

    def test_no_stale_decision(self):
        self.ask("Can I return NovaWatch Fit? Delivered 9 days ago.", "Yes, within")
        self.ask("It was not delivered 9 days ago.", "How many days")
        self.ask("Can I return another watch?", "Which product")

    def test_warranty(self):
        self.ask("Is a confirmed manufacturing defect covered?", "Which product")
        self.ask("NovaBook Air", "How many months")
        self.ask("6 months after delivery", "Covered.", "novabook-air-warranty.md")
        self.ask(
            "Actually I reported it 15 months after delivery.",
            "Outside the reporting window",
        )
        self.ask("What about the Pro?", "no warranty terms")

    def test_reverse_warranty(self):
        self.ask(
            "NovaBook Air warranty: I reported it 5 months after delivery.",
            "confirmed?",
        )
        self.ask("Yes.", "Covered.")
        self.ask("I dropped it.", "excluded")
        self.ask("I didn't drop it.", "confirmed?")

    def test_damage_before_model(self):
        self.ask("I dropped my laptop. Is that covered?", "Which product")
        self.ask("NovaBook Air", "excluded")
        self.ask("Can I return my smartwatch after 20 days?", "Which product")

    def test_order(self):
        self.ask("Where is my order?", "order ID")
        self.ask("NT-2102", "shipped")
        self.ask("Where is my other order?", "order ID")
        self.ask("Track NT-2101 and NT-2103", "processing", "delivered")
        self.ask("Has it shipped?", "order ID")

    def test_recommendation_and_phone(self):
        self.ask(
            "Which laptop is best for programming?",
            "NovaBook Pro",
            "development",
            "products.json",
        )
        self.ask("Is it in stock?", "out of stock")
        self.ask("My smartphone is overheating.", "Stop using", "phone-temperature.md")
        self.ask("Is it in stock?", "Which product")

    def test_invalid_memory(self):
        self.state = dict(
            product="NovaWatch Fit", topic="return", days=-12, basis="delivery"
        )
        self.ask("NovaWatch Fit", "How many days")
