"""Typed generated artwork authority, deliberately separate from Git evidence."""

# Standard Library
import io
import re
import dataclasses

# PIP3 modules
import PIL.Image

# local repo modules
import daily_blog.io_utils
import daily_blog.prompt_registry.definitions
import daily_blog.publication_body


IMAGE_MODEL = "fal-ai/nano-banana-pro"
MAX_IMAGE_BYTES = 8 * 1024 * 1024
MAX_IMAGE_DIMENSION = 4096
SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")


class IllustrationUnavailable(RuntimeError):
	"""An optional external artwork attempt produced no usable raster."""


#============================================
def raster_dimensions(contents: bytes) -> tuple[int, int]:
	"""Decode and verify one bounded PNG/JPEG raster, not merely its file header."""
	if type(contents) is not bytes or not 0 < len(contents) <= MAX_IMAGE_BYTES:
		raise IllustrationUnavailable("invalid_raster")
	try:
		image = PIL.Image.open(io.BytesIO(contents))
	except (OSError, ValueError, PIL.Image.DecompressionBombError):
		raise IllustrationUnavailable("invalid_raster") from None
	with image:
		width, height = image.size
		if (
			image.format not in {"PNG", "JPEG"} or getattr(image, "n_frames", 1) != 1
			or not 1 <= width <= MAX_IMAGE_DIMENSION or not 1 <= height <= MAX_IMAGE_DIMENSION
			or abs(width / height - 16 / 9) > 0.02
		):
			raise IllustrationUnavailable("invalid_raster")
		try:
			image.load()
		except (OSError, ValueError):
			raise IllustrationUnavailable("invalid_raster") from None
	return width, height


@dataclasses.dataclass(frozen=True)
class GeneratedIllustration:
	"""One sealed, date-owned non-evidence attachment for a selected complete post."""

	report_date: str
	source_post_hash: str
	source_body_sha256: str
	prompt_identity: str
	art_prompt_hash: str
	model: str
	byte_sha256: str
	width: int
	height: int
	alt_text: str
	asset_path: str
	publish_path: str
	illustration_id: str

	#============================================
	def __post_init__(self) -> None:
		"""Require pinned identities and deterministic paths with safe plain alt text."""
		if type(self.report_date) is not str or re.fullmatch(r"\d{4}-\d{2}-\d{2}", self.report_date) is None:
			raise RuntimeError("Illustration date is invalid.")
		for value in (self.source_post_hash, self.source_body_sha256, self.prompt_identity, self.art_prompt_hash, self.byte_sha256):
			if type(value) is not str or SHA256_RE.fullmatch(value) is None:
				raise RuntimeError("Illustration identity is invalid.")
		if (
			self.model != IMAGE_MODEL
			or self.prompt_identity != daily_blog.prompt_registry.definitions.HEADING_IMAGE_PROMPT_SET.identity_sha256()
			or type(self.width) is not int or type(self.height) is not int
			or not 1 <= self.width <= MAX_IMAGE_DIMENSION
			or not 1 <= self.height <= MAX_IMAGE_DIMENSION
			or abs(self.width / self.height - 16 / 9) > 0.02
			or type(self.alt_text) is not str or not 1 <= len(self.alt_text) <= 240
			or not self.alt_text.startswith("AI-generated illustration: ")
			or re.search(r"[\[\]<>\\`\r\n\x00-\x1f]", self.alt_text) is not None
		):
			raise RuntimeError("Illustration metadata is invalid.")
		name = "heading_" + self.byte_sha256[:24] + ".png"
		if self.asset_path != "assets/" + name or self.publish_path != self.report_date + "/" + name:
			raise RuntimeError("Illustration paths are not machine-owned.")
		if self.illustration_id != daily_blog.io_utils.hash_value(self.identity_dict()):
			raise RuntimeError("Illustration metadata checksum is invalid.")

	#============================================
	def identity_dict(self) -> dict:
		"""Return the canonical attachment metadata without a self-referential digest."""
		value = dataclasses.asdict(self)
		value.pop("illustration_id")
		return value

	#============================================
	def to_dict(self) -> dict:
		"""Return compact portable metadata without prompts, URLs, or image bytes."""
		return dataclasses.asdict(self)

	#============================================
	@classmethod
	def from_dict(cls, value: object) -> "GeneratedIllustration":
		"""Restore only the current exact sealed metadata shape."""
		if type(value) is not dict or set(value) != {field.name for field in dataclasses.fields(cls)}:
			raise RuntimeError("Illustration metadata shape is invalid.")
		return cls(**value)

	#============================================
	def verify_bytes(self, contents: bytes) -> None:
		"""Bind the actual decoded raster to its sealed byte and dimension identities."""
		if daily_blog.io_utils.sha256_bytes(contents) != self.byte_sha256:
			raise RuntimeError("Illustration byte checksum is invalid.")
		try:
			dimensions = raster_dimensions(contents)
		except IllustrationUnavailable:
			raise RuntimeError("Illustration raster is invalid.") from None
		if dimensions != (self.width, self.height) or not contents.startswith(b"\x89PNG\r\n\x1a\n"):
			raise RuntimeError("Illustration raster metadata is invalid.")

	#============================================
	def verify_post(self, content: str) -> None:
		"""Reject art from another selected body even when raster and metadata are intact."""
		markup = f"![{self.alt_text}]({self.publish_path})"
		identity = daily_blog.publication_body.illustration_parent_hash(content, self.report_date, markup)
		if identity != self.source_body_sha256:
			raise RuntimeError("Illustration does not bind the selected post body.")


#============================================
def create_illustration(
	report_date: str, source_post_hash: str, art_prompt: str, alt_text: str, contents: bytes,
	*, source_content: str,
) -> GeneratedIllustration:
	"""Seal provider-independent metadata for the validated normalized PNG."""
	if not contents.startswith(b"\x89PNG\r\n\x1a\n"):
		raise IllustrationUnavailable("invalid_raster")
	width, height = raster_dimensions(contents)
	byte_hash = daily_blog.io_utils.sha256_bytes(contents)
	name = "heading_" + byte_hash[:24] + ".png"
	alt = re.sub(r"[\[\]<>\\`\x00-\x1f]", " ", alt_text)
	alt = "AI-generated illustration: " + " ".join(alt.split())[:200]
	value = {
		"report_date": report_date, "source_post_hash": source_post_hash,
		"source_body_sha256": daily_blog.publication_body.illustration_parent_hash(source_content, report_date),
		"prompt_identity": daily_blog.prompt_registry.definitions.HEADING_IMAGE_PROMPT_SET.identity_sha256(),
		"art_prompt_hash": daily_blog.io_utils.sha256_text(art_prompt), "model": IMAGE_MODEL,
		"byte_sha256": byte_hash, "width": width, "height": height, "alt_text": alt,
		"asset_path": "assets/" + name, "publish_path": report_date + "/" + name,
	}
	value["illustration_id"] = daily_blog.io_utils.hash_value(value)
	illustration = GeneratedIllustration.from_dict(value)
	illustration.verify_bytes(contents)
	return illustration
