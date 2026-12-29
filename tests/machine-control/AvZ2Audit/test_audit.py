"""Self-tests for the audit's fail-closed input and lexical measurement."""
import pathlib
import tempfile
import unittest
import audit

class AuditTests(unittest.TestCase):
    def test_keep_lines_hide_comments_literals(self):
        code = """// AConnect
/* AConnect
ACoLaunch */ auto x=LR"note(AConnect();
co_await something)note";
const char* a="AConnect"; auto k='T';
AConnect(7); co_await local;
"""
        masked = audit.masked(code)
        assert len(masked)==len(code)
        assert masked.count("\n")==code.count("\n")
        assert audit.CALL.findall(masked)==["AConnect"]
        assert "co_await local" in masked
        assert "co_await something" not in masked
    def test_wrong_source_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d); (root/"main.cpp").write_text("int main() {}")
            with self.assertRaisesRegex(ValueError,"not the audited pinned bytes"):
                audit.read_pinned(root)
    def test_symlink_rejected_without_dereferencing(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d); (root/"main.cpp").symlink_to(root/"missing.cpp")
            with self.assertRaisesRegex(ValueError,"not a bounded regular file"):
                audit.read_pinned(root)

if __name__=="__main__":unittest.main()
