"""Render only explicitly public travel documents for the React document view."""
import re
from pathlib import Path
from urllib.parse import urlsplit
from html import escape
import markdown

DOCUMENTS = {
    "itinerary": "전체 상세 일정", "checklist": "출발 전 체크리스트",
    "accommodation": "숙소 안내", "rome": "로마", "naples": "나폴리·폼페이",
    "day-trips": "근교 여행", "concert-0101": "1/1 음악회 해설",
    "decisions": "결정 기록", "reservations": "예약 현황",
}
BASE = "/italy-family-trip-2026/"

def build_documents(root: Path):
    result = {}
    for name, title in DOCUMENTS.items():
        source = (root / "docs" / (name + ".md")).read_text(encoding="utf-8")
        # Task-list source state is authoritative; no editable browser copy.
        source = re.sub(r"(?m)^([ \t]*[-*] )\[([ xX])\] ", lambda m: m[1] + ("☑ " if m[2].lower() == "x" else "☐ "), source)
        body = markdown.markdown(source, extensions=["attr_list", "md_in_html", "tables", "toc", "admonition", "fenced_code"])
        def link(match):
            target = match[1]
            url = urlsplit(target)
            if url.scheme in ("https", "http"):
                return 'href="' + target + '" target="_blank" rel="noopener noreferrer"'
            if target.startswith("#"):
                return 'href="#/docs/' + name + '/' + target[1:] + '"'
            if url.path.endswith(".md"):
                slug = Path(url.path).stem
                if slug == "map":
                    destination = "#/map"
                elif slug == "restaurants":
                    destination = "#/restaurants"
                elif slug in DOCUMENTS:
                    destination = "#/docs/" + slug + ("/" + url.fragment if url.fragment else "")
                else:
                    raise ValueError(f"Unknown public document link: {name}: {target}")
                return 'href="' + escape(destination, quote=True) + '"'
            return match[0]
        body = re.sub(r'href="([^"]+)"', link, body)
        if not body.strip():
            raise ValueError(f"Empty document: {name}")
        result[name] = {"title": title, "html": body}
    return result
