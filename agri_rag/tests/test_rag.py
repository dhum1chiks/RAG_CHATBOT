import unittest
from hybrid_rag_service import HybridRAG

class TestHybridRAG(unittest.TestCase):
    def setUp(self):
        self.hrag = HybridRAG()

    def test_query_returns_results(self):
        result = self.hrag.query("test query")
        self.assertIn("answer_context", result)
        self.assertIn("expanded_context", result)
        self.assertIn("sources", result)
        self.assertGreater(len(result["sources"]), 0)

    def test_query_with_top_k(self):
        result = self.hrag.query("wheat farming", top_k=3)
        self.assertLessEqual(len(result["sources"]), 3)

    def test_hybrid_fields_present(self):
        result = self.hrag.query("soil health")
        self.assertIn("dense_hits", result)
        self.assertIn("sparse_hits", result)
        self.assertIn("fused_count", result)
        self.assertIn("graph_expanded", result)

if __name__ == "__main__":
    unittest.main()