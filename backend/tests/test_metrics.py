"""Unit tests for the deterministic metrics.

These are exact-value tests on purpose: the whole point of moving readability
and buzzword density off the LLM is that the same input must always produce
the same number.
"""
from app import metrics


class TestSyllables:
    def test_common_words(self):
        assert metrics.count_syllables("cat") == 1
        assert metrics.count_syllables("running") == 2
        assert metrics.count_syllables("professional") == 4

    def test_silent_e_is_dropped(self):
        assert metrics.count_syllables("make") == 1

    def test_le_ending_keeps_its_syllable(self):
        assert metrics.count_syllables("little") == 2

    def test_never_returns_zero(self):
        assert metrics.count_syllables("rhythm") >= 1


class TestSentences:
    def test_counts_terminators(self):
        assert metrics.count_sentences("One. Two! Three?") == 3

    def test_unpunctuated_chat_message_counts_as_one(self):
        assert metrics.count_sentences("no way I can finish this today") == 1


class TestReadability:
    def test_is_deterministic(self):
        text = "The report is late again."
        assert metrics.flesch_reading_ease(text) == metrics.flesch_reading_ease(text)

    def test_plain_speech_scores_higher_than_corporate_prose(self):
        plain = metrics.flesch_reading_ease("no way I can finish this today")
        dense = metrics.flesch_reading_ease(
            "Following a comprehensive assessment of my existing commitments and "
            "deliverables, I have determined that completion within the requested "
            "timeframe is not achievable."
        )
        assert plain > dense
        assert plain > 80 and dense < 30

    def test_clamped_to_range(self):
        assert 0.0 <= metrics.flesch_reading_ease("Supercalifragilistic obfuscation.") <= 100.0
        assert metrics.flesch_reading_ease("") == 0.0


class TestBuzzwordDensity:
    def test_exact_density(self):
        # 8 words; "circle back" (2) + "leverage" (1) + "synergy" (1) = 4 flagged
        assert metrics.buzzword_density("We should circle back and leverage our synergy.") == 50.0

    def test_clean_text_scores_zero(self):
        assert metrics.buzzword_density("The report is late again.") == 0.0

    def test_multiword_phrases_are_not_double_counted(self):
        # "low hanging fruit" is one phrase (3 words) out of 4 total
        assert metrics.buzzword_density("the low hanging fruit") == 75.0

    def test_empty_text(self):
        assert metrics.buzzword_density("") == 0.0


class TestScoreText:
    def test_returns_both_metrics_only(self):
        out = metrics.score_text("We should circle back.")
        assert set(out) == {"readability", "buzzword_density"}
        # professionalism is deliberately NOT computed here — it stays an LLM call
