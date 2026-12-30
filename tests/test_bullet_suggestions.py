import pytest

from app.services.resume_optimizer import rewrite_bullets


@pytest.mark.parametrize("line", [
    "Focused on candidate outreach",
    "Reused widgets and unmade beds",
    "Self-made entrepreneur",
    "Networked with clients",
    "A responsible and careful driver",
    "Worked with the sales team",
    "",
])
def test_no_suggestion_without_a_weak_phrase(line):
    assert rewrite_bullets(line) == []


@pytest.mark.parametrize("line, weak, strong", [
    ("Helped customers", "helped", "assisted"),
    ("Worked on a payments app", "worked on", "developed"),
    ("I did the weekly report", "did", "implemented"),
    ("• Made a dashboard.", "made", "built"),
    ("USED Python", "used", "utilized"),
    ("Responsible  for a team of 5", "responsible for", "managed"),
])
def test_weak_phrase_is_found(line, weak, strong):
    assert rewrite_bullets(line) == [f"Replace '{weak}' with '{strong}' in: {line}"]


def test_at_most_ten_suggestions():
    assert len(rewrite_bullets("Made a thing\n" * 20)) == 10
