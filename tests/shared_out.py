"""A long list of product types (or of proven drafts) shared out over several test files, so that each file stays below a minute.

    KINDS = part(all_kinds, 0, 3)       # this file; the other parts are in the files OTHERS names

tests/test_y2_shared_out.py proves for each family that its files together have every type, and none twice."""

FAMILIES = {'och_niche_sweep': 3, 'ccb1_theme_images': 3, 'cxac_visual_qa': 2, 'cxw_product_integration': 7,
            'ccb2_truth_promises': 3, 't1_b_deep_sheets': 6, 'cxz_samples': 4, 'cxn_builder_listings': 3,
            'cxad_listings': 3, 'cxap_buyers': 3}


def files(family):
    """The test files of a family: the old name, then tests/test_y2_<family>_2.py, _3 ..."""
    return ['test_' + family] + [f'test_y2_{family}_{number}' for number in range(2, FAMILIES[family] + 1)]


def part(kinds, number, family):
    return tuple(kinds)[number::FAMILIES[family]]
