import re
import unittest
from pathlib import Path

class GateCallerContractTests(unittest.TestCase):
    def test_gate_caller_tracks_gate_main_and_maps_secret(self):
        # 这个仓是 gate 侧的金丝雀：它的职责就是拿 zlxlabs/gate 的主干跑在最前面，
        # 给 v2 标签的前移提供「这个提交真的跑绿过」的行为证据。
        # 所以这里断言的是**意图**（跟随 main），不是某个具体 SHA——
        # 钉 SHA 在本仓是错的：每次换钉都会让这条断言过期，
        # 而它过期的表现是门禁红，跟真实缺陷长得一模一样。
        # 钉 @v2 同样是错的，那会构成循环：v2 只前移到金丝雀验过的提交。
        workflow = (Path(__file__).parents[1] / ".github/workflows/gate.yml").read_text()
        self.assertRegex(
            workflow,
            r"(?m)^\s*uses:\s+zlxlabs/gate/\.github/workflows/gate-v2\.yml@main\s*$",
        )
        self.assertRegex(workflow, r"FEISHU_CI_WEBHOOK:\s*\$\{\{\s*secrets\.FEISHU_CI_WEBHOOK\s*\}\}")

    def test_tested_evidence_job_contract(self):
        workflow = (Path(__file__).parents[1] / ".github/workflows/gate.yml").read_text()
        # 跨仓日志权限只能在 canary 侧判定，见 README「tested-evidence」一节。
        self.assertRegex(workflow, r"(?m)^  tested-evidence:\s*$")
        # 等 gate（可重用调用 job）全部结束后才读同 run 日志
        self.assertRegex(workflow, r"(?m)^    needs: gate\s*$")
        # 判定走本仓脚本，不宽泛搜索整份日志
        self.assertRegex(workflow, r"python3 scripts/verify_tested_evidence\.py")

    def test_doc_paths_trigger_gate_and_only_receipt_stays_ignored(self):
        # 纯文档 PR 必须触发 gate：再 paths-ignore **.md / docs/** 会让
        # gate / primary 缺席，合并前检查空等 120 分钟。.ci-release-receipt
        # 仍由本 workflow 的 paths-ignore 隔离，交给 release-receipt.yml。
        workflow = (Path(__file__).parents[1] / ".github/workflows/gate.yml").read_text()
        self.assertRegex(
            workflow,
            r"(?m)^    # .+\n    paths-ignore:\n      - '\.ci-release-receipt'\n",
        )
        paths_ignore = re.search(
            r"(?m)^    paths-ignore:\n(?P<body>(?:      [^\n]*\n)*)",
            workflow,
        )
        self.assertIsNotNone(paths_ignore)
        entries = [
            line.strip()[2:].strip("'\"")
            for line in paths_ignore.group("body").splitlines()
            if line.strip().startswith("- ")
        ]
        self.assertEqual(entries, [".ci-release-receipt"])
        exempt = re.search(
            r"(?m)^      review_exempt_paths: \|\n(?P<body>(?:        [^\n]*\n)*)",
            workflow,
        )
        self.assertIsNotNone(exempt)
        exempt_entries = [
            line.strip() for line in exempt.group("body").splitlines() if line.strip()
        ]
        # gate-v2 只接受目录前缀或精确路径；写入 **.md 会作废整段声明。
        self.assertEqual(exempt_entries, ["docs/**"])
