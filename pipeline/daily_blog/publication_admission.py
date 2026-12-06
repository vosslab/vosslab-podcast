"""One survivor-scoped evidence surface for final-post editorial admission."""

# Standard Library
import dataclasses

# local repo modules
import daily_blog.artifacts
import daily_blog.illustration_contract
import daily_blog.projection
import daily_blog.schema
import daily_blog.stage6_context


#============================================
@dataclasses.dataclass(frozen=True)
class PublicationSurface:
	"""Exact editorial survivors and the material allowed into publication."""

	source_packets: tuple[daily_blog.schema.EvidencePacket, ...]
	evidence_context: daily_blog.schema.BoundedEvidenceContext
	stage6_prompt_context: daily_blog.stage6_context.Stage6PromptContext
	coverage_repositories: tuple[str, ...]
	source_artifacts: tuple[daily_blog.artifacts.EditorialArtifact, ...]
	daily_outline: daily_blog.artifacts.DailyOutline = dataclasses.field(init=False)
	generated_illustration: daily_blog.illustration_contract.GeneratedIllustration | None = None
	repo_stories: tuple[daily_blog.artifacts.RepoStory, ...] = dataclasses.field(init=False)
	narrative_repo_stories: tuple[daily_blog.artifacts.RepoStory, ...] = dataclasses.field(init=False)
	narrative_repositories: tuple[str, ...] = dataclasses.field(init=False)
	packet: daily_blog.schema.EvidencePacket = dataclasses.field(init=False)
	projection: daily_blog.schema.EditorialProjection = dataclasses.field(init=False)
	allowed_evidence_ids: tuple[str, ...] = dataclasses.field(init=False)
	allowed_images: tuple[daily_blog.stage6_context.PublicationImage, ...] = dataclasses.field(
		init=False,
	)

	#============================================
	@property
	def allowed_image_paths(self) -> tuple[str, ...]:
		"""Return the post-body paths derived from typed image authority."""
		paths = [image.publish_path for image in self.allowed_images]
		if self.generated_illustration is not None:
			paths.append(self.generated_illustration.publish_path)
		return tuple(sorted(paths))

	#============================================
	def __post_init__(self) -> None:
		"""Reject direct construction that separates provenance from publication evidence."""
		if (
			type(self.source_packets) is not tuple
			or not self.source_packets
			or any(type(item) is not daily_blog.schema.EvidencePacket for item in self.source_packets)
		):
			raise RuntimeError("Publication surface must bind one exact survivor evidence union.")
		source_packet_ids = tuple(item.packet_id for item in self.source_packets)
		if (
			source_packet_ids != tuple(sorted(source_packet_ids))
			or len(set(source_packet_ids)) != len(source_packet_ids)
			or type(self.evidence_context) is not daily_blog.schema.BoundedEvidenceContext
			or type(self.stage6_prompt_context) is not daily_blog.stage6_context.Stage6PromptContext
			or type(self.coverage_repositories) is not tuple
			or not self.coverage_repositories
			or self.coverage_repositories != tuple(sorted(set(self.coverage_repositories)))
			or type(self.source_artifacts) is not tuple
			or not self.source_artifacts
			or any(type(item) not in {
				daily_blog.artifacts.DailyOutline, daily_blog.artifacts.RepoStory,
			} for item in self.source_artifacts)
		):
			raise RuntimeError("Publication surface must bind one exact survivor evidence union.")
		artifact_ids = tuple(item.artifact_id for item in self.source_artifacts)
		if artifact_ids != tuple(sorted(artifact_ids)) or len(set(artifact_ids)) != len(artifact_ids):
			raise RuntimeError("Publication surface source artifacts must be canonical and unique.")
		packet = _aggregate_packet(self.source_packets)
		packet_repositories = {item.repository for item in packet.activity} or {
			item.repository for item in packet.items
		}
		if packet_repositories != set(self.coverage_repositories):
			raise RuntimeError("Publication surface packets do not exactly cover the survivor scope.")
		# ASVS 2.2.3: validate the bounded model view and its packet union as one
		# combined authority before either editorial generation or admission uses it.
		outline = tuple(
			item for item in self.source_artifacts
			if type(item) is daily_blog.artifacts.DailyOutline
		)
		stories = tuple(
			item for item in self.source_artifacts
			if type(item) is daily_blog.artifacts.RepoStory
		)
		if len(outline) != 1 or not stories:
			raise RuntimeError("Publication surface requires one outline and survivor stories.")
		narrative_stories = tuple(
			item for item in stories if item.repositories[0] in outline[0].repositories
		)
		narrative_packet_ids = set(outline[0].packet_ids)
		narrative_packets = tuple(
			item for item in self.source_packets if item.packet_id in narrative_packet_ids
		)
		if (
			outline[0].packet_ids != tuple(item.packet_id for item in narrative_packets)
			or tuple(sorted({repository for item in narrative_stories for repository in item.repositories}))
			!= outline[0].repositories
			or tuple(sorted({repository for item in stories for repository in item.repositories}))
			!= self.coverage_repositories
		):
			raise RuntimeError("Publication surface artifacts do not match its survivor scope.")
		if not daily_blog.artifacts.evaluate_eligibility(
			outline[0], narrative_packets, allowed_repositories=outline[0].repositories,
		).eligible or any(not daily_blog.artifacts.evaluate_eligibility(
			item, self.source_packets, allowed_repositories=self.coverage_repositories,
		).eligible for item in stories):
			raise RuntimeError("Publication surface source artifacts are not mechanically grounded.")
		daily_blog.projection.validate_bounded_evidence_context(narrative_packets, self.evidence_context)
		context_repositories = tuple(sorted(card.repository for card in self.evidence_context.repositories))
		if not set(context_repositories).issubset(outline[0].repositories):
			raise RuntimeError("Publication surface context exceeds its narrative scope.")
		if self.stage6_prompt_context.evidence_context != self.evidence_context:
			raise RuntimeError("Publication surface prompt and admission evidence disagree.")
		self.stage6_prompt_context.validate_against(
			outline[0], tuple(sorted(narrative_stories, key=lambda item: item.artifact_id)),
			narrative_packets, tuple(sorted(stories, key=lambda item: item.artifact_id)),
			self.source_packets,
		)
		allowed_images = _resolve_artifact_images(packet, outline[0], narrative_stories)
		if self.stage6_prompt_context.allowed_images != allowed_images:
			raise RuntimeError("Publication surface prompt image authority disagrees.")
		allowed_ids = {
			excerpt.evidence_id for excerpt in self.evidence_context.excerpts
		} | {image.evidence_id for image in allowed_images}
		packet_ids = {item.evidence_id for item in packet.items}
		if not allowed_ids or not allowed_ids.issubset(packet_ids):
			raise RuntimeError("Publication surface exposes evidence outside its survivor packets.")
		projection = daily_blog.schema.EditorialProjection.create(
			packet.packet_id, self.evidence_context.report_date, self.evidence_context.timezone,
			dict(self.evidence_context.projection_limits),
			list(self.evidence_context.repositories), list(self.evidence_context.excerpts),
		)
		# The full packet and source-artifact lineage preserve all provenance. The
		# projection remains the bounded prose-evidence view, while the typed image
		# catalog independently exposes every screenshot the final author or optional
		# decorator may choose.  Only the final post's references select image bytes.
		projection.render_context()
		projection_ids = {item.evidence_id for item in projection.excerpts}
		image_ids = {image.evidence_id for image in allowed_images}
		if projection_ids | image_ids != allowed_ids:
			raise RuntimeError("Publication surface evidence channels do not cover their allowed evidence.")
		# ASVS 2.2.3: later editorial stages read the cross-validated artifacts
		# from this authority instead of accepting a parallel outline/story copy.
		object.__setattr__(self, "daily_outline", outline[0])
		object.__setattr__(self, "narrative_repositories", outline[0].repositories)
		object.__setattr__(self, "repo_stories", tuple(sorted(
			stories, key=lambda item: item.repositories[0],
		)))
		object.__setattr__(self, "narrative_repo_stories", tuple(sorted(
			narrative_stories, key=lambda item: item.repositories[0],
		)))
		object.__setattr__(self, "packet", packet)
		object.__setattr__(self, "projection", projection)
		object.__setattr__(self, "allowed_evidence_ids", tuple(sorted(allowed_ids)))
		object.__setattr__(self, "allowed_images", allowed_images)
		if self.generated_illustration is not None:
			art = self.generated_illustration
			if type(art) is not daily_blog.illustration_contract.GeneratedIllustration:
				raise RuntimeError("Publication illustration requires sealed typed metadata.")
			art.__post_init__()
			if art.report_date != packet.report_date or any(
				art.publish_path == image.publish_path or art.asset_path == image.asset_path
				for image in allowed_images
			):
				raise RuntimeError("Publication illustration conflicts with screenshot authority.")

#============================================
def build_surface(
	packets: tuple[daily_blog.schema.EvidencePacket, ...],
	coverage_repositories: tuple[str, ...],
	projection_limits: dict[str, int],
	source_artifacts: tuple[daily_blog.artifacts.EditorialArtifact, ...],
) -> PublicationSurface:
	"""Bind one model-visible survivor context to its exact admission authority."""
	if type(packets) is not tuple or not packets or any(
		type(item) is not daily_blog.schema.EvidencePacket for item in packets
	):
		raise RuntimeError("Publication surface requires exact survivor evidence packets.")
	if (
		type(coverage_repositories) is not tuple
		or not coverage_repositories
		or coverage_repositories != tuple(sorted(set(coverage_repositories)))
	):
		raise RuntimeError("Publication surface requires a canonical survivor repository scope.")
	source_packets = tuple(sorted(packets, key=lambda item: item.packet_id))
	if type(source_artifacts) is not tuple:
		raise RuntimeError("Publication surface requires exact source artifacts.")
	ordered_artifacts = tuple(sorted(source_artifacts, key=lambda item: item.artifact_id))
	outlines = tuple(
		item for item in ordered_artifacts if type(item) is daily_blog.artifacts.DailyOutline
	)
	stories = tuple(
		item for item in ordered_artifacts if type(item) is daily_blog.artifacts.RepoStory
	)
	if len(outlines) != 1 or not stories:
		raise RuntimeError("Publication surface requires one outline and survivor stories.")
	narrative_packet_ids = set(outlines[0].packet_ids)
	narrative_packets = tuple(
		item for item in source_packets if item.packet_id in narrative_packet_ids
	)
	narrative_stories = tuple(
		item for item in stories if item.repositories[0] in outlines[0].repositories
	)
	allowed_images = _resolve_artifact_images(
		_aggregate_packet(source_packets), outlines[0], narrative_stories,
	)
	stage6_prompt_context = daily_blog.stage6_context.build_stage6_prompt_context(
		outlines[0], narrative_stories, narrative_packets, stories, source_packets,
		allowed_images, coverage_repositories, projection_limits,
	)
	return PublicationSurface(
		source_packets, stage6_prompt_context.evidence_context, stage6_prompt_context,
		coverage_repositories, ordered_artifacts,
	)


#============================================
def _aggregate_packet(
	packets: tuple[daily_blog.schema.EvidencePacket, ...],
) -> daily_blog.schema.EvidencePacket:
	"""Recompute the only aggregate packet permitted for exact survivor packets."""
	if type(packets) is not tuple or not packets or any(
		type(item) is not daily_blog.schema.EvidencePacket for item in packets
	):
		raise RuntimeError("Publication surface requires exact survivor evidence packets.")
	first = packets[0]
	if any(
		item.report_date != first.report_date or item.timezone != first.timezone
		or not item.complete or item.collection_limits != first.collection_limits
		for item in packets
	):
		raise RuntimeError("Publication surface survivor packets disagree on trusted collection facts.")
	if any(
		({activity.repository for activity in packet.activity} and {
			activity.repository for activity in packet.activity
		} != {item.repository for item in packet.items})
		or len({item.repository for item in packet.items}) != 1
		for packet in packets
	):
		raise RuntimeError("Publication surface requires one repository per survivor packet.")
	return daily_blog.schema.EvidencePacket.create(
		first.report_date, first.timezone, True, first.collection_limits.to_dict(),
		[mirror.to_dict() for item in packets for mirror in item.mirrors],
		[activity for item in packets for activity in item.activity],
		[evidence for item in packets for evidence in item.items],
	)


#============================================
def _packet_screenshot_images(
	packet: daily_blog.schema.EvidencePacket,
) -> tuple[daily_blog.stage6_context.PublicationImage, ...]:
	"""Return a packet's one-to-one screenshot identity triples.

	ASVS 2.2.3: reject ambiguous evidence-to-file mappings before a model can
	observe the surface, so writer, bundle, and publisher all inherit one mapping.
	"""
	images = []
	seen_evidence_ids: set[str] = set()
	seen_assets: set[str] = set()
	seen_publish_paths: set[str] = set()
	for item in packet.items:
		if item.kind != "screenshot":
			continue
		image = daily_blog.stage6_context.PublicationImage(
			item.evidence_id, _image_description(item), item.asset_path, item.publish_path,
		)
		if (
			image.evidence_id in seen_evidence_ids
			or image.asset_path in seen_assets
			or image.publish_path in seen_publish_paths
		):
			raise RuntimeError("Publication surface screenshot paths must be one-to-one.")
		seen_evidence_ids.add(image.evidence_id)
		seen_assets.add(image.asset_path)
		seen_publish_paths.add(image.publish_path)
		images.append(image)
	return tuple(sorted(images, key=lambda image: (
		image.evidence_id, image.asset_path, image.publish_path,
	)))


#============================================
def _image_description(item: daily_blog.schema.EvidenceItem) -> str:
	"""Return a compact stable screenshot description for the Stage 6 frame."""
	# Screenshot evidence text commonly contains its checkout-relative source path.
	# Retain only the filename-derived label, never its directory or asset location.
	filename = item.path.rsplit("/", 1)[-1]
	stem = filename.rsplit(".", 1)[0].replace("_", " ").replace("-", " ")
	label = " ".join(stem.split()) or "image"
	return "Screenshot: " + label + " (" + item.repository + ")."


#============================================
def _resolve_artifact_images(
	packet: daily_blog.schema.EvidencePacket,
	outline: daily_blog.artifacts.DailyOutline,
	narrative_stories: tuple[daily_blog.artifacts.RepoStory, ...],
) -> tuple[daily_blog.stage6_context.PublicationImage, ...]:
	"""Expose survivor screenshots while validating artifact-provided paths."""
	all_images = _packet_screenshot_images(packet)
	by_publish_path = {item.publish_path: item for item in all_images}
	artifacts = (outline,) + narrative_stories
	embedded_paths = {
		path for artifact in artifacts for path in artifact.image_paths
	}
	if not embedded_paths.issubset(by_publish_path):
		raise RuntimeError("Publication surface exposes an unapproved survivor image.")
	return all_images


#============================================
def survivor_assets(
	surface: PublicationSurface,
	assets: dict[str, bytes],
	post: daily_blog.artifacts.CompletePost | None = None,
) -> dict[str, bytes]:
	"""Return only screenshot bytes actually referenced by the final Markdown."""
	if (
		type(surface) is not PublicationSurface or type(assets) is not dict
		or (post is not None and type(post) is not daily_blog.artifacts.CompletePost)
	):
		raise RuntimeError("Publication surface assets require exact typed inputs.")
	by_publish_path = {image.publish_path: image.asset_path for image in surface.allowed_images}
	if surface.generated_illustration is not None:
		art = surface.generated_illustration
		by_publish_path[art.publish_path] = art.asset_path
	selected_paths = surface.allowed_image_paths if post is None else post.image_paths
	if not set(selected_paths).issubset(by_publish_path):
		raise RuntimeError("Final post references an image outside its publication surface.")
	required = {by_publish_path[path] for path in selected_paths}
	if any(path not in assets or type(assets[path]) is not bytes for path in required):
		raise RuntimeError("Publication surface is missing a survivor screenshot asset.")
	if surface.generated_illustration is not None:
		art = surface.generated_illustration
		if art.asset_path in required:
			art.verify_bytes(assets[art.asset_path])
	return {path: assets[path] for path in sorted(required)}


#============================================
def complete_post_eligibility(
	post: daily_blog.artifacts.CompletePost,
	surface: PublicationSurface,
	output_root: str,
	*,
	recovery: bool = False,
) -> daily_blog.artifacts.EligibilityResult:
	"""Admit mechanically safe, evidence-grounded complete posts."""
	return complete_post_mechanical_eligibility(
		post, surface, output_root, recovery=recovery,
	)


#============================================
def complete_post_mechanical_eligibility(
	post: daily_blog.artifacts.CompletePost,
	surface: PublicationSurface,
	output_root: str,
	*,
	recovery: bool = False,
) -> daily_blog.artifacts.EligibilityResult:
	"""Verify provenance and output ownership without applying authored-body taste."""
	if type(surface) is not PublicationSurface:
		raise RuntimeError("Complete-post admission requires the frozen publication surface.")
	allowed_repositories = (
		surface.coverage_repositories if recovery else surface.narrative_repositories
	)
	base = daily_blog.artifacts.evaluate_eligibility(
		post, surface.source_packets, (output_root,), allowed_repositories,
		approved_illustration_paths=(() if surface.generated_illustration is None else (
			surface.generated_illustration.publish_path,
		)),
	)
	reasons = set(base.reasons)
	if surface.generated_illustration is not None:
		surface.generated_illustration.verify_post(post.content)
	used_ids = set(daily_blog.artifacts.evidence_references(post.content)) | set(post.evidence_ids)
	allowed_evidence_ids = (
		{item.evidence_id for item in surface.packet.items}
		if recovery else set(surface.allowed_evidence_ids)
	)
	if not used_ids.issubset(allowed_evidence_ids):
		reasons.add("unknown_evidence_reference")
	used_images = set(daily_blog.artifacts.referenced_image_paths(post.content)) | set(post.image_paths)
	if not used_images.issubset(surface.allowed_image_paths):
		reasons.update({"unapproved_image_path", "unapproved_screenshot_path"})
	if "evidence_outside_repository_scope" in reasons:
		reasons.add("repository_scope_mismatch")
	return daily_blog.artifacts.EligibilityResult(not reasons, tuple(sorted(reasons)))
