"""Summarize advisory reports while distinguishing findings from failed scans."""

import json
import sys
from collections import Counter
from pathlib import Path


def cell(value):
    return str(value or "â€”").replace("|", "&#124;").replace("<", "&lt;").replace("\n", " ")


def table(headers, rows):
    print("| " + " | ".join(headers) + " |")
    print("| " + " | ".join("---" for _ in headers) + " |")
    for row in rows:
        print("| " + " | ".join(cell(item) for item in row) + " |")


def python_report(report):
    rows = []
    for dependency in report["dependencies"]:
        if dependency.get("skip_reason"):
            raise ValueError(f"Skipped dependency {dependency['name']}")
        for item in dependency["vulns"]:
            rows.append((dependency["name"], dependency["version"], item["id"],
                         ", ".join(item["fix_versions"])))
    print(f"{len(rows)} advisories. Review applicability and severity before triage.\n")
    if rows:
        table(("Package", "Locked version", "Advisory", "Fixed in"), rows)


def npm_report(report, lock):
    if "error" in report:
        raise ValueError("npm audit returned a registry error")
    packages = json.loads(lock.read_text(encoding="utf-8"))["packages"]
    rows = []
    for name, item in report["vulnerabilities"].items():
        versions = sorted({packages[node]["version"] for node in item["nodes"]})
        fix = item["fixAvailable"]
        if isinstance(fix, dict):
            fix = f"{fix['name']} {fix['version']}"
        elif fix:
            fix = "Available through npm audit fix"
        else:
            fix = "No automatic fix"
        rows.append((name, ", ".join(versions), item["severity"], fix))
    counts = report["metadata"]["vulnerabilities"]
    print("Reported package counts: " + ", ".join(f"{key} {value}" for key, value in counts.items()) + ".\n")
    if rows:
        table(("Package", "Locked version(s)", "Severity", "Fix"), rows)


def image_report(report):
    if not report.get("Results"):
        raise ValueError("Trivy reported no scan targets")
    findings = {
        (item["PkgName"], item["InstalledVersion"], item["VulnerabilityID"],
         item["Severity"], item.get("FixedVersion"))
        for target in report["Results"]
        for item in target.get("Vulnerabilities") or []
    }
    counts = Counter(row[3] for row in findings)
    print("Unique findings: " + (", ".join(f"{key} {value}" for key, value in sorted(counts.items())) or "0") + ".\n")
    high = sorted(row for row in findings if row[3] in {"HIGH", "CRITICAL"})
    if high:
        table(("Package", "Installed version", "Advisory", "Severity", "Fixed in"), high)


def main(directory):
    scans = [
        ("django", "Django runtime dependencies", python_report, ()),
        ("flask", "Flask runtime dependencies", python_report, ()),
        ("express", "Express runtime dependencies", npm_report,
         (Path("server/database/package-lock.json"),)),
        ("react", "React frontend and build dependencies", npm_report,
         (Path("server/frontend/package-lock.json"),)),
        *[(key + "-image", f"{title} runtime image", image_report, ())
          for key, title in (("django", "Django"), ("express", "Express"),
                             ("flask", "Flask"), ("mongo", "MongoDB"))],
    ]
    print("# Security baseline\n\nFindings are reported for triage. Scan errors fail this job.")
    failed = False
    for name, title, summarize, args in scans:
        print(f"\n## {title}\n")
        try:
            report = json.loads((directory / f"{name}.json").read_text(encoding="utf-8"))
            summarize(report, *args)
        except (OSError, ValueError, KeyError, TypeError) as error:
            print(f"Scan failed or did not complete for {name}. See the scan step logs.")
            print(f"{name}: {error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
