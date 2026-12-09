import json
import unittest
from dondream_api.repositories.mysql import normalized, select_hits


class CosineTests(unittest.TestCase):
    def test_exact_cosine_threshold_dedup_and_topk(self):
        def hit(slug, key, text, vector):
            return dict(benefitSlug=slug, chunkId=key, excerpt=text, embedding=json.dumps(vector))
        query = [2.0] + [0.0] * 1023
        same = [10.0] + [0.0] * 1023
        weak = [0.0, 1.0] + [0.0] * 1022
        rows = [hit('a', '3', 'duplicate', same), hit('a', '1', 'duplicate', query),
                hit('a', '2', 'second', query), hit('a', '4', 'third', query),
                hit('b', '5', 'different', query), hit('b', '6', 'weak', weak)]
        results = select_hits(iter(rows), query, .45, 6)
        self.assertEqual([r['chunkId'] for r in results], ['1', '2', '5'])
        self.assertEqual([r['score'] for r in results], [1.0] * 3)
        self.assertEqual(select_hits(reversed(rows), query, .45, 1), results[:1])

    def test_invalid_vectors_fail_instead_of_fabricating_scores(self):
        for vector in [[], [0.0] * 1024, [True] * 1024, [float('nan')] * 1024,
                       [float('inf')] * 1024, ['1'] * 1024]:
            with self.subTest(vector=repr(vector[:1])), self.assertRaises(ValueError):
                normalized(vector)
