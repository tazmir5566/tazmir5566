"""Checks for the public profile README and the GitHub Pages site in docs/."""

import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
INDEX = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
DASH = (ROOT / "docs" / "demo" / "qa-dashboard.html").read_text(encoding="utf-8")

WEBSITE = "https://www.b2bleadwarriors.com/"
UPWORK = "https://www.upwork.com/freelancers/tazmirleadgenerationdatamining"
ALLOWED_EXTERNAL = re.compile(
    r"^(https://www\.b2bleadwarriors\.com/(contact/)?"
    r"|https://www\.upwork\.com/freelancers/tazmirleadgenerationdatamining"
    r"|https://tazmir5566\.github\.io/tazmir5566/(demo/[a-z-]+\.html)?"
    r"|https://www\.linkedin\.com/in/tazmir-h-leadgenerationb2bleadwarrior/"
    r"|https://github\.com/tazmir5566(/[A-Za-z0-9._-]+)?)$"
)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.imgs, self.h1, self.scripts, self.ids, self.stack = [], [], 0, [], set(), []
        self.title, self._in_title, self.lang = "", False, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if tag in ("a", "link") and a.get("href"):
            self.links.append(a["href"])
        if tag in ("img", "script", "iframe") and a.get("src"):
            self.links.append(a["src"])
        if tag == "img":
            self.imgs.append(a)
        if tag == "h1":
            self.h1 += 1
        if tag in ("script", "iframe", "form"):
            self.scripts.append(tag)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "title":
            self._in_title = True

    def handle_data(self, data):
        if self._in_title:
            self.title += data

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False


def parse(html):
    p = Page()
    p.feed(html)
    return p


class ReadmeTests(unittest.TestCase):
    def test_public_gmail_is_gone(self):
        self.assertNotRegex(README.lower(), r"gmail|mailto:")
        self.assertNotRegex(INDEX.lower(), r"gmail|mailto:")

    def test_required_links_present(self):
        self.assertIn(f"]({WEBSITE})", README)
        self.assertIn(f"]({UPWORK})", README)
        self.assertIn("](https://www.linkedin.com/in/tazmir-h-leadgenerationb2bleadwarrior/)", README)
        self.assertIn("](https://tazmir5566.github.io/tazmir5566/)", README)
        self.assertIn("practical AI-assisted automation", README)  # ChatGPT's published bio is preserved

    def test_branding_is_consistent(self):
        for name, text in (("README", README), ("site", INDEX)):
            self.assertNotRegex(text, r"B2B Lead Warrior(?!s)", name)
            self.assertIn("B2B Lead Warriors", text)
        self.assertIn("B2B Lead Warriors", (ROOT / "banner.svg").read_text(encoding="utf-8"))

    def test_banner_and_milestones_kept(self):
        self.assertIn('src="banner.svg"', README)
        self.assertTrue((ROOT / "banner.svg").exists())
        self.assertIn("Top Rated Plus on Upwork · 99% Job Success · $200K+ earned · 680+ total jobs · 17,500+ hours", README)

    def test_figures_current_attributed_and_not_stale(self):
        page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        for text in (README, page):
            self.assertIn("December 8, 2026", text)
            self.assertIn("screenshot", text)
            self.assertIn("not only completed", text)
            self.assertNotIn("650+", text)
            self.assertNotIn("17,000+", text)
            self.assertIn("99% Job Success", text)

    def test_public_sample_exception_stated(self):
        self.assertIn("public-company-sample.csv", README)

    def test_data_handling_section_present(self):
        self.assertIn("## Responsible data handling", README)
        self.assertRegex(README, r"never presented as verified")

    def test_no_unverifiable_guarantees(self):
        for text in (README, INDEX):
            self.assertNotRegex(text.lower(), r"guarantee|100% (accura|verif|valid|deliver)|compliant|best in class")

    def test_all_markdown_links_are_allowed(self):
        visible = re.sub(r"<!--.*?-->", "", README, flags=re.S)
        urls = re.findall(r"\]\((https?://[^)\s]+)\)", visible)
        self.assertTrue(urls)
        for u in urls:
            self.assertRegex(u, ALLOWED_EXTERNAL, u)


class SiteTests(unittest.TestCase):
    def setUp(self):
        self.page = parse(INDEX)

    def test_basic_structure(self):
        self.assertEqual(self.page.lang, "en")
        self.assertTrue(self.page.title.strip())
        self.assertEqual(self.page.h1, 1)
        self.assertIn("main", self.page.ids)

    def test_images_have_alt_text(self):
        for img in self.page.imgs:
            self.assertTrue(img.get("alt"), img)

    def test_no_scripts_forms_or_frames(self):
        self.assertEqual(self.page.scripts, [])

    def test_local_references_exist_and_anchors_resolve(self):
        for href in self.page.links:
            if href.startswith("http"):
                continue
            if href.startswith("#"):
                self.assertIn(href[1:], self.page.ids, href)
            else:
                self.assertTrue((ROOT / "docs" / href).exists(), href)

    def test_external_links_are_only_the_expected_ones(self):
        external = [h for h in self.page.links if h.startswith("http")]
        self.assertIn(WEBSITE, external)
        self.assertIn(UPWORK, external)
        for u in external:
            self.assertRegex(u, ALLOWED_EXTERNAL, u)

    def test_site_makes_no_third_party_requests(self):
        css = (ROOT / "docs" / "style.css").read_text(encoding="utf-8")
        self.assertNotRegex(css, r"url\(|@import|https?://")

    def test_pages_housekeeping_files(self):
        self.assertTrue((ROOT / "docs" / ".nojekyll").exists())


class DemoDashboardTests(unittest.TestCase):
    def test_demo_is_static_synthetic_and_has_no_personal_data(self):
        self.assertIn("Synthetic data", DASH)
        self.assertNotRegex(DASH.lower(), r"<script|https?://|@[a-z0-9-]+\.")
        self.assertIn("Content-Security-Policy", DASH)


class NewToolsTests(unittest.TestCase):
    REPOS = ["ai-assisted-lead-research-pipeline", "email-verification-report-dashboard", "crm-enrichment-sync-demo",
             "icp-lead-scoring-engine", "sheets-lead-management"]

    def test_five_projects_linked_in_readme_and_page(self):
        page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        for r in self.REPOS:
            self.assertIn(f"https://github.com/tazmir5566/{r}", README, r)
            self.assertIn(f"https://github.com/tazmir5566/{r}", page, r)

    def test_upwork_figures_still_present(self):
        self.assertIn("680+ total jobs", README)
        self.assertIn("17,500+ hours", README)

    def test_email_demo_is_local_and_labelled_synthetic(self):
        d = (ROOT / "docs" / "demo" / "email-report-dashboard.html").read_text(encoding="utf-8")
        self.assertIn("Synthetic data", d)
        self.assertNotRegex(d, r"(src|href)=[\"']https?://")
        for bad in ("fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon"):
            self.assertNotIn(bad, d)

    def test_workflow_is_real_text_list_not_a_shrunken_image(self):
        page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        self.assertIn('class="flow-steps"', page)
        self.assertEqual(page.count('<li><span class="n">'), 5)
        self.assertNotIn("<svg", page.split('id="new"')[1].split('id="demo"')[0])
        css = (ROOT / "docs" / "style.css").read_text(encoding="utf-8")
        self.assertIn("@media(max-width:860px){.flow-steps{grid-template-columns:1fr", css)


if __name__ == "__main__":
    unittest.main()
