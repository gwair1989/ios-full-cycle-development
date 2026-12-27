#!/usr/bin/env python3
"""Reproducible iOS checks; resources belong to a checkout and one invocation."""

import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import subprocess
import sys
import time
import uuid
import xml.etree.ElementTree as ElementTree


ROOT = Path(__file__).resolve().parents[1]


FOREIGN_WAIT_ENV = "IOS_AGENT_FOREIGN_LOAD_WAIT_SECONDS"
FOREIGN_POLL_SECONDS = 15
MINIMUM_XCODE = "27.3"
EXECUTED = {"Passed", "Expected Failure"}
BUNDLE_KINDS = {"Unit test bundle": "unit", "UI test bundle": "ui"}
# Levels: what each action runs. The xcodebuild part of a level holds the machine slot; the rest does not.
PREFLIGHT_ACTIONS = ("preflight", "quick", "verify")
PACKAGE_ACTIONS = ("test-core", "quick", "verify")
SIMULATOR_ACTIONS = ("test", "quick", "verify")
COMPILE_ACTIONS = ("build", "build-release", *SIMULATOR_ACTIONS)
SLOT_ACTIONS = ("resolve", *COMPILE_ACTIONS)
ACTIONS = ("doctor", "resolve", "preflight", "test-core", "build", "build-release", "test", "quick", "verify")
SOURCE_WARNING = re.compile(r"^(?P<path>/.+?\.(?:swift|m|mm|c|cc|cpp|h|hpp)):\d+(?::\d+)?:\s*warning:\s+")
OTHER_WARNING = re.compile(r"(?:^|\s)warning:\s+")
SOURCE_EXCERPT = re.compile(r"^\d*\s*\|")


class CheckFailed(RuntimeError):
    pass


class CommandStalled(CheckFailed):
    pass


@contextlib.contextmanager
def build_slot(path, timeout, owner):
    """Kernel releases the lock after crashes; never unlink the lock inode."""
    import fcntl  # Discovery can run on hosts without POSIX file locks.

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+") as handle:
        asked = time.monotonic()
        deadline = asked + timeout
        waiting = False
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if not waiting:
                    print("Waiting for the machine build/test slot…", flush=True)
                    waiting = True
                if time.monotonic() >= deadline:
                    raise CheckFailed("Build/test slot timed out; its owner was not interrupted")
                time.sleep(0.2)
        try:
            handle.seek(0)
            handle.truncate()
            json.dump(owner, handle)
            handle.flush()
            yield round(time.monotonic() - asked, 2)
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def capture(args, cwd=ROOT, timeout=None):
    return subprocess.check_output(args, cwd=cwd, text=True, stderr=subprocess.PIPE, timeout=timeout).strip()


def version_tuple(value):
    if not re.fullmatch(r"\d+(?:\.\d+){0,2}", value):
        raise CheckFailed(f"Invalid version: {value!r}")
    parts = tuple(int(x) for x in value.split("."))
    return parts + (0,) * (3 - len(parts))


def require_xcode(output):
    match = re.search(r"^Xcode (\d+(?:\.\d+){0,2})(?:\s|$)", output, re.MULTILINE)
    if not match or version_tuple(match[1]) < version_tuple(MINIMUM_XCODE):
        raise CheckFailed(f"Xcode {MINIMUM_XCODE}+ required. Selected: {output or 'unknown'}. Check DEVELOPER_DIR.")


def tool_result(args, root, *, env=None, timeout=30):
    """Bound discovery output, including errors from the system command shims."""
    try:
        result = subprocess.run(args, cwd=root, env=env, text=True, errors="replace",
                                capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"exit_code": None, "output": "", "error": str(error)}
    return {"exit_code": result.returncode, "output": result.stdout.strip()[:12000],
            "error": result.stderr.strip()[:2000] if result.returncode else None}


def developer_tools(root, xcode):
    """Describe the active selection separately from the optional standalone CLT receipt."""
    override = os.environ.get("DEVELOPER_DIR")
    selected = tool_result(["xcode-select", "-p"], root, timeout=5)
    active = (selected["output"] or None) if selected["exit_code"] == 0 else None
    receipt = tool_result(["pkgutil", "--pkg-info", "com.apple.pkg.CLTools_Executables"], root, timeout=5)
    version = re.search(r"^version:[ \t]*(\d+(?:\.\d+)*)[ \t]*$", receipt["output"], re.MULTILINE)
    info = {"developer_dir": active, "clt_version": version[1] if receipt["exit_code"] == 0 and version else None}
    if not active:
        info["selection_error"] = selected["error"] or "xcode-select returned no developer directory"
    if override:
        info["developer_dir_override"] = override
        env = os.environ.copy()
        env.pop("DEVELOPER_DIR")
        default = tool_result(["xcode-select", "-p"], root, env=env, timeout=5)
        info["default_developer_dir"] = default["output"] if default["exit_code"] == 0 else None

    advice = ("Correct DEVELOPER_DIR for this command or unset it to use the default selection."
              if override else "Check Xcode Settings > Locations > Command Line Tools or set DEVELOPER_DIR for this command.")
    if ((active and Path(active) == Path("/Library/Developer/CommandLineTools"))
            or "is a command line tools instance" in (xcode["error"] or "").lower()):
        info.update(status="command_line_tools",
                    hint=f"Standalone Command Line Tools selected. iOS requires full Xcode {MINIMUM_XCODE}+. {advice}")
    elif override and xcode["exit_code"] != 0 and not (Path(root) / override).is_dir():
        info.update(status="invalid_override", hint=f"DEVELOPER_DIR points to an inaccessible directory. {advice}")
    elif xcode["exit_code"] != 0:
        info.update(status="unavailable", hint=f"Check the xcodebuild error and full Xcode {MINIMUM_XCODE}+ installation. {advice}")
    else:
        try:
            require_xcode(xcode["output"])
        except CheckFailed:
            info.update(status="unsupported", hint=f"Select full Xcode {MINIMUM_XCODE}+. {advice}")
        else:
            info["status"] = "xcode"
    return info


def selected_xcode(*, diagnose=False):
    result = tool_result(["xcodebuild", "-version"], ROOT)
    if diagnose or result["exit_code"] != 0:
        info = developer_tools(ROOT, result)
        detail = f"Developer directory: {info['developer_dir'] or 'unknown'}"
        if "developer_dir_override" in info:
            detail += f" (DEVELOPER_DIR={info['developer_dir_override']}, default={info['default_developer_dir'] or 'unknown'})"
        detail += f" | standalone CLT receipt: {info['clt_version'] or 'unknown'}"
        if info.get("selection_error"):
            detail += f" | {info['selection_error']}"
        if info["status"] != "xcode":
            cause = result["error"] or result["output"] or "No version information"
            raise CheckFailed(f"{detail}\n{cause}\n{info['hint']}")
        print(detail)
    return result["output"]


def choose_runtime(runtimes, minimum, requested=None, *, device_type):
    available = [r for r in runtimes if r.get("isAvailable")
                 and ".iOS-" in r["identifier"]
                 and version_tuple(r["version"]) >= version_tuple(minimum)]
    if requested:
        available = [r for r in available if requested in (r["identifier"], r["version"])]
    if not available:
        raise CheckFailed(f"No available iOS runtime >= {minimum} matching {requested or 'latest'}")
    compatible = [r for r in available if any(
        device.get("identifier") == device_type for device in (r.get("supportedDeviceTypes") or []))]
    if not compatible:
        unknown = [r["identifier"] for r in available if not r.get("supportedDeviceTypes")]
        detail = f" Missing supportedDeviceTypes for {unknown}." if unknown else ""
        raise CheckFailed(f"No compatible iOS runtime for {device_type} (minimum {minimum}, "
                          f"requested {requested or 'latest'}).{detail}")
    latest = max(version_tuple(r["version"]) for r in compatible)
    matches = [r for r in compatible if version_tuple(r["version"]) == latest]
    if len(matches) > 1:
        choices = ", ".join(sorted(r["identifier"] for r in matches))
        raise CheckFailed(f"Multiple runtimes for {device_type}. Select an ID with IOS_TEST_RUNTIME: {choices}")
    return matches[0]


def source_fingerprint(root):
    digest = hashlib.sha256()
    paths = capture(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], root)
    for name in sorted(set(paths.split("\0"))):
        p = root / name
        if name and p.suffix.lower() != ".md":
            digest.update(name.encode())
            digest.update(p.read_bytes() if p.is_file() else b"MISSING")
    return digest.hexdigest()


def simulator_listing():
    return json.loads(capture(["xcrun", "simctl", "list", "devices", "-j"]))


def foreign_simulators(listing, own=None):
    """Booted simulators that are not this run's own; a second one starves the tests of memory."""
    found = [{"name": device.get("name"), "udid": device.get("udid")}
             for devices in listing.get("devices", {}).values() for device in devices
             if device.get("state") == "Booted" and device.get("udid") != own]
    return sorted(found, key=lambda device: (str(device["name"]), str(device["udid"])))


def configured_targets(cfg):
    """(unit, ui, split): the test targets, and whether the configuration tells the two kinds apart."""
    if "unit_test_targets" in cfg or "ui_test_targets" in cfg:
        return cfg.get("unit_test_targets", []), cfg.get("ui_test_targets", []), True
    return cfg.get("test_targets", []), [], False


def only_testing(selectors, targets):
    """xcodebuild selectors; each must start with a configured target, none means every target."""
    if not targets:
        raise CheckFailed("No configured test targets; test success cannot be claimed")
    for selector in selectors:
        if selector.split("/")[0] not in targets:
            raise CheckFailed(f"--only {selector}: start with one of {', '.join(targets)}")
    return ["-only-testing:" + selector for selector in (selectors or targets)]


def descendants(node):
    for child in node.get("children", []):
        yield child
        yield from descendants(child)


def result_cases(tree):
    """One budget per logical test, even with arguments, configurations or repetitions."""
    cases = []

    def walk(node, target=None, kind=None, suites=()):
        tag, name = node.get("nodeType"), node.get("name", "")
        if tag in BUNDLE_KINDS:
            target, kind, suites = name.removesuffix(".xctest"), BUNDLE_KINDS[tag], ()
        elif tag == "Test Suite":
            suites += (name,)
        elif tag == "Test Case":
            if not target or not kind:
                raise CheckFailed(f"Unverified bundle type for test {name}")
            seconds = node.get("durationInSeconds")
            runs = list(descendants(node))
            cases.append({
                "name": "/".join((target, *suites, name)), "kind": kind, "target": target,
                "identifier": node.get("nodeIdentifier") or "/".join((*suites, name)),
                "result": node.get("result"), "seconds": None if seconds is None else float(seconds),
                "configurations": sorted({n["name"] for n in runs if n.get("nodeType") == "Test Plan Configuration"
                                          and n.get("result") in EXECUTED}),
                "argument_runs": sum(n.get("nodeType") == "Arguments" for n in runs),
                "repetitions": sum(n.get("nodeType") == "Repetition" for n in runs),
            })
            return
        for child in node.get("children", []):
            walk(child, target, kind, suites)

    for node in tree.get("testNodes", []):
        walk(node)
    return cases


def missing_tests(cases, selectors, configurations):
    """Match each requested target/suite/test in each reported plan configuration."""
    executed = {name: set() for name in configurations}
    for case in cases:
        if case["result"] not in EXECUTED:
            continue
        parts = [case["target"], *case["identifier"].split("/")]
        paths = {"/".join(parts[:end]).removesuffix("()") for end in range(1, len(parts) + 1)}
        for name in case["configurations"] or (configurations if len(configurations) == 1 else []):
            if name in executed:
                executed[name].update(paths)
    return [selector + (f" [{name}]" if name else "")
            for name, paths in executed.items() for selector in selectors
            if selector.removesuffix("()") not in paths]


def package_cases(report):
    """Test cases of a `swift test --xunit-output` report."""
    return [{"name": f"{case.get('classname')}/{case.get('name')}", "kind": "package",
             "seconds": float(case.get("time")) if case.get("time") else None}
            for case in ElementTree.fromstring(report).iter("testcase")]


def scan_warnings(log, root):
    """Read distinct diagnostics in order from the raw Xcode log."""
    local = (root / ".agent-local").resolve()
    warnings = {"source": [], "other": []}
    with log.open(errors="replace") as stream:
        for raw_line in stream:
            line = raw_line.strip()
            if SOURCE_EXCERPT.match(line):
                continue
            match = SOURCE_WARNING.match(line)
            if match:
                parents = Path(match["path"]).resolve().parents
                if root in parents and local not in parents:
                    warnings["source"].append(line)
                    continue
            elif not OTHER_WARNING.search(line):
                continue
            warnings["other"].append(line)
    return {kind: list(dict.fromkeys(lines)) for kind, lines in warnings.items()}


class Runner:
    def __init__(self, root=ROOT):
        self.root = Path(root).resolve()
        self.config = json.loads((self.root / "config/agent-build.json").read_text())
        self.run_id = time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:10]
        self.output = self.root / ".agent-local/runs" / self.run_id
        self.output.mkdir(parents=True)
        xcode = selected_xcode()
        cache_key = hashlib.sha256(xcode.encode()).hexdigest()[:12]
        self.cache = self.root / ".agent-local/cache" / cache_key
        self.cache.mkdir(parents=True, exist_ok=True)
        self.strict_warnings = False
        self.simulator = None
        self.cases = []
        try:
            revision = capture(["git", "rev-parse", "--verify", "HEAD"], self.root)
        except subprocess.CalledProcessError:
            revision = "unborn"
        self.report = {
            "run_id": self.run_id, "checkout": str(self.root), "pid": os.getpid(),
            "revision": revision,
            "source_fingerprint": source_fingerprint(self.root), "xcode": xcode,
            "commands": [], "status": "running",
        }

    def save(self):
        (self.output / "manifest.json").write_text(json.dumps(self.report, indent=2) + "\n")

    def run(self, name, args, timeout=None):
        log = self.output / f"{name}.log"
        print(f"START {name}\nLOG {log}", flush=True)
        started = time.monotonic()
        with log.open("w") as stream:
            process = subprocess.Popen(args, cwd=self.root, stdout=stream,
                                       stderr=subprocess.STDOUT, start_new_session=True)
            outcome = "completed"
            limit = timeout or self.config["command_timeout_seconds"]
            stall = self.config.get("stall_seconds")
            size, changed = -1, started
            try:
                while True:
                    try:
                        code = process.wait(timeout=0.2)
                        break
                    except subprocess.TimeoutExpired:
                        now, written = time.monotonic(), log.stat().st_size
                        if written != size:
                            size, changed = written, now
                        if stall is not None and now - changed >= stall:
                            # A hung xcodebuild or simulator writes nothing; do not wait for the long timeout.
                            raise CommandStalled(f"{name} stalled: no output for {stall} s; see {log}")
                        if now - started >= limit:
                            raise subprocess.TimeoutExpired(args, limit)
            except BaseException as error:
                outcome = ("stalled" if isinstance(error, CommandStalled) else
                           "timed_out" if isinstance(error, subprocess.TimeoutExpired) else "interrupted")
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGTERM)
                with contextlib.suppress(subprocess.TimeoutExpired):
                    process.wait(timeout=10)
                # A parent can exit before its children; still kill our remaining group.
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGKILL)
                process.wait()
                raise
            finally:
                self.report["commands"].append({"name": name, "argv": args,
                    "exit_code": process.returncode, "status": outcome,
                    "seconds": round(time.monotonic() - started, 2), "log": str(log)})
                self.save()
        if args[0] == "xcodebuild":
            self.readable(name, log)
        print(f"END {name}: exit {code}", flush=True)
        if code:
            with contextlib.suppress(OSError):
                lines = log.read_text(errors="replace").splitlines()
                useful = [line for line in lines if re.search(r"error:|failed|Error|must be enabled", line)]
                print("\n".join((useful or lines[-30:])[-40:]), flush=True)
            raise CheckFailed(f"{name} failed ({code}); see {log}")

    def readable(self, name, log):
        """Presentation is separate; it can neither replace the producer's exit status nor hold the run."""
        if not shutil.which("xcbeautify"):
            return
        try:
            with log.open() as source, (self.output / f"{name}.readable.log").open("w") as target:
                subprocess.run(["xcbeautify"], stdin=source, stdout=target, stderr=subprocess.STDOUT,
                               check=False, timeout=self.config.get("formatter_timeout_seconds", 120))
        except subprocess.TimeoutExpired:
            print(f"NOTE {name}: readable log abandoned; the raw log is complete", flush=True)
        except OSError as error:
            print(f"NOTE {name}: readable log unavailable: {error}", flush=True)

    def compile(self, name, args):
        try:
            self.run(name, args)
        except BaseException:
            self.record_warnings(name)
            raise
        warnings = self.record_warnings(name)
        if not self.strict_warnings:
            return
        if "error" in warnings:
            raise CheckFailed(f"Cannot check compiler warnings for {name}: {warnings['error']}")
        source = warnings["source"]
        if source:
            raise CheckFailed(f"{name}: {len(source)} compiler warning(s) in project sources; see {warnings['log']}")

    def record_warnings(self, name):
        log = self.output / f"{name}.log"
        warnings = {"enforced": self.strict_warnings, "log": str(log)}
        self.report["warnings"] = warnings
        try:
            warnings.update(scan_warnings(log, self.root))
        except (OSError, RuntimeError) as error:
            warnings["error"] = str(error)
            print(f"WARNINGS {name}: warnings unavailable: {error}", flush=True)
            return warnings
        source = warnings["source"]
        print(f"WARNINGS {name}: {len(source)} source, {len(warnings['other'])} other", flush=True)
        for line in source[:8]:
            print(line, flush=True)
        return warnings

    @property
    def derived_data(self):
        return (self.output if self.strict_warnings else self.cache) / "DerivedData"

    def xcode_arguments(self, configuration=None):
        cfg = self.config
        container = ["-workspace", cfg["workspace"]] if cfg.get("workspace") else ["-project", cfg["project"]]
        args = ["xcodebuild", *container, "-scheme", cfg["scheme"],
                "-configuration", configuration or cfg["configuration"], "-derivedDataPath", str(self.derived_data),
                "-clonedSourcePackagesDirPath", str(self.cache / "SourcePackages"),
                "-onlyUsePackageVersionsFromResolvedFile"]
        if cfg.get("trust_locked_macros"):
            args.append("-skipMacroValidation")
        return args

    def build_settings(self):
        # A generic simulator destination builds arm64 and x86_64; tests run on this machine only.
        return ["-jobs", str(self.config["xcode_jobs"]), "CODE_SIGNING_ALLOWED=NO",
                "ARCHS=" + platform.machine(), "ONLY_ACTIVE_ARCH=NO"]

    def resolve(self):
        self.run("resolve", self.xcode_arguments() + ["-resolvePackageDependencies"])

    def build_for_testing(self):
        """The one compilation of a run: the app and both test bundles."""
        self.compile("build-for-testing", self.test_plan_arguments() + self.build_settings() + [
            "-destination", "generic/platform=iOS Simulator", "build-for-testing"])

    def build_app(self):
        """A project with no test targets has no test bundles to build."""
        self.compile("build", self.xcode_arguments() + self.build_settings() + [
            "-destination", "generic/platform=iOS Simulator", "build"])

    def build_release(self):
        """The app a user gets: Release configuration, no test bundles, no Debug-only switches."""
        self.compile("build-release", self.xcode_arguments("Release") + self.build_settings() + [
            "-destination", "generic/platform=iOS Simulator", "build"])
        products = self.derived_data / "Build/Products/Release-iphonesimulator"
        self.report["release_app"] = str(products / (self.config["scheme"] + ".app"))
        print(f"APP {self.report['release_app']}", flush=True)

    def test_plan_arguments(self):
        args = self.xcode_arguments()
        if self.config.get("test_plan"):
            self.report["test_plan"] = self.config["test_plan"]
            args.extend(["-testPlan", self.config["test_plan"]])
        return args

    def test_arguments(self, result, only):
        return self.test_plan_arguments() + self.build_settings() + [
            "-destination", "platform=iOS Simulator,id=" + self.simulator, "-destination-timeout", "120",
            "-resultBundlePath", str(result), "-parallel-testing-enabled", "NO",
            "-maximum-concurrent-test-simulator-destinations", "1", *only, "test-without-building"]

    def simulator_tests(self, selectors):
        cfg = self.config
        unit, ui, _ = configured_targets(cfg)
        only = only_testing(selectors, unit + ui)
        runtimes = json.loads(capture(["xcrun", "simctl", "list", "runtimes", "-j"]))["runtimes"]
        runtime = choose_runtime(runtimes, cfg["minimum_ios"], os.getenv("IOS_TEST_RUNTIME"),
                                 device_type=cfg["simulator_device_type"])
        candidate = capture(["xcrun", "simctl", "create", "Agent-" + self.run_id,
                             cfg["simulator_device_type"], runtime["identifier"]])
        try:
            uuid.UUID(candidate)
        except ValueError:
            raise CheckFailed("simctl did not return a simulator UUID")
        self.simulator = candidate
        self.report["simulator"] = {
            "id": self.simulator, "owned": True, "device_type": cfg["simulator_device_type"],
            "runtime": runtime["version"], "runtime_id": runtime["identifier"],
            "runtime_build": runtime.get("buildversion"),
        }
        self.save()
        self.run("simulator-boot", ["xcrun", "simctl", "bootstatus", self.simulator, "-b"], timeout=240)
        result = self.output / "tests.xcresult"
        self.run("test", self.test_arguments(result, only))
        summary = json.loads(capture(["xcrun", "xcresulttool", "get", "test-results", "summary",
                                      "--path", str(result), "--format", "json"]))
        (self.output / "test-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        self.report["test_summary"] = summary
        tree = json.loads(capture(["xcrun", "xcresulttool", "get", "test-results", "tests",
                                   "--path", str(result), "--format", "json"]))
        self.record_test_results(summary, tree, selectors)

    def record_test_results(self, summary, tree, selectors):
        unit, ui, split = configured_targets(self.config)
        requested = list(selectors) or unit + ui
        plans = {n["name"] for n in tree.get("testNodes", []) if n.get("nodeType") == "Test Plan"}
        if self.config.get("test_plan") and plans != {self.config["test_plan"]}:
            raise CheckFailed(f"Expected test plan {self.config['test_plan']}, found {sorted(plans)}")
        cases = result_cases(tree)
        configurations = [c["configurationName"] for c in tree.get("testPlanConfigurations", [])]
        required = self.config.get("required_test_configurations", [])
        if not isinstance(required, list) or not all(isinstance(c, str) and c.strip() for c in required):
            raise CheckFailed("required_test_configurations must be a list of configuration names")
        expected = set(required)
        expected.update(row["testPlanConfiguration"]["configurationName"]
                        for row in summary.get("devicesAndConfigurations", []) if row.get("testPlanConfiguration"))
        missing = sorted(expected.difference(configurations))
        missing.extend(missing_tests(cases, requested, configurations or [""]))
        self.report["test_coverage"] = {
            "requested": requested, "plans": sorted(plans), "configurations": configurations, "missing": missing,
            "executed_targets": sorted({case["target"] for case in cases
                                        if case["result"] in EXECUTED}),
            "logical_tests": len(cases), "argument_runs": sum(c["argument_runs"] for c in cases),
            "repetitions": sum(c["repetitions"] for c in cases),
        }
        total = summary.get("totalTestCount", 0)
        if (not total or summary.get("result") != "Passed" or summary.get("failedTests")
                or summary.get("skippedTests")):
            raise CheckFailed("Required tests were absent, failed, or skipped; inspect test-summary.json")
        for case in cases:
            if case["result"] not in EXECUTED:
                raise CheckFailed(f"Unverified test {case['name']}: {case['result']}")
            if split and case["target"] not in (ui if case["kind"] == "ui" else unit):
                raise CheckFailed(f"Unexpected {case['kind']} bundle: {case['target']}")
        if missing:
            raise CheckFailed("Required tests missing from xcresult: " + ", ".join(missing))
        print(f"TESTS: {total} total; {summary.get('passedTests')} passed", flush=True)
        self.cases.extend(cases)

    def package_tests(self, pattern=None):
        """Pure-logic packages: built and tested on this Mac, no simulator, outside the machine slot."""
        record = self.report.setdefault("package_tests", {})
        for name in self.config.get("packages", []):
            # A package may live in a subfolder; its logs and reports stay flat in the run folder.
            label = name.strip("/").replace("/", "-")
            common = ["--package-path", name, "--scratch-path", str(self.cache / "packages" / name)]
            self.run(f"package-build-{label}", ["swift", "build", *common, "--build-tests"])
            try:
                description = capture(["swift", "package", *common, "describe", "--type", "json"],
                                      self.root, timeout=self.config["command_timeout_seconds"])
            except subprocess.CalledProcessError as error:
                raise CheckFailed(f"Could not describe package {name}: {error.stderr.strip()}") from error
            targets = json.loads(description)["targets"]
            if not any(t["type"] == "test" and t["sources"] for t in targets):
                record[name] = {"tests": 0}
                print(f"PACKAGE {name}: no test files; nothing is claimed for it", flush=True)
                continue
            report = self.output / f"package-{label}.xml"
            # SwiftPM's XCTest runner emits xUnit in parallel mode. Use one worker for serial execution.
            args = ["swift", "test", *common, "--skip-build", "--parallel", "--num-workers", "1",
                    "--xunit-output", str(report)]
            self.run(f"package-test-{label}", args + (["--filter", pattern] if pattern else []))
            # Swift Testing writes its cases beside the XCTest report.
            reports = [report, report.with_name(f"package-{label}-swift-testing.xml")]
            cases = [case for path in reports if path.exists() for case in package_cases(path.read_text())]
            if not cases and not pattern:
                raise CheckFailed(f"Package {name} has test files but ran no test; success cannot be claimed")
            record[name] = {"tests": len(cases)}
            self.cases += cases
            print(f"PACKAGE {name}: tests passed: {len(cases)}", flush=True)
        if pattern and not any(entry["tests"] for entry in record.values()):
            raise CheckFailed(f"--filter {pattern}: no package test matched; nothing was tested")

    def foreign_gate(self, refuse, listing=simulator_listing, clock=time.monotonic, sleep=time.sleep):
        """The gate waits for foreign booted simulators, then refuses; working levels only record them."""
        configured = os.getenv(FOREIGN_WAIT_ENV, self.config.get("foreign_simulator_wait_seconds"))
        # A configuration that names no wait predates the refusal: its gate records and runs, as it did.
        refuse = refuse and configured is not None
        try:
            limit = float(configured or 0)
        except ValueError:
            raise CheckFailed(f"{FOREIGN_WAIT_ENV} must be a number of seconds")
        # One allowance for the run: a later check waits only what the earlier ones left.
        wait = max(0, limit - self.report.get("foreign_wait_seconds", 0))
        started = clock()
        found = foreign_simulators(listing(), self.simulator)
        while found and refuse and clock() - started < wait:
            print(f"Waiting for {len(found)} foreign booted simulator(s) to shut down…", flush=True)
            sleep(min(FOREIGN_POLL_SECONDS, wait - (clock() - started)))
            found = foreign_simulators(listing(), self.simulator)
        self.report["foreign_simulators"] = found
        waited = self.report.get("foreign_wait_seconds", 0) + clock() - started
        self.report["foreign_wait_seconds"] = round(waited, 2)
        if not found:
            return
        names = "; ".join(f"{device['name']} ({device['udid']})" for device in found)
        if refuse:
            raise CheckFailed(f"REFUSED: foreign booted simulator: {names}. Its owner shuts it down "
                              "(Simulator.app, or `xcrun simctl shutdown <udid>`); this run never stops "
                              "a simulator it does not own")
        print(f"WARNING foreign booted simulator: {names}; a load failure of this run is not a finding",
              flush=True)

    def check_budgets(self):
        """A slow test or a slow run fails: time is a property of the suite, like correctness."""
        budgets = self.config.get("budgets", {})
        timed = [case for case in self.cases if case["seconds"] is not None]
        untimed = [case for case in self.cases if case["seconds"] is None]
        slowest = sorted(timed, key=lambda case: -case["seconds"])
        violations = [f"{case['name']} took {case['seconds']:.2f} s; a {case['kind']} test has {limit:g} s"
                      for case in slowest
                      for limit in [budgets.get(case["kind"] + "_test_seconds")]
                      if limit is not None and case["seconds"] > limit]
        limit = budgets.get("simulator_tests_seconds")
        for command in self.report["commands"]:
            if command["name"] == "test" and limit is not None and command["seconds"] > limit:
                violations.append(f"simulator tests took {command['seconds']:.0f} s; the run has {limit:g} s")
        if untimed:
            self.report["untimed_tests"] = len(untimed)
            self.report["untimed_test_names"] = [case["name"] for case in untimed]
            for case in untimed:
                if budgets.get(case["kind"] + "_test_seconds") is not None:
                    violations.append(f"{case['name']} has no recorded duration for its {case['kind']} budget")
        enforced = bool(budgets) and budgets.get("enforced", True)
        self.report["slowest_tests"] = slowest[:10]
        self.report["budget_violations"] = violations
        self.report["budgets_enforced"] = enforced
        for case in slowest[:5]:
            print(f"SLOWEST {case['seconds']:8.2f} s  {case['name']}", flush=True)
        if violations and enforced:
            raise CheckFailed("Time budget exceeded (config/agent-build.json, budgets):\n" + "\n".join(violations))
        for violation in violations:
            # A project that starts with slow tests reports them until its owner turns enforcement on.
            print(f"WARNING over budget, not enforced: {violation}", flush=True)

    def check_ui(self):
        policy = self.config["ui_guard"]
        if not isinstance(policy, dict):
            raise CheckFailed("ui_guard must be an object")
        if "command" in policy:
            command = policy["command"]
            if (len(policy) != 1 or not isinstance(command, list) or not command
                    or not all(isinstance(s, str) and s for s in command)):
                raise CheckFailed("ui_guard.command must be a nonempty argv list with no bundled settings")
            self.run("ui-guard", command)
            return

        enforced = policy.get("enforced", False)
        base = os.getenv("IOS_UI_GUARD_BASE", policy.get("base", "HEAD"))
        if type(enforced) is not bool or not isinstance(base, str) or not base.strip():
            raise CheckFailed("ui_guard needs a boolean enforced and a nonempty comparison base")
        args = [sys.executable, "scripts/ui_guard.py", "check", "--format", "json",
                "--report-only", "--changed-since", base]
        options = {"source_directories": "--source-dir", "asset_catalogs": "--asset-catalog",
                   "context_sources": "--context-source", "palette_symbols": "--palette-symbol",
                   "semantic_layers": "--semantic-layer"}
        single = {"reference_canvas": "--reference-canvas", "palette_name_regex": "--palette-name-regex"}
        unknown = set(policy) - options.keys() - single.keys() - {"base", "enforced"}
        if unknown:
            raise CheckFailed(f"Unknown ui_guard settings: {sorted(unknown)}")
        for key, flag in options.items():
            values = policy.get(key, self.config["source_directories"] if key == "source_directories" else [])
            if not isinstance(values, list) or not all(isinstance(v, str) and v for v in values):
                raise CheckFailed(f"ui_guard.{key} must be a list of names or paths")
            for value in values:
                args.extend([flag, value])
        for key, flag in single.items():
            if key in policy:
                if not isinstance(policy[key], str) or not policy[key]:
                    raise CheckFailed(f"Invalid ui_guard.{key}")
                args.extend([flag, policy[key]])

        self.run("ui-guard", args)
        log = self.output / "ui-guard.log"
        result = json.loads(log.read_text())
        active = [f for f in result["findings"] if not f["waived"]]
        self.report["ui_guard"] = {
            "base": base, "enforced": enforced, "active": len(active),
            "waived": len(result["findings"]) - len(active), "files_scanned": result["files_scanned"],
            "catalogs_scanned": result["catalogs_scanned"],
            "checked_rules": result["checked_rules"], "reviewer_rules": result["reviewer_rules"],
        }
        self.save()
        for item in active[:20]:
            print(f"{item['path']}:{item['line']}: {item['rule']} {item['message']}", flush=True)
        if active:
            message = f"UI_GUARD_DIRTY: {len(active)} findings, see {log}"
            if enforced:
                raise CheckFailed(message)
            print("WARNING " + message, flush=True)
        else:
            print(f"UI_GUARD_CLEAN: {result['files_scanned']} Swift files, "
                  f"{result['catalogs_scanned']} catalogs checked", flush=True)

    def check_localization(self):
        policy = self.config["localization"]
        if not isinstance(policy, dict):
            raise CheckFailed("localization must be an object")
        base = os.getenv("IOS_LOCALIZATION_BASE", policy.get("base", "HEAD"))
        if not isinstance(base, str) or not base.strip() or base.startswith("-"):
            raise CheckFailed("Invalid localization comparison base")
        if "command" in policy:
            args = policy["command"]
            if (set(policy) - {"command", "base"} or not isinstance(args, list) or not args
                    or not all(isinstance(s, str) and s for s in args)):
                raise CheckFailed("localization.command requires an argv list without bundled settings")
        else:
            if set(policy) - {"base", "locales", "source_locale"}:
                raise CheckFailed("Unknown localization settings")
            locales = policy.get("locales", [])
            if not isinstance(locales, list) or not all(isinstance(v, str) and v for v in locales):
                raise CheckFailed("Invalid localization.locales")
            args = [sys.executable, "scripts/localization_context.py", "preflight", "--root", ".", "--base", base]
            for locale in locales:
                args.extend(["--locale", locale])
            if "source_locale" in policy:
                source = policy["source_locale"]
                if not isinstance(source, str) or not source:
                    raise CheckFailed("Invalid localization.source_locale")
                args.extend(["--source-locale", source])
            for variable, option in (("IOS_LOCALIZATION_ENTRIES", "--entries-file"),
                                     ("IOS_LOCALIZATION_REMOVALS", "--approved-removals-file")):
                if os.getenv(variable):
                    args.extend([option, os.environ[variable]])

        # Never start a project checker on a clean localization tree.
        patterns = ["--", "*.xcstrings", "*.strings", "*.stringsdict"]
        unborn = base == "HEAD" and self.report["revision"] == "unborn"
        files = ["git", "ls-files", "-z", "--others", "--exclude-standard"]
        files_changed = ""
        if unborn:
            files.append("--cached")
        else:
            sha = capture(["git", "rev-parse", "--verify", base + "^{commit}"], self.root)
            files_changed = capture(["git", "diff", "--no-renames", "--name-only", "-z", sha, *patterns], self.root)
        if not files_changed and not capture([*files, *patterns], self.root):
            self.report["localization"] = {"base": base, "status": "unchanged"}
            return
        if "command" in policy:
            self.run("localization", args)
            return
        log = self.output / "localization.log"
        try:
            self.run("localization", args)
        except CheckFailed:
            # The runner already printed the failure. Keep its counts when available.
            with contextlib.suppress(OSError, json.JSONDecodeError):
                self.record_localization(json.loads(log.read_text()))
            raise
        result = json.loads(log.read_text())
        self.record_localization(result)
        for item in result["findings"]:
            print(f"{item['level']} {item['rule']} {item['path']!r} {item['key']!r} {item['detail']!r}",
                  flush=True)
        print(f"Localization: {result['keys']} changed keys, {result['errors']} errors, "
              f"{result['warnings']} warnings. See {log}", flush=True)

    def record_localization(self, result):
        self.report["localization"] = {k: v for k, v in result.items() if k != "findings"}
        self.save()

    def preflight(self):
        dirs = self.config["source_directories"]
        self.run("format-check", ["swiftformat", *dirs, "--lint"])
        self.run("lint", ["swiftlint", "lint", "--strict", "--quiet", "--no-cache", "--config", ".swiftlint.yml"])
        if "ui_guard" in self.config:
            self.check_ui()
        if "localization" in self.config:
            self.check_localization()
        self.run("harness-tests", [sys.executable, "-m", "unittest", "discover", "-s", "scripts/tests", "-v"])
        if self.config.get("spec_command"):
            self.run("specs", self.config["spec_command"])
        if self.config.get("problem_log"):
            self.run("problems", [sys.executable, "scripts/check_problems.py"])
        change = os.getenv("OPENSPEC_CHANGE")
        if change and self.config.get("sdd") == "openspec":
            self.run("change", ["scripts/spec", "validate", change, "--type", "change", "--strict", "--json", "--no-interactive"])

    def perform(self, action, slot, only=(), pattern=None, strict_warnings=False):
        cfg = self.config
        if action in SLOT_ACTIONS or action == "test-core":
            require_xcode(self.report["xcode"])
        warnings = cfg.get("warnings")
        self.strict_warnings = strict_warnings or (action == "verify" and isinstance(warnings, dict)
                                                   and warnings.get("enforced") is True)
        unit, ui, split = configured_targets(cfg)
        if action == "quick" and not split:
            raise CheckFailed("quick: name `unit_test_targets` and `ui_test_targets` in config/agent-build.json; "
                              "`test_targets` does not tell which tests to leave out")
        if action == "quick" and not unit:
            raise CheckFailed("quick: `unit_test_targets` in config/agent-build.json is empty; "
                              "the level has no test to run")
        if action == "test-core" and not cfg.get("packages"):
            raise CheckFailed("test-core: no `packages` in config/agent-build.json; nothing was tested")
        selectors = list(only) or (unit if action == "quick" else unit + ui)
        self.report["action"] = action
        if only:
            self.report["only"] = list(only)
        if action in SIMULATOR_ACTIONS:
            only_testing(selectors, unit + ui)
        if action in PREFLIGHT_ACTIONS:
            self.preflight()
        if action in PACKAGE_ACTIONS:
            self.package_tests(pattern)
        if action in SLOT_ACTIONS:
            with slot() as waited:
                self.report["lock_wait_seconds"] = waited
                try:
                    if action == "resolve":
                        self.resolve()
                    elif action == "build-release":
                        self.build_release()
                    else:
                        if action in SIMULATOR_ACTIONS:
                            self.foreign_gate(action == "verify")
                        if action == "build" and not unit + ui:
                            self.build_app()
                        else:
                            self.build_for_testing()
                        if action in SIMULATOR_ACTIONS:
                            # A simulator opened during the build would otherwise run beside the tests.
                            self.foreign_gate(action == "verify")
                            self.simulator_tests(selectors)
                finally:
                    self.cleanup()
        if action in PACKAGE_ACTIONS or action in SIMULATOR_ACTIONS:
            self.check_budgets()

    def cleanup(self):
        if not self.simulator:
            return
        # This UUID was returned by our own successful create; never use 'all'.
        for operation in ("shutdown", "delete"):
            result = subprocess.run(["xcrun", "simctl", operation, self.simulator],
                                    capture_output=True, text=True, timeout=60)
            self.report.setdefault("cleanup", {})[operation] = result.returncode
        if self.report["cleanup"]["delete"]:
            raise CheckFailed(f"Could not remove owned simulator {self.simulator}")


def check_scheme(cfg):
    """Respect a required file, or resolve the generated scheme via the selected container."""
    key = "workspace" if cfg.get("workspace") else "project"
    args = ["xcodebuild", "-" + key, cfg[key], "-disableAutomaticPackageResolution"]
    if cfg.get("scheme_path"):
        if not (ROOT / cfg["scheme_path"]).is_file():
            raise CheckFailed(f"Missing configured scheme file: {cfg['scheme_path']}")
    else:
        listing = json.loads(capture(args + ["-list", "-json"], cwd=ROOT, timeout=60))
        if cfg["scheme"] not in listing.get(key, {}).get("schemes", []):
            raise CheckFailed(f"Cannot resolve scheme {cfg['scheme']} in {cfg[key]}")
    if cfg.get("test_plan"):
        plans = json.loads(capture(args + ["-scheme", cfg["scheme"], "-showTestPlans", "-json"],
                                   cwd=ROOT, timeout=60))
        if not any(plan.get("name") == cfg["test_plan"] for plan in plans.get("testPlans", [])):
            raise CheckFailed(f"Cannot resolve test plan {cfg['test_plan']} for {cfg['scheme']}")


def doctor():
    xcode = selected_xcode(diagnose=True)
    print(xcode)
    cfg = json.loads((ROOT / "config/agent-build.json").read_text())
    missing = []
    for name in ("xcodebuild", "xcrun", *cfg.get("prerequisites", []), *cfg["tools"]):
        path = shutil.which(name)
        print(f"{name}: {path or 'MISSING'}")
        if not path:
            missing.append(name)
    for name, expected in cfg["tools"].items():
        if shutil.which(name):
            actual = capture([name, "version" if name == "swiftlint" else "--version"])
            print(f"{name} version: {actual} (expected {expected})")
            if actual != expected:
                missing.append(f"{name} version mismatch")
    container = cfg.get("workspace") or cfg["project"]
    if not (ROOT / container).exists():
        missing.append(container)
    if missing:
        raise CheckFailed("Prerequisites: " + ", ".join(missing))
    try:
        check_scheme(cfg)
    except (ValueError, subprocess.SubprocessError) as error:
        raise CheckFailed(f"Could not inspect {container}: {error}") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=ACTIONS)
    parser.add_argument("--only", action="append", default=[], metavar="TARGET[/SUITE[/TEST]]",
                        help="test: run only this target, suite or test; repeatable")
    parser.add_argument("--filter", metavar="REGEX", help="test-core: run only the package tests that match")
    parser.add_argument("--strict-warnings", action="store_true",
                        help="compile with fresh DerivedData and fail on warnings in project sources")
    options = parser.parse_args()
    action = options.action
    if options.only and action != "test":
        parser.error("--only belongs to the test action")
    if options.filter and action != "test-core":
        parser.error("--filter belongs to the test-core action")
    if options.strict_warnings and action not in COMPILE_ACTIONS:
        parser.error("--strict-warnings requires build, build-release, test, quick or verify")
    if action == "doctor":
        doctor()
        return
    runner = Runner()
    coordination = Path(os.environ.get("IOS_AGENT_COORDINATION_DIR", Path.home() / "Library/Caches/ios-agent-harness"))

    def slot():
        return build_slot(coordination / "build.lock", runner.config["lock_timeout_seconds"],
                          {"pid": os.getpid(), "run_id": runner.run_id, "checkout": str(ROOT)})

    print(f"RUN {runner.output}", flush=True)
    try:
        runner.perform(action, slot, options.only, options.filter, strict_warnings=options.strict_warnings)
        if source_fingerprint(ROOT) != runner.report["source_fingerprint"]:
            raise CheckFailed("Inputs changed during verification; rerun after edits finish")
        runner.report["status"] = "passed"
    except BaseException as error:
        runner.report["status"] = "failed"
        runner.report["error"] = str(error)
        raise
    finally:
        runner.save()
        print(f"REPORT {runner.output / 'manifest.json'}", flush=True)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    try:
        main()
    except (CheckFailed, subprocess.SubprocessError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
