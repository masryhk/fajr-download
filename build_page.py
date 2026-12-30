"""Generates the landing page from the latest GitHub release.

Runs inside GitHub Actions on every published release: the version number,
the "what's new" list, the release date and the APK size all come from the
release itself, so the page needs no manual edit.
"""
import html
import json
import os
import re
import urllib.request
from datetime import datetime, timezone

REPO = os.environ.get("GITHUB_REPOSITORY", "masryhk/fajr-download")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
DOWNLOAD_URL = "https://github.com/%s/releases/latest/download/fajr-alarm.apk" % REPO
RELEASES_URL = "https://github.com/%s/releases" % REPO

AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
             "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def api(path):
    req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Accept", "application/vnd.github+json")
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def arabic_date(iso):
    dt = datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return "%d %s %d" % (dt.day, AR_MONTHS[dt.month - 1], dt.year)


def notes_to_html(body):
    body = (body or "").strip()
    if not body:
        return "<ul><li>أول إصدار.</li></ul>"
    items = []
    for raw in body.splitlines():
        line = raw.strip()
        if not line:
            continue
        line = re.sub(r"^[-*•]\s*", "", line)
        line = re.sub(r"^#+\s*", "", line)
        line = html.escape(line)
        line = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", line)
        items.append("<li>%s</li>" % line)
    return "<ul>" + "".join(items) + "</ul>"


def main():
    rel = api("/repos/%s/releases/latest" % REPO)
    tag = rel.get("tag_name", "")
    version = tag[1:] if tag.lower().startswith("v") else tag
    size = 0
    for a in rel.get("assets", []):
        if a.get("name") == "fajr-alarm.apk":
            size = a.get("size", 0)
    size_mb = round(size / (1024 * 1024)) if size else 0

    page = open("template.html", encoding="utf-8").read()
    page = (page
            .replace("{{VERSION}}", html.escape(version))
            .replace("{{DATE_AR}}", arabic_date(rel["published_at"]))
            .replace("{{NOTES_HTML}}", notes_to_html(rel.get("body")))
            .replace("{{APK_SIZE}}", str(size_mb) if size_mb else "")
            .replace("{{DOWNLOAD_URL}}", DOWNLOAD_URL)
            .replace("{{RELEASES_URL}}", RELEASES_URL))

    os.makedirs("_site", exist_ok=True)
    with open("_site/index.html", "w", encoding="utf-8") as f:
        f.write(page)
    with open("_site/version.json", "w", encoding="utf-8") as f:
        json.dump({"version": version, "tag": tag,
                   "published_at": rel["published_at"],
                   "apk_size_bytes": size,
                   "download_url": DOWNLOAD_URL}, f, ensure_ascii=False, indent=2)
    print("built page for %s (%s bytes apk)" % (version, size))


if __name__ == "__main__":
    main()
