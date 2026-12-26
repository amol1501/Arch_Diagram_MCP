import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

from pydantic import ValidationError

from arch_diagram.icons import list_icons, providers, resolve_icon
from arch_diagram.models import DiagramSpec
from arch_diagram.renderer import render


class DiagramValidationTests(unittest.TestCase):
    def test_discovers_cloud_provider_icons(self):
        self.assertTrue({"aws", "azure", "gcp", "oci"}.issubset(providers()))
        self.assertEqual(list_icons("azure", "VMScaleSet", 1)[0].path, "azure.compute.VMScaleSet")
        self.assertEqual(list_icons("Azure", "VMScaleSet", 1)[0].path, "azure.compute.VMScaleSet")
        self.assertEqual(resolve_icon("aws.compute.EC2").__name__, "EC2")
        self.assertEqual(resolve_icon("Azure.Compute.VM").__name__, "VM")

    def test_rejects_unknown_edge_endpoint(self):
        with self.assertRaisesRegex(ValidationError, "Unknown edge endpoint"):
            DiagramSpec.model_validate({
                "name": "invalid",
                "nodes": [{"id": "a", "label": "A"}],
                "edges": [{"source": "a", "target": "missing"}],
            })

    def test_rejects_cluster_cycle(self):
        with self.assertRaisesRegex(ValidationError, "Cluster cycle"):
            DiagramSpec.model_validate({
                "name": "invalid",
                "clusters": [{"id": "a", "label": "A", "parent": "b"}, {"id": "b", "label": "B", "parent": "a"}],
                "nodes": [{"id": "n", "label": "N"}],
            })

    def test_rejects_output_escape(self):
        spec = DiagramSpec(name="safe", nodes=[{"id": "a", "label": "A"}])
        with self.assertRaisesRegex(ValueError, "without"):
            render(spec, "../outside")


@unittest.skipUnless(shutil.which("dot"), "Graphviz dot is required")
class DiagramRenderingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.patch = patch.dict(os.environ, {"ARCH_DIAGRAM_OUTPUT_DIR": str(self.root)})
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def test_renders_editable_nested_graph(self):
        spec = DiagramSpec.model_validate({
            "name": "Nested Architecture",
            "clusters": [
                {"id": "cloud", "label": "Cloud"},
                {"id": "subnet", "label": "Subnet", "parent": "cloud"},
            ],
            "nodes": [
                {"id": "api", "label": "API", "icon": "aws.compute.EC2", "cluster": "subnet"},
                {"id": "db", "label": "Database", "icon": "azure.database.DatabaseForPostgresqlServers", "cluster": "cloud"},
            ],
            "edges": [{"source": "api", "target": "db", "label": "TLS", "style": "dashed"}],
        })
        result = render(spec)
        for path in result.files.values():
            self.assertTrue(Path(path).is_file())
        self.assertTrue((self.root / "nested-architecture" / "spec.json").is_file())
        root = ET.parse(result.files["drawio"]).getroot()
        cells = {cell.get("id"): cell for cell in root.findall(".//mxCell")}
        self.assertEqual(cells["c_subnet"].get("parent"), "c_cloud")
        self.assertEqual(cells["n_api"].get("parent"), "c_subnet")
        self.assertEqual(cells["e_0"].get("source"), "n_api")
        self.assertEqual(cells["e_0"].get("target"), "n_db")
        self.assertEqual(cells["e_0"].get("value"), "TLS")
        self.assertIn("dashed=1", cells["e_0"].get("style"))
        self.assertIn("image=data:image/png,iVBOR", cells["n_api"].get("style"))
        self.assertIn("data:image/png;base64,", Path(result.files["svg"]).read_text())
        self.assertNotIn(str(self.root / ".venv"), Path(result.files["dot"]).read_text())
        self.assertIn("icons/", Path(result.files["dot"]).read_text())

    def test_overwrite_requires_explicit_flag(self):
        spec = DiagramSpec(name="Existing", nodes=[{"id": "a", "label": "A"}])
        render(spec)
        with self.assertRaises(FileExistsError):
            render(spec)
        self.assertEqual(render(spec, overwrite=True).node_count, 1)


if __name__ == "__main__":
    unittest.main()
