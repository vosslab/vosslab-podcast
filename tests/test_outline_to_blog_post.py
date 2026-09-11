import os
import sys

import file_utils as git_file_utils


REPO_ROOT = git_file_utils.get_repo_root()
PIPELINE_DIR = os.path.join(REPO_ROOT, "pipeline")
if PIPELINE_DIR not in sys.path:
	sys.path.insert(0, PIPELINE_DIR)

import outline_to_blog_post


#============================================
def sample_outline() -> dict:
	"""
	Create compact outline payload for blog generation tests.
	"""
	return {
		"user": "vosslab",
		"window_start": "2026-02-15",
		"window_end": "2026-02-22",
		"totals": {
			"repos": 1,
			"commit_records": 8,
			"issue_records": 2,
			"pull_request_records": 3,
		},
		"repo_activity": [
			{
				"repo_full_name": "vosslab/alpha_repo",
				"description": "alpha updates",
				"language": "Python",
				"commit_count": 8,
				"issue_count": 2,
				"pull_request_count": 3,
				"latest_event_time": "2026-02-21T12:00:00+00:00",
				"commit_messages": ["c1", "c2"],
				"issue_titles": ["i1"],
				"pull_request_titles": ["p1"],
			},
		],
		"notable_commit_messages": ["c1", "c2"],
		"llm_global_outline": "global text",
	}


def test_blog_quality_issue_flags_error_payload() -> None:
	"""
	Quality check should flag model error payload text.
	"""
	issue = outline_to_blog_post.blog_quality_issue(
		'{"error_code":-6,"error":"GenerationError"}',
	)
	assert "error" in issue


#============================================
def test_blog_quality_issue_allows_short_markdown() -> None:
	"""
	Word count should be a target, not a hard validity requirement.
	"""
	issue = outline_to_blog_post.blog_quality_issue("# Title\n\nTiny update.")
	assert issue == ""


#============================================
def test_normalize_markdown_blog_promotes_h2_to_h1() -> None:
	"""
	Salvage should promote leading H2 to H1.
	"""
	text = outline_to_blog_post.normalize_markdown_blog("## Update\n\nBody")
	assert text.startswith("# Update")


#============================================
def test_normalize_markdown_blog_injects_default_h1() -> None:
	"""
	Salvage should inject a default H1 when none exists.
	"""
	text = outline_to_blog_post.normalize_markdown_blog("Plain opening line.\n\nMore text.")
	assert text.startswith("# Daily Engineering Update")


#============================================
def test_date_stamp_output_path_adds_local_date() -> None:
	"""
	Output filename should gain a local-date suffix when missing.
	"""
	path = outline_to_blog_post.date_stamp_output_path("output-pipeline/blog_post.md", "2026-02-22")
	assert path.endswith("output-pipeline/blog_post_2026-02-22.md")


#============================================
def test_date_stamp_output_path_keeps_existing_date() -> None:
	"""
	Output filename should not duplicate an existing date stamp.
	"""
	path = outline_to_blog_post.date_stamp_output_path(
		"output-pipeline/blog_post_2026-02-22.md",
		"2026-02-22",
	)
	assert path.endswith("output-pipeline/blog_post_2026-02-22.md")


#============================================
def test_build_repo_blog_markdown_prompt_includes_outline() -> None:
	"""
	Prompt context should include repo_outline and global_outline_summary.
	"""
	outline = sample_outline()
	outline["llm_global_outline"] = "This is the global outline summary text."
	repo_bucket = outline["repo_activity"][0]
	repo_bucket["llm_repo_outline"] = "Alpha repo had major refactoring work."
	prompt = outline_to_blog_post.build_repo_blog_markdown_prompt(
		outline, repo_bucket, 1, 1, 200,
	)
	assert "Alpha repo had major refactoring work" in prompt
	assert "global outline summary text" in prompt
	assert "repo_outline" in prompt
