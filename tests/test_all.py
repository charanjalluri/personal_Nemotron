"""
Tests for Nemotron AI Studio backend.
Run with: python -m pytest tests/ -v
"""
import pytest
import asyncio
import os
import sys
from pathlib import Path

# Ensure backend is importable
sys.path.insert(0, str(Path(__file__).parent.parent))

# Set required env vars for tests
os.environ.setdefault("NVIDIA_API_KEY", "test-key-for-unit-tests")
os.environ.setdefault("DATABASE_URL", "sqlite:///./data/test_nemotron.db")


# ============================================================
# Test: Security utilities
# ============================================================
class TestSecurity:
    def test_safe_path_within_base(self):
        from backend.utils.security import is_safe_path
        assert is_safe_path("/base/dir", "/base/dir/subdir/file.py") is True

    def test_safe_path_traversal_blocked(self):
        from backend.utils.security import is_safe_path
        assert is_safe_path("/base/dir", "/base/dir/../../etc/passwd") is False

    def test_safe_path_exact_base(self):
        from backend.utils.security import is_safe_path
        assert is_safe_path("/base/dir", "/base/dir") is True

    def test_validate_upload_valid_pdf(self):
        from backend.utils.security import validate_upload_file
        ok, err = validate_upload_file("document.pdf", 1024, 50 * 1024 * 1024)
        assert ok is True
        assert err == ""

    def test_validate_upload_too_large(self):
        from backend.utils.security import validate_upload_file
        ok, err = validate_upload_file("document.pdf", 100 * 1024 * 1024, 50 * 1024 * 1024)
        assert ok is False
        assert "large" in err.lower()

    def test_validate_upload_bad_extension(self):
        from backend.utils.security import validate_upload_file
        ok, err = validate_upload_file("virus.exe", 100, 50 * 1024 * 1024)
        assert ok is False

    def test_sanitize_filename(self):
        from backend.utils.security import sanitize_filename
        result = sanitize_filename("../../../etc/passwd")
        assert ".." not in result
        assert "/" not in result

    def test_sanitize_input_removes_null(self):
        from backend.utils.security import sanitize_input
        result = sanitize_input("hello\x00world")
        assert "\x00" not in result

    def test_sanitize_input_truncates(self):
        from backend.utils.security import sanitize_input
        long_input = "a" * 100000
        result = sanitize_input(long_input, max_length=1000)
        assert len(result) <= 1000


# ============================================================
# Test: Document text extraction
# ============================================================
class TestDocumentExtraction:
    def test_extract_txt(self, tmp_path):
        from backend.services.documents import extract_text
        f = tmp_path / "test.txt"
        f.write_text("Hello world\nThis is a test.")
        text, pages = extract_text(str(f), "txt")
        assert "Hello world" in text
        assert pages == 1

    def test_extract_json(self, tmp_path):
        from backend.services.documents import extract_text
        import json
        data = {"key": "value", "number": 42}
        f = tmp_path / "test.json"
        f.write_text(json.dumps(data))
        text, pages = extract_text(str(f), "json")
        assert "value" in text
        assert pages == 1

    def test_extract_csv(self, tmp_path):
        from backend.services.documents import extract_text
        f = tmp_path / "test.csv"
        f.write_text("name,age\nAlice,30\nBob,25")
        text, pages = extract_text(str(f), "csv")
        assert "Alice" in text
        assert pages == 1

    def test_unsupported_type_raises(self, tmp_path):
        from backend.services.documents import extract_text
        f = tmp_path / "test.xyz"
        f.write_text("content")
        with pytest.raises(ValueError, match="Unsupported"):
            extract_text(str(f), "xyz")

    def test_chunk_text(self):
        from backend.services.documents import chunk_text
        text = "A" * 2000
        chunks = chunk_text(text, chunk_size=500, overlap=50)
        assert len(chunks) > 1
        for c in chunks:
            assert len(c["text"]) <= 500

    def test_chunk_text_preserves_content(self):
        from backend.services.documents import chunk_text
        text = "Hello world. " * 100
        chunks = chunk_text(text, chunk_size=100, overlap=10)
        # Reconstruct (ignoring overlaps) and check content is present
        assert any("Hello world" in c["text"] for c in chunks)


# ============================================================
# Test: Filesystem tools
# ============================================================
class TestFilesystemTools:
    def test_read_file_success(self, tmp_path):
        from backend.tools.filesystem import read_file
        f = tmp_path / "hello.py"
        f.write_text("print('hello')")
        result = read_file(str(tmp_path), "hello.py")
        assert result["content"] == "print('hello')"
        assert result["truncated"] is False

    def test_read_file_path_traversal(self, tmp_path):
        from backend.tools.filesystem import read_file
        result = read_file(str(tmp_path), "../../etc/passwd")
        assert "error" in result
        assert "denied" in result["error"].lower()

    def test_read_file_not_found(self, tmp_path):
        from backend.tools.filesystem import read_file
        result = read_file(str(tmp_path), "nonexistent.py")
        assert "error" in result

    def test_list_files_success(self, tmp_path):
        from backend.tools.filesystem import list_files
        (tmp_path / "a.py").write_text("")
        (tmp_path / "b.js").write_text("")
        result = list_files(str(tmp_path), "")
        assert "items" in result
        names = [item["name"] for item in result["items"]]
        assert "a.py" in names
        assert "b.js" in names

    def test_list_files_traversal_blocked(self, tmp_path):
        from backend.tools.filesystem import list_files
        result = list_files(str(tmp_path), "../../")
        assert "error" in result


# ============================================================
# Test: Search tools
# ============================================================
class TestSearchTools:
    def test_search_finds_content(self, tmp_path):
        from backend.tools.search import search_files
        f = tmp_path / "main.py"
        f.write_text("def authenticate(user):\n    pass\n")
        result = search_files(str(tmp_path), "authenticate")
        assert result["total_matches"] > 0
        assert any("main.py" in r["file"] for r in result["results"])

    def test_search_no_results(self, tmp_path):
        from backend.tools.search import search_files
        (tmp_path / "code.py").write_text("print('hello')")
        result = search_files(str(tmp_path), "zebra_unicorn_xyz")
        assert result["total_matches"] == 0


# ============================================================
# Test: Database & Memory
# ============================================================
class TestMemory:
    @pytest.fixture(autouse=True)
    def setup_db(self):
        from backend.database.database import SessionLocal, Base, engine
        from backend.database import models  # noqa - register all models
        Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()
        yield
        self.db.close()
        Base.metadata.drop_all(bind=engine)

    def test_create_conversation(self):
        from backend.services.memory import create_conversation
        conv = create_conversation(self.db, title="Test Chat", mode="chat")
        assert conv.id is not None
        assert conv.title == "Test Chat"
        assert conv.mode == "chat"

    def test_add_and_get_messages(self):
        from backend.services.memory import create_conversation, add_message, get_messages
        conv = create_conversation(self.db)
        add_message(self.db, conv.id, "user", "Hello!")
        add_message(self.db, conv.id, "assistant", "Hi there!")
        msgs = get_messages(self.db, conv.id)
        assert len(msgs) == 2
        assert msgs[0].role == "user"
        assert msgs[1].role == "assistant"

    def test_auto_title_from_first_message(self):
        from backend.services.memory import create_conversation, add_message, get_conversation
        conv = create_conversation(self.db)
        assert conv.title == "New Conversation"
        add_message(self.db, conv.id, "user", "What is machine learning?")
        updated = get_conversation(self.db, conv.id)
        assert updated.title != "New Conversation"
        assert "machine learning" in updated.title.lower()

    def test_delete_conversation(self):
        from backend.services.memory import create_conversation, delete_conversation, get_conversation
        conv = create_conversation(self.db)
        delete_conversation(self.db, conv.id)
        assert get_conversation(self.db, conv.id) is None

    def test_clear_messages(self):
        from backend.services.memory import create_conversation, add_message, get_messages, clear_messages
        conv = create_conversation(self.db)
        add_message(self.db, conv.id, "user", "Hi")
        add_message(self.db, conv.id, "assistant", "Hello!")
        clear_messages(self.db, conv.id)
        assert len(get_messages(self.db, conv.id)) == 0

    def test_get_messages_for_api_format(self):
        from backend.services.memory import create_conversation, add_message, get_messages_for_api
        conv = create_conversation(self.db)
        add_message(self.db, conv.id, "user", "Hello")
        add_message(self.db, conv.id, "assistant", "Hi!")
        api_msgs = get_messages_for_api(self.db, conv.id)
        assert all("role" in m and "content" in m for m in api_msgs)


# ============================================================
# Test: Project Analyzer
# ============================================================
class TestProjectAnalyzer:
    def test_language_detection(self):
        from backend.services.project_analyzer import LANGUAGE_MAP
        assert LANGUAGE_MAP[".py"] == "Python"
        assert LANGUAGE_MAP[".js"] == "JavaScript"
        assert LANGUAGE_MAP[".ts"] == "TypeScript"
        assert LANGUAGE_MAP[".java"] == "Java"
        assert LANGUAGE_MAP[".rs"] == "Rust"

    def test_ignore_dirs(self):
        from backend.services.project_analyzer import IGNORE_DIRS
        assert "node_modules" in IGNORE_DIRS
        assert ".git" in IGNORE_DIRS
        assert "__pycache__" in IGNORE_DIRS

    def test_read_project_file_success(self, tmp_path):
        from backend.services.project_analyzer import read_project_file
        from backend.database.models import Project
        (tmp_path / "hello.py").write_text("print('hello')")
        project = Project(id="test", name="test", original_filename="test.zip",
                          extract_path=str(tmp_path), status="ready")
        content = read_project_file(project, "hello.py")
        assert "print('hello')" in content

    def test_read_project_file_traversal_blocked(self, tmp_path):
        from backend.services.project_analyzer import read_project_file
        from backend.database.models import Project
        project = Project(id="test", name="test", original_filename="test.zip",
                          extract_path=str(tmp_path), status="ready")
        with pytest.raises(PermissionError):
            read_project_file(project, "../../etc/passwd")

    def test_sensitive_file_detection(self):
        from backend.services.project_analyzer import is_sensitive_file
        assert is_sensitive_file(".env", ".env") is True
        assert is_sensitive_file("id_rsa", "id_rsa") is True
        assert is_sensitive_file("credentials.json", "credentials.json") is True
        assert is_sensitive_file("main.py", "main.py") is False

    def test_build_project_context_active_file_priority(self, tmp_path):
        from backend.services.project_analyzer import build_project_context
        from backend.database.models import Project, ProjectFile
        from backend.database.database import SessionLocal, Base, engine
        (tmp_path / "app.py").write_text("print('app')")
        (tmp_path / "auth.py").write_text("print('auth')")
        db = SessionLocal()
        try:
            Base.metadata.create_all(bind=engine)
            p = Project(id="p1", name="p1", original_filename="p1.zip", extract_path=str(tmp_path), status="ready")
            db.add(p)
            f1 = ProjectFile(id="f1", project_id="p1", relative_path="app.py", filename="app.py", extension=".py", size_bytes=100, language="Python", line_count=5)
            f2 = ProjectFile(id="f2", project_id="p1", relative_path="auth.py", filename="auth.py", extension=".py", size_bytes=100, language="Python", line_count=5)
            db.add_all([f1, f2])
            db.commit()
            
            _, files_used = build_project_context(db, p, "how to analyze", active_file_path="auth.py")
            assert files_used[0] == "auth.py"
        finally:
            db.close()
            Base.metadata.drop_all(bind=engine)

    def test_build_project_context_excludes_sensitive(self, tmp_path):
        from backend.services.project_analyzer import build_project_context
        from backend.database.models import Project, ProjectFile
        from backend.database.database import SessionLocal, Base, engine
        (tmp_path / "app.py").write_text("print('app')")
        (tmp_path / ".env").write_text("API_KEY=123")
        db = SessionLocal()
        try:
            Base.metadata.create_all(bind=engine)
            p = Project(id="p1", name="p1", original_filename="p1.zip", extract_path=str(tmp_path), status="ready")
            db.add(p)
            f1 = ProjectFile(id="f1", project_id="p1", relative_path="app.py", filename="app.py", extension=".py", size_bytes=100, language="Python", line_count=5)
            f2 = ProjectFile(id="f2", project_id="p1", relative_path=".env", filename=".env", extension="", size_bytes=100, language="Shell", line_count=5)
            db.add_all([f1, f2])
            db.commit()
            
            _, files_used = build_project_context(db, p, "general query")
            assert "app.py" in files_used
            assert ".env" not in files_used
        finally:
            db.close()
            Base.metadata.drop_all(bind=engine)

    def test_run_tests_tool_registration(self):
        from backend.services.agent import AGENT_TOOLS
        tool_names = [t["function"]["name"] for t in AGENT_TOOLS]
        assert "run_tests" in tool_names


# ============================================================
# Test: Export utilities
# ============================================================
class TestExport:
    def test_export_markdown(self):
        from backend.utils.export import export_to_markdown
        conv = {"id": "1", "title": "Test", "created_at": "2024-01-01"}
        msgs = [
            {"role": "user", "content": "Hello", "created_at": ""},
            {"role": "assistant", "content": "Hi!", "created_at": ""},
        ]
        md = export_to_markdown(conv, msgs)
        assert "# Test" in md
        assert "Hello" in md
        assert "Hi!" in md

    def test_export_txt(self):
        from backend.utils.export import export_to_txt
        conv = {"id": "1", "title": "Chat", "created_at": ""}
        msgs = [{"role": "user", "content": "Test", "created_at": ""}]
        txt = export_to_txt(conv, msgs)
        assert "Test" in txt

    def test_export_json(self):
        from backend.utils.export import export_to_json
        import json
        conv = {"id": "1", "title": "Chat", "created_at": ""}
        msgs = [{"role": "user", "content": "Test", "created_at": ""}]
        result = export_to_json(conv, msgs)
        data = json.loads(result)
        assert "conversation" in data
        assert "messages" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
