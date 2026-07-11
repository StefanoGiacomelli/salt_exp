"""Broad Sound Taxonomy to SALT mapping utilities."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable

import pandas as pd


RELATION_VOCABULARY = {
  'exact_equivalent',
  'narrower_than_salt',
  'broader_than_salt',
  'overlap',
  'multiple_possible',
  'unresolved',
}

REVIEW_STATUS_VOCABULARY = {
  'reviewed',
  'needs_expert_review',
  'unresolved',
}

SUPPORTED_BST_TAXONOMY_VERSIONS = {
  'BST-2026-04-08-shared',
}

REQUIRED_COLUMNS = [
  'bst_taxonomy_version',
  'bsd_dataset_versions',
  'bst_class_key',
  'bst_class_idx',
  'bst_class_key_long',
  'bst_parent_key',
  'bst_parent_label',
  'bst_level',
  'bst_label',
  'bst_description',
  'salt_event_id',
  'salt_event_label',
  'relation',
  'review_status',
  'evidence',
  'notes',
]


class BstSaltMapper:
  """Resolver and validator for Broad Sound Taxonomy mappings on SALT.

  The mapping asset is intentionally richer than SALT's three-column
  dataset mapping because BST/BSD classes have stable class IDs, explicit
  hierarchy, relation types, and unresolved categories.
  """

  relation_vocabulary = RELATION_VOCABULARY
  review_status_vocabulary = REVIEW_STATUS_VOCABULARY

  def __init__(self,
               mapping_file_path: str | os.PathLike | None = None,
               salt_mapping_file_path: str | os.PathLike | None = None,
               salt_roots_file_path: str | os.PathLike | None = None):
    assets_dir_path = Path(__file__).parent.parent / 'assets'

    if mapping_file_path is None:
      mapping_file_path = assets_dir_path / 'bst_salt_mapping.tsv'
    if salt_mapping_file_path is None:
      salt_mapping_file_path = assets_dir_path / 'salt_event_mapping.tsv'
    if salt_roots_file_path is None:
      salt_roots_file_path = assets_dir_path / 'salt_event_roots.json'

    self.mapping_file_path = Path(mapping_file_path)
    self.salt_mapping_file_path = Path(salt_mapping_file_path)
    self.salt_roots_file_path = Path(salt_roots_file_path)

    self.map_df = self._load_mapping()
    self.salt_labels = self._load_salt_labels()
    self._salt_ancestors = None

  def _load_mapping(self) -> pd.DataFrame:
    if not self.mapping_file_path.is_file():
      raise FileNotFoundError(f'BST-SALT mapping file not found: {self.mapping_file_path}')

    map_df = pd.read_csv(self.mapping_file_path, sep='\t', dtype=str)
    map_df = map_df.fillna('')
    return map_df

  def _load_salt_labels(self) -> set[str]:
    if not self.salt_mapping_file_path.is_file():
      raise FileNotFoundError(f'SALT mapping file not found: {self.salt_mapping_file_path}')

    salt_df = pd.read_csv(self.salt_mapping_file_path, sep='\t', dtype=str)
    return set(salt_df['standard_event'].dropna().unique())

  @staticmethod
  def _records(df: pd.DataFrame) -> list[dict]:
    return df.fillna('').to_dict(orient='records')

  def get_mapping_for_bst_id(self,
                             bst_class_key: str,
                             mapped_only: bool = False) -> list[dict]:
    """Return mapping records for a BST class key such as ``fx-v``."""
    rows = self.map_df.loc[self.map_df['bst_class_key'] == bst_class_key]
    if rows.empty:
      raise ValueError(f'BST class key "{bst_class_key}" is not present in the mapping')
    if mapped_only:
      rows = rows.loc[rows['salt_event_id'] != '']
    return self._records(rows)

  def get_mapping_for_bst_label(self,
                                bst_label: str,
                                mapped_only: bool = False,
                                case_sensitive: bool = False) -> list[dict]:
    """Return mapping records for a BST display label.

    Labels such as ``Other`` are intentionally non-unique in BST, so this
    method may return records for multiple source class keys.
    """
    labels = self.map_df['bst_label']
    if case_sensitive:
      rows = self.map_df.loc[labels == bst_label]
    else:
      rows = self.map_df.loc[labels.str.casefold() == bst_label.casefold()]

    if rows.empty:
      raise ValueError(f'BST label "{bst_label}" is not present in the mapping')
    if mapped_only:
      rows = rows.loc[rows['salt_event_id'] != '']
    return self._records(rows)

  def resolve_bst_id_to_salt_ids(self,
                                 bst_class_key: str,
                                 mapped_only: bool = True) -> list[str]:
    """Resolve a BST class key to SALT event IDs."""
    rows = self.get_mapping_for_bst_id(bst_class_key, mapped_only=mapped_only)
    return sorted({row['salt_event_id'] for row in rows if row['salt_event_id']})

  def resolve_bst_label_to_salt_ids(self,
                                    bst_label: str,
                                    mapped_only: bool = True,
                                    case_sensitive: bool = False) -> list[str]:
    """Resolve a BST display label to SALT event IDs."""
    rows = self.get_mapping_for_bst_label(
      bst_label,
      mapped_only=mapped_only,
      case_sensitive=case_sensitive,
    )
    return sorted({row['salt_event_id'] for row in rows if row['salt_event_id']})

  def batch_resolve_bst_ids(self,
                            bst_class_keys: Iterable[str],
                            mapped_only: bool = True) -> dict[str, list[str]]:
    """Resolve multiple BST class keys to SALT event IDs."""
    return {
      key: self.resolve_bst_id_to_salt_ids(key, mapped_only=mapped_only)
      for key in bst_class_keys
    }

  def get_unmapped_labels(self) -> list[dict]:
    """Return source classes explicitly marked as unresolved."""
    rows = self.map_df.loc[
      (self.map_df['salt_event_id'] == '') |
      (self.map_df['relation'] == 'unresolved')
    ]
    return self._records(rows.drop_duplicates(subset=['bst_class_key']))

  def get_mapping_statistics(self) -> dict:
    """Return source-level and row-level mapping summary statistics."""
    source_groups = self.map_df.groupby('bst_class_key', dropna=False)
    source_relation_sets = source_groups['relation'].apply(lambda values: set(values))
    mapped_targets = source_groups['salt_event_id'].apply(
      lambda values: sorted({value for value in values if value})
    )

    return {
      'total_bst_labels': int(source_groups.ngroups),
      'mapping_rows': int(len(self.map_df)),
      'mapped_bst_labels': int(sum(bool(targets) for targets in mapped_targets)),
      'unmapped_bst_labels': int(sum(not bool(targets) for targets in mapped_targets)),
      'multi_target_bst_labels': int(sum(len(targets) > 1 for targets in mapped_targets)),
      'ambiguous_bst_labels': int(sum(
        bool(relations & {'overlap', 'multiple_possible', 'unresolved'})
        for relations in source_relation_sets
      )),
      'relation_rows': {
        key: int(value)
        for key, value in self.map_df['relation'].value_counts().sort_index().items()
      },
      'review_status_rows': {
        key: int(value)
        for key, value in self.map_df['review_status'].value_counts().sort_index().items()
      },
    }

  def validate_bsd_metadata(self, metadata_file_path: str | os.PathLike) -> dict:
    """Validate that a BSD metadata CSV uses class keys known to this mapping."""
    metadata_path = Path(metadata_file_path)
    metadata_df = pd.read_csv(metadata_path, dtype=str)
    required = {'class', 'class_idx', 'class_top'}
    missing_columns = sorted(required - set(metadata_df.columns))
    known_keys = set(self.map_df['bst_class_key'])
    unknown_classes = sorted(set(metadata_df.get('class', pd.Series(dtype=str)).dropna()) - known_keys)

    class_idx_mismatches = []
    if not missing_columns:
      class_idx_by_key = self.map_df.drop_duplicates('bst_class_key').set_index('bst_class_key')['bst_class_idx']
      for key, expected_idx in class_idx_by_key.items():
        actual = set(metadata_df.loc[metadata_df['class'] == key, 'class_idx'].dropna())
        if actual and actual != {expected_idx}:
          class_idx_mismatches.append({
            'bst_class_key': key,
            'expected_class_idx': expected_idx,
            'metadata_class_idx_values': sorted(actual),
          })

    return {
      'metadata_file_path': str(metadata_path),
      'rows': int(len(metadata_df)),
      'missing_columns': missing_columns,
      'unknown_classes': unknown_classes,
      'class_idx_mismatches': class_idx_mismatches,
      'valid': not missing_columns and not unknown_classes and not class_idx_mismatches,
    }

  def validate(self) -> dict:
    """Validate mapping asset schema, SALT targets, relations, and hierarchy."""
    errors = []
    warnings = []

    missing_columns = [col for col in REQUIRED_COLUMNS if col not in self.map_df.columns]
    if missing_columns:
      errors.append({'type': 'missing_columns', 'columns': missing_columns})
      return {'valid': False, 'errors': errors, 'warnings': warnings}

    unknown_versions = sorted(set(self.map_df['bst_taxonomy_version']) -
                              SUPPORTED_BST_TAXONOMY_VERSIONS)
    if unknown_versions:
      errors.append({'type': 'unsupported_bst_taxonomy_versions',
                     'versions': unknown_versions})

    malformed_rows = []
    for idx, row in self.map_df.iterrows():
      for col in REQUIRED_COLUMNS:
        if col in {'bst_parent_key', 'bst_parent_label', 'salt_event_id',
                   'salt_event_label', 'notes'}:
          continue
        if row[col] == '':
          malformed_rows.append({'row': int(idx), 'column': col})
    if malformed_rows:
      errors.append({'type': 'malformed_rows', 'rows': malformed_rows})

    invalid_relations = sorted(set(self.map_df['relation']) - RELATION_VOCABULARY)
    if invalid_relations:
      errors.append({'type': 'invalid_relations', 'relations': invalid_relations})

    invalid_statuses = sorted(set(self.map_df['review_status']) - REVIEW_STATUS_VOCABULARY)
    if invalid_statuses:
      errors.append({'type': 'invalid_review_statuses', 'review_statuses': invalid_statuses})

    invalid_salt_targets = sorted(
      target for target in set(self.map_df['salt_event_id'])
      if target and target not in self.salt_labels
    )
    if invalid_salt_targets:
      errors.append({'type': 'invalid_salt_targets', 'salt_event_ids': invalid_salt_targets})

    duplicate_rows = self.map_df.loc[
      self.map_df.duplicated(
        subset=['bst_class_key', 'salt_event_id', 'relation'],
        keep=False,
      )
    ]
    if not duplicate_rows.empty:
      errors.append({
        'type': 'duplicate_mapping_rows',
        'rows': self._records(duplicate_rows),
      })

    inconsistent_source_rows = []
    source_identity_columns = [
      'bst_taxonomy_version',
      'bsd_dataset_versions',
      'bst_class_idx',
      'bst_class_key_long',
      'bst_parent_key',
      'bst_parent_label',
      'bst_level',
      'bst_label',
      'bst_description',
    ]
    for key, group in self.map_df.groupby('bst_class_key'):
      for col in source_identity_columns:
        if group[col].nunique(dropna=False) > 1:
          inconsistent_source_rows.append({'bst_class_key': key, 'column': col})
    if inconsistent_source_rows:
      errors.append({'type': 'inconsistent_source_rows', 'rows': inconsistent_source_rows})

    unresolved_with_targets = self.map_df.loc[
      (self.map_df['relation'] == 'unresolved') & (self.map_df['salt_event_id'] != '')
    ]
    if not unresolved_with_targets.empty:
      errors.append({
        'type': 'unresolved_rows_with_targets',
        'rows': self._records(unresolved_with_targets),
      })

    mapped_without_targets = self.map_df.loc[
      (self.map_df['relation'] != 'unresolved') & (self.map_df['salt_event_id'] == '')
    ]
    if not mapped_without_targets.empty:
      errors.append({
        'type': 'mapped_rows_without_targets',
        'rows': self._records(mapped_without_targets),
      })

    warnings.extend(self._validate_hierarchy())

    return {
      'valid': not errors,
      'errors': errors,
      'warnings': warnings,
      'statistics': self.get_mapping_statistics(),
    }

  def _validate_hierarchy(self) -> list[dict]:
    warnings = []
    source_rows = self.map_df.drop_duplicates('bst_class_key').set_index('bst_class_key')
    targets_by_source = self.map_df.groupby('bst_class_key')['salt_event_id'].apply(
      lambda values: sorted({value for value in values if value})
    ).to_dict()

    for source_key, row in source_rows.iterrows():
      parent_key = row['bst_parent_key']
      if not parent_key:
        continue
      parent_targets = targets_by_source.get(parent_key, [])
      child_targets = targets_by_source.get(source_key, [])

      if parent_targets and not child_targets:
        warnings.append({
          'type': 'mapped_parent_with_unmapped_child',
          'parent_bst_class_key': parent_key,
          'child_bst_class_key': source_key,
        })
      if child_targets and not parent_targets:
        warnings.append({
          'type': 'unmapped_parent_with_mapped_child',
          'parent_bst_class_key': parent_key,
          'child_bst_class_key': source_key,
        })

      for parent_target in parent_targets:
        for child_target in child_targets:
          if child_target == parent_target:
            continue
          if not self._is_salt_descendant(child_target, parent_target):
            warnings.append({
              'type': 'child_target_not_descendant_of_parent_target',
              'parent_bst_class_key': parent_key,
              'child_bst_class_key': source_key,
              'parent_salt_event_id': parent_target,
              'child_salt_event_id': child_target,
            })

    for parent_key, child_group in source_rows.loc[source_rows['bst_parent_key'] != ''].groupby('bst_parent_key'):
      child_targets = {}
      for child_key in child_group.index:
        for target in targets_by_source.get(child_key, []):
          child_targets.setdefault(target, []).append(child_key)
      for target, child_keys in child_targets.items():
        if len(child_keys) > 1:
          warnings.append({
            'type': 'bsd_siblings_collapse_to_same_salt_target',
            'parent_bst_class_key': parent_key,
            'salt_event_id': target,
            'child_bst_class_keys': sorted(child_keys),
          })

    return warnings

  def _is_salt_descendant(self, child: str, ancestor: str) -> bool:
    if child == ancestor:
      return True
    if self._salt_ancestors is None:
      self._salt_ancestors = self._build_salt_ancestor_map()
    return ancestor in self._salt_ancestors.get(child, set())

  def _build_salt_ancestor_map(self) -> dict[str, set[str]]:
    import json

    with self.salt_roots_file_path.open('r', encoding='utf-8') as json_file:
      roots = json.load(json_file)

    ancestors: dict[str, set[str]] = {}

    def walk(node, parent_stack):
      if isinstance(node, dict):
        for key, value in node.items():
          ancestors.setdefault(key, set()).update(parent_stack)
          walk(value, parent_stack + [key])

    walk(roots, [])
    return ancestors


BsdSaltMapper = BstSaltMapper
