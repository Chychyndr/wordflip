import unittest

import numpy as np

from wordflip.pipeline import Playback
from wordflip.replay import match_words
from wordflip.speech import WordTracker, reverse_text


class SpeechTests(unittest.TestCase):
    def test_alignment_with_repeated_phrases(self):
        reference = ["я", "был", "дома"] * 14
        emitted = reference.copy()
        emitted[10] = "жил"
        emitted.insert(39, "и")
        pairs = match_words(reference, emitted)
        self.assertEqual(len(pairs), 41)
        self.assertEqual(pairs[0], (0, 0))
        self.assertEqual(pairs[-1], (41, 42))

    def test_examples(self):
        for source, expected in [
            ("Я был дома", "Я лыб амод"),
            ("Привет, как дела?", "Тевирп, как алед?"),
            ("Я играю в компьютер", "Я юарги в ретюьпмок"),
            ("Ёж  был-был!", "Жё  лыб-лыб!"),
        ]:
            self.assertEqual(reverse_text(source), expected)

    def test_revisions_and_repetitions(self):
        tracker = WordTracker()
        self.assertEqual(tracker.update(["я", "был"], 0), [])
        self.assertEqual(tracker.update(["я", "был"], 0.2), ["я"])
        self.assertEqual(tracker.update(["я", "был", "там"], 0.24), ["был"])
        self.assertEqual(tracker.update(["я", "был", "был"], 0.4), [])
        self.assertEqual(tracker.update(["я", "был", "был", "дома"], 0.6), ["был"])
        self.assertEqual(tracker.update(["я", "был", "был", "дома"], 0.7, True), ["дома"])

    def test_final_revision(self):
        tracker = WordTracker()
        tracker.update(["я", "был", "дома"], 0)
        self.assertEqual(tracker.update(["я", "был", "дома"], 0.2), ["я", "был"])
        self.assertEqual(tracker.update(["вчера", "я", "был", "дома"], 0.3, True), ["дома"])

    def test_isolated_word_and_substitution(self):
        tracker = WordTracker()
        self.assertEqual(tracker.update(["там"], 0), [])
        self.assertEqual(tracker.update(["там"], 0.5), ["там"])
        self.assertEqual(tracker.update(["дом", "был", "старый"], 0.6), [])
        self.assertEqual(tracker.update(["дом", "был", "старый"], 0.8), ["был"])
        self.assertEqual(tracker.update(["дом", "был", "старый"], 1.0, True), ["старый"])

    def test_playback_across_word_boundaries(self):
        player = Playback()
        player.buffers.extend([np.array([1, 2]), np.array([3, 4])])
        output = np.empty((3, 2))
        status = type("Status", (), {"output_underflow": False})()
        player.write(output, 3, None, status)
        np.testing.assert_equal(output[:, 0], [1, 2, 3])
        player.write(output, 3, None, status)
        np.testing.assert_equal(output[:, 1], [4, 0, 0])
