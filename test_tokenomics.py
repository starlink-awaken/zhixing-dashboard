import unittest
from tokenomics_engine import TokenomicsEngine

class TestTokenomics(unittest.TestCase):
    def setUp(self):
        self.engine = TokenomicsEngine()

    def test_get_stats(self):
        stats = self.engine.get_stats()
        self.assertIn('summary', stats)
        self.assertIn('cloud_parity_savings', stats)
        self.assertIn('models_breakdown', stats)

        sum_data = stats['summary']
        self.assertGreater(sum_data['total_tokens'], 10_000_000)
        self.assertEqual(sum_data['sovereign_independence_ratio'], 1.0)
        self.assertEqual(sum_data['vram_occupied_gb'], 50.2)

        sav_data = stats['cloud_parity_savings']
        self.assertGreater(sav_data['benchmark_cny_saved'], 100.0)
        self.assertGreater(sav_data['claude_cny_saved'], 100.0)

    def test_record_usage(self):
        initial_prompt = self.engine.state['total_prompt_tokens']
        self.engine.record_usage('qwen-3.8-27b', 1000, 200)
        self.assertEqual(self.engine.state['total_prompt_tokens'], initial_prompt + 1000)

if __name__ == '__main__':
    unittest.main()
