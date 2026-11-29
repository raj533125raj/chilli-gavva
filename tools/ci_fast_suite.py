"""Bounded routine-cycle unit/guard suite; code changes still require every test."""
FAST_MODULES = (
    'tests.test_r22_markdown_currency', 'tests.test_secret_guard', 'tests.test_autofix_control_copy',
    'tests.test_cycle_safety', 'tests.test_atomic_saved_state', 'tests.test_cxea_last_green',
    'tests.test_cxar_test_plan', 'tests.test_cxfb_shallow', 'tests.test_cxde_workflow_order',
    'tests.test_message_diet', 'tests.test_message_receipts', 'tests.test_message_worker_budget',
    'tests.test_ci_parity', 'tests.test_lead_chunk_timeout', 'tests.test_cxl_chunk_isolation',
    'tests.test_w3c_ci_tools', 'tests.test_scheduler', 'tests.test_sanitize_status_restore',
)
