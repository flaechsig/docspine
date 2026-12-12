"""The state a spoke keeps on a story, shown next to its status (US-0056)."""

from __future__ import annotations

import unittest

from docspine import project, render, spokes

from support import PROFILE, STORY, ProjectTest, criterion

MANIFEST = """\
name: discovery
model: ">=1.0, <2.0"
fields:
  story: [discovery]
show:
  story:
    discovery:
      de: {observed: beobachtet, confirmed: bestätigt, drilled: gebohrt, accepted: abgenommen}
"""
STORY_PATH = "docs/01-goals/stories/US-0001.md"


def story(status: str = "open", state: str = "accepted") -> str:
    text = STORY.replace("status: open", f"status: {status}")
    return text.replace("---\n\n", f"discovery: {state}\n---\n\n", 1) if state else text


class Shown(ProjectTest):
    language = "de"

    def files(self, status="open", state="accepted", manifest=MANIFEST):
        files = {STORY_PATH: story(status, state),
                 ".spine/PROFILE.md": PROFILE.replace("language: en", f"language: {self.language}")}
        if manifest is not None:
            files[".spine/spokes/discovery.yaml"] = manifest
        return files

    def render(self, **kw):
        self.write(self.files(**kw))
        render.run(project.load(self.root))
        text = (self.root / STORY_PATH).read_text(encoding="utf-8")
        head = text.split("<!-- generated:head -->")[1].split("<!-- /generated -->")[0]
        overview = (self.root / "docs/01-goals/README.md").read_text(encoding="utf-8")
        return head, overview


@criterion("US-0056", "AC-1")
class NextToStatus(Shown):
    def test_head_and_overview(self):
        head, overview = self.render()
        self.assertIn("Status: ⚪ offen · discovery: abgenommen", head)
        self.assertIn("| [US-0001](stories/US-0001.md) | First story | ⚪ offen · discovery: abgenommen |", overview)

    def test_while_planned_and_in_progress(self):
        for status, label in (("planned", "🔵 freigegeben"), ("in-progress", "🟡 in Arbeit")):
            head, _ = self.render(status=status, state="drilled")
            self.assertIn(f"Status: {label} · discovery: gebohrt", head)


@criterion("US-0056", "AC-2")
class StatusOnly(Shown):
    def test_from_verified_on(self):
        for status in ("verified", "validated", "superseded", "retired"):
            self.assertEqual(render.STATUS_ONLY >= {status}, True)
            head, overview = self.render(status=status)
            self.assertNotIn("discovery:", head, status)
            self.assertNotIn("discovery: abgenommen", overview, status)

    def test_story_without_the_field(self):
        head, overview = self.render(state=None)
        self.assertIn("Status: ⚪ offen\n", head)
        self.assertNotIn("discovery:", overview)


@criterion("US-0056", "AC-3")
class Labels(Shown):
    def test_label_of_the_project_language(self):
        head, _ = self.render(state="observed")
        self.assertIn("discovery: beobachtet", head)

    def test_value_as_it_stands_without_label(self):
        self.language = "en"
        head, _ = self.render(state="observed")
        self.assertIn("Status: ⚪ open · discovery: observed", head)

    def test_listed_without_labels(self):
        head, _ = self.render(manifest=MANIFEST.split("show:")[0] + "show:\n  story: [discovery]\n")
        self.assertIn("discovery: accepted", head)


@criterion("US-0056", "AC-4")
class Unchanged(Shown):
    def test_spoke_without_show(self):
        head, overview = self.render(manifest=MANIFEST.split("show:")[0])
        self.assertIn("Status: ⚪ offen\n", head)
        self.assertNotIn("discovery:", overview)

    def test_without_spokes(self):
        head, overview = self.render(manifest=None)
        self.assertNotIn("discovery:", overview)


class Manifest(unittest.TestCase):
    def test_malformed_show_is_reported(self):
        with self.assertRaises(spokes.ManifestError):
            spokes._show("x.yaml", ["discovery"])
        with self.assertRaises(spokes.ManifestError):
            spokes._show("x.yaml", {"story": {"discovery": {"de": "gebohrt"}}})


if __name__ == "__main__":
    unittest.main()
