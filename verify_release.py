#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
KIT = ROOT / "real-stack-adapters/independent-reproducer-v0.2-candidate"
REFERENCE_RETURN = KIT / "results/tyche-controlled-reference-2026-08-12"
# Returns supplied by other controllers: directory name -> SHA-256 of its RETURN-SHA256SUMS.
INDEPENDENT_RETURNS = {
    "khaklin-independent-2026-10-14": (
        "a21ce570db1f681b13a05326f1e6da5aef9ea093046c4950720c569cd35af95b"
    ),
}
# What a run itself determines. All other fields of a return follow from the pins and the kit.
RUN_FIELDS = {"receipt_id", "execution", "observations", "evidence_files"}
OBSERVED_FIELDS = {"observed_verdict", "comparison", "raw_reason", "normalized_reason"}
RUN_SUMMARY_FIELDS = {
    "controller",
    "in_scope_mismatches",
    "independent_run_package",
    "rows",
    "status",
}
RUN_ENVIRONMENT_FIELDS = {"architecture", "kernel", "os", "python"}


def run(*command: str, cwd: Path = ROOT) -> str:
    result = subprocess.run(command, cwd=cwd, text=True, capture_output=True, check=False)
    if result.returncode:
        raise SystemExit(
            f"FAIL: {' '.join(command)}\n{result.stdout}\n{result.stderr}"
        )
    output = result.stdout.strip()
    if output:
        print(output)
    return output


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_manifest() -> set[Path]:
    manifest = ROOT / "RELEASE-SHA256SUMS"
    listed: set[Path] = set()
    for line in manifest.read_text(encoding="utf-8").splitlines():
        digest, relative = line.split("  ", 1)
        path = ROOT / relative
        if not path.is_file() or sha256(path) != digest:
            raise SystemExit(f"FAIL: release hash mismatch: {relative}")
        listed.add(Path(relative))
    actual = {
        path.relative_to(ROOT)
        for path in ROOT.rglob("*")
        if path.is_file()
        and path.name != "RELEASE-SHA256SUMS"
        and ".git" not in path.relative_to(ROOT).parts
        and "__pycache__" not in path.relative_to(ROOT).parts
    }
    if listed != actual:
        raise SystemExit(
            "FAIL: release manifest set mismatch: "
            f"missing={sorted(actual-listed)}, extra={sorted(listed-actual)}"
        )
    return actual


def verify_nested_manifest(directory: Path, manifest_name: str = "SHA256SUMS") -> None:
    manifest = directory / manifest_name
    for line in manifest.read_text(encoding="utf-8").splitlines():
        digest, relative = line.split("  ", 1)
        path = directory / relative
        if not path.is_file() or sha256(path) != digest:
            raise SystemExit(
                f"FAIL: nested hash mismatch: {directory.relative_to(ROOT)}/{relative}"
            )


def read_receipts(directory: Path) -> dict[str, dict]:
    receipts = {}
    for path in sorted((directory / "receipts").glob("*.json")):
        receipt = json.loads(path.read_text(encoding="utf-8"))
        receipts[receipt["adapter_id"]] = receipt
    return receipts


def differing(expected: dict, observed: dict) -> list[str]:
    def text(record: dict, key: str) -> str | None:
        return json.dumps(record[key], sort_keys=True) if key in record else None

    return sorted(
        key
        for key in expected.keys() | observed.keys()
        if text(expected, key) != text(observed, key)
    )


def fixed_part(receipt: dict) -> dict:
    fixed = {key: value for key, value in receipt.items() if key not in RUN_FIELDS}
    fixed["evidence_files"] = [item["path"] for item in receipt["evidence_files"]]
    fixed["observations"] = [
        {key: value for key, value in item.items() if key not in OBSERVED_FIELDS}
        for item in receipt["observations"]
    ]
    return fixed


def verify_receipt_ids(directory: Path) -> None:
    for adapter, receipt in read_receipts(directory).items():
        executed_at = receipt["execution"]["executed_at"]
        expected = f"urn:tyche:eudi:provenance:{adapter}:independent-return:{executed_at}"
        if receipt["receipt_id"] != expected:
            raise SystemExit(f"FAIL: receipt_id does not fit the run: {directory.name}: {adapter}")


def verify_against_reference(directory: Path) -> None:
    """Compare with the reference return every field that does not depend on the run."""
    for name, run_fields in (
        ("return-summary.json", RUN_SUMMARY_FIELDS),
        ("environment.json", RUN_ENVIRONMENT_FIELDS),
    ):
        expected, observed = (
            {
                key: value
                for key, value in json.loads((root / name).read_text(encoding="utf-8")).items()
                if key not in run_fields
            }
            for root in (REFERENCE_RETURN, directory)
        )
        changed = differing(expected, observed)
        if changed:
            raise SystemExit(
                f"FAIL: {name} differs from the reference return: "
                f"{directory.name}: {', '.join(changed)}"
            )
    reference, received = read_receipts(REFERENCE_RETURN), read_receipts(directory)
    if set(reference) != set(received):
        raise SystemExit(f"FAIL: receipts of other entry points: {directory.name}")
    for adapter, expected in reference.items():
        observed = received[adapter]
        changed = differing(fixed_part(expected), fixed_part(observed))
        if changed:
            raise SystemExit(
                f"FAIL: receipt fields differ from the reference return: "
                f"{directory.name}: {adapter}: {', '.join(changed)}"
            )
        for left, right in zip(expected["observations"], observed["observations"]):
            if (
                left["observed_verdict"] == right["observed_verdict"]
                and left["normalized_reason"] != right["normalized_reason"]
            ):
                raise SystemExit(
                    f"FAIL: normalized reason differs for an equal verdict: "
                    f"{directory.name}: {adapter}: {right['case_id']}"
                )


def verify_independent_returns(actual: set[Path]) -> None:
    results = (KIT / "results").relative_to(ROOT)
    recorded: dict[str, set[str]] = {}
    for path in actual:
        if results in path.parents and path.parent != results:
            name, *rest = path.relative_to(results).parts
            recorded.setdefault(name, set()).add("/".join(rest))
    recorded.pop(REFERENCE_RETURN.name, None)
    if set(recorded) != set(INDEPENDENT_RETURNS):
        raise SystemExit(f"FAIL: unexpected set of independent returns: {sorted(recorded)}")
    for name, manifest_digest in INDEPENDENT_RETURNS.items():
        directory = KIT / "results" / name
        manifest = directory / "RETURN-SHA256SUMS"
        if sha256(manifest) != manifest_digest:
            raise SystemExit(f"FAIL: independent return changed since intake: {name}")
        listed = {
            line.split("  ", 1)[1]
            for line in manifest.read_text(encoding="utf-8").splitlines()
        }
        if recorded[name] != listed | {manifest.name}:
            raise SystemExit(f"FAIL: files of an independent return differ from its list: {name}")
        run("bash", str(KIT / "verify-return.sh"), str(directory))
        verify_receipt_ids(directory)
        verify_against_reference(directory)
        summary = json.loads((directory / "return-summary.json").read_text(encoding="utf-8"))
        if summary["independent_run_package"] is not True:
            raise SystemExit(f"FAIL: return does not declare independence: {name}")


def verify_privacy(actual: set[Path]) -> None:
    email = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
    forbidden = (
        "/home/",
        "/srv/",
        "contact-ledger",
        "fieldwork-log",
        "professional_email",
        "eudiw-survey.tyche.institute",
        "dfcc915f-a6ff-404c-9605-a34ef0809b77",
        "7937934",
    )
    scanner_sources = {
        Path("verify_release.py"),
        Path("assurance-graph/verify_graph.py"),
        Path("engagement/rp-programme-travel-mobility/build.sh"),
    }
    no_email_scan_suffixes = {".xml"}
    for relative in sorted(actual):
        path = ROOT / relative
        if path.is_symlink():
            raise SystemExit(f"FAIL: symlink in release: {relative}")
        if path.stat().st_size > 2_000_000:
            raise SystemExit(f"FAIL: unexpectedly large release file: {relative}")
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if relative not in scanner_sources:
            lowered = content.lower()
            if any(term in lowered for term in forbidden):
                raise SystemExit(f"FAIL: privacy scan: {relative}")
            if path.suffix.lower() not in no_email_scan_suffixes and email.search(content):
                raise SystemExit(f"FAIL: privacy email scan: {relative}")


def main() -> int:
    actual = verify_manifest()

    run(sys.executable, "real-stack-adapters/tools/verify_common_presentation_packet.py")
    run(sys.executable, "assurance-graph/build_graph.py", "--check")
    run(sys.executable, "assurance-graph/verify_graph.py")
    run(sys.executable, "arf-iteration-5-companion/verify_vectors.py", "--check")
    run(sys.executable, "real-stack-adapters/receipt-schema-v1.1-candidate/verify_schema.py")
    run(sys.executable, "real-stack-adapters/decision-scope-census/verify_results.py")
    run(sys.executable, "artifact/mutation-analysis/verify_mutation_analysis.py")
    for relative in (
        "real-stack-adapters/receipt-schema-v1.1-candidate",
        "real-stack-adapters/decision-scope-census",
        "artifact/mutation-analysis",
    ):
        verify_nested_manifest(ROOT / relative)

    # Invoke through Bash so verification also works after extraction tools that
    # conservatively discard executable bits from ZIP entries.
    run("bash", str(KIT / "verify-return.sh"), str(REFERENCE_RETURN))
    run(sys.executable, str(KIT / "test-verifier-semantics.py"), str(REFERENCE_RETURN))
    verify_receipt_ids(REFERENCE_RETURN)
    verify_independent_returns(actual)

    summary = json.loads(
        (REFERENCE_RETURN / "return-summary.json").read_text(encoding="utf-8")
    )
    if summary != {
        **summary,
        "independent_run_package": False,
        "android_sdk_used": False,
        "in_scope_mismatches": 0,
        "observations": 12,
        "entry_point_executions": 2,
        "status": "PASS_RETURN_COMPLETE_NO_IN_SCOPE_MISMATCH",
    }:
        raise SystemExit("FAIL: reference-return claim boundary changed")
    expected_image = (
        "sha256:6663ff8c0511c09567e7e17dd82eb6b6943056a8b230680650085add9d610f33"
    )
    if (REFERENCE_RETURN / "CONTAINER-IMAGE-ID").read_text(encoding="utf-8").strip() != expected_image:
        raise SystemExit("FAIL: reference container image ID changed")

    verify_privacy(actual)
    print(json.dumps({
        "status": "PASS_PUBLIC_RELEASE_V0_2_1",
        "files": len(actual),
        "decision_scope_observations": 18,
        "reference_return_observations": 12,
        "valid_rule_omission_mutants_killed": 51,
        "tampered_evidence_rejected": True,
        "oracle_disagreement_representable": True,
        "independent_executions": len(INDEPENDENT_RETURNS),
        "public_release_modified": False,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
