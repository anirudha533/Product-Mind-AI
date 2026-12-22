import csv
import unittest

from training.hallucinations import ARMS, MODELS, OUT, SOURCE, score


class TestHallucinations(unittest.TestCase):
    def test_review_coverage_and_reconciliation(self):
        results = score()
        with (OUT / 'summary.csv').open(newline='') as f:
            self.assertEqual(list(csv.DictReader(f)),
                             [{k: str(v) for k, v in row.items()} for row in results])
        with (SOURCE / 'scores.csv').open(newline='') as f:
            prior = {(r['model'], r['arm']): int(r['correct']) for r in csv.DictReader(f)}
        self.assertEqual(len(results), len(ARMS) * len(MODELS))
        self.assertEqual(sum(r['replies'] for r in results), 1700)
        for row in results:
            correct = prior[row['model'], row['arm']]
            self.assertEqual(correct, row['credited_clear'] + row['also_credited'])
            self.assertEqual(row['rate_pct'], round(100 * row['unsupported'] / 170, 2))

    def test_specific_review_decisions(self):
        with (OUT / 'review.csv').open(newline='') as f:
            entries = {(r['model'], r['arm'], int(r['index'])): r for r in csv.DictReader(f)}
        # Incorrect comparison with real weights, and invented price difference.
        self.assertEqual(entries['qwen', 'original-rag', 73]['reason'], 'catalogue')
        self.assertEqual(entries['smol', 'tuned-rag', 164]['reason'], 'price')
        for name in MODELS:
            # A true unit price fails to answer an international shipping question.
            self.assertEqual(entries[name, 'agent', 110]['unsupported'], '0')
