# Intake record: Khaklin Technologies, run of 14 October 2026

- **Intake date:** 21 December 2026
- **Rule:** `INDEPENDENT-RETURN-INTAKE.md`
- **Files:** `results/khaklin-independent-2026-10-14`, unchanged

| Decision | Result |
|---|---|
| Technical package validity | valid |
| Independence provenance | independent, as declared by the controller |
| Permission for public use | given, with the name of the controller |

## 1. Received object

| Item | Value |
|---|---|
| Report | [issue 2](https://github.com/tyche-institute/eudi-rp-assurance-evidence/issues/2), 14 October 2026 |
| Files | [pull request 3](https://github.com/tyche-institute/eudi-rp-assurance-evidence/pull/3), 15 October 2026, commit `3abc8ec1b9e06e9d6cd7fc747b1262406c3d6823`, 12 files, supplied unpacked instead of the archive named in the report; the hash of that archive was not checked |
| SHA-256 of `RETURN-SHA256SUMS` | `a21ce570db1f681b13a05326f1e6da5aef9ea093046c4950720c569cd35af95b`, as in the report |
| Kit | v0.2.0, commit `26d777f84032aab4535f20f4f413cceb1cbdb7ff`; the hashes of the kit tarball and of the release asset in the report are correct |
| Platform | linux/arm64 on Apple silicon; the base-image manifest in the report is the arm64 entry of the pinned base image |

## 2. Technical package validity

- `verify-return.sh` from a clean checkout of v0.2.0 exits with 0 and prints
  `PASS_RETURN_PACKAGE_VALID`. All 11 files listed in `RETURN-SHA256SUMS` match.
- `verify_return.py` leaves some receipt fields to the hash list. One of them, `applicability`,
  decides whether a verdict is compared with the expected one. We recomputed `source_tree`,
  `dependency_material` and `build` from the 2 pinned commits and the files of the kit, checked that
  `receipt_id` fits the run time, and compared every other field that does not depend on the run
  with the reference return. We found no difference.
- The 3 controls in the report give the same results here. The untouched return passes. A changed
  evidence hash is rejected by `verify_return.py`. A changed `source_tree` passes
  `verify_return.py` and is rejected by `sha256sum -c`.
- The times in the JUnit files, the build logs and the receipts fit the run window in the report,
  21:05:51 to 21:31:21 UTC.
- The report states that the image was built with the legacy builder, and that the last check ran
  inside the kit image instead of on the host.
- The report gives 4 notes on the kit. All 4 are right. The READMEs of v0.2.1 state them, and
  `verify_release.py` closes the one on unchecked fields for the returns recorded here.

## 3. Independence provenance

- Both receipts state `independent-third-party-run` and `independent_of_tyche=true`, with the
  relationship "no affiliation with Tyche".
- Tyche controlled neither the host nor the execution.
- The controller develops an OpenID4VP verifier of its own and offers it in the report as a further
  stack for the kit. It is not one of the 2 stacks run.
- The history of the 2 pinned commits holds no commit by the controller. The controller reported a
  test flaw in the European Commission verifier endpoint on 11 October 2026, before the run, and a
  test change by the controller was merged there on 15 October 2026.
- The controller reports that the run was carried out with AI-agent assistance, and that the 3
  controls were re-run by a second review from a separately fetched copy of the kit.
- We did not check the controller's identity beyond the public GitHub accounts.

These points rest on the controller's statements, on public records and on our own knowledge that
this run was not ours. A return cannot prove who ran it.

## 4. Comparison with the reference run

- All 12 verdicts and raw reasons equal those of the Tyche-controlled run of 12 August 2026.
- 8 observations are in scope and match the expected verdict. The other 4 are key-binding
  properties that the selected walt.id policy does not consume; it accepts them, as in the
  reference run, and they are not assessed.
- The architecture (aarch64, x86_64 in the reference run), the kernel, the image ID, the times and
  the raw logs differ.
- The walt.id pin names 2 SNAPSHOT versions. The repository metadata, read on 21 December 2026,
  dates their last builds to 17 March 2025 (`cose-java`) and 19 May 2026 (`kotlinx-serialization`),
  before both runs. The returns do not record the resolved artifacts, so equality of all dependency
  bytes is not shown.

## 5. What the return covers

- It repeats 12 of the 18 observations of the decision-scope census: the EC and walt.id entry
  points on 6 inputs. The first 2 inputs are also the common presentation and its variant with an
  invalid issuer signature.
- It covers nothing else in this packet: not Multipaz, the 36-vector experiment, the mutation
  analysis or the lifecycle vectors.
- Both runs use the same inputs, test sources and expected verdicts. The agreement shows that the
  result can be repeated on another platform and, by the controller's statement, by another party.
  It does not test the expected verdicts themselves.

## 6. Public use

- The report permits including the return in a release or paper and naming Khaklin Technologies as
  its controller.
- The privacy rules of `verify_release.py` pass on all 12 files.
