import os
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
PY_SALT_ROOT = ROOT / 'taxonomy' / 'salt' / 'py-salt'
sys.path.insert(0, str(PY_SALT_ROOT))

os.environ.setdefault('MPLCONFIGDIR', str(ROOT / '.tmp_matplotlib'))

from py_salt import BstSaltMapper, EventExplorer


class BstSaltMapperTest(unittest.TestCase):

  @classmethod
  def setUpClass(cls):
    cls.mapper = BstSaltMapper()

  def test_existing_salt_event_explorer_still_loads(self):
    explorer = EventExplorer()
    self.assertIn('AudioSet', explorer.get_mapped_datasets())
    self.assertIn('music', explorer.roots)

  def test_mapping_asset_validates(self):
    report = self.mapper.validate()
    self.assertTrue(report['valid'], report)
    self.assertEqual(report['statistics']['total_bst_labels'], 33)
    self.assertGreater(report['statistics']['unmapped_bst_labels'], 0)

  def test_id_resolution(self):
    self.assertEqual(self.mapper.resolve_bst_id_to_salt_ids('fx-v'), ['vehicle'])
    self.assertEqual(self.mapper.resolve_bst_id_to_salt_ids('fx-ex'), [])

  def test_label_resolution_handles_non_unique_labels(self):
    salt_ids = self.mapper.resolve_bst_label_to_salt_ids('Other')
    self.assertIn('music', salt_ids)
    self.assertIn('musical_instrument', salt_ids)
    self.assertIn('speech', salt_ids)

  def test_ambiguous_multi_target_case(self):
    records = self.mapper.get_mapping_for_bst_id('is-s')
    self.assertEqual({record['relation'] for record in records}, {'multiple_possible'})
    self.assertEqual(
      {record['salt_event_id'] for record in records},
      {'plucked_string_instrument', 'bowed_string_instrument', 'harp'},
    )

  def test_unmapped_cases_are_explicit(self):
    unmapped_keys = {record['bst_class_key'] for record in self.mapper.get_unmapped_labels()}
    self.assertIn('fx', unmapped_keys)
    self.assertIn('fx-ex', unmapped_keys)
    self.assertIn('ss-s', unmapped_keys)

  def test_hierarchy_validation_reports_expected_warnings(self):
    warnings = self.mapper.validate()['warnings']
    warning_types = {warning['type'] for warning in warnings}
    self.assertIn('unmapped_parent_with_mapped_child', warning_types)
    self.assertIn('child_target_not_descendant_of_parent_target', warning_types)

  def test_bsd10k_metadata_compatible(self):
    report = self.mapper.validate_bsd_metadata(
      ROOT / 'datasets' / 'BSD10k_meta' / 'metadata' / 'BSD10k_metadata.csv'
    )
    self.assertTrue(report['valid'], report)

  def test_bsd35k_metadata_compatible(self):
    report = self.mapper.validate_bsd_metadata(
      ROOT / 'datasets' / 'BSD35k_meta' / 'metadata' / 'BSD35k-CS_metadata.csv'
    )
    self.assertTrue(report['valid'], report)


if __name__ == '__main__':
  unittest.main()
