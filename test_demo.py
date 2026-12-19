"""Offline smoke tests for a clean checkout. No model or API required."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from conversation import chat_turn
from agent_tools import route_tool
import setup_demo
import playground


class Demo(unittest.TestCase):
    def test_orders(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(setup_demo,'ROOT',Path(folder)):
            (Path(folder)/'data').mkdir()
            setup_demo.orders()
            setup_demo.orders()
            with sqlite3.connect(Path(folder)/'data/orders.sqlite3') as db:
                self.assertEqual(db.execute("SELECT status FROM orders WHERE order_id='NT-2102'").fetchone(),('shipped',))

    def test_context(self):
        _,state=chat_turn('Search for NovaBook Air',{})
        self.assertIn('8 units',chat_turn('Is it in stock?',state)[0])
        self.assertIn('Which product',chat_turn('Is it in stock?',{})[0])

    def test_ticket(self):
        with tempfile.TemporaryDirectory() as folder:
            db=Path(folder)/'test.db'
            ask=lambda:route_tool('Open a ticket for my broken keyboard',db)[1]
            self.assertIn('Created',ask())
            self.assertIn('Existing',ask())

    def test_disabled_tools(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(playground,'generate_one',return_value={'answer':'Test'}):
            db=Path(folder)/'test.db'
            playground.run('Open a ticket for my broken keyboard',dict(tools=False,rag=False,mode='both'),db)
            self.assertFalse(db.exists())


if __name__=='__main__':
    unittest.main()
