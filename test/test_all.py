import glob

import base

from parameterized import parameterized_class

files = sorted(glob.glob("testcases/*.rdl"))

@parameterized_class([{"rdl_file": f} for f in files])
class TestAll(base.BaseRDLTestcase):
    def test_roundtrip(self) -> None:
        self.do_test()
