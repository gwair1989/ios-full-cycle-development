# CI

Use only the selected provider. Pin a documented Xcode image at 27.3 or later compatible with the project format. Run the project’s doctor before verification. For CI without a version check, adapt only the first script (Verify Xcode version) of the [CI example](../assets/ci/codemagic.example.yaml). Keep the provider and publishing policy unchanged.

For self-managed installers, [Xcode 27.3](https://developer.apple.com/documentation/xcode-release-notes/xcode-27_3-release-notes) is the last release supporting `.xip`. Use the documented `.aea` extraction workflow for newer releases. Install required missing tooling in an owned directory with pinned versions and integrity checks; reuse compatible installed binaries. Call the same repository verify command and upload raw logs/xcresult even on failure. Only label a file JUnit when valid JUnit XML is actually produced.

Preparing CI YAML is different from connecting a repository, provisioning credentials, publishing an app or observing a remote run. Report this distinction accurately.

For a selected Codemagic distribution workflow, see [codemagic.md](codemagic.md). An IPA/TestFlight pipeline does not replace test or architecture verification.
