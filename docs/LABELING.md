# Adding real policies to the golden set

Use only **public** policy wordings (insurer websites publish prospectus / policy wording PDFs). Never use a real person's policy.

1. Save the PDF (or its text with `=== PAGE n ===` markers) under `data/real/` and note its source URL in the golden file.
2. Run `python -m policy_decoder.cli <file>` once to see the model's draft answers. Do **not** copy them as the label.
3. Read the policy yourself and write `tests/golden/<name>.golden.json`:
   `{"policy": "data/real/<name>.pdf", "source_url": "...", "expected": {"co_pay": "20%", "room_rent_limit": null, ...}}`
   Use `null` when the policy does not state the field. Expected values should be a short substring of the policy's own wording.
4. Have a second person review the labels (domain expert review) before trusting any accuracy number.
5. Record the model's answers for CI replay: `tests/golden/<name>.fake.json`, then commit only if the policy is freely redistributable.
6. Report accuracy only from `--live` runs on real policies, with the failures listed.
