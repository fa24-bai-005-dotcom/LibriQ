import unittest
from ml.neuro_symbolic import RULES, forward_chain, backward_prove, unify

class NeuroSymbolicEngineTests(unittest.TestCase):
    def test_at_least_25_rules(self):
        self.assertGreaterEqual(len(RULES), 25)

    def test_unification_substitution(self):
        self.assertEqual(unify(("genre", "?Book", "programming"), ("genre", "python", "programming")), {"?Book": "python"})

    def test_forward_chaining_derives_recommendation(self):
        facts = {
            ("book", 1), ("copies", 1, 2), ("positive", 2), ("available", 1),
            ("student_interested", "reader", "programming"),
            ("predicted_genre", 1, "programming", .8),
            ("confidence_at_least", .8, .55), ("confidence_at_least", .8, .35),
        }
        closure, trace = forward_chain(facts)
        self.assertIn(("recommend", "reader", 1), closure)
        self.assertTrue(trace)

    def test_backward_chaining_derives_recommendation(self):
        facts = {
            ("student_interested", "reader", "programming"),
            ("predicted_genre", 1, "programming", .8),
            ("available", 1),
        }
        success, trace = backward_prove(("recommend", "reader", 1), facts)
        self.assertTrue(success)
        self.assertTrue(trace)

    def test_unavailable_book_is_not_recommended(self):
        facts = {
            ("student_interested", "reader", "programming"),
            ("predicted_genre", 1, "programming", .8),
            ("unavailable", 1),
        }
        closure, _ = forward_chain(facts)
        self.assertNotIn(("recommend", "reader", 1), closure)
        self.assertIn(("not_recommend", "reader", 1), closure)

    def test_unknown_query_fails(self):
        facts = {("student_interested", "reader", "programming")}
        success, _ = backward_prove(("recommend", "reader", 999), facts)
        self.assertFalse(success)

if __name__ == "__main__":
    unittest.main()

class ExpandedFeatureTests(unittest.TestCase):
    def test_rule_descriptions_match_rule_count(self):
        from ml.neuro_symbolic import describe_rules
        self.assertEqual(len(describe_rules()), len(RULES))

    def test_disabled_rule_set_can_be_used(self):
        from ml.neuro_symbolic import forward_chain
        facts = {("student_interested", "reader", "programming"), ("predicted_genre", 1, "programming", .8), ("available", 1)}
        closure, _ = forward_chain(facts, rules=[])
        self.assertNotIn(("recommend", "reader", 1), closure)

    def test_held_out_evaluation_reports_insufficient_small_data(self):
        from types import SimpleNamespace
        from ml.neuro_symbolic import evaluate_catalog_model
        books = [SimpleNamespace(title=f"Book {i}", author="Author", genre="OnlyClass", description="Text") for i in range(4)]
        result = evaluate_catalog_model(books)
        self.assertEqual(result["status"], "insufficient_data")

    def test_held_out_evaluation_uses_available_stratified_split(self):
        from types import SimpleNamespace
        from ml.neuro_symbolic import evaluate_catalog_model
        books = [SimpleNamespace(title=f"Programming book {i}", author=f"Writer {i}", genre="Programming", description="Python software algorithms") for i in range(6)]
        books += [SimpleNamespace(title=f"Science book {i}", author=f"Writer {i}", genre="Science", description="space astronomy physics") for i in range(6)]
        result = evaluate_catalog_model(books)
        self.assertEqual(result["status"], "evaluated")
        self.assertIn("accuracy", result["metrics"])
