"""Check the rendered GitHub Pages artifact using Python's standard library."""

import argparse
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree


ORIGIN = "https://hayesyachtcompany.com"
SITEMAP_NAMESPACE = "http://www.sitemaps.org/schemas/sitemap/0.9"
MARKETING_ROUTES = {
    "/",
    "/about/",
    "/free-visit/",
    "/services/",
    "/services/dock-check/",
    "/services/dock-watch/",
    "/services/dock-watch-plus/",
}


class PageMetadata(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonicals = []
        self.noindex = False
        self.form_subjects = []

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        name = attrs.get("name", "").lower()
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.append(attrs.get("href"))
        if tag == "meta" and name in {"robots", "googlebot"}:
            directives = attrs.get("content", "").lower().replace(",", " ").split()
            self.noindex |= bool({"noindex", "none"}.intersection(directives))
        if tag == "input" and name == "subject":
            self.form_subjects.append(attrs.get("value", ""))


def check_build(directory, production):
    for path in ("docs", "prototype", "tests", "assets/qr/README.html"):
        assert not (directory / path).exists(), f"Unexpected published path: {path}"

    pages = {}
    for file in directory.rglob("*.html"):
        relative = file.relative_to(directory).as_posix()
        route = "/" + (relative[:-len("index.html")] if file.name == "index.html" else relative)
        metadata = PageMetadata()
        metadata.feed(file.read_text(encoding="utf-8"))
        assert metadata.canonicals == [ORIGIN + route], f"Unexpected canonical for {route}"
        pages[route] = metadata

    assert MARKETING_ROUTES <= pages.keys(), "A public marketing page is missing"
    assert pages["/referrals/"].noindex, "The referral campaign must stay out of search"
    for route in ("/", "/free-visit/", "/referrals/"):
        assert any("{{ name }}" in subject for subject in pages[route].form_subjects), route

    root = ElementTree.parse(directory / "sitemap.xml").getroot()
    namespace = f"{{{SITEMAP_NAMESPACE}}}"
    assert root.tag == namespace + "urlset", "Expected a sitemap urlset"
    locations = []
    for entry in root:
        assert entry.tag == namespace + "url" and len(entry) == 1, "Expected URL with only a location"
        assert entry[0].tag == namespace + "loc" and entry[0].text, "Missing sitemap location"
        locations.append(entry[0].text)
    assert len(set(locations)) == len(locations), "Duplicate sitemap URL"

    robots = (directory / "robots.txt").read_text(encoding="utf-8").strip().splitlines()
    expected_robots = ["User-agent: *", "Disallow:"]
    if production:
        indexable = {route for route, metadata in pages.items() if not metadata.noindex}
        assert MARKETING_ROUTES <= indexable, "A public marketing page has noindex"
        assert set(locations) == {ORIGIN + route for route in indexable}, "Sitemap differs from indexable routes"
        expected_robots.append(f"Sitemap: {ORIGIN}/sitemap.xml")
    else:
        assert all(metadata.noindex for metadata in pages.values()), "Preview HTML must have noindex"
        assert not locations, "Preview sitemap must be empty"
    assert robots == expected_robots, "Unexpected crawler rules"
    print(f"Checked {len(pages)} pages and {len(locations)} sitemap URLs in {directory}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("mode", choices=("production", "preview"))
    args = parser.parse_args()
    check_build(args.directory, args.mode == "production")
