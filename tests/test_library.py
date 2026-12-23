import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_catalog  # noqa: E402
import validate  # noqa: E402

YAML = """apiVersion: automation.opsmx.io/v1
kind: Automation
name: Demo report
description: Reports on one application. Read-only.
functions: [Security reporting]
personas: [Developer]
requests:
  - Report on {{application}}.
"""


class LibraryTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        shutil.copy(ROOT / "taxonomy.yaml", self.root)
        (self.root / "automations/com/demo").mkdir(parents=True)
        (self.root / "docs/com/demo/report").mkdir(parents=True)
        self.write("automations/com/demo/report.yaml", YAML)

    def write(self, path, text):
        (self.root / path).write_text(text, encoding="utf-8")

    def messages(self):
        return " | ".join(f"{where}: {message}" for where, message in validate.validate(self.root))

    def readme(self):
        text = (ROOT / "templates/README.md").read_text(encoding="utf-8")
        return (text.replace("your-github-login", "someone").replace("SSD release you ran it on", "December")
                .replace("TODO", "Done").replace("application`", "application`"))

    def test_a_yaml_alone_passes(self):
        self.assertEqual(self.messages(), "")

    def test_the_filled_template_passes(self):
        self.write("docs/com/demo/report/README.md", self.readme())
        self.write("docs/com/demo/report/example-output.md", "Three findings.")
        self.assertEqual(self.messages(), "")

    def test_the_unfilled_template_is_refused(self):
        shutil.copy(ROOT / "templates/README.md", self.root / "docs/com/demo/report/README.md")
        self.assertIn("placeholder text", self.messages())

    def test_an_unknown_persona_is_refused(self):
        self.write("automations/com/demo/report.yaml", YAML.replace("[Developer]", "[Complinance]"))
        self.assertIn("'Complinance' is not in taxonomy.yaml", self.messages())

    def test_capitals_do_not_count_and_the_catalog_uses_the_list_spelling(self):
        self.write("automations/com/demo/report.yaml", YAML.replace("[Security reporting]", "[Security Reporting]"))
        self.assertEqual(self.messages(), "")
        build_catalog.build(self.root, self.root / "site")
        html = (self.root / "site/function.html").read_text(encoding="utf-8")
        self.assertIn("<h2>Security reporting</h2>", html)
        self.assertNotIn("Not yet classified", html)

    def test_an_unclosed_parameter_is_refused(self):
        self.write("automations/com/demo/report.yaml", YAML.replace("{{application}}", "{{application"))
        self.assertIn("never closed", self.messages())

    def test_an_internal_hostname_is_refused(self):
        self.write("docs/com/demo/report/example-output.md", "See build.acme.internal")
        self.assertIn("internal hostname", self.messages())

    def test_docs_without_an_automation_are_refused(self):
        (self.root / "docs/com/demo/other").mkdir()
        self.write("docs/com/demo/other/README.md", self.readme())
        self.assertIn("no automation matches", self.messages())

    def test_html_in_documentation_is_not_run(self):
        self.write("docs/com/demo/report/README.md", self.readme() + "\n<script>alert(1)</script>\n[x](javascript:alert(1))\n")
        build_catalog.build(self.root, self.root / "site")
        html = (self.root / "site/a/com.demo.report.html").read_text(encoding="utf-8")
        self.assertNotIn("<script>", html)
        self.assertNotIn('href="javascript:', html)


if __name__ == "__main__":
    unittest.main()
