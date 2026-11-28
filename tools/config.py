# SPDX-License-Identifier: LGPL-2.1-or-later
"""Paths that the tools share."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = os.path.join(ROOT, "modules", "ROOT", "pages")
PARTIALS = os.path.join(ROOT, "modules", "ROOT", "partials", "generated")
IMAGES = os.path.join(ROOT, "modules", "ROOT", "images")
NAV = os.path.join(ROOT, "modules", "ROOT", "nav.adoc")
STRUCTURE = os.path.join(ROOT, "structure.yml")
FACTS = os.path.join(ROOT, "facts", "sheetdesign.json")
VOCABULARY = os.path.join(ROOT, "facts", "vocabulary.json")

#: The FreeCAD source tree with the workbench. SHEETDESIGN_SOURCE selects a different one.
SOURCE = os.environ.get("SHEETDESIGN_SOURCE", os.path.expanduser("~/FreeCAD/src/Mod/SheetDesign"))
ADR = os.path.join(SOURCE, "Roadmap", "ADR", "ADR-000.md")

FORMS = ("tutorial", "how-to", "reference", "explanation")


def load_structure():
    import yaml

    with open(STRUCTURE, encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    for section in data["sections"]:
        groups = section.get("groups") or [{"title": None, "pages": section.get("pages", [])}]
        section["groups"] = groups
        for group in groups:
            for page in group["pages"]:
                page.setdefault("form", section["form"])
                page["section"] = section["id"]
    return data


def all_pages(structure):
    for section in structure["sections"]:
        for group in section["groups"]:
            for page in group["pages"]:
                yield page


def slug(text):
    import re

    text = re.sub(r"\s*\(.*?\)\s*", " ", text)
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
