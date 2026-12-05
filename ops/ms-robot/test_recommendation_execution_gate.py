import unittest
from recommendation_execution_gate import RecommendationExecutionRefused, classify_recommendation


VALID = {
    "recommendationDisposition": "proposal_only",
    "recommendedAction": "Review the measured query drop before any change.",
    "evidenceRefs": ["snapshot:ga4:1"],
}


class RecommendationExecutionGateTest(unittest.TestCase):
    def test_proposal_is_inert(self):
        result = classify_recommendation(VALID, mode="propose")
        self.assertFalse(result["executed"])
        self.assertFalse(result["publisherInvoked"])
        self.assertEqual(result["action"], "none")
        self.assertEqual(result["recommendationDisposition"], "proposal_only")

    def test_publish_mode_is_refused(self):
        with self.assertRaises(RecommendationExecutionRefused) as caught:
            classify_recommendation(VALID, mode="publish")
        self.assertEqual(caught.exception.code, "recommendation_execution_disabled")

    def test_missing_evidence_is_refused(self):
        insight = dict(VALID)
        insight["evidenceRefs"] = []
        with self.assertRaises(RecommendationExecutionRefused) as caught:
            classify_recommendation(insight, mode="propose")
        self.assertEqual(caught.exception.code, "recommendation_evidence_missing")

    def test_non_proposal_disposition_is_refused(self):
        insight = dict(VALID)
        insight["recommendationDisposition"] = "approved_to_publish"
        with self.assertRaises(RecommendationExecutionRefused) as caught:
            classify_recommendation(insight, mode="propose")
        self.assertEqual(caught.exception.code, "recommendation_not_proposal_only")

    def test_non_ascii_modes_fail_closed(self):
        insight = dict(VALID)
        for mode in ("propose\u200b", "ｐｒｏｐｏｓｅ", "propose\ufeff", "execute\u200b"):
            with self.assertRaises(RecommendationExecutionRefused) as caught:
                classify_recommendation(insight, mode=mode)
            self.assertEqual(caught.exception.code, "recommendation_mode_unknown")

    def test_non_ascii_disposition_and_action_fail_closed(self):
        insight = dict(VALID)
        insight["recommendationDisposition"] = "proposal_only\u200b"
        with self.assertRaises(RecommendationExecutionRefused) as caught:
            classify_recommendation(insight, mode="propose")
        self.assertEqual(caught.exception.code, "recommendation_not_proposal_only")
        insight = dict(VALID)
        insight["recommendedAction"] = "review SEO title\u200b"
        with self.assertRaises(RecommendationExecutionRefused) as caught:
            classify_recommendation(insight, mode="propose")
        self.assertEqual(caught.exception.code, "recommendation_action_missing")
        insight = dict(VALID)
        insight["recommendationDisposition"] = "ｐｒｏｐｏｓａｌ＿ｏｎｌｙ"
        with self.assertRaises(RecommendationExecutionRefused) as caught:
            classify_recommendation(insight, mode="propose")
        self.assertEqual(caught.exception.code, "recommendation_not_proposal_only")

    def test_raw_control_and_length_fail_closed(self):
        insight = dict(VALID)
        # Trailing control that strip() would remove
        with self.assertRaises(RecommendationExecutionRefused) as caught:
            classify_recommendation(insight, mode="propose\n")
        self.assertEqual(caught.exception.code, "recommendation_mode_unknown")
        with self.assertRaises(RecommendationExecutionRefused) as caught:
            classify_recommendation(insight, mode="propose\t")
        self.assertEqual(caught.exception.code, "recommendation_mode_unknown")
        # Excessively long mode
        with self.assertRaises(RecommendationExecutionRefused) as caught:
            classify_recommendation(insight, mode="propose" + "x" * 100)
        self.assertEqual(caught.exception.code, "recommendation_mode_unknown")
        # Raw control in disposition
        insight["recommendationDisposition"] = "proposal_only\x00"
        with self.assertRaises(RecommendationExecutionRefused) as caught:
            classify_recommendation(insight, mode="propose")
        self.assertEqual(caught.exception.code, "recommendation_not_proposal_only")
        # Raw control in action
        insight = dict(VALID)
        insight["recommendedAction"] = "Review\x1b the drop"
        with self.assertRaises(RecommendationExecutionRefused) as caught:
            classify_recommendation(insight, mode="propose")
        self.assertEqual(caught.exception.code, "recommendation_action_missing")


if __name__ == "__main__":
    unittest.main()
