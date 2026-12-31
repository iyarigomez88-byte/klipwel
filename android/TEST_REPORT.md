# Android alpha — Test report

Date: 2026-12-31. Product version: 0.1.0-alpha. Android CI tested commit 542d313838f818f869baed7df7edcabc751a1aa4.

| Verification | Result |
| --- | --- |
| Gradle 8.11.1 / JDK 17 / SDK 35 | PASS |
| `:app:testDebugUnitTest` | PASS |
| `:app:lintDebug` | PASS |
| `:app:assembleDebug` | PASS |
| Debug APK artifact upload | PASS |
| Existing Windows/Linux CI matrix | 4/4 jobs successful |

[Android successful CI](https://github.com/iyarigomez88-byte/klipwel/actions/runs/52927882775) · [Debug APK ZIP](https://github.com/iyarigomez88-byte/klipwel/actions/runs/52927882775/artifacts/18314607388) · [Validation reports](https://github.com/iyarigomez88-byte/klipwel/actions/runs/52927882775/artifacts/18314776923).

The first run stopped during SDK setup (obsolete tools installation). The CI workflow was corrected to use the hosted SDK; subsequent Gradle output reported BUILD SUCCESSFUL. The debug APK was uploaded (ZIP size 871,303 bytes, expires 2027-01-14). The tests cover deterministic privacy policy, sensitive filtering, preview limits, suggestion completion and AES-GCM row binding/tamper detection using JVM fixtures.

Not tested physically: Android Keystore in an installed IME, SQLite CRUD/retention on the phone, clipboard lifecycle across apps, actual typing/paste, secure-fields behavior, device/OS variations, layout/accessibility and debug installation. No real phone or emulator was attached. Swipe/autocorrect/personalized learning and cross-device sync are not implemented.

Existing desktop source and data are untouched.
