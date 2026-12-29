import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build.py"
SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><style>%s</style><path d="M0 0" marker-end="%s"/></svg>'
FLOW = "flowchart LR\n  A(one) --> B(two):::main\n"


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.out = self.root / ".project-insight"
        (self.out / "diagrams").mkdir(parents=True)

    def build(self, name, source, minute=0, notes="", **extra):
        (self.out / "diagrams" / name).write_text(source, encoding="utf-8")
        diagram = dict(title="t", description="d", status="fact", evidence=["a.py:1"], file="diagrams/" + name, **extra)
        model = dict(schema_version=1, name="n", summary="s", tech_stack=[], findings=[], files=[], diagrams=[diagram],
                     analysis=dict(timestamp=f"2026-01-01T00:{minute:02}:00+00:00", agent="a", scope="s", commit=None, dirty=None))
        (self.out / "project.json").write_text(json.dumps(model), encoding="utf-8")
        (self.out / "notes.md").write_text(notes, encoding="utf-8")
        run = subprocess.run([sys.executable, str(SCRIPT), "--project", str(self.root)], capture_output=True, text=True)
        return run.returncode, run.stderr

    def html(self):
        return (self.out / "index.html").read_text(encoding="utf-8")

    def test_mermaid_library_is_embedded_once(self):
        self.assertEqual(self.build("a.mmd", FLOW), (0, ""))
        first = len(self.html())
        self.assertEqual(self.build("a.mmd", FLOW, notes="- note\n"), (0, ""))
        self.assertLess(len(self.html()) - first, 10000)
        self.assertNotIn("__MERMAID_LIB__", self.html())

    def test_svg_only_report_stays_small(self):
        self.assertEqual(self.build("a.svg", SVG % ("", "url(#m)"))[0], 0)
        self.assertLess(len(self.html()), 200000)

    def test_svg_local_references(self):
        for i, ref in enumerate(["url(#m)", "url('#m')", "url( #m )", "url( '#m' )"]):
            with self.subTest(ref):
                self.assertEqual(self.build("a.svg", SVG % (f"path{{marker-end:{ref}}}", ref), i), (0, ""))

    def test_svg_external_references_are_rejected(self):
        for ref in ["url(http://x/a)", "url('http://x/a')", "url( 'data:x' )", "url(//x)"]:
            for css, attr in [("", ref), (f"path{{fill:{ref}}}", "none")]:
                with self.subTest(ref=ref, css=css):
                    self.assertEqual(self.build("a.svg", SVG % (css, attr))[0], 1)

    def test_mermaid_rules(self):
        bad = ["pie\n", FLOW + "  classDef main fill:red\n", FLOW + "  style A fill:red\n",
               FLOW + '  click A "http://x"\n', "%%{init: {}}%%\n" + FLOW, "---\ntitle: x\n---\n" + FLOW]
        for source in bad:
            with self.subTest(source):
                self.assertEqual(self.build("a.mmd", source)[0], 1)

    def test_nodes(self):
        node = dict(title="t", description="d", evidence=[])
        self.assertEqual(self.build("a.mmd", FLOW, nodes={"A": node}), (0, ""))
        self.assertIn("not in", self.build("a.mmd", FLOW, nodes={"Z": node})[1])
        self.assertEqual(self.build("a.mmd", FLOW, nodes={"A": {"title": "t"}})[0], 1)
        self.assertEqual(self.build("a.mmd", "erDiagram\n  A ||--o{ B : has\n", nodes={"A": node})[0], 1)

    def test_node_links(self):
        node = dict(title="t", description="d", evidence=[], diagram="diagrams/missing.mmd")
        self.assertIn("another diagram", self.build("a.mmd", FLOW, nodes={"A": node})[1])
        node["diagram"] = "diagrams/a.mmd"
        self.assertIn("another diagram", self.build("a.mmd", FLOW, nodes={"A": node})[1])


if __name__ == "__main__":
    unittest.main()
