"""Offline checks for resilient one-word publication URL selection."""

# local repo modules
import daily_blog.publication_url


#============================================
def test_extract_url_word_uses_the_last_wrapper_and_normalizes_case() -> None:
	"""Noisy model prose still yields the final usable local-wrapper XML tag."""
	word = daily_blog.publication_url.extract_url_word(
		"First <single_word>old</single_word> then <single_word>Signal</single_word>",
	)

	assert word == "signal"


#============================================
def test_extract_url_word_salvages_an_unclosed_final_tag() -> None:
	"""The established XML grabber convention accepts the final unfinished wrapper."""
	word = daily_blog.publication_url.extract_url_word("Ready: <single_word>proof")

	assert word == "proof"


#============================================
def test_extract_url_word_rejects_nonword_path_text() -> None:
	"""Only a normalized lowercase alphabetic segment reaches the publication route."""
	word = daily_blog.publication_url.extract_url_word("<single_word>two words</single_word>")

	assert word is None
