"""Release check for the bundled public PDAC demo, including its embedded film."""
import base64
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEGACY = (
    "synthetic pdac validation cohort", "1,400-patient cohort",
    "fourteen-hundred patient pancreatic cohort", "96.6%", "96.3%", "91.4%",
    "the fusion model leads auroc by a hair", "0.688",
)


def inspect_page(text, where="page", depth=0):
    if depth > 8:
        raise ValueError("Unexpectedly deep embedded asset in " + where)
    lower = text.lower()
    for bad in LEGACY:
        if bad in lower:
            raise ValueError(f"{where}: retired research claim {bad!r}")
    for label, payload in re.findall(
        r'<script type="__bundler/(manifest|template)">(.*?)</script>', text, re.S
    ):
        obj = json.loads(payload)
        if label == "template":
            if not isinstance(obj, str):
                raise ValueError(f"{where}: unreadable template")
            inspect_page(obj, where + "/template", depth + 1)
        else:
            for key, item in obj.items():
                mime = item["mime"].split(";")[0].lower()
                if mime.startswith("text/") or mime in {"application/javascript", "application/json"}:
                    data = base64.b64decode(item["data"], validate=True)
                    if item.get("compressed"):
                        data = gzip.decompress(data)
                    inspect_page(data.decode("utf-8"), where + "/" + key, depth + 1)


def main():
    data = (ROOT / "index.html").read_bytes()
    inspect_page(data.decode("utf-8"))
    expected = (ROOT / "tools/approved-page.sha256").read_text().strip()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Unreviewed index.html. Review the rendered dashboard, Ask answers, and decoded film against the dated evidence before updating the approved digest.")
    print("OK: approved page bytes and no known retired figures in bundled text.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as err:
        sys.exit(str(err))
