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


class PortfolioTests(unittest.TestCase):
    REPOS = ["b2b-lead-research-sample", "data-cleaning-quality-check", "market-research-sample",
             "ai-assisted-lead-research-pipeline", "email-verification-report-dashboard", "crm-enrichment-sync-demo",
             "icp-lead-scoring-engine", "sheets-lead-management"]
    ROLE = "AI-Assisted B2B Lead Generation & Data Research Specialist"

    def setUp(self):
        self.page_html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")

    def test_eight_projects_linked_in_readme_and_page(self):
        for r in self.REPOS:
            self.assertIn(f"https://github.com/tazmir5566/{r}", README, r)
            self.assertIn(f"https://github.com/tazmir5566/{r}", self.page_html, r)

    def test_positioning_and_palette(self):
        self.assertIn(self.ROLE.replace("&", "&amp;"), self.page_html)
        self.assertIn("AI-Assisted B2B Lead Generation & Data Research Specialist", README)
        css = (ROOT / "docs" / "style.css").read_text(encoding="utf-8")
        self.assertIn("#0A1728", css)
        self.assertIn("#45D4C3", css)
        banner = (ROOT / "banner.svg").read_text(encoding="utf-8")
        self.assertIn("#0A1728", banner)
        self.assertIn("#45D4C3", banner)

    def test_required_page_sections(self):
        for sid in ("proof", "services", "projects", "demos", "workflow", "method", "qa", "why", "data", "contact"):
            self.assertIn(f'id="{sid}"', self.page_html, sid)

    def test_each_project_has_cover_and_demo_image_that_exist_and_are_svg(self):
        import xml.dom.minidom
        for r in self.REPOS:
            for kind in ("cover", "sample-output"):
                p = ROOT / "docs" / "img" / f"{r}-{kind}.svg"
                self.assertTrue(p.exists(), p)
                xml.dom.minidom.parseString(p.read_text(encoding="utf-8"))
                self.assertIn(f"img/{r}-{kind}.svg", self.page_html)
            self.assertIn("DEMO OUTPUT", (ROOT / "docs" / "img" / f"{r}-sample-output.svg").read_text(encoding="utf-8"))

    def test_page_has_no_tracking_scripts_or_remote_assets(self):
        for bad in ("<script", "google-analytics", "gtag", "fbq(", "<iframe", "<form"):
            self.assertNotIn(bad, self.page_html)
        self.assertNotRegex(self.page_html, r"(src|href)=[\"']https?://(?!(www\.b2bleadwarriors\.com|www\.upwork\.com|www\.linkedin\.com|github\.com/tazmir5566))")

    def test_upwork_figures_preserved_and_dated(self):
        for text in (README, self.page_html):
            for s in ("99% Job Success", "Top Rated Plus", "$200K+", "680+ total jobs", "17,500+ hours", "December 8, 2026", "screenshot"):
                self.assertIn(s, text, s)

    def test_limitations_stated(self):
        for text in (README, self.page_html):
            self.assertIn("live CRM", text)
            self.assertIn("Google Sheets", text)

    def test_workflow_is_real_text_list_not_a_shrunken_image(self):
        self.assertIn('class="flow-steps"', self.page_html)
        self.assertEqual(self.page_html.count('<li><span class="n">'), 5)
        self.assertIn("@media(max-width:860px){.flow-steps{grid-template-columns:1fr", (ROOT / "docs" / "style.css").read_text(encoding="utf-8"))

    def test_demo_pages_still_present(self):
        self.assertTrue((ROOT / "docs" / "demo" / "email-report-dashboard.html").exists())
        self.assertTrue((ROOT / "docs" / "demo" / "qa-dashboard.html").exists())


if __name__ == "__main__":
    unittest.main()
