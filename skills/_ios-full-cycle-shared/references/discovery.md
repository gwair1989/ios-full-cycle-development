# Discover the active Xcode project

Inspect applicable AGENTS, CLAUDE, imports, nested rules, README, engineering decisions, CI, scripts and locks in the selected checkout. Reuse the [probe](../scripts/probe.py) summary and Git inspection from full preparation when available. The summary keeps Git and instruction details and samples up to eight paths per inventory list. Check `*_omitted`, depth limits and unreadable paths. For incomplete lists inspect the relevant subtree or filter the default JSON by field. Even the default report limits `context_files` to 120. Build inputs, nested instructions and embedded workspaces are listed separately.

In the probe, `tools` covers commands on PATH and `local_tools` lists executable OpenSpec copies in the project's `node_modules`. Prefer the project copy when one is listed. The probe does not check MCP servers, including those started with `npx`. Confirm them from the tools exposed in the current session.

Check the selected Xcode version and build, macOS, Swift compiler and simulator SDK in the probe. For Xcode work require 27.3+ locally and on CI. The runner checks the numeric minimum in `doctor`, builds, dependency resolution and tests. Leave deployment minimum, `SWIFT_VERSION`, actor isolation, concurrency settings, package manifests and locks as the project defines them. An SDK version does not establish runtime availability.

## Diagnose the selected developer tools

Read `toolchain` in the probe or run the installed project's `doctor` in the same environment as the failing command. `developer_dir` comes from `xcode-select -p`. When `DEVELOPER_DIR` is set, compare `developer_dir_override` with `default_developer_dir` measured without the override. A path such as `/usr/bin/xcodebuild` alone cannot confirm a working Xcode.

- `xcode` means the version check passed. The [standalone Command Line Tools](https://developer.apple.com/documentation/xcode/installing-the-command-line-tools) receipt in `clt_version` is informational. A missing or different version needs no action for a working Xcode.
- For `command_line_tools` or `invalid_override`, check the wrapper or CI job that selected the directory. Verify a known full installation for one process with `env DEVELOPER_DIR="/path/to/Xcode.app" xcodebuild -version`. Use `env -u DEVELOPER_DIR xcodebuild -version` to test the default. Preserve intentional [per-command selections](https://developer.apple.com/documentation/xcode/configuring-command-line-tools-settings).
- For `unsupported` or `unavailable`, inspect `xcode.output`, `xcode.error` and the hint. Report missing selection evidence separately. Preserve the original failure. Never switch the global developer directory, install software or accept a license as part of diagnosis.

## Resolve the project and test plan

Identify the authoritative generator, container, configuration, test targets and plan with Xcode. Preserve the [project format](https://developer.apple.com/documentation/xcode/updating-your-xcode-project-configuration-file-format) inside `.xcodeproj`. Both `project.xcproj` and `project.pbxproj` are supported. For automatic schemes or plans, confirm resolution on a fresh checkout. A folder of test sources alone says nothing about execution.

Filesystem-synchronized Xcode groups can include documentation or directory markers as resources. If retaining empty directories with markers, exclude those markers from target membership; repeated filenames can cause duplicate bundle outputs. For app-hosted unit tests inspect the framework's official example: linking the same SwiftPM product independently into app and test targets may change dynamic linkage or duplicate symbols. Verify the actual test build instead of assuming the app build covers it.

Match the active scheme, destination, configuration and test plan to each operation. Check enabled targets and distinguish unit and UI tests by product type, including Swift Testing with XCUIAutomation. Record missing coverage. Confirm that a runtime supports the selected device type before running tests.

## Xcode 27.3 and later

[Agents launched inside Xcode](https://developer.apple.com/documentation/xcode/extending-and-customizing-agents) use their own configuration. Confirm where this client loads skills and instructions. [External clients](https://developer.apple.com/documentation/xcode/giving-external-agents-access-to-xcode) can use Xcode through MCP when enabled. Check tools exposed in the current session. A CLI on PATH cannot prove MCP access. Preserve the user's settings and permissions.

For project discovery, open the intended workspace or project using the available integration. Check `XcodeListSchemes`, `XcodeListTargets`, `XcodeListRunDestinations` and `XcodeListTestPlans` as needed. `GetTestList` reflects the active scheme and plan. Confirm both, distinguish disabled tests, and use the full result path when truncated. The active destination can be a physical device. Follow the project's [command order](build-commands.md) and [device policy](physical-iphone.md). Close only sessions you opened.

Without MCP, use existing scripts or permitted Xcode queries such as `-list -json`, `-showdestinations` and `-showTestPlans -json` with the actual container and scheme as appropriate. Preserve the project's package resolution policy. Only run installed tools when needed. Xcode plans can seed the selected requirements workflow. Keep accepted requirements in the project.

Check `xcrun simctl list runtimes -j`. The runner selects the newest compatible iOS runtime using `supportedDeviceTypes`, `minimum_ios` and the optional `IOS_TEST_RUNTIME` version or exact ID. Equal versions can target different hardware. Ambiguous matches require an exact ID. Missing compatibility data blocks creation. Keep the selected device type, runtime ID, version, build and UDID in the local manifest. Compile-only builds can use a generic simulator. For missing runtimes inspect availability and [Xcode 27.3 runtime validation](https://developer.apple.com/documentation/xcode-release-notes/xcode-27_3-release-notes) before changing anything. Avoid automatic system permission changes.
