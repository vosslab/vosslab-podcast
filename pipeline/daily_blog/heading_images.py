"""Optional fresh heading-art designer and bounded managed-image worker."""

# Standard Library
import os
import re
import time
import json
import signal
import base64
import binascii
import pathlib
import tempfile
import subprocess
import dataclasses
import collections.abc

# local repo modules
import daily_blog.agents
import daily_blog.artifacts
import daily_blog.editorial_stage_config
import daily_blog.illustration_contract
import daily_blog.io_utils
import daily_blog.locks
import daily_blog.prompt_registry.definitions
import daily_blog.prompt_registry.loader
import daily_blog.publication_admission
import daily_blog.publication_body


WORKER_TIMEOUT_SECONDS = 300
MAX_WORKER_OUTPUT = 12 * 1024 * 1024
MAX_DESIGN_POST_CHARS = 12000


#============================================
def _worker_command(worker: pathlib.Path, launcher: pathlib.Path) -> tuple[str, ...]:
	"""Retain the installation's dependency bootstrap while executing a file, not a module."""
	try:
		resolved = subprocess.run(
			(str(launcher), "--print-runtime-command", "--module", "runpy"),
			stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=15, check=False,
		)
	except (OSError, subprocess.TimeoutExpired):
		raise daily_blog.illustration_contract.IllustrationUnavailable("worker_start_failure") from None
	try:
		command = json.loads(resolved.stdout)
	except (json.JSONDecodeError, UnicodeDecodeError):
		raise daily_blog.illustration_contract.IllustrationUnavailable("worker_start_failure") from None
	entry = "runpy.run_module('runpy', run_name='__main__', alter_sys=True)"
	if (
		resolved.returncode != 0 or type(command) is not list or len(command) != 4
		or any(type(item) is not str for item in command)
		or command[1:3] != ["-I", "-c"] or not command[3].endswith(entry)
	):
		raise daily_blog.illustration_contract.IllustrationUnavailable("worker_start_failure")
	# Only replace the known entry call; keep the installed interpreter and PM bootstrap intact.
	command[3] = command[3][:-len(entry)] + "runpy.run_path(sys.argv[1], run_name='__main__')"
	return tuple(command) + (str(worker),)


#============================================
def managed_image_worker(art_prompt: str, working_directory: str) -> bytes:
	"""Execute the installation-bound adapter with a total generation/download deadline."""
	launcher = pathlib.Path.home() / ".local" / "bin" / "hermes"
	worker = pathlib.Path(__file__).resolve().with_name("heading_image_worker.py")
	deadline = time.monotonic() + WORKER_TIMEOUT_SECONDS
	command = _worker_command(worker, launcher)
	with tempfile.TemporaryFile() as output:
		try:
			process = subprocess.Popen(
				command, cwd=working_directory, stdin=subprocess.PIPE, stdout=output,
				stderr=subprocess.DEVNULL, start_new_session=True,
			)
		except OSError:
			raise daily_blog.illustration_contract.IllustrationUnavailable("worker_start_failure") from None
		try:
			process.communicate(
				json.dumps({"art_prompt": art_prompt}).encode(),
				timeout=max(0.01, deadline - time.monotonic()),
			)
		except subprocess.TimeoutExpired:
			# Kill and reap the entire owned group, including any SDK child processes.
			os.killpg(process.pid, signal.SIGKILL)
			process.communicate()
			raise daily_blog.illustration_contract.IllustrationUnavailable("worker_timeout") from None
		if process.returncode != 0:
			raise RuntimeError("Heading illustration worker failed unexpectedly.")
		output.seek(0)
		response = output.read(MAX_WORKER_OUTPUT + 1)
	if len(response) > MAX_WORKER_OUTPUT:
		raise daily_blog.illustration_contract.IllustrationUnavailable("invalid_worker_output")
	try:
		value = json.loads(response)
	except (json.JSONDecodeError, UnicodeDecodeError):
		raise daily_blog.illustration_contract.IllustrationUnavailable("invalid_worker_output") from None
	if value == {"error": "managed_generation_unavailable"}:
		raise daily_blog.illustration_contract.IllustrationUnavailable("managed_generation_unavailable")
	if type(value) is not dict or set(value) != {"png_base64"} or type(value["png_base64"]) is not str:
		raise daily_blog.illustration_contract.IllustrationUnavailable("invalid_worker_output")
	try:
		contents = base64.b64decode(value["png_base64"], validate=True)
	except (binascii.Error, ValueError):
		raise daily_blog.illustration_contract.IllustrationUnavailable("invalid_worker_output") from None
	daily_blog.illustration_contract.raster_dimensions(contents)
	return contents


#============================================
def _design(response: str) -> tuple[str, str] | None:
	"""Salvage a bounded art brief and plain alternative text from noisy model output."""
	decoder = json.JSONDecoder()
	response = response[:12000]
	for index, character in enumerate(response):
		if character != "{":
			continue
		try:
			value, _end = decoder.raw_decode(response, index)
		except json.JSONDecodeError:
			continue
		if type(value) is not dict:
			continue
		prompt, alt = value.get("art_prompt"), value.get("alt_text")
		if type(prompt) is str and prompt.strip() and type(alt) is str and alt.strip():
			return prompt.strip()[:3000], alt.strip()[:200]
	return None


@dataclasses.dataclass(frozen=True)
class HeadingImageResult:
	"""An optional derived post and final image authority, or its exact incumbent."""

	post: daily_blog.artifacts.CompletePost
	surface: daily_blog.publication_admission.PublicationSurface
	assets: dict[str, bytes]
	status: str


#============================================
def _attach(
	post: daily_blog.artifacts.CompletePost,
	surface: daily_blog.publication_admission.PublicationSurface,
	illustration: daily_blog.illustration_contract.GeneratedIllustration,
	contents: bytes,
) -> HeadingImageResult:
	"""Insert artwork after the title, keeping frozen evidence and its IDs unchanged."""
	if illustration.source_post_hash != post.content_hash or illustration.report_date != post.report_date:
		raise RuntimeError("Illustration does not bind the selected post.")
	illustration.verify_bytes(contents)
	image = f"\n![{illustration.alt_text}]({illustration.publish_path})\n"
	match = re.search(r"^# [^\n]+\n", post.content, re.MULTILINE)
	if match is None:
		# Stage 8 may repair an absent title; preserve the machine envelope here.
		end = post.content.find("\n---\n", 4) + 5
	else:
		end = match.end()
	content = post.content[:end] + image + post.content[end:]
	illustration.verify_post(content)
	derived = daily_blog.artifacts.CompletePost.create(
		post.report_date, surface.source_packets, post.repositories, content, post.evidence_ids,
		post.publication_id, post.output_path,
		daily_blog.artifacts.referenced_image_paths(content),
	)
	final_surface = dataclasses.replace(surface, generated_illustration=illustration)
	return HeadingImageResult(derived, final_surface, {illustration.asset_path: contents}, "succeeded")


#============================================
def generate_heading_image(
	post: daily_blog.artifacts.CompletePost,
	surface: daily_blog.publication_admission.PublicationSurface,
	runner: object, budget: daily_blog.agents.RouteBudget,
	route: daily_blog.editorial_stage_config.RoleRoute, working_directory: str,
	cache: daily_blog.locks.PhaseCache,
	image_worker: collections.abc.Callable[[str, str], bytes] | None = None,
) -> HeadingImageResult:
	"""Attempt optional art without letting ordinary designer/provider loss veto a post."""
	prompts = daily_blog.prompt_registry.loader.load_prompt_set(
		daily_blog.prompt_registry.definitions.HEADING_IMAGE_PROMPT_SET,
	)
	# Include the title explicitly even when it occurs late in the selected content.
	title = re.search(r"^# ([^\n]+)", post.content, re.MULTILINE)
	data = json.dumps({
		"title": title.group(1)[:500] if title is not None else "",
		"content": post.content[:MAX_DESIGN_POST_CHARS],
	}, ensure_ascii=True)
	prompt = prompts.render(daily_blog.prompt_registry.definitions.HEADING_IMAGE_RESOURCE, {"post": data})
	designer_route = dataclasses.replace(route, name="heading_image_designer")
	identity = daily_blog.io_utils.hash_value({
		"post": post.content_hash, "prompt": prompts.identity_dict(),
		"model": daily_blog.illustration_contract.IMAGE_MODEL,
		"body_identity_version": daily_blog.publication_body.ILLUSTRATION_BODY_VERSION,
		"route": dataclasses.asdict(designer_route),
	})
	cached = cache.load_json("heading_image", identity, "image.json")
	if cached is not None:
		if type(cached) is not dict or set(cached) != {"illustration", "png_base64"}:
			raise RuntimeError("Cached illustration shape is invalid.")
		illustration = daily_blog.illustration_contract.GeneratedIllustration.from_dict(cached["illustration"])
		try:
			contents = base64.b64decode(cached["png_base64"], validate=True)
		except (binascii.Error, ValueError, TypeError):
			raise RuntimeError("Cached illustration raster is invalid.") from None
		result = _attach(post, surface, illustration, contents)
		return dataclasses.replace(result, status="reused")
	request = daily_blog.agents.RouteRequest(
		"heading_image_" + identity[:24], "heading_image", designer_route, prompt, working_directory,
		role="heading_image_designer", retry_attempts=1, maximum_parallel_calls=1,
		input_hash=identity, cache_input_hash=identity,
		contract_version=daily_blog.prompt_registry.definitions.HEADING_IMAGE_PROMPT_SET.version,
	)
	response = daily_blog.agents.execute_requests([request], runner, 1, budget)[0]
	design = _design(response.text) if response.ok else None
	if design is None:
		return HeadingImageResult(post, surface, {}, "designer_unavailable")
	art_prompt, alt_text = design
	worker = managed_image_worker if image_worker is None else image_worker
	try:
		contents = worker(art_prompt, working_directory)
	except daily_blog.illustration_contract.IllustrationUnavailable:
		return HeadingImageResult(post, surface, {}, "generation_unavailable")
	try:
		illustration = daily_blog.illustration_contract.create_illustration(
			post.report_date, post.content_hash, art_prompt, alt_text, contents,
			source_content=post.content,
		)
	except daily_blog.illustration_contract.IllustrationUnavailable:
		return HeadingImageResult(post, surface, {}, "generation_unavailable")
	result = _attach(post, surface, illustration, contents)
	cache.store_json("heading_image", identity, "image.json", {
		"illustration": illustration.to_dict(), "png_base64": base64.b64encode(contents).decode("ascii"),
	})
	return result
