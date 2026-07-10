# Updating SALT With a New Dataset

This guide documents the update workflow for this local `py-salt` codebase.
It is based on the current implementation under `taxonomy/salt/py-salt`.

## 1. Overview

`py-salt` represents SALT with one aggregate mapping table and one cached
hierarchy file:

- `assets/salt_event_mapping.tsv`: the authoritative local mapping table used
  by the package.
- `assets/salt_event_roots.json`: a cached nested hierarchy generated from the
  mapping table.
- `py_salt/dataset_info.py`: registry and descriptive metadata for mapped
  datasets.
- `py_salt/event_mapping.py`: SALT-specific explorer. `EventExplorer()` loads
  the two asset files by default.
- `py_salt/mapping_manager.py`: generic mapping, hierarchy, search, filtering,
  and plotting logic.
- `setup.py`: package installation metadata and package-data inclusion.

The package does not use one mapping file per dataset. To add a dataset, append
rows to `assets/salt_event_mapping.tsv`, register the dataset in
`py_salt/dataset_info.py`, regenerate or validate `assets/salt_event_roots.json`,
and verify installation includes the asset files.

## 2. Prerequisites

Before adding a dataset, inspect:

- the official dataset class list, vocabulary, and documentation;
- any hierarchy or parent-child relationships supplied by the dataset;
- existing SALT labels in `assets/salt_event_mapping.tsv`;
- existing dataset registrations in `py_salt/dataset_info.py`;
- the SALT paper, especially label standardization, accurate aggregation, and
  hierarchy expansion.

Use the project virtual environment for all checks:

```bash
cd /Users/stefano/Documents/gpat_framework
./.venv/bin/python -m pip install -e ./taxonomy/salt/py-salt
```

## 3. Required Source Metadata

Collect the following source material from the new dataset:

- canonical dataset name;
- stable short mapping identifier to use in the TSV `dataset` column;
- official class identifiers, if available;
- official class label names exactly as published;
- class hierarchy, if available;
- subset relationship to another mapped dataset, if any;
- dataset URL;
- dataset description;
- source audio description, if relevant.

The current TSV stores only `standard_event`, `dataset_label`, and `dataset`.
It does not store external class ids. Keep class ids in a separate derived
reference file if they are needed for traceability.

## 4. Mapping Decisions

Every row in `assets/salt_event_mapping.tsv` has this schema:

```text
standard_event<TAB>dataset_label<TAB>dataset
```

Column meanings:

- `standard_event`: SALT standardized label. Current convention uses lowercase
  text with underscores instead of spaces.
- `dataset_label`: original/default class label from the source dataset.
- `dataset`: short dataset mapping identifier, for example `AudioSet`,
  `Esc50`, `UrbanSound8k`, or `VggSound`.

The SALT paper defines the local semantics:

- labels from different datasets that describe the same acoustic event map to
  the same standardized label;
- a dataset label can map to multiple standard labels when it contributes to
  hierarchy levels or multiple compatible aggregation targets;
- standard labels can have many dataset labels across datasets;
- when a source label combines acoustically similar sources, SALT may preserve
  the combination with an `or` standard label, as in
  `railroad_car_or_train_wagon`;
- when a source label combines acoustically distinct events, map to the finest
  standard label that avoids incorrect aggregation. The paper gives the SONYC
  `dog-barking-whining` case as a broader `dog` mapping rather than a specific
  barking or whining mapping.

## 5. Files To Create

No new mapping file is required by the current implementation.

Create separate derived documentation files only when needed for traceability,
for example:

- `assets/<dataset>_mapping_notes.md` for ambiguous mapping decisions;
- `assets/<dataset>_source_labels.tsv` for source ids and official labels.

These files are not loaded by the current package unless code is added for
them. If they must be included in an installed package, update `setup.py`
package data accordingly.

## 6. Files To Modify

Modify these files for a normal dataset integration:

1. `assets/salt_event_mapping.tsv`
   Add rows for the dataset mapping.

2. `py_salt/dataset_info.py`
   Add a `DatasetInformer` subclass and register the class name in `__all__`.

3. `assets/salt_event_roots.json`
   Regenerate or validate the cached hierarchy after mapping changes.

4. `README.md`
   Add the dataset to the user-facing mapped dataset list.

5. `setup.py`
   Only modify if new package-data files were added.

6. `UPDATE_SALT_GUIDE.md`
   Update this guide if the integration process changes.

## 7. TSV Format And Structural Rules

The TSV must have exactly this header:

```text
standard_event	dataset_label	dataset
```

Rules:

- keep tab separation;
- do not add comma-separated or JSON content inside the structural columns;
- preserve original dataset label spelling in `dataset_label`;
- use one mapping relationship per row;
- do not insert blank spacer rows;
- leave semantic duplicates in place until their purpose is reviewed;
- do not reorder existing mappings unless there is a specific maintenance
  reason.

Rows with all three fields empty are structurally invalid and can be removed.
Rows with a standard event and dataset but an empty dataset label are not
equivalent to blank rows; review them explicitly before removal.

## 8. Dataset Identifiers

The `dataset` column must use the same identifier expected by package APIs.
Examples from the current mapping include:

- `AudioSet`
- `AudioSetStrong`
- `Freesound50k`
- `Esc50`
- `UrbanSound8k`
- `VggSound`

Register the same identifier in `py_salt/dataset_info.py` as
`DatasetInformer.mapping_id`. The user-facing `DatasetInformer.name` can be a
longer human-readable name.

Current caveat: `assets/salt_event_mapping.tsv` contains `NoisenseDb`, but the
current `dataset_info.py` registry does not define a `NoisenseDb` class. Avoid
adding new datasets with this mismatch.

## 9. Dataset Label Names

Use official dataset labels exactly. Do not silently normalize punctuation,
case, or separators in the `dataset_label` column. The helper
`general_utils.standardize_string()` is used only as a lookup convenience in
`get_std_label_from_dataset_label()`.

If the source dataset has both ids and display names, keep display names in the
TSV and record ids in a separate traceability file.

## 10. Hierarchy Information

The current hierarchy is not stored as explicit edges in the TSV. Instead,
`MappingExplorer.generate_taxonomy_roots()` infers hierarchy from set inclusion:

- `get_coarse_labels_for_std_label()` treats another standard label as coarser
  when the current label's dataset labels are a subset of the other label's
  dataset labels.
- `get_fine_labels_for_std_label()` treats another standard label as finer when
  the other label's dataset labels are a subset of the current label's dataset
  labels.
- root labels are standard labels with no coarser labels.

Because of this design, adding or removing rows can alter inferred hierarchy.
Validate parent, child, sibling, and path queries after every mapping update.

## 11. Mapping Cardinality

Supported cardinalities in the current implementation:

- one standard label to many dataset labels:
  `get_mapping_for_std_label()` returns a dictionary keyed by dataset;
- one dataset label to many standard labels:
  repeated TSV rows support ancestor and aggregation mappings;
- many dataset labels to one standard label:
  common case for cross-dataset aggregation;
- duplicate triples:
  currently present in the source data and not automatically removed by the
  loader.

`get_std_label_from_dataset_label()` resolves a dataset label to one standard
label by selecting among matching standard labels using the smallest number of
dataset labels associated with that standard label. This is a heuristic in the
local code and should be checked for ambiguous new labels.

## 12. Ambiguous And Unmatched Labels

For every source label:

- map to an existing SALT standard label when scientifically defensible;
- add a new standard label only when existing labels cannot cover the source
  label without losing meaning or causing incorrect aggregation;
- document ambiguous decisions in a notes file;
- do not add placeholder rows with an empty `dataset_label`;
- do not map unmatched labels to `other` unless the dataset definition and SALT
  semantics justify that choice.

## 13. API Integration

Add a dataset class to `py_salt/dataset_info.py`:

```python
class NewDataset(DatasetInformer):
  def __init__(self) -> None:
    super().__init__(
      name='New Dataset',
      mapping_id='NewDataset',
      url='https://example.org/new-dataset',
      subset_of=None,
      description='Short dataset description.',
      source_audio=None
    )
```

Then add `NewDataset` to `__all__`.

Verify:

```python
from py_salt import dataset_info

assert 'NewDataset' in dataset_info.get_mapped_dataset()
assert dataset_info.NewDataset().mapping_id == 'NewDataset'
```

Also verify the mapping APIs:

```python
from py_salt.event_mapping import EventExplorer

e = EventExplorer()
assert 'NewDataset' in e.get_mapped_datasets()
e.get_default_labels_for_dataset('NewDataset')
```

## 14. Package Data Inclusion

`EventExplorer()` loads default assets from:

```text
Path(py_salt/event_mapping.py).parent.parent / "assets"
```

An installed package must therefore include `assets/salt_event_mapping.tsv` and
`assets/salt_event_roots.json` beside the installed `py_salt` package. If new
runtime data files are added, update `setup.py` so they are included in
installation.

## 15. Validation Steps

Run structural TSV validation:

```bash
./.venv/bin/python - <<'PY'
import csv
from pathlib import Path

p = Path('taxonomy/salt/py-salt/assets/salt_event_mapping.tsv')
rows = list(csv.reader(p.open(newline='', encoding='utf-8'), delimiter='\t'))
assert rows[0] == ['standard_event', 'dataset_label', 'dataset']
assert all(len(row) == 3 for row in rows[1:])
print('rows:', len(rows) - 1)
PY
```

Run loader validation:

```bash
cd /Users/stefano/Documents/gpat_framework
./.venv/bin/python - <<'PY'
from py_salt.event_mapping import EventExplorer

e = EventExplorer()
print(len(e.map_df), len(e.get_mapped_datasets()))
print(e.get_mapping_for_std_label('car_horn'))
PY
```

Regenerate roots only after reviewing the hierarchy impact:

```python
from py_salt.event_mapping import EventExplorer

e = EventExplorer()
e.generate_taxonomy_roots()
```

Because `generate_taxonomy_roots()` overwrites `assets/salt_event_roots.json`
after confirmation when the file exists, review the generated diff before
keeping it.

## 16. Tests

The current local `py-salt` tree does not contain a test suite. Add focused
tests when integrating a dataset. Minimum checks:

- import `py_salt`;
- initialize `EventExplorer()`;
- verify the new dataset appears in `e.get_mapped_datasets()`;
- verify `get_default_labels_for_dataset('<DatasetId>')`;
- verify representative `get_mapping_for_std_label()` results;
- verify representative `get_mapping_for_dataset_label()` results;
- verify `get_paths_to_label()` for any new standard labels;
- verify `dataset_info.get_mapped_dataset()` includes the new registry class.

## 17. Installation Verification

Verify regular and editable installation from outside the repository, so imports
do not succeed only because the current working directory leaks onto
`sys.path`.

```bash
cd /Users/stefano/Documents/gpat_framework
./.venv/bin/python -m pip install ./taxonomy/salt/py-salt
cd /private/tmp
/Users/stefano/Documents/gpat_framework/.venv/bin/python - <<'PY'
from pathlib import Path
from py_salt.event_mapping import EventExplorer
import py_salt

e = EventExplorer()
print(Path(py_salt.__file__).resolve())
print(len(e.map_df), e.get_mapped_datasets()[:5])
PY
```

Editable mode:

```bash
cd /Users/stefano/Documents/gpat_framework
./.venv/bin/python -m pip install -e ./taxonomy/salt/py-salt
```

## 18. Backward-Compatibility Checks

Before finishing:

- confirm existing standard labels still resolve;
- confirm existing dataset identifiers still resolve;
- confirm `EventExplorer()` works without explicit asset paths;
- confirm `from py_salt import event_mapping, dataset_info` works;
- confirm installed package access to `assets/salt_event_mapping.tsv`;
- do not change public method names or return shapes unless explicitly planned.

## 19. Common Failure Modes

- `ModuleNotFoundError: No module named 'py_salt'`
  Usually caused by package discovery not including `py_salt`.

- `AssertionError` in `EventExplorer.__init__`
  The installed layout does not include `assets/` beside `py_salt/`.

- `ValueError: Dataset ... not found in mapping`
  The dataset identifier passed to APIs does not exactly match the TSV
  `dataset` column.

- New dataset appears in `EventExplorer.get_mapped_datasets()` but not in
  `dataset_info.get_mapped_dataset()`
  The TSV was updated but `dataset_info.py` was not registered.

- Hierarchy paths change unexpectedly
  The inferred hierarchy depends on set inclusion across mapped dataset labels.

- Plotting methods fail because `pygraphviz` is missing
  The README documents installing `pygraphviz` separately. Non-plotting mapping
  APIs do not require it at import time.

## 20. Completion Checklist

- [ ] Official dataset labels and metadata collected.
- [ ] Mapping decisions reviewed against SALT semantics.
- [ ] Ambiguous and unmatched labels documented.
- [ ] `assets/salt_event_mapping.tsv` updated with tab-separated rows.
- [ ] No blank TSV spacer rows added.
- [ ] `py_salt/dataset_info.py` class added.
- [ ] New dataset class added to `__all__`.
- [ ] `README.md` updated.
- [ ] Hierarchy impact reviewed.
- [ ] `assets/salt_event_roots.json` regenerated or validated.
- [ ] Package data updated if new runtime files were added.
- [ ] Imports verified from outside the repository.
- [ ] Regular install verified.
- [ ] Editable install verified.
- [ ] Existing representative mappings still work.
