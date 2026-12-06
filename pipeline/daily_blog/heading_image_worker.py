#!/usr/bin/env python3
"""Installation-bound adapter for Hermes' internal Nous managed FAL queue API.

Run only through the installed Hermes launcher; the parent owns a 300-second
process-group deadline covering credential refresh, generation, and download.
No direct FAL route or shared image configuration is consulted or changed.
"""

# Standard Library
import io
import sys
import json
import uuid
import base64
import random
import time
import contextlib
import importlib
import urllib.parse
import urllib.request
import http.client

# PIP3 modules
import PIL.Image


IMAGE_MODEL = "fal-ai/nano-banana-pro"
MAX_IMAGE_BYTES = 8 * 1024 * 1024
MAX_DIMENSION = 4096


#============================================
def _https_url(url: object) -> str:
	"""Constrain provider downloads to HTTPS without forwarding gateway credentials."""
	if type(url) is not str:
		raise ValueError("invalid_download")
	parsed = urllib.parse.urlsplit(url)
	if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
		raise ValueError("invalid_download")
	return url


class _HttpsRedirect(urllib.request.HTTPRedirectHandler):
	"""Keep redirects inside the same HTTPS-only credential-free boundary."""

	#============================================
	def redirect_request(
		self, req: urllib.request.Request, fp: object, code: int,
		msg: str, headers: http.client.HTTPMessage, newurl: str,
	) -> urllib.request.Request | None:
		# Downloads are GET-only and carry no cookies, auth, or other forwarded headers.
		request = urllib.request.Request(_https_url(newurl), method="GET")
		return request


#============================================
def _managed_image(prompt: str) -> bytes:
	"""Pin Nano Banana while resolving the current profile's refreshed entitlement."""
	# These modules belong to the installed Hermes runtime, not project dependencies.
	gateway_module = importlib.import_module("tools.managed_tool_gateway")
	fal_common = importlib.import_module("tools.fal_common")
	image_tool = importlib.import_module("tools.image_generation_tool")
	gateway = gateway_module.resolve_managed_tool_gateway("fal-queue")
	if gateway is None:
		raise ValueError("managed_gateway_unavailable")
	fal = fal_common.import_fal_client()
	httpx = importlib.import_module("httpx")
	client = fal_common._ManagedFalSyncClient(
		fal, key=gateway.nous_user_token, queue_run_origin=gateway.gateway_origin,
	)
	payload = image_tool._build_fal_payload(IMAGE_MODEL, prompt, aspect_ratio="landscape")
	# One idempotency-keyed submission: ambiguous transport loss must not double bill.
	time.sleep(random.random())
	try:
		handle = client.submit(IMAGE_MODEL, payload, headers={"x-idempotency-key": str(uuid.uuid4())})
		result = handle.get()
	except (httpx.HTTPError, fal.client.FalClientHTTPError, KeyError, TypeError):
		raise ValueError("managed_generation_unavailable") from None
	if type(result) is not dict or type(result.get("images")) is not list or not result["images"]:
		raise ValueError("invalid_provider_result")
	image = result["images"][0]
	if type(image) is not dict:
		raise ValueError("invalid_provider_result")
	url = _https_url(image.get("url"))
	opener = urllib.request.build_opener(_HttpsRedirect())
	time.sleep(random.random())
	with opener.open(url, timeout=30) as response:
		contents = response.read(MAX_IMAGE_BYTES + 1)
	if not 0 < len(contents) <= MAX_IMAGE_BYTES:
		raise ValueError("invalid_raster")
	with PIL.Image.open(io.BytesIO(contents)) as raster:
		width, height = raster.size
		if (
			raster.format not in {"PNG", "JPEG"} or getattr(raster, "n_frames", 1) != 1
			or not 1 <= width <= MAX_DIMENSION or not 1 <= height <= MAX_DIMENSION
			or abs(width / height - 16 / 9) > 0.02
		):
			raise ValueError("invalid_raster")
		raster.load()
		output = io.BytesIO()
		# Strip metadata and normalize the raster to a deterministic file type.
		raster.convert("RGB").save(output, format="PNG")
	contents = output.getvalue()
	if len(contents) > MAX_IMAGE_BYTES:
		raise ValueError("invalid_raster")
	return contents


#============================================
def main() -> None:
	"""Expose only a compact byte protocol, never upstream URLs or diagnostics."""
	value = json.loads(sys.stdin.read(12000))
	if type(value) is not dict or set(value) != {"art_prompt"}:
		raise ValueError("invalid_request")
	prompt = value["art_prompt"]
	if type(prompt) is not str or not 1 <= len(prompt) <= 3000:
		raise ValueError("invalid_request")
	# Internal Hermes modules may print diagnostics; keep them outside the protocol.
	with contextlib.redirect_stdout(sys.stderr):
		try:
			contents = _managed_image(prompt)
		except (ValueError, OSError, ImportError, http.client.HTTPException, PIL.Image.DecompressionBombError):
			contents = None
	if contents is None:
		print(json.dumps({"error": "managed_generation_unavailable"}))
		return
	print(json.dumps({"png_base64": base64.b64encode(contents).decode("ascii")}))


if __name__ == "__main__":
	main()
