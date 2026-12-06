"""Canonical publication heading and packaging-insensitive artwork parent identity."""

# Standard Library
import re

# local repo modules
import daily_blog.io_utils



H1_RE = re.compile(r"^#\s+(?P<title>\S.*?)\s*$", re.MULTILINE)
FRONT_MATTER_RE = re.compile(r"\A---\n.*?\n---\n", re.DOTALL)
ILLUSTRATION_BODY_VERSION = "heading-and-excerpt.v2"


#============================================
def normalize_excerpt(body: str) -> tuple[str, bool]:
	"""Supply publisher excerpt packaging without asking a model to reauthor prose."""
	if "<!-- more -->" in body:
		return body, False
	# Split before the first real section, not a heading inside a code example.
	position = 0
	fence = ""
	for line in body.splitlines(keepends=True):
		marker = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
		if fence:
			if re.fullmatch(r" {0,3}" + re.escape(fence[0])
				+ "{" + str(len(fence)) + r",}[ 	]*\n?", line):
				fence = ""
		elif marker is not None:
			fence = marker.group(1)
		elif re.match(r"^#{2,6}[ 	]+\S", line):
			break
		position += len(line)
	separator = "" if body[:position].endswith("\n\n") else "\n\n"
	normalized = body[:position] + separator + "<!-- more -->\n\n" + body[position:]
	return normalized, True


#============================================
def normalize_heading(body: str, report_date: str) -> tuple[str, str, bool]:
	"""Keep one H1 while repairing only publisher-owned heading packaging."""
	matches = tuple(H1_RE.finditer(body))
	if len(matches) == 1:
		return body, matches[0].group("title"), False
	if not matches:
		title = "Work on " + report_date
		return "# " + title + "\n\n" + body.lstrip(), title, True
	first = True

	def normalize(match: re.Match[str]) -> str:
		nonlocal first
		if first:
			first = False
			return match.group(0)
		return "## " + match.group("title")

	return H1_RE.sub(normalize, body), matches[0].group("title"), True


#============================================
def illustration_parent_hash(content: str, report_date: str, markup: str = "") -> str:
	"""Bind source prose through metadata repair and one exact generated-image insertion."""
	body = FRONT_MATTER_RE.sub("", content, count=1)
	if markup:
		insertion = "\n" + markup + "\n"
		if body.count(insertion) != 1:
			raise RuntimeError("Generated illustration must appear exactly once.")
		body = body.replace(insertion, "", 1)
	body, _title, _changed = normalize_heading(body, report_date)
	body, _changed = normalize_excerpt(body)
	identity = daily_blog.io_utils.sha256_text(body.strip())
	return identity
