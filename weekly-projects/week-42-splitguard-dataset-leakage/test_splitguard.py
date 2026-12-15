import random, unittest
from splitguard import pairs
class TestIndex(unittest.TestCase):
    def test_oracle(self):
        r=random.Random(42); h=[r.getrandbits(64) for _ in range(200)]; h += [h[0],h[1]^15,h[2]^31]
        for radius in (0,1,4,8):
            self.assertEqual(set(pairs(h,radius)[0]),{(i,j) for j in range(len(h)) for i in range(j) if (h[i]^h[j]).bit_count()<=radius})
    def test_invalid(self):
        with self.assertRaises(ValueError): pairs([],64)

class TestIntegration(unittest.TestCase):
    def test_invoice(self):
        import tempfile
        from invoice_fixture import run
        with tempfile.TemporaryDirectory() as d:
            r=run(d); self.assertTrue(r['oracle_equal']); self.assertTrue(r['parent_integrity'])
    def test_manifest(self):
        from splitguard import audit
        with self.assertRaises(ValueError): audit([{}])
        rows=[dict(id='a',path='example.png',label='x'),dict(id='b',path='example.png',label='y')]
        self.assertEqual(audit(rows)['quarantined'],2)
        self.assertEqual(audit(rows),audit(rows[::-1]))
