import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import claim_check


ABSTRACT = (
    "Bacteria protect themselves through an RNA-mediated adaptive immune system. "
    "The CRISPR RNA and the trans-activating crRNA were both required to direct the Cas9 "
    "endonuclease to cleave the invading target DNA. Engineered RNA molecules could program "
    "the enzyme to cut specific sequences."
)


class SentenceTests(unittest.TestCase):
    def test_splits_and_drops_short_fragments(self):
        parts = claim_check.sentences(ABSTRACT)
        self.assertEqual(len(parts), 3)
        self.assertTrue(parts[0].startswith("Bacteria protect"))

    def test_words_drop_stopwords_and_short_tokens(self):
        found = claim_check.words("The CRISPR RNA is required to cut DNA")
        self.assertIn("crispr", found)
        self.assertIn("required", found)
        self.assertNotIn("the", found)
        self.assertNotIn("to", found)


class NumberTests(unittest.TestCase):
    def test_catches_percentages_and_units(self):
        self.assertEqual(claim_check.numbers("90% of cells in 12 days"), ["90%", "12 days"])

    def test_ignores_digits_inside_words(self):
        self.assertEqual(claim_check.numbers("CRISPR-Cas9 cut the DNA"), [])


class RankTests(unittest.TestCase):
    def test_the_matching_sentence_comes_first(self):
        claim = "Cas9 needs the crRNA and the tracrRNA to cut target DNA"
        ranked = claim_check.rank(claim, claim_check.sentences(ABSTRACT))
        self.assertIn("crRNA were both required", ranked[0][2])
        self.assertGreater(ranked[0][0], ranked[1][0])

    def test_shared_words_are_reported(self):
        claim = "Cas9 cuts target DNA"
        ranked = claim_check.rank(claim, claim_check.sentences(ABSTRACT))
        self.assertIn("cas9", ranked[0][3])


class AbstractTests(unittest.TestCase):
    def test_openalex_inverted_index_is_rebuilt_in_order(self):
        record = {"abstract_inverted_index": {"second": [1], "first": [0], "third": [2]}}
        self.assertEqual(claim_check.abstract_from_openalex(record), "first second third")

    def test_missing_index_gives_empty_text(self):
        self.assertEqual(claim_check.abstract_from_openalex({}), "")


if __name__ == "__main__":
    unittest.main()
