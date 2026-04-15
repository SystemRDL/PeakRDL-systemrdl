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

    @property
    def pkg_file(self) -> str:
        """Optional UDP package sidecar: testcases/foo.rdl -> testcases/foo_pkg.rdl"""
        base, ext = os.path.splitext(self.rdl_file)
        return base + "_pkg" + ext

    def do_export(self) -> None:
        os.makedirs(self.output_dir, exist_ok=True)

        this_dir = os.path.dirname(__file__)
        rdl_path = os.path.join(this_dir, self.rdl_file)
        pkg_path = os.path.join(this_dir, self.pkg_file)

        rdlc = RDLCompiler()
        if os.path.isfile(pkg_path):
            rdlc.compile_file(pkg_path)
        rdlc.compile_file(rdl_path)
        top = rdlc.elaborate()

        x = SystemRDLExporter()
        x.export(top, os.path.join(self.output_dir, "out.rdl"))

    def do_recompile(self) -> None:
        # Compile the UDP package first (if present) to bring property
        # declarations into scope, then compile the exported output.
        # Mirrors the multi-file peakrdl flow: peakrdl -f pkg.rdl -f out.rdl
        this_dir = os.path.dirname(__file__)
        pkg_path = os.path.join(this_dir, self.pkg_file)

        rdlc = RDLCompiler()
        if os.path.isfile(pkg_path):
            rdlc.compile_file(pkg_path)
        rdlc.compile_file(os.path.join(self.output_dir, "out.rdl"))
        rdlc.elaborate()

    def do_test(self) -> None:
        self.do_export()
        self.do_recompile()
