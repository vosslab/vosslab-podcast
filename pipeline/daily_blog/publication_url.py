"""Select one short, validated URL word for a dated publication."""

# Standard Library
import dataclasses
import json
import re

# local repo modules
import daily_blog.agents
import daily_blog.artifacts
import daily_blog.editorial_stage_config
import daily_blog.io_utils
import daily_blog.prompt_registry.definitions
import daily_blog.prompt_registry.loader


DEFAULT_URL_WORD = "work"
URL_WORD_RE = re.compile(r"[a-z]+\Z")
XML_TAG_NAME = "single_word"
MAX_WORD_GETTER_ATTEMPTS = 2


@dataclasses.dataclass(frozen=True)
class PublicationUrlWord:
	"""Record the bounded semantic choice behind one publication URL segment."""

	word: str
	attempts: int
	source: str

	#============================================
	def __post_init__(self) -> None:
		"""Keep the route word and its bounded selection facts valid."""
		if (
			type(self.word) is not str or URL_WORD_RE.fullmatch(self.word) is None
			or type(self.attempts) is not int or not 0 <= self.attempts <= MAX_WORD_GETTER_ATTEMPTS
			or self.source not in {"model", "fallback"}
		):
			raise RuntimeError("Publication URL word is invalid.")

	#============================================
	def to_dict(self) -> dict[str, object]:
		"""Return durable, bounded selection facts without model response text."""
		return {"attempts": self.attempts, "source": self.source, "word": self.word}


#============================================
def extract_url_word(response: object) -> str | None:
	"""Recover the last XML word tag using the local-wrapper extraction convention."""
	if type(response) is not str or not response:
		return None
	lower = response.lower()
	open_token = "<" + XML_TAG_NAME
	close_token = "</" + XML_TAG_NAME
	start = lower.rfind(open_token)
	if start < 0:
		return None
	opening_end = response.find(">", start)
	if opening_end < 0:
		return None
	closing_start = lower.find(close_token, opening_end + 1)
	value = response[opening_end + 1:] if closing_start < 0 else response[opening_end + 1:closing_start]
	word = value.strip().lower()
	# ASVS 1.2.2 and 2.2.1: only one normalized ASCII word may enter a URL path.
	if URL_WORD_RE.fullmatch(word) is None:
		return None
	return word


#============================================
def select_url_word(
	post: daily_blog.artifacts.CompletePost,
	runner: object,
	budget: daily_blog.agents.RouteBudget,
	route: daily_blog.editorial_stage_config.RoleRoute,
	working_directory: str,
	*, retry_attempts: int, maximum_parallel_calls: int,
) -> PublicationUrlWord:
	"""Request one semantic word twice at most, then retain a safe dated route."""
	if (
		type(post) is not daily_blog.artifacts.CompletePost
		or type(budget) is not daily_blog.agents.RouteBudget
		or type(route) is not daily_blog.editorial_stage_config.RoleRoute
		or type(working_directory) is not str or not working_directory
		or type(retry_attempts) is not int or retry_attempts < 0
		or type(maximum_parallel_calls) is not int or maximum_parallel_calls < 1
	):
		raise RuntimeError("Publication URL word selection inputs are invalid.")
	prompts = daily_blog.prompt_registry.loader.load_prompt_set(
		daily_blog.prompt_registry.definitions.PUBLICATION_URL_PROMPT_SET,
	)
	post_data = json.dumps(
		{"encoding": "utf-8-json-string", "literal_content": post.content},
		ensure_ascii=True, separators=(",", ":"),
	).replace("<", "\\u003c").replace(">", "\\u003e")
	prompt = prompts.render(
		daily_blog.prompt_registry.definitions.PUBLICATION_URL_RESOURCE,
		{"post": post_data},
	)
	identity = daily_blog.io_utils.hash_value({
		"post": post.content_hash, "prompt": prompts.identity_dict(),
	})
	for attempt in range(1, MAX_WORD_GETTER_ATTEMPTS + 1):
		request = daily_blog.agents.RouteRequest(
			"publication_url_word_" + identity[:20] + "_" + str(attempt),
			"publication_url_word", route, prompt, working_directory,
			role="publication_url_word", retry_attempts=retry_attempts,
			maximum_parallel_calls=maximum_parallel_calls,
			input_hash=identity + ":" + str(attempt),
			contract_version=daily_blog.prompt_registry.definitions.PUBLICATION_URL_PROMPT_SET.version,
			cache_input_hash=identity + ":" + str(attempt),
		)
		result = daily_blog.agents.execute_requests(
			[request], runner, maximum_parallel_calls, budget,
		)[0]
		word = extract_url_word(result.text) if result.ok else None
		if word is not None:
			return PublicationUrlWord(word, attempt, "model")
	return PublicationUrlWord(DEFAULT_URL_WORD, MAX_WORD_GETTER_ATTEMPTS, "fallback")
