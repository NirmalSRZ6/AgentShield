"""Check every exact project pin on PyPI, including development and Windows packages."""

import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen


def pins():
    yield "pip", "26.3.1"
    for file in sorted(Path("backend").glob("requirements*.txt")):
        for line in file.read_text(encoding="utf-8").splitlines():
            if not line or line.startswith(("#", "-r ")):
                continue
            pin = line.split(";", 1)[0]
            if not re.fullmatch(r"[a-zA-Z0-9_.-]+==[a-zA-Z0-9_.+-]+", pin):
                raise ValueError(f"Expected an exact pin in {file}")
            yield tuple(pin.split("=="))


def check(pair):
    name, version = pair
    with urlopen(
        f"https://pypi.org/pypi/{name}/{version}/json", timeout=30
    ) as response:
        return [
            (name, version, issue["id"], issue["fixed_in"])
            for issue in json.load(response)["vulnerabilities"]
            if not issue.get("withdrawn")
        ]


if __name__ == "__main__":
    packages = list(pins())
    with ThreadPoolExecutor(max_workers=4) as pool:
        findings = [item for group in pool.map(check, packages) for item in group]
    for name, version, advisory, fixes in findings:
        print(
            name, version, advisory, "Fixed in", ", ".join(fixes) or "no listed release"
        )
    print(len(packages), "pins checked,", len(findings), "active advisory records")
    sys.exit(int(bool(findings)))
