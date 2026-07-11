# py-salt Assets

This directory contains local assets loaded by `py-salt`.

- `salt_event_mapping.tsv`: original SALT mapping table used by `EventExplorer`.
- `salt_event_roots.json`: cached SALT hierarchy used by `EventExplorer`.
- `bst_salt_mapping.tsv`: derived Broad Sound Taxonomy (BST/BSD) to SALT
  mapping table used by `BstSaltMapper`.

Do not edit original dataset metadata under `datasets/` when maintaining these
assets. BSD-to-SALT changes must be made in `bst_salt_mapping.tsv` or in a
separate derived review file.

## BST-SALT Mapping Purpose

`bst_salt_mapping.tsv` integrates the Broad Sound Taxonomy on top of SALT
without merging BSD directly into `salt_event_mapping.tsv`.

This separate file is necessary because BSD mappings need information that the
original SALT dataset table cannot store:

- stable BSD/BST class keys such as `fx-v`;
- stable numeric class indices such as `402`;
- source hierarchy information;
- one-to-many or unresolved mappings;
- semantic relation type;
- manual review status;
- evidence and notes for ambiguous decisions.

The mapping is intentionally conservative. A source class can remain unresolved
when the available taxonomy evidence does not support a reliable SALT target.

## TSV Schema

The file must remain tab-separated and must keep this exact header:

```text
bst_taxonomy_version	bsd_dataset_versions	bst_class_key	bst_class_idx	bst_class_key_long	bst_parent_key	bst_parent_label	bst_level	bst_label	bst_description	salt_event_id	salt_event_label	relation	review_status	evidence	notes
```

Column meanings:

- `bst_taxonomy_version`: local identifier for the BST taxonomy version used by
  the mapping.
- `bsd_dataset_versions`: semicolon-separated BSD dataset versions covered by
  the row.
- `bst_class_key`: canonical BST class key, for example `m`, `fx-v`, or `ss-n`.
- `bst_class_idx`: official numeric class index from `BST_description.csv`.
- `bst_class_key_long`: short display path from `BST_description.csv`.
- `bst_parent_key`: parent BST class key for second-level classes. Empty for
  top-level classes.
- `bst_parent_label`: parent BST label for second-level classes. Empty for
  top-level classes.
- `bst_level`: `top` or `second`.
- `bst_label`: official BST label.
- `bst_description`: official BST description.
- `salt_event_id`: SALT standardized event id. Empty only for unresolved rows.
- `salt_event_label`: human-readable SALT label. In the current asset this is
  the same as `salt_event_id`; keep it aligned unless a display-label layer is
  added later.
- `relation`: semantic relation between the BST class and SALT target.
- `review_status`: review state of the row.
- `evidence`: concise source evidence for the mapping decision.
- `notes`: optional caveats, warnings, or expert-review instructions.

## Relation Vocabulary

Use only these relation values:

- `exact_equivalent`: the BST class and SALT target represent the same concept
  at the relevant level of abstraction.
- `narrower_than_salt`: the BST class is a subset of the SALT target.
- `broader_than_salt`: the BST class is broader than the SALT target.
- `overlap`: the concepts overlap, but neither contains the other cleanly.
- `multiple_possible`: the BST class needs more than one SALT target, or the
  best target depends on interpretation.
- `unresolved`: no reliable SALT target is currently assigned.

Do not introduce numerical confidence scores unless a documented scoring
methodology is added. Prefer categorical review status.

## Review Status Vocabulary

Use only these review values:

- `reviewed`: evidence supports the mapping as currently written.
- `needs_expert_review`: the mapping is useful but ambiguous, partial, or
  hierarchy-sensitive.
- `unresolved`: no target is assigned.

Rows marked `unresolved` must have empty `salt_event_id` and `salt_event_label`
fields.

## Maintenance Rules

Before changing a mapping:

1. Inspect the relevant BSD row in `datasets/*/metadata/BST_description.csv`.
2. Inspect the relevant SALT labels in `salt_event_mapping.tsv`.
3. Inspect the SALT hierarchy in `salt_event_roots.json` or through
   `EventExplorer`.
4. Check whether the relationship is exact, broader, narrower, overlapping,
   multi-target, or unresolved.
5. Record evidence in the `evidence` column.
6. Add a caveat in `notes` when hierarchy or semantics are not clean.

Do not make decisions from string similarity alone.

## Correcting An Existing Mapping

To correct a row:

1. Keep the BSD source columns unchanged unless the source metadata has been
   verified to differ.
2. Change `salt_event_id` and `salt_event_label` together.
3. Update `relation` if the semantic relationship changed.
4. Update `review_status`.
5. Rewrite `evidence` so the new decision is auditable.
6. Run validation.

Example validation command from the repository root:

```bash
MPLCONFIGDIR=/private/tmp/gpat_mpl XDG_CACHE_HOME=/private/tmp/gpat_cache .venv/bin/python - <<'PY'
import sys
sys.path.insert(0, 'taxonomy/salt/py-salt')
from py_salt import BstSaltMapper

mapper = BstSaltMapper()
report = mapper.validate()
print(report['valid'])
print(report['errors'])
print(report['statistics'])
PY
```

## Adding A Target To An Existing BSD Class

Some BSD classes validly map to multiple SALT targets. Add one row per target.

Rules:

- duplicate the BSD source columns exactly;
- set a valid SALT target from `salt_event_mapping.tsv`;
- use `multiple_possible` when the target is one of several alternatives;
- use `overlap` when the target is partial but useful;
- explain why the additional target is needed;
- avoid adding targets merely because label names look similar.

After adding a target, run validation and inspect hierarchy warnings.

## Adding A New BSD Class

Only add a new BSD class if a newer official BST release adds it.

Required steps:

1. Preserve the official class key, index, label, parent, description, and
   examples in a derived source note or updated mapping row.
2. Update `bst_taxonomy_version` if the mapping no longer represents the
   current shared version.
3. Add one or more rows if a SALT mapping is defensible.
4. Add one unresolved row if no reliable mapping exists.
5. Update tests or validation examples if the total BST label count changes.

Do not modify original BSD metadata files.

## Deleting A Mapping Row

Delete a row only when one of these is true:

- the row is a duplicate of another row with the same source, target, relation,
  evidence, and notes;
- the target is semantically wrong and no replacement target is defensible;
- the source class no longer exists in the official BST version represented by
  the file.

If the source class still exists but no target is reliable, keep one unresolved
row rather than deleting the source class from the mapping.

## Marking A Class Unresolved

Use an unresolved row when mapping would be scientifically unsafe.

Rules:

- keep the BSD source columns populated;
- leave `salt_event_id` and `salt_event_label` empty;
- set `relation` to `unresolved`;
- set `review_status` to `unresolved`;
- explain the missing evidence or semantic problem in `evidence`;
- use `notes` to describe what expert review would need.

## Hierarchy Review

The validator reports hierarchy warnings, not only hard errors.

Important warning types:

- `unmapped_parent_with_mapped_child`: a BSD parent is unresolved while one or
  more children map to SALT. This is common when a broad BSD top-level category
  crosses multiple SALT branches.
- `mapped_parent_with_unmapped_child`: a BSD parent maps to SALT while one or
  more children remain unresolved.
- `child_target_not_descendant_of_parent_target`: the child target is outside
  the parent target's SALT subtree.
- `bsd_siblings_collapse_to_same_salt_target`: multiple BSD siblings map to
  the same SALT target.

These warnings do not automatically mean the mapping is wrong. They mark cases
that require explicit semantic review.

## Metadata Compatibility Checks

Use `validate_bsd_metadata()` to verify that BSD metadata files use class keys
and class indices known to the mapping:

```python
from py_salt import BstSaltMapper

mapper = BstSaltMapper()
mapper.validate_bsd_metadata(
    'datasets/BSD10k_meta/metadata/BSD10k_metadata.csv'
)
mapper.validate_bsd_metadata(
    'datasets/BSD35k_meta/metadata/BSD35k-CS_metadata.csv'
)
```

## Tests

Run the focused tests from the repository root:

```bash
MPLCONFIGDIR=/private/tmp/gpat_mpl XDG_CACHE_HOME=/private/tmp/gpat_cache .venv/bin/python -m unittest discover -s taxonomy/salt/py-salt/tests -v
```

The tests cover:

- existing SALT import behavior;
- BST mapping validation;
- ID-based resolution;
- label-based resolution;
- ambiguous multi-target mappings;
- explicit unresolved mappings;
- hierarchy warning generation;
- BSD10K metadata compatibility;
- BSD35K-CS metadata compatibility.

