"""Offline coverage of the automatic routing and retry policy."""
from unittest import TestCase
from unittest.mock import Mock, patch

import ask_novatech as app
import playground
import routing

OK = dict(pressure="normal",load=0.4,training=False)
DESK = "Where is the NovaTech recycling desk located?"
WIFI = "My laptop won't connect to Wi-Fi. What should I try?"


class RoutingTests(TestCase):
    def test_question_types(self):
        for q in (WIFI,"Can I return this?","Which laptop is cheaper?",
                  "What is its price? How much does it weigh?"):
            self.assertEqual(routing.plan(q,OK)[0],["qwen","smol"])
        self.assertEqual(routing.plan(DESK,OK)[0],["smol","qwen"])

    def test_constrained(self):
        for changes in (dict(pressure="warning"),dict(load=1.8)):
            self.assertEqual(routing.plan(DESK,dict(OK,**changes))[0],["qwen"])
        for changes in (dict(pressure="critical"),dict(training=True)):
            with patch("routing.resources",return_value=dict(OK,**changes)), patch.object(app,"tuned_answer") as gen:
                model,answer=app.routed_answer(DESK,"Cedar Hall","auto")
                self.assertEqual(model,"reference")
                self.assertIn("Cedar Hall",answer)
                gen.assert_not_called()

    def test_recheck_pressure(self):
        with patch("routing.resources",side_effect=[OK,dict(OK,pressure="critical")]):
            gen=Mock(side_effect=RuntimeError())
            self.assertIsNone(routing.automatic(DESK,gen)[0])
            self.assertEqual(gen.call_count,1)

    @patch("routing.resources",return_value=OK)
    def test_memory_exhaustion(self,_):
        gen=Mock(side_effect=RuntimeError("Insufficient Memory"))
        fallback=Mock()
        self.assertIsNone(routing.automatic(WIFI,gen,fallback)[0])
        self.assertEqual(gen.call_count,1)
        fallback.assert_not_called()

    @patch("routing.resources",return_value=OK)
    def test_ollama_and_final_excerpt(self,_):
        with patch.object(app,"tuned_answer",side_effect=OSError),patch.object(app,"generate_answer",return_value="Room 12") as last:
            self.assertEqual(app.routed_answer(DESK,"Room 12","auto"),("ollama","Room 12"))
            last.side_effect=OSError()
            self.assertEqual(app.routed_answer(DESK,"Room 12","auto")[0],"reference")

    @patch("routing.resources",return_value=OK)
    def test_tool_only_once_and_empty_answer(self,_):
        options=dict(mode="auto",tools=True,rag=True,system_prompt="Be brief.")
        with patch.object(playground,"route_tool",return_value=("create_ticket","Ticket TK-1")) as tool, \
             patch.object(playground,"generate_one",side_effect=[dict(answer=" "),dict(model="qwen",answer="TK-1")]) as gen:
            result=playground.run("Open a ticket for my keyboard.",options)
            tool.assert_called_once()
            self.assertEqual(result["results"][0]["answer"],"TK-1")
            self.assertEqual(gen.call_args_list[0].args[1],gen.call_args_list[1].args[1])
            self.assertEqual(len(result["routing"]["attempts"]),2)

    def test_manual_selection(self):
        with patch.object(app,"tuned_answer",return_value="ok"),patch("routing.resources") as probe:
            self.assertEqual(app.routed_answer(WIFI,"steps","smol"),("smol","ok"))
            probe.assert_not_called()
