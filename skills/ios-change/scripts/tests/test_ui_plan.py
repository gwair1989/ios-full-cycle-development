#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from copy import deepcopy
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[2]
CLI = SKILL_ROOT / "scripts" / "ui_plan.py"
TEMPLATE = SKILL_ROOT / "templates" / "UI_PLAN.template.json"


def valid_plan() -> dict:
    return {
        "schema_version": 1,
        "feature": "checkout",
        "figma_pin": {
            "file_key": "AbCdEf123",
            "parent_node_id": "10:20",
            "version": "v1",
        },
        "project_contract": {
            "manifest": "docs/checkout_PIPELINE.md",
            "checked_base": "abc123",
        },
        "screens": [
            {
                "id": "checkout-main",
                "name": "Checkout",
                "figma_nodes": [
                    {"node_id": "11:21", "state": "default"},
                    {"node_id": "11:22", "state": "loading"},
                ],
                "view": {
                    "symbol": "CheckoutView",
                    "path": "Sources/Checkout/CheckoutView.swift",
                    "status": "new",
                },
                "layout": [
                    {
                        "id": "root",
                        "parent": None,
                        "relation": "root",
                        "component": {
                            "symbol": "VStack",
                            "kind": "system",
                            "source_ref": None,
                        },
                        "tokens": [],
                    },
                    {
                        "id": "submit",
                        "parent": "root",
                        "relation": "below:summary",
                        "component": {
                            "symbol": "PrimaryButton",
                            "kind": "project",
                            "source_ref": {
                                "path": "Sources/DesignSystem/PrimaryButton.swift",
                                "symbol": "PrimaryButton",
                            },
                        },
                        "tokens": [
                            {
                                "symbol": "Spacing.m",
                                "kind": "project",
                                "source_ref": {
                                    "path": "Sources/DesignSystem/Spacing.swift",
                                    "symbol": "Spacing",
                                },
                            }
                        ],
                    },
                ],
                "copy": [
                    {"copy_id": "checkout.submit", "usage": "submit button", "status": "resolved"}
                ],
                "assets": [
                    {"node_id": "12:30", "name": "checkoutLogo", "status": "resolved"}
                ],
                "states": [
                    {"id": "default", "source": "figma", "status": "resolved"},
                    {"id": "loading", "source": "spec", "status": "resolved"},
                ],
                "interactions": [
                    {
                        "id": "submit-order",
                        "from": "default",
                        "to": "loading",
                        "source": "spec",
                        "status": "resolved",
                        "merge_blocking": True,
                    }
                ],
                "sources": [
                    {"kind": "figma", "ref": "11:21"},
                    {"kind": "project-doc", "ref": "docs/ui.md#buttons"},
                ],
                "unknowns": [],
            }
        ],
    }


def manifest_text() -> str:
    return """# Checkout — Pipeline manifest

## Feature copy inventory (unique semantics only)

| Copy ID | Source copy | Usages | Kind | Resource | Evidence | Translation | Source status |
|---------|-------------|--------|------|----------|----------|-------------|---------------|
| checkout.submit | Submit | checkout button | simple | App.xcstrings | lookup | none | verified |

### Translation handoff batches

| Batch | Copy IDs | Owner | Artifact / evidence | Merge policy / due | Status |
|-------|----------|-------|---------------------|--------------------|--------|
| H1 | checkout.submit | localization | artifact.md | merge after verification | verified |

## Sub-checklist: assets (stage 2)

| Asset | node-id | Type | Status | Check |
|-------|---------|------|--------|-------|
| checkoutLogo | 12:30 | vector | done | exists |
"""


def legacy_russian_manifest() -> str:
    """A manifest written from the pre-translation template, still in the wild."""
    return """# Checkout — Pipeline manifest

## Feature copy inventory (unique semantics only)

| Copy ID | Source copy | Usages | Kind | Resource | Evidence | Translation | Source status |
|---------|-------------|--------|------|----------|----------|-------------|---------------|
| checkout.submit | Submit | checkout button | simple | App.xcstrings | lookup | none | verified |

## Под-чеклист: ассеты (этап 2)

| Ассет | node-id | Тип | Статус | Проверка |
|-------|---------|-----|--------|----------|
| checkoutLogo | 12:30 | vector | done | exists |
"""


class UIPlanCLITests(unittest.TestCase):
    def run_cli(
        self,
        plan: dict,
        *,
        phase: str = "ui",
        manifest: str | None = None,
        manifest_relative: str | None = None,
        project_files: dict[str, str] | None = None,
        project_symlinks: dict[str, str] | None = None,
        outside_files: dict[str, str] | None = None,
        extra_args: list[str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan_path = root / "plan.json"
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            args = [
                sys.executable,
                str(CLI),
                "validate",
                "--plan",
                str(plan_path),
                "--phase",
                phase,
            ]

            project_root: Path | None = None
            if project_files is not None:
                project_root = root / "project"
                project_root.mkdir(parents=True, exist_ok=True)
                if extra_args and "--check-recorded" in extra_args:
                    (project_root / "docs").mkdir()
                    plan_path = plan_path.rename(project_root / "docs/checkout_UI_PLAN.json")
                    args[args.index("--plan") + 1] = str(plan_path)
                for relative, content in project_files.items():
                    path = project_root / relative
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(content, encoding="utf-8")
                for relative, content in (outside_files or {}).items():
                    path = root / relative
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(content, encoding="utf-8")
                for relative, target in (project_symlinks or {}).items():
                    path = project_root / relative
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.symlink_to(target, target_is_directory=True)
                args.extend(["--project-root", str(project_root)])

            if manifest is not None:
                if project_root is not None:
                    relative = manifest_relative or plan["project_contract"]["manifest"]
                    manifest_path = project_root / relative
                    if not manifest_path.parent.exists():
                        manifest_path.parent.mkdir(parents=True, exist_ok=True)
                else:
                    manifest_path = root / "PIPELINE.md"
                manifest_path.write_text(manifest, encoding="utf-8")
                args.extend(["--manifest", str(manifest_path)])

            if extra_args:
                args.extend(extra_args)

            return subprocess.run(args, text=True, capture_output=True, check=False)

    def run_bound(self, replace=None, reuse=False, phase="ui", feature="checkout", change_id=None):
        plan = valid_plan()
        plan["feature"] = feature
        digest = hashlib.sha256(json.dumps(plan).encode()).hexdigest()
        header = (
            "> pipeline_schema_version: 17\n"
            "> Figma pin: fileKey=AbCdEf123 node=10-20 version=v1 checked_at=2026-12-01T09:00:00Z\n"
            "> Base: main @ abc123\n"
            f"> UI Plan: docs/checkout_UI_PLAN.json schema=1 sha256={digest} "
            f"validated_at=2026-12-01T09:01:00Z phase={phase} status=valid\n"
            "## Requirements sources\n"
            "> Workflow: project | Change: `store/CART 123` | Accepted behavior: docs/cart.md\n"
        )
        if replace:
            header = header.replace(*replace)
        extra = ["--check-recorded"] if reuse else []
        if change_id is not None:
            extra.extend(["--change-id", change_id])
        return self.run_cli(plan, phase=phase, manifest=header + manifest_text(), project_files={
            "Sources/Checkout/CheckoutView.swift": "struct CheckoutView {}",
            "Sources/DesignSystem/PrimaryButton.swift": "struct PrimaryButton {}",
            "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
        }, extra_args=extra)

    def design_plan(self, provider="figcraft"):
        plan = valid_plan()
        plan["schema_version"] = 2
        old = plan.pop("figma_pin")
        pin = {"provider": provider, "document_id": old["file_key"],
               "parent_node_id": old["parent_node_id"], "version": old["version"]}
        plan["design_pin"] = pin
        screen = plan["screens"][0]
        screen["design_nodes"] = screen.pop("figma_nodes")
        screen["states"][0]["source"] = "design"
        screen["sources"][0]["kind"] = "design"
        screen["interactions"][0]["source"] = "design-prototype"
        if provider == "figcraft":
            folder = tempfile.TemporaryDirectory()
            self.addCleanup(folder.cleanup)
            self.document = Path(folder.name) / "local design.figcraft"
            with zipfile.ZipFile(self.document, "w") as archive:
                archive.writestr("document.json", json.dumps({
                    "format": "figcraft", "version": 1, "pages": [1],
                    "nodes": {"1": {"id": 1, "children": [2, 3]}, "2": {"id": 2, "children": [4]},
                              "3": {"id": 3}, "4": {"id": 4}, "5": {"id": 5}},
                }))
            pin.update(parent_node_id="1", version=hashlib.sha256(self.document.read_bytes()).hexdigest())
            screen["design_nodes"][0]["node_id"] = screen["sources"][0]["ref"] = "2"
            screen["design_nodes"][1]["node_id"] = "3"
            screen["assets"][0]["node_id"] = "4"
        return plan

    def validate_design(self, plan, phase="ui", replace=None, pass_file=True):
        pin = plan["design_pin"]
        header = (
            "> pipeline_schema_version: 18\n"
            f"> Design pin: provider={pin['provider']} document={pin['document_id']} "
            f"node={pin['parent_node_id'].replace(':', '-')} version={pin['version']} checked_at=2026-12-01T09:00:00Z\n"
            "> Base: main @ abc123\n"
            f"> UI Plan: docs/checkout_UI_PLAN.json schema=2 sha256={hashlib.sha256(json.dumps(plan).encode()).hexdigest()} "
            f"validated_at=2026-12-01T09:01:00Z phase={phase} status=valid\n"
        )
        if replace:
            header = header.replace(*replace)
        asset = plan["screens"][0]["assets"][0]["node_id"]
        flags = ["--check-recorded"]
        if pass_file and pin["provider"] == "figcraft":
            flags.extend(["--design-file", str(self.document)])
        return self.run_cli(plan, phase=phase, manifest=header + manifest_text().replace("12:30", asset),
                            project_files={
                                "Sources/Checkout/CheckoutView.swift": "struct CheckoutView {}",
                                "Sources/DesignSystem/PrimaryButton.swift": "struct PrimaryButton {}",
                                "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
                            }, extra_args=flags)

    def test_design_plans_validate_both_providers_in_both_phases(self):
        for provider in ("figma", "figcraft"):
            plan = self.design_plan(provider)
            for phase in ("ui", "production"):
                with self.subTest(provider=provider, phase=phase):
                    result = self.validate_design(plan, phase)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("schema=2", result.stdout)

    def test_new_pin_is_bound_to_manifest_provider_scope_version_and_plan_digest(self):
        plan = self.design_plan("figma")
        for edit in [("provider=figma", "provider=figcraft"), ("AbCdEf123", "other"),
                     ("10-20", "10-21"), ("version=v1", "version=v2"), ("sha256=", "sha256=0"),
                     ("version: 18", "version: 17"), ("version: 18", "version: 19"),
                     ("Design pin:", "Figma pin:"), ("Base:", "Figma pin: x\n> Base:")]:
            with self.subTest(edit=edit):
                self.assertEqual(self.validate_design(plan, replace=edit).returncode, 1)

    def test_figcraft_scope_and_file_rechecked_even_with_matching_manifest(self):
        plan = self.design_plan()
        self.assertIn("--design-file", self.validate_design(plan, pass_file=False).stderr)
        for section in ("assets", "design_nodes"):
            changed = deepcopy(plan)
            changed["screens"][0][section][-1]["node_id"] = "5"
            self.assertIn("out-of-scope", self.validate_design(changed).stderr)
        self.document.write_bytes(b"replaced")
        self.assertIn("Stale FigCraft", self.validate_design(plan).stderr)

    def test_provider_specific_ids_and_provenance_cannot_be_mixed(self):
        plan = self.design_plan()
        screen = plan["screens"][0]
        for mapping, field, value in [
            (plan["design_pin"], "provider", "unknown"),
            (plan["design_pin"], "document_id", "/private/file.figcraft"),
            (plan["design_pin"], "parent_node_id", "1:2"),
            (plan["design_pin"], "version", "v1"),
            (screen["design_nodes"][0], "node_id", "2:3"),
            (screen["states"][0], "source", "figma"),
            (screen["sources"][0], "ref", "99"),
            (screen["interactions"][0], "source", "design"),
            (screen["interactions"][0], "source", "figma-prototype"),
        ]:
            with self.subTest(field=field, value=value):
                old, mapping[field] = mapping[field], value
                self.assertIn("." + field, self.validate_design(plan).stderr)
                mapping[field] = old
        plan["figma_pin"] = valid_plan()["figma_pin"]
        self.assertIn("mix design schemas", self.validate_design(plan).stderr)
        plan = self.design_plan("figma")
        plan["design_pin"]["parent_node_id"] = "2"
        self.assertIn("Figma node ID", self.validate_design(plan).stderr)

    def test_native_change_id_and_feature_checked_separately(self):
        current = self.run_bound(change_id="store/CART 123", reuse=True)
        self.assertEqual(current.returncode, 0, current.stderr)
        wrong = self.run_bound(change_id="store/CART 111", reuse=True)
        self.assertIn("--change-id", wrong.stderr)
        other = self.run_bound(feature="catalog")
        self.assertIn("$.feature", other.stderr)

    def test_production_rejects_stale_pin_base_and_changed_digest(self):
        current = self.run_bound(reuse=True, phase="production")
        self.assertEqual(current.returncode, 0, current.stderr)
        digest = hashlib.sha256(json.dumps(valid_plan()).encode()).hexdigest()
        for edit in [("version=v1", "version=v2"), ("abc123", "abc999"), (digest, "0" * 64)]:
            with self.subTest(edit=edit):
                result = self.run_bound(edit, reuse=True, phase="production")
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("differs", result.stderr)

    def test_accepts_normalized_pin_and_current_record(self):
        result = self.run_bound(reuse=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_drift_and_missing_or_future_headers(self):
        for edit in [("AbCdEf123", "wrong"), ("10-20", "10-21"), ("version=v1", "version=v2"),
                     ("abc123", "abc456"), ("Base:", "Old:"), ("Figma pin:", "Old pin:"),
                     ("version: 17", "version: 18"), ("version: 17", "version: 17\n> pipeline_schema_version: 17")]:
            with self.subTest(edit=edit):
                result = self.run_bound(edit)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("ERROR", result.stderr)

    def test_reuse_rejects_changed_evidence_without_blocking_initial_validation(self):
        for edit in [("status=valid", "status=stale"), ("phase=ui", "phase=production"),
                     ("schema=1", "schema=2"), ("sha256=", "sha256=0"), ("docs/", "other/"),
                     ("version: 17", "version: 16")]:
            with self.subTest(edit=edit):
                result = self.run_bound(edit, reuse=True)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("ERROR", result.stderr)
                fresh = self.run_bound(edit)
                self.assertEqual(fresh.returncode, 0, fresh.stderr)

    def test_valid_ui_plan_passes_with_manifest_and_project_sources(self) -> None:
        result = self.run_cli(
            valid_plan(),
            manifest=manifest_text(),
            project_files={
                "Sources/DesignSystem/PrimaryButton.swift": "struct PrimaryButton {}",
                "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
            },
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("UI_PLAN_VALID screens=1 phase=ui", result.stdout)
        self.assertIn("schema=1", result.stdout)
        self.assertRegex(result.stdout, r"sha256=[0-9a-f]{64}\b")

    def test_feature_validation_requires_manifest_and_project_root(self) -> None:
        result = self.run_cli(valid_plan())

        self.assertEqual(result.returncode, 1)
        self.assertIn("--manifest", result.stderr)
        self.assertIn("--project-root", result.stderr)

    def test_feature_validation_rejects_unresolved_placeholders(self) -> None:
        plan = valid_plan()
        plan["figma_pin"]["file_key"] = "<FILE_KEY>"

        result = self.run_cli(
            plan,
            manifest=manifest_text(),
            project_files={
                "Sources/DesignSystem/PrimaryButton.swift": "struct PrimaryButton {}",
                "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
            },
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("$.figma_pin.file_key", result.stderr)
        self.assertIn("placeholder", result.stderr.lower())

    def test_allow_placeholders_is_restricted_to_bundled_template(self) -> None:
        result = self.run_cli(valid_plan(), extra_args=["--allow-placeholders"])

        self.assertEqual(result.returncode, 1)
        self.assertIn("restricted", result.stderr)

    def test_complete_plan_passes_production_validation(self) -> None:
        result = self.run_cli(
            valid_plan(),
            phase="production",
            manifest=manifest_text(),
            project_files={
                "Sources/Checkout/CheckoutView.swift": "struct CheckoutView {}",
                "Sources/DesignSystem/PrimaryButton.swift": "struct PrimaryButton {}",
                "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
            },
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("phase=production", result.stdout)

    def test_invalid_enum_reports_json_path_and_allowed_values(self) -> None:
        plan = valid_plan()
        plan["screens"][0]["view"]["status"] = "generated"

        result = self.run_cli(plan)

        self.assertEqual(result.returncode, 1)
        self.assertIn("$.screens[0].view.status", result.stderr)
        self.assertIn("allowed: existing, new, tbd", result.stderr)

    def test_duplicate_screen_id_is_rejected(self) -> None:
        plan = valid_plan()
        duplicate = deepcopy(plan["screens"][0])
        duplicate["name"] = "Checkout duplicate"
        plan["screens"].append(duplicate)

        result = self.run_cli(plan)

        self.assertEqual(result.returncode, 1)
        self.assertIn("$.screens[1].id", result.stderr)
        self.assertIn("duplicate", result.stderr)

    def test_project_source_path_cannot_escape_project_root(self) -> None:
        plan = valid_plan()
        plan["screens"][0]["layout"][1]["component"]["source_ref"]["path"] = "../Outside.swift"

        result = self.run_cli(plan, project_files={})

        self.assertEqual(result.returncode, 1)
        self.assertIn("$.screens[0].layout[1].component.source_ref.path", result.stderr)
        self.assertIn("inside --project-root", result.stderr)

    def test_missing_project_symbol_is_rejected(self) -> None:
        result = self.run_cli(
            valid_plan(),
            project_files={
                "Sources/DesignSystem/PrimaryButton.swift": "struct SecondaryButton {}",
                "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
            },
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("$.screens[0].layout[1].component.source_ref.symbol", result.stderr)
        self.assertIn("PrimaryButton", result.stderr)

    def test_existing_view_symbol_must_exist_in_project_source(self) -> None:
        plan = valid_plan()
        plan["screens"][0]["view"]["status"] = "existing"

        result = self.run_cli(
            plan,
            project_files={
                "Sources/Checkout/CheckoutView.swift": "struct DifferentView {}",
                "Sources/DesignSystem/PrimaryButton.swift": "struct PrimaryButton {}",
                "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
            },
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("$.screens[0].view.symbol", result.stderr)
        self.assertIn("CheckoutView", result.stderr)

    def test_new_view_must_exist_by_production_validation(self) -> None:
        result = self.run_cli(
            valid_plan(),
            phase="production",
            project_files={
                "Sources/DesignSystem/PrimaryButton.swift": "struct PrimaryButton {}",
                "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
            },
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("$.screens[0].view.path", result.stderr)

    def test_new_view_path_cannot_escape_through_symlink_in_ui_phase(self) -> None:
        result = self.run_cli(
            valid_plan(),
            manifest=manifest_text(),
            project_files={
                "Sources/DesignSystem/PrimaryButton.swift": "struct PrimaryButton {}",
                "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
            },
            outside_files={"outside/placeholder": ""},
            project_symlinks={"Sources/Checkout": "../../outside"},
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("$.screens[0].view.path", result.stderr)
        self.assertIn("inside --project-root", result.stderr)

    def test_layout_parent_cycle_is_rejected(self) -> None:
        plan = valid_plan()
        plan["screens"][0]["layout"].extend(
            [
                {
                    "id": "cycle-a",
                    "parent": "cycle-b",
                    "relation": "inside",
                    "component": {"symbol": "Text", "kind": "system"},
                    "tokens": [],
                },
                {
                    "id": "cycle-b",
                    "parent": "cycle-a",
                    "relation": "inside",
                    "component": {"symbol": "Text", "kind": "system"},
                    "tokens": [],
                },
            ]
        )

        result = self.run_cli(plan)

        self.assertEqual(result.returncode, 1)
        self.assertIn("$.screens[0].layout", result.stderr)
        self.assertIn("cycle", result.stderr.lower())

    def test_manifest_references_must_exist(self) -> None:
        plan = valid_plan()
        plan["screens"][0]["copy"][0]["copy_id"] = "checkout.missing"
        plan["screens"][0]["assets"][0]["node_id"] = "99:99"

        result = self.run_cli(plan, manifest=manifest_text())

        self.assertEqual(result.returncode, 1)
        self.assertIn("$.screens[0].copy[0].copy_id", result.stderr)
        self.assertIn("$.screens[0].assets[0].node_id", result.stderr)

    def test_manifest_argument_matches_declared_project_path(self) -> None:
        result = self.run_cli(
            valid_plan(),
            manifest=manifest_text(),
            manifest_relative="docs/different_PIPELINE.md",
            project_files={
                "Sources/DesignSystem/PrimaryButton.swift": "struct PrimaryButton {}",
                "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
            },
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("$.project_contract.manifest", result.stderr)

    def test_manifest_path_cannot_escape_through_symlink(self) -> None:
        result = self.run_cli(
            valid_plan(),
            manifest=manifest_text(),
            project_files={
                "Sources/DesignSystem/PrimaryButton.swift": "struct PrimaryButton {}",
                "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
            },
            outside_files={"outside_docs/placeholder": ""},
            project_symlinks={"docs": "../outside_docs"},
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("$.project_contract.manifest", result.stderr)
        self.assertIn("inside --project-root", result.stderr)

    def test_manifest_requires_copy_and_asset_sections(self) -> None:
        result = self.run_cli(
            valid_plan(),
            manifest="# Checkout — Pipeline manifest\n",
            project_files={
                "Sources/DesignSystem/PrimaryButton.swift": "struct PrimaryButton {}",
                "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
            },
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("Feature copy inventory", result.stderr)
        self.assertIn("Sub-checklist: assets", result.stderr)

    def test_legacy_russian_asset_heading_still_validates(self) -> None:
        result = self.run_cli(
            valid_plan(),
            manifest=legacy_russian_manifest(),
            project_files={
                "Sources/DesignSystem/PrimaryButton.swift": "struct PrimaryButton {}",
                "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
            },
        )

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_manifest_headings_without_expected_tables_are_rejected(self) -> None:
        malformed_manifest = """# Checkout — Pipeline manifest

## Feature copy inventory (unique semantics only)

Inventory will be added later.

## Sub-checklist: assets (stage 2)

Assets will be added later.
"""
        result = self.run_cli(
            valid_plan(),
            manifest=malformed_manifest,
            project_files={
                "Sources/DesignSystem/PrimaryButton.swift": "struct PrimaryButton {}",
                "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
            },
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("contiguous Markdown table headed by Copy ID", result.stderr)
        self.assertIn("contiguous Markdown table with a node-id column", result.stderr)

    def test_manifest_items_cannot_be_omitted_from_plan(self) -> None:
        expanded_manifest = manifest_text().replace(
            "| checkout.submit | Submit | checkout button | simple | App.xcstrings | lookup | none | verified |",
            "| checkout.submit | Submit | checkout button | simple | App.xcstrings | lookup | none | verified |\n"
            "| checkout.title | Checkout | title | simple | App.xcstrings | lookup | none | verified |",
        ).replace(
            "| checkoutLogo | 12:30 | vector | done | exists |",
            "| checkoutLogo | 12:30 | vector | done | exists |\n"
            "| cardLogo | 12:31 | vector | done | exists |",
        )

        result = self.run_cli(valid_plan(), manifest=expanded_manifest)

        self.assertEqual(result.returncode, 1)
        self.assertIn("checkout.title", result.stderr)
        self.assertIn("12:31", result.stderr)

    def test_figma_node_state_must_reference_declared_state(self) -> None:
        plan = valid_plan()
        plan["screens"][0]["figma_nodes"][0]["state"] = "ghost"

        result = self.run_cli(plan)

        self.assertEqual(result.returncode, 1)
        self.assertIn("$.screens[0].figma_nodes[0].state", result.stderr)

    def test_figma_source_ref_must_reference_screen_node(self) -> None:
        plan = valid_plan()
        plan["screens"][0]["sources"][0]["ref"] = "99:99"

        result = self.run_cli(plan)

        self.assertEqual(result.returncode, 1)
        self.assertIn("$.screens[0].sources[0].ref", result.stderr)

    def test_external_interaction_target_requires_stable_id(self) -> None:
        for invalid_target in ("external:", "external:with spaces", "external:!!!"):
            with self.subTest(invalid_target=invalid_target):
                plan = valid_plan()
                plan["screens"][0]["interactions"][0]["to"] = invalid_target

                result = self.run_cli(
                    plan,
                    manifest=manifest_text(),
                    project_files={
                        "Sources/DesignSystem/PrimaryButton.swift": "struct PrimaryButton {}",
                        "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
                    },
                )

                self.assertEqual(result.returncode, 1)
                self.assertIn("$.screens[0].interactions[0].to", result.stderr)

    def test_schema_version_requires_an_exact_integer(self) -> None:
        for invalid_version in (True, 1.0):
            with self.subTest(invalid_version=invalid_version):
                plan = valid_plan()
                plan["schema_version"] = invalid_version

                result = self.run_cli(plan)

                self.assertEqual(result.returncode, 1)
                self.assertIn("$.schema_version", result.stderr)

    def test_invalid_source_path_is_an_actionable_diagnostic(self) -> None:
        plan = valid_plan()
        plan["screens"][0]["layout"][1]["component"]["source_ref"]["path"] = "bad\u0000.swift"

        result = self.run_cli(plan, project_files={})

        self.assertEqual(result.returncode, 1)
        self.assertIn("component.source_ref.path", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_project_root_symlink_loop_is_an_actionable_diagnostic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan_path = root / "plan.json"
            manifest_path = root / "manifest.md"
            loop = root / "loop"
            plan_path.write_text(json.dumps(valid_plan()), encoding="utf-8")
            manifest_path.write_text(manifest_text(), encoding="utf-8")
            loop.symlink_to("loop", target_is_directory=True)

            result = subprocess.run(
                [
                    sys.executable,
                    str(CLI),
                    "validate",
                    "--plan",
                    str(plan_path),
                    "--manifest",
                    str(manifest_path),
                    "--project-root",
                    str(loop),
                ],
                text=True,
                capture_output=True,
                check=False,
            )

        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)
        self.assertIn("project-root", result.stderr)

    def test_deep_json_is_an_actionable_diagnostic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plan_path = Path(tmp) / "deep.json"
            plan_path.write_text("[" * 2000 + "0" + "]" * 2000, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(CLI), "validate", "--plan", str(plan_path)],
                text=True,
                capture_output=True,
                check=False,
            )

        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)
        # Depending on the interpreter's recursion limits the deep document either
        # fails to parse or parses into a non-object; both must stay actionable.
        self.assertTrue(
            "invalid JSON" in result.stderr
            or "expected a JSON object" in result.stderr,
            result.stderr[:400],
        )

    def test_waived_merge_blocker_requires_reason_and_evidence(self) -> None:
        plan = valid_plan()
        plan["screens"][0]["interactions"][0].update(
            {"source": "tbd", "status": "waived", "merge_blocking": True}
        )
        plan["screens"][0]["unknowns"] = [
            {
                "id": "checkout-api",
                "question": "Which endpoint submits the order?",
                "status": "waived",
                "merge_blocking": True,
            }
        ]

        result = self.run_cli(plan, phase="production")

        self.assertEqual(result.returncode, 1)
        self.assertIn("$.screens[0].interactions[0].waiver", result.stderr)
        self.assertIn("$.screens[0].unknowns[0].waiver", result.stderr)

    def test_ui_phase_allows_open_behavior_but_production_rejects_it(self) -> None:
        plan = valid_plan()
        plan["screens"][0]["interactions"][0].update(
            {"source": "tbd", "status": "tbd", "merge_blocking": True}
        )
        plan["screens"][0]["unknowns"] = [
            {
                "id": "checkout-api",
                "question": "Which endpoint submits the order?",
                "status": "open",
                "merge_blocking": True,
            }
        ]

        project_files = {
            "Sources/Checkout/CheckoutView.swift": "struct CheckoutView {}",
            "Sources/DesignSystem/PrimaryButton.swift": "struct PrimaryButton {}",
            "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
        }
        ui_result = self.run_cli(
            plan,
            phase="ui",
            manifest=manifest_text(),
            project_files=project_files,
        )
        production_result = self.run_cli(
            plan,
            phase="production",
            manifest=manifest_text(),
            project_files=project_files,
        )

        self.assertEqual(ui_result.returncode, 0, ui_result.stderr)
        self.assertEqual(production_result.returncode, 1)
        self.assertIn("$.screens[0].interactions[0].status", production_result.stderr)
        self.assertIn("$.screens[0].unknowns[0].status", production_result.stderr)

    def test_resolved_state_and_interaction_require_real_provenance(self) -> None:
        plan = valid_plan()
        plan["screens"][0]["states"][1].update({"source": "tbd", "status": "resolved"})
        plan["screens"][0]["interactions"][0].update(
            {"source": "tbd", "status": "resolved"}
        )

        result = self.run_cli(
            plan,
            phase="production",
            manifest=manifest_text(),
            project_files={
                "Sources/Checkout/CheckoutView.swift": "struct CheckoutView {}",
                "Sources/DesignSystem/PrimaryButton.swift": "struct PrimaryButton {}",
                "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
            },
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("$.screens[0].states[1].source", result.stderr)
        self.assertIn("$.screens[0].interactions[0].source", result.stderr)

    def test_production_rejects_tbd_visual_state(self) -> None:
        plan = valid_plan()
        plan["screens"][0]["states"][1]["status"] = "tbd"

        result = self.run_cli(
            plan,
            phase="production",
            manifest=manifest_text(),
            project_files={
                "Sources/Checkout/CheckoutView.swift": "struct CheckoutView {}",
                "Sources/DesignSystem/PrimaryButton.swift": "struct PrimaryButton {}",
                "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
            },
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("$.screens[0].states[1].status", result.stderr)

    def test_evidenced_waiver_can_pass_production(self) -> None:
        plan = valid_plan()
        plan["screens"][0]["interactions"][0].update(
            {
                "source": "tbd",
                "status": "waived",
                "merge_blocking": True,
                "waiver": {
                    "reason": "Backend rollout is tracked separately",
                    "evidence": "owner=payments issue=PAY-42 expires=2026-09-01",
                },
            }
        )

        result = self.run_cli(
            plan,
            phase="production",
            manifest=manifest_text(),
            project_files={
                "Sources/Checkout/CheckoutView.swift": "struct CheckoutView {}",
                "Sources/DesignSystem/PrimaryButton.swift": "struct PrimaryButton {}",
                "Sources/DesignSystem/Spacing.swift": "enum Spacing { static let m = 8 }",
            },
        )

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_bundled_template_self_check_allows_placeholders(self) -> None:
        result = subprocess.run(
            [
                sys.executable,
                str(CLI),
                "validate",
                "--plan",
                str(TEMPLATE),
                "--phase",
                "ui",
                "--allow-placeholders",
            ],
            text=True,
            capture_output=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("UI_PLAN_VALID", result.stdout)


if __name__ == "__main__":
    unittest.main()
