import os
from unittest import TestCase

from systemrdl import RDLCompiler
from peakrdl_systemrdl import SystemRDLExporter


class BaseRDLTestcase(TestCase):
    rdl_file = ""

    @property
    def output_dir(self) -> str:
        this_dir = os.path.dirname(__file__)
        return os.path.join(this_dir, "test.out", self.__class__.__name__)

    def do_export(self) -> None:
        os.makedirs(self.output_dir, exist_ok=True)
        rdl_path = os.path.join(os.path.dirname(__file__), self.rdl_file)

        rdlc = RDLCompiler()
        rdlc.compile_file(rdl_path)
        top = rdlc.elaborate()

        x = SystemRDLExporter()
        x.export(top, os.path.join(self.output_dir, "out.rdl"))

    def do_recompile(self) -> None:
        rdlc = RDLCompiler()
        rdlc.compile_file(os.path.join(self.output_dir, "out.rdl"))
        rdlc.elaborate()

    def do_test(self) -> None:
        self.do_export()
        self.do_recompile()
