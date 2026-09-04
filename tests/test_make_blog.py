"""Root daily-blog command contract tests."""

# Standard Library
import argparse
import types

# PIP3 modules
import pytest

# local repo modules
import make_blog
import automation.publish_daily_blog


#============================================
@pytest.mark.parametrize(
	("value", "expected"),
	(
		("2026-08-21", "2026-08-21"),
		("2026-21-08", "2026-08-21"),
		("2026-08-09", "2026-08-09"),
	),
)
def test_normalize_report_date_accepts_canonical_and_requested_forms(
	value: str,
	expected: str,
) -> None:
	"""The public date boundary preserves ISO and normalizes the requested day-month form."""
	assert make_blog.normalize_report_date(value) == expected


#============================================
@pytest.mark.parametrize(
	"value",
	(
		"2026-21-99",
		"2026-02-29",
		"2026/08/21",
		"21-08-2026",
		"2026-8-21",
	),
)
def test_normalize_report_date_rejects_invalid_inputs(value: str) -> None:
	"""Malformed and impossible dates stop before configuration or publication work."""
	with pytest.raises(argparse.ArgumentTypeError):
		make_blog.normalize_report_date(value)


#============================================
def test_parse_args_requires_one_date_selector() -> None:
	"""The public command requires one unambiguous date selector."""
	with pytest.raises(SystemExit):
		make_blog.parse_args([])


#============================================
def test_parse_args_normalizes_an_explicit_date() -> None:
	"""An explicit date accepts the documented unambiguous form and replacement flag."""
	assert make_blog.parse_args(["-d", "2026-27-08"]).report_date == "2026-08-27"
	assert make_blog.parse_args(["-y", "-d", "2026-27-08"]).yes is True


def test_selected_report_date_uses_configured_timezone_for_yesterday(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	"""Yesterday is owned by the configured report timezone, not the host shell timezone."""
	args = argparse.Namespace(yesterday=True, report_date=None)
	def yesterday(timezone_name: str) -> str:
		if timezone_name != "America/Chicago":
			raise AssertionError("configured report timezone was not used")
		return "2026-08-27"

	monkeypatch.setattr(make_blog, "yesterday_for_timezone", yesterday)

	assert make_blog.selected_report_date(args, "America/Chicago") == "2026-08-27"
def test_yesterday_publishes_without_terminal_input(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	"""Yesterday uses the configured timezone without terminal input."""
	config = types.SimpleNamespace(report_timezone="America/Chicago")
	observed: list[dict[str, object]] = []
	monkeypatch.setattr(make_blog.daily_blog.config, "load_config", lambda *_args, **_kwargs: config)
	monkeypatch.setattr(
		make_blog.automation.publish_daily_blog,
		"publish_report_date",
		lambda _config, _date, **kwargs: observed.append(kwargs) or True,
	)

	monkeypatch.setattr(make_blog, "yesterday_for_timezone", lambda _timezone: "2026-08-27")
	make_blog.main(["--yesterday"])

	assert observed == [{"replace_existing": True, "confirm_replace": None}]


#============================================
def test_explicit_date_passes_the_confirmation_callback(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	"""An explicit date delegates its occupied-date decision to the service."""
	config = types.SimpleNamespace(report_timezone="America/Chicago")
	observed: list[dict[str, object]] = []
	monkeypatch.setattr(make_blog.daily_blog.config, "load_config", lambda *_args, **_kwargs: config)
	monkeypatch.setattr(
		make_blog.automation.publish_daily_blog,
		"publish_report_date",
		lambda _config, _date, **kwargs: observed.append(kwargs) or True,
	)

	confirmation = lambda _prompt: "y"
	make_blog.main(["--date", "2026-08-27"], confirmation=confirmation)

	assert observed == [{"replace_existing": False, "confirm_replace": confirmation}]
