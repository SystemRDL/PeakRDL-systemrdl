import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from systemrdl import RDLCompiler

from peakrdl_systemrdl.exporter import SystemRDLExporter


class TestCounterAliases(unittest.TestCase):
    def test_round_trip(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "input.rdl"
            output = Path(directory) / "output.rdl"
            source.write_text("""
                addrmap top {
                    reg {
                        field { counter; saturate; threshold = 3; } a[3:0];
                        field { counter; incrsaturate = 7; incrthreshold; } b[7:4];
                    } counters;
                };
            """, encoding="utf-8")
            compiler = RDLCompiler()
            compiler.compile_file(str(source))
            SystemRDLExporter().export(compiler.elaborate(), str(output))

            reader = RDLCompiler()
            reader.compile_file(str(output))
            reg = reader.elaborate().top.get_child_by_name("counters")
            a, b = reg.fields()
            self.assertIs(a.get_property("incrsaturate"), True)
            self.assertEqual(a.get_property("incrthreshold"), 3)
            self.assertEqual(b.get_property("incrsaturate"), 7)
            self.assertIs(b.get_property("incrthreshold"), True)
