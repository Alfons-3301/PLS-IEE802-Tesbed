# AGENTS.md

## Mission
This repository is being reimplemented with strict traceability.

Reference baseline commit:
`476523e53258d7e912a0ea5d530f0346d4ad3a1b`

The goal is to recreate work from that point onward on a new branch with:
1. Small implementation steps.
2. Small, expressive commits.
3. Step-by-step documentation with reasoning.
4. Tests created or updated for every behavioral change.
5. Verified evidence for each step.

## Scope
These rules apply to all contributors (human or AI) working in this repository unless a stricter policy overrides them.

## Mandatory Working Model
Each change must follow this loop:
1. Define one small step.
2. Document intent and reasoning before coding.
3. Implement only that step.
4. Add or update tests.
5. Run verification commands.
6. Record evidence and outcomes.
7. Commit with an expressive message.

No step may skip documentation or verification.

## Branch Strategy
1. Create and use a dedicated reimplementation branch.
2. Keep that branch focused only on reimplementation work from the baseline commit onward.
3. Do not mix unrelated cleanups unless explicitly required by the step and documented.
4. Preserve behavioral parity unless a deliberate change is documented and tested.

Recommended branch name:
`reimpl/from-476523e-traceable`

## Required Artifacts
Create and maintain these files:
1. `docs/reimplementation/PLAN.md`
2. `docs/reimplementation/CHANGELOG.md`
3. `docs/reimplementation/TEST_LOG.md`
4. `docs/reimplementation/steps/` (directory)

Each implementation step must add exactly one file in:
`docs/reimplementation/steps/NNNN-short-title.md`

Step IDs are zero-padded and strictly increasing (`0001`, `0002`, ...).

## Step Document Template (Required)
Each `docs/reimplementation/steps/NNNN-short-title.md` must contain:

1. `Step`: `NNNN`
2. `Date`: `YYYY-MM-DD`
3. `Author`
4. `Objective`: one specific change only
5. `Source Mapping`: source commit(s) or rationale if no direct mapping
6. `Pre-Change Behavior`: what was true before this step
7. `Planned Change`: exact intended delta
8. `Reasoning`: why this approach was chosen
9. `Alternatives Considered`: brief rejected options
10. `Implementation Notes`: files changed and important details
11. `Tests Added/Updated`: precise test names and intent
12. `Verification Commands`: exact commands executed
13. `Verification Results`: pass/fail and short evidence summary
14. `Post-Change Behavior`: what is now true
15. `Risks / Follow-ups`: known limits or future work

## Commit Rules (Pedantic)
1. One commit = one logical step.
2. Commit code and docs together for that step.
3. Commit messages must be explicit and self-contained.
4. Avoid "wip", "misc", "fix stuff", or vague summaries.
5. Keep commits reviewable in one pass.

Recommended commit size guideline:
1. Prefer under ~200 net changed lines.
2. Prefer touching no more than ~5 files, excluding generated files.
3. Split further if reviewer reasoning becomes difficult.

### Commit Message Format (Required)
Use this structure:

```text
reimpl(step-NNNN): short imperative summary

Why:
- reason 1
- reason 2

What:
- concrete change 1
- concrete change 2

Verification:
- <command>: <result>
- <command>: <result>

Source:
- baseline: 476523e53258d7e912a0ea5d530f0346d4ad3a1b
- mapped-from: <source commit(s) or "new">
```

## Testing and Verification Rules
1. Every behavioral change must include tests or a justified update to existing tests.
2. Tests must validate intended behavior, not only execution paths.
3. Prefer writing or updating tests before finalizing implementation.
4. Run focused tests for the modified area.
5. Run broader regression checks when practical.
6. Record all verification commands and outcomes in step docs and `TEST_LOG.md`.
7. If a test cannot be run, document why, impact, and exact follow-up action.

Minimum verification checklist per step:
1. Build or syntax validation for touched components.
2. Targeted tests for changed behavior.
3. At least one negative or edge case for new logic when applicable.

## Documentation Rules
1. Update `PLAN.md` before or at step start.
2. Update step file during implementation, not after the fact.
3. Update `CHANGELOG.md` immediately after commit creation.
4. Use concrete statements; avoid vague summaries.
5. Record rationale for decisions, not just what changed.

## Code Comment Rules
Comments are required for non-obvious logic and must explain intent or constraints.

Required comment contexts:
1. Protocol assumptions and invariants.
2. Numeric constants with domain meaning.
3. Non-trivial algorithm choices.
4. Workarounds and compatibility decisions.

Comment quality requirements:
1. Explain `why`, not only `what`.
2. Stay close to the code they justify.
3. Keep comments synchronized with behavior changes.
4. Remove stale comments in the same step where discovered.

## Traceability Rules
1. Each step must map to source history or explicitly justify divergence.
2. `PLAN.md` must track mapping status for all intended source commits after baseline.
3. Missing mappings must be marked with reason and owner.
4. No silent skips.

Recommended `PLAN.md` columns:
1. Source Commit
2. Source Summary
3. Reimpl Step ID
4. Status (`todo`, `in_progress`, `done`, `skipped`)
5. Notes

## Definition of Done (Per Step)
A step is done only if all are true:
1. Exactly one logical change is implemented.
2. Step document is complete.
3. Tests are added or updated, or justified if impossible.
4. Verification commands were executed and recorded.
5. Commit message follows required format.
6. `CHANGELOG.md` and `TEST_LOG.md` are updated.

## Definition of Done (Reimplementation Effort)
The reimplementation effort is done only if all are true:
1. Planned scope from baseline onward is mapped and closed.
2. Every source commit is mapped, intentionally grouped, or explicitly skipped with reason.
3. Test evidence is present for all behavior-affecting steps.
4. Final docs explain parity status and known differences.

## Explicit Prohibitions
1. No large opaque commits that combine many unrelated changes.
2. No undocumented behavior changes.
3. No "trust me" merges without verification evidence.
4. No skipping tests without written rationale and follow-up.
5. No force-push on shared branches without explicit team approval.

## Practical Defaults
When uncertain, choose the option that improves:
1. Reviewability.
2. Reproducibility.
3. Traceability.
4. Test confidence.

If tradeoffs are necessary, document them in the step file under `Reasoning` and `Risks / Follow-ups`.
