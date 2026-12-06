"""Exact selected-asset manifests for screenshots and sealed generated illustrations."""

# local repo modules
import daily_blog.artifacts
import daily_blog.illustration_contract
import daily_blog.io_utils
import daily_blog.schema


#============================================
def surface_assets(surface: dict) -> dict[str, dict]:
	"""Index sealed image paths without mixing illustration and evidence provenance."""
	images = {image["asset_path"]: image for image in surface["allowed_images"]}
	if surface["generated_illustration"] is not None:
		art = daily_blog.illustration_contract.GeneratedIllustration.from_dict(surface["generated_illustration"])
		images[art.asset_path] = art.to_dict()
	return images


#============================================
def selected_asset_paths(surface: dict, post: str) -> set[str]:
	"""Require final references to map to exactly the sealed image authority."""
	if surface["generated_illustration"] is not None:
		art = daily_blog.illustration_contract.GeneratedIllustration.from_dict(surface["generated_illustration"])
		art.verify_post(post)
	by_publish = {image["publish_path"]: path for path, image in surface_assets(surface).items()}
	paths = daily_blog.artifacts.referenced_image_paths(post)
	if not set(paths).issubset(by_publish):
		raise RuntimeError("Post references unsealed publication images.")
	return {by_publish[path] for path in paths}


#============================================
def asset_manifest(
	surface: dict, packet: daily_blog.schema.EvidencePacket, assets: dict[str, bytes],
) -> list[dict]:
	"""Verify raster metadata and bytes before attesting either kind of image."""
	images = surface_assets(surface)
	packet_items = {item.evidence_id: item for item in packet.items}
	if not set(assets).issubset(images):
		raise RuntimeError("Bundle assets must remain within publication surface authority.")
	manifest = []
	for path in sorted(assets):
		daily_blog.schema.validate_bundle_asset_path(path)
		contents = assets[path]
		if type(contents) is not bytes:
			raise RuntimeError("Bundle asset bytes are invalid.")
		image = images[path]
		entry = {
			"path": path, "sha256": daily_blog.io_utils.sha256_bytes(contents),
			"publish_path": image["publish_path"],
		}
		if "illustration_id" in image:
			art = daily_blog.illustration_contract.GeneratedIllustration.from_dict(image)
			art.verify_bytes(contents)
			entry.update({"kind": "generated_illustration", "illustration_id": art.illustration_id})
		else:
			item = packet_items[image["evidence_id"]]
			entry.update({"evidence_id": image["evidence_id"], "git_blob_hash": item.blob_hash})
		manifest.append(entry)
	return manifest
