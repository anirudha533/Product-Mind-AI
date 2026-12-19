"""Run English end-to-end checks with isolated demo tickets."""
import io
import json
import sqlite3
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import agent_tools
import ask_novatech as app


def main():
    results = []

    def check(question, *expected, model="auto", scenario="normal"):
        output = io.StringIO()
        with patch.object(sys, "argv", ["ask_novatech.py", question, "--model", model]), redirect_stdout(output):
            app.main()
        answer = output.getvalue().strip()
        missing = [s for s in expected if s.lower() not in answer.lower()]
        print("FAIL" if missing else "PASS", question, answer[:200], flush=True)
        results.append(dict(question=question, model=model, scenario=scenario, answer=answer, missing=missing))
        return answer

    check("Search for NovaBook", "search_products", "NovaBook Air", "NovaBook Pro")
    check("Where is my order NT-2102?", "track_order", "shipped")
    check("Where is my order?", "track_order", "provide your order ID")
    check("Compare NovaBook Air and Pro", "compare_products", "8 GB", "16 GB", "256 GB", "512 GB")
    check("Is NovaBook Air in stock?", "check_inventory", "8 units")
    check("Is NovaBook Pro in stock?", "out of stock")
    check("Is Alder Go in stock?", "unavailable")
    check("Is my NovaBook Air covered for a confirmed manufacturing defect reported 6 months after delivery?", "check_warranty", "Covered.")
    check("I dropped my NovaBook Air. Is that covered?", "excluded")
    check("Does my NovaBook Air warranty cover a broken keyboard?", "confirmed?")
    check("I didn’t drop my NovaBook Air. Is it covered?", "Please clarify")
    check("Is a confirmed manufacturing defect reported 15 months after delivery covered for NovaBook Air?", "Outside the reporting window", "novabook-air-warranty.md")
    check("What is the warranty for Alder Go?", "12 months", "accessory-service-catalogue.json")
    with tempfile.TemporaryDirectory() as folder, patch.object(agent_tools, "DATA", Path(folder)):
        db = Path(folder) / "tickets.sqlite3"
        check("Open a ticket", "describe the issue")
        assert not db.exists()
        q = "Please create a support ticket for my broken keyboard."
        check(q, "Created local demo ticket")
        check(q, "Existing open demo ticket")
        with sqlite3.connect(db) as conn:
            assert conn.execute("SELECT issue,status FROM tickets").fetchall() == [("my broken keyboard", "open")]
    desk = "Where is the NovaTech recycling desk located?"
    check(desk, "Model: smol", "Cedar Hall", "Room 12", "recycling.txt")
    app.load_tuned.cache_clear()
    check("My NovaBook won’t connect to wireless internet. What should I try?", "Model: qwen", "airplane mode", "back on", "password", "troubleshooting.md — Wi-Fi")
    check(desk, "Model: qwen", "Cedar Hall", "Room 12", model="qwen")
    original = app.tuned_answer

    def offline(name, *args):
        if name == "smol":
            raise RuntimeError("simulated outage")
        return original(name, *args)

    with patch.object(app, "tuned_answer", offline):
        check(desk, "smol unavailable", "Model: qwen", "Cedar Hall", "Room 12", scenario="simulated SmolLM2 failure")
    (app.ROOT / "training/evaluation/week4-checks.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")
    assert not any(row["missing"] for row in results)


if __name__ == "__main__":
    main()
