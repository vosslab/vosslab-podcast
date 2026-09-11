"""Offline contract tests for the bounded Stage 6 attempt topology."""

# Standard Library
import hashlib

# PIP3 modules
import pytest

# local repo modules
import daily_blog.stage6_attempt_plan


#============================================
def make_policy() -> daily_blog.stage6_attempt_plan.Stage6AttemptPolicy:
	"""Build a small valid policy without coupling tests to live tuning."""
	return daily_blog.stage6_attempt_plan.Stage6AttemptPolicy(2, 2, 3, 1, 1)


#============================================
def generation_ids(
	plan: daily_blog.stage6_attempt_plan.Stage6AttemptPlan,
	rung: str,
	batch_index: int,
) -> tuple[str, ...]:
	"""Return only dispatchable generation identities through one boundary."""
	return tuple(
		item.semantic_identity for item in plan.terminal_prefix(rung, batch_index)
		if item.work_kind == "generation"
	)


#============================================
def candidate_set(
	rung: str, batch_index: int,
) -> daily_blog.stage6_attempt_plan.Stage6CandidateSetBinding:
	"""Build one safe canonical complete-set witness without raw artifacts."""
	identities = tuple(sorted(
		hashlib.sha256(f"{rung}:{batch_index}:{index}".encode("ascii")).hexdigest()
		for index in range(5)
	))
	return daily_blog.stage6_attempt_plan.Stage6CandidateSetBinding(
		rung, batch_index, identities,
	)


#============================================
def test_materialization_rejects_generation_outside_its_terminal_boundary() -> None:
	"""Generation materialization stays within its named terminal boundary."""
	plan = daily_blog.stage6_attempt_plan.build_stage6_attempt_plan(make_policy())
	later = next(item for item in plan.attempts if item.rung == "daily_outline_expansion")
	with pytest.raises(RuntimeError, match="noncanonical or post-terminal"):
		plan.materialize("primary", 0, (later.semantic_identity,))


#============================================
def test_candidate_set_binding_requires_canonical_distinct_digests() -> None:
	"""A review witness contains one complete canonical identity set."""
	with pytest.raises(RuntimeError, match="distinct canonical SHA-256"):
		daily_blog.stage6_attempt_plan.Stage6CandidateSetBinding(
			"primary", 0, ("1" * 64, "1" * 64),
		)
	with pytest.raises(RuntimeError, match="distinct canonical SHA-256"):
		daily_blog.stage6_attempt_plan.Stage6CandidateSetBinding(
			"primary", 0, ("unsafe", "2" * 64),
		)


#============================================
def test_materialization_rejects_duplicate_or_post_terminal_set_bindings() -> None:
	"""Only one complete-set witness belongs to each admitted review wave."""
	plan = daily_blog.stage6_attempt_plan.build_stage6_attempt_plan(make_policy())
	binding = candidate_set("primary", 0)
	with pytest.raises(RuntimeError, match="unique per review wave"):
		plan.materialize("primary", 0, (), (binding, binding))
	with pytest.raises(RuntimeError, match="noncanonical or post-terminal"):
		plan.materialize("primary", 0, (), (candidate_set("daily_outline_expansion", 0),))
