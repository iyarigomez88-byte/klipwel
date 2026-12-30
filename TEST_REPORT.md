test_aead_tamper_and_aad (test_core.CoreTests.test_aead_tamper_and_aad) ... ok
test_clipboard_opt_in_and_filter (test_core.CoreTests.test_clipboard_opt_in_and_filter) ... ok
test_config_roundtrip (test_core.CoreTests.test_config_roundtrip) ... ok
test_config_validation_and_repair (test_core.CoreTests.test_config_validation_and_repair) ... ok
test_dedup_and_retention (test_core.CoreTests.test_dedup_and_retention) ... ok
test_doctor_no_private_payload (test_core.CoreTests.test_doctor_no_private_payload) ... ok
test_encryption_at_rest (test_core.CoreTests.test_encryption_at_rest) ... ok
test_no_key_regeneration (test_core.CoreTests.test_no_key_regeneration) ... ok
test_nonce_unique (test_core.CoreTests.test_nonce_unique) ... ok
test_notes_crud_search_pin (test_core.CoreTests.test_notes_crud_search_pin) ... ok
test_retention_age (test_core.CoreTests.test_retention_age) ... ok
test_wrong_key (test_core.CoreTests.test_wrong_key) ... ok
test_dpapi_roundtrip (test_windows.WindowsTests.test_dpapi_roundtrip) ... skipped 'Requires Windows DPAPI'
test_persisted_key (test_windows.WindowsTests.test_persisted_key) ... skipped 'Requires Windows DPAPI'

----------------------------------------------------------------------
Ran 14 tests in 0.014s

OK (skipped=2)

Environment: Linux, Python 3.12.16. 12 passed; 2 skipped (Windows DPAPI).
PySide6 unavailable in the execution environment; no GUI, native Windows hook,
PowerShell scripts, distribution build, clipboard integration or physical click tested.
Doctor reports dependency FAIL for PySide6 here, as expected. Compile check passed.
