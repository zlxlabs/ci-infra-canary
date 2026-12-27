import importlib.util
import json
import re
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path


ROOT = Path(__file__).parents[1]


def _run_script_bodies(workflow: str) -> str:
    lines = workflow.splitlines()
    bodies: list[str] = []
    index = 0
    while index < len(lines):
        stripped = lines[index].lstrip()
        indent = len(lines[index]) - len(stripped)
        if stripped == "run: |" or stripped.startswith("run: |"):
            index += 1
            buf: list[str] = []
            while index < len(lines):
                if lines[index].strip() == "":
                    buf.append(lines[index])
                    index += 1
                    continue
                line_indent = len(lines[index]) - len(lines[index].lstrip())
                if line_indent <= indent:
                    break
                buf.append(lines[index])
                index += 1
            bodies.append("\n".join(buf))
            continue
        if stripped.startswith("run:"):
            bodies.append(stripped[len("run:") :])
            index += 1
            continue
        index += 1
    return "\n".join(bodies)


def _load_health_server():
    path = ROOT / "scripts" / "canary_health_server.py"
    spec = importlib.util.spec_from_file_location("canary_health_server", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DeployCanaryContractTests(unittest.TestCase):
    def test_healthz_returns_ok_and_unknown_path_returns_404(self):
        source = (ROOT / "scripts" / "canary_health_server.py").read_text()
        self.assertIn('{"status":"ok"}', source)
        self.assertRegex(
            source,
            r'ThreadingHTTPServer\(\("0\.0\.0\.0", port\), HealthHandler\)',
        )
        self.assertIn('os.environ.get("PORT", "8000")', source)
        module = _load_health_server()
        server = module.ThreadingHTTPServer(("127.0.0.1", 0), module.HealthHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = server.server_address[1]
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz") as resp:
                body = resp.read()
                self.assertEqual(resp.status, 200)
                self.assertEqual(body, b'{"status":"ok"}')
                self.assertEqual(json.loads(body), {"status": "ok"})
            with self.assertRaises(urllib.error.HTTPError) as caught:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/not-a-route")
            self.assertEqual(caught.exception.code, 404)
            caught.exception.close()
        finally:
            server.shutdown()
            thread.join(timeout=5)
            server.server_close()
            self.assertFalse(thread.is_alive())

    def test_dockerfile_pins_old_uv_and_does_not_touch_the_lock(self):
        dockerfile = (ROOT / "Dockerfile").read_text()
        self.assertRegex(dockerfile, r"(?m)^FROM python:3\.12-slim\s*$")
        self.assertIn("ghcr.io/astral-sh/uv:0.5.11", dockerfile)
        self.assertRegex(dockerfile, r"COPY --from=ghcr\.io/astral-sh/uv:0\.5\.11 /uv ")
        self.assertIn("pyproject.toml", dockerfile)
        self.assertIn("uv.lock", dockerfile)
        self.assertRegex(dockerfile, r"(?m)^RUN uv sync --frozen --no-install-project\s*$")
        self.assertIn("scripts/canary_health_server.py", dockerfile)
        self.assertRegex(dockerfile, r"(?m)^EXPOSE 8000\s*$")
        self.assertRegex(
            dockerfile,
            r'(?m)^CMD \["python3", "scripts/canary_health_server\.py"\]\s*$',
        )
        self.assertNotIn("proxy-index", dockerfile)
        self.assertNotIn("type=secret", dockerfile)

    def test_dockerignore_drops_vcs_venv_and_docs(self):
        lines = {
            line.strip()
            for line in (ROOT / ".dockerignore").read_text().splitlines()
            if line.strip() and not line.strip().startswith("#")
        }
        for entry in (".git", ".venv", "__pycache__", ".pytest_cache", "docs"):
            self.assertIn(entry, lines)

    def test_compose_image_port_and_log_rotation_match_the_probe(self):
        compose = (ROOT / "docker-compose.yml").read_text()
        self.assertRegex(compose, r"(?m)^  ci-infra-canary:\s*$")
        self.assertRegex(compose, r"(?m)^    image: ci-infra-canary:latest\s*$")
        self.assertRegex(compose, r"(?m)^    container_name: ci-infra-canary\s*$")
        self.assertIn('"127.0.0.1:18099:8000"', compose)
        self.assertRegex(compose, r"(?m)^    restart: unless-stopped\s*$")
        self.assertIn("http://127.0.0.1:8000/healthz", compose)
        self.assertRegex(compose, r"(?m)^      driver: json-file\s*$")
        self.assertRegex(compose, r'(?m)^        max-size: "10m"\s*$')
        self.assertRegex(compose, r'(?m)^        max-file: "3"\s*$')

    def test_deploy_workflow_calls_build_deploy_main_without_secret_inherit(self):
        workflow = (ROOT / ".github/workflows/deploy-canary.yml").read_text()
        self.assertRegex(workflow, r"(?m)^name: deploy-canary\s*$")
        self.assertRegex(workflow, r"(?m)^  workflow_dispatch:\s*$")
        self.assertRegex(workflow, r"(?m)^  push:\s*$")
        self.assertRegex(workflow, r"(?m)^      - main\s*$")
        for path in (
            "Dockerfile",
            "uv.lock",
            "pyproject.toml",
            "docker-compose.yml",
            "scripts/canary_health_server.py",
            ".github/workflows/deploy-canary.yml",
            ".dockerignore",
        ):
            self.assertRegex(workflow, rf"(?m)^      - {re.escape(path)}\s*$")
        self.assertRegex(
            workflow,
            r"(?m)^  deploy:\n    needs: check-fresh-sha\n    uses: zlxlabs/ci-templates/\.github/workflows/build-deploy\.yml@main\s*$",
        )
        self.assertRegex(workflow, r"(?m)^      image_name: ci-infra-canary\s*$")
        self.assertRegex(
            workflow,
            r"(?m)^      host: \$\{\{\s*vars\.CANARY_DEPLOY_HOST\s*\}\}\s*$",
        )
        self.assertRegex(
            workflow,
            r"(?m)^      ssh_user: \$\{\{\s*vars\.CANARY_DEPLOY_USER\s*\}\}\s*$",
        )
        self.assertNotRegex(workflow, r"(?m)^\s*local_registry:")
        self.assertRegex(workflow, r"(?m)^      deploy_dir: /opt/tools/ci-infra-canary\s*$")
        self.assertRegex(
            workflow,
            r"(?m)^      healthcheck_url: http://127\.0\.0\.1:18099/healthz\s*$",
        )
        self.assertRegex(workflow, r"(?m)^      ci_templates_ref: main\s*$")
        self.assertRegex(workflow, r"(?m)^      runner: self\s*$")
        for secret in (
            "ACR_USERNAME",
            "ACR_PASSWORD",
            "SSH_DEPLOY_KEY",
            "KNOWN_HOSTS",
            "TS_AUTHKEY",
            "CI_TEMPLATES_PAT",
        ):
            self.assertRegex(
                workflow,
                rf"(?m)^      {secret}: \$\{{{{\s*secrets\.{secret}\s*\}}}}\s*$",
            )
        self.assertNotRegex(workflow, r"secrets:\s*inherit")
        self.assertIn("ci-infra-canary:latest", (ROOT / "docker-compose.yml").read_text())
        self.assertRegex((ROOT / "Dockerfile").read_text(), r"(?m)^EXPOSE 8000\s*$")

    def test_check_fresh_sha_rejects_reused_image_without_splicing_secrets(self):
        workflow = (ROOT / ".github/workflows/deploy-canary.yml").read_text()
        self.assertRegex(workflow, r"(?m)^  check-fresh-sha:\s*$")
        self.assertRegex(
            workflow,
            r"(?m)^    runs-on: \[self-hosted, linux, x64, ci\]\s*$",
        )
        self.assertRegex(
            workflow,
            r"(?m)^      LOCAL_REGISTRY: \$\{\{\s*vars\.LOCAL_REGISTRY\s*\}\}\s*$",
        )
        self.assertRegex(
            workflow,
            r"(?m)^      ACR_REGISTRY: crpi-0vsre5argteykh9m\.cn-guangzhou\.personal\.cr\.aliyuncs\.com\s*$",
        )
        self.assertRegex(
            workflow,
            r"(?m)^      ACR_USERNAME: \$\{\{\s*secrets\.ACR_USERNAME\s*\}\}\s*$",
        )
        self.assertRegex(
            workflow,
            r"(?m)^      ACR_PASSWORD: \$\{\{\s*secrets\.ACR_PASSWORD\s*\}\}\s*$",
        )
        scripts = _run_script_bodies(workflow)
        self.assertIn('tag="${GITHUB_SHA::12}"', scripts)
        self.assertIn("docker buildx imagetools inspect", scripts)
        self.assertIn("::error::canary-reused-image", scripts)
        self.assertIn('printf \'%s\' "$ACR_PASSWORD" | docker login', scripts)
        self.assertNotIn("${{", scripts)
        self.assertNotRegex(scripts, r"secrets\.")
        self.assertNotRegex(scripts, r"\.ts\.net")
        self.assertRegex(
            workflow,
            r"(?m)^      ssh_user: \$\{\{\s*vars\.CANARY_DEPLOY_USER\s*\}\}\s*$",
        )


if __name__ == "__main__":
    unittest.main()
