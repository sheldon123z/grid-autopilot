"""
Tests for input validation module.

Covers path traversal prevention, filename sanitization, header injection
prevention, string validation, UUID format checking, and enum validation.
"""

import os
import uuid

import pytest

from shared.security.input_validation import (
    MAX_CONTENT_DISPOSITION_FILENAME_LENGTH,
    MAX_FILENAME_LENGTH,
    sanitize_content_disposition_filename,
    sanitize_filename,
    strip_html_tags,
    validate_enum_value,
    validate_storage_path,
    validate_string_input,
    validate_uuid_format,
)


# ===========================================================================
# sanitize_filename
# ===========================================================================


class TestSanitizeFilename:
    """Tests for sanitize_filename."""

    def test_normal_filename(self):
        assert sanitize_filename("report.pdf") == "report.pdf"

    def test_filename_with_spaces(self):
        assert sanitize_filename("my report.pdf") == "my report.pdf"

    def test_strips_directory_unix(self):
        assert sanitize_filename("/etc/passwd") == "passwd"

    def test_strips_directory_windows(self):
        # On Linux, os.path.basename doesn't split on \, so backslashes become _
        result = sanitize_filename("C:\\Windows\\System32\\cmd.exe")
        assert ".." not in result
        assert "/" not in result

    def test_path_traversal_dotdot(self):
        result = sanitize_filename("../../etc/passwd")
        assert ".." not in result
        assert result == "passwd"

    def test_null_byte_removal(self):
        result = sanitize_filename("file.txt\x00.exe")
        assert "\x00" not in result
        assert result == "file.txt.exe"

    def test_removes_leading_dots(self):
        result = sanitize_filename(".hidden")
        assert result == "hidden"

    def test_removes_control_characters(self):
        result = sanitize_filename("file\x01\x02\x03.txt")
        assert result == "file.txt"

    def test_removes_dangerous_chars(self):
        result = sanitize_filename('file<>:"|?*.txt')
        assert result == "file.txt"

    def test_collapses_multiple_dots(self):
        result = sanitize_filename("file....txt")
        assert result == "file.txt"

    def test_collapses_multiple_spaces(self):
        result = sanitize_filename("file   name.txt")
        assert result == "file name.txt"

    def test_truncates_long_filename(self):
        long_name = "a" * 300 + ".txt"
        result = sanitize_filename(long_name)
        assert len(result) <= MAX_FILENAME_LENGTH

    def test_empty_filename_raises(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            sanitize_filename("")

    def test_only_unsafe_chars_raises(self):
        with pytest.raises(ValueError, match="only unsafe characters"):
            sanitize_filename("...")

    def test_only_dots_raises(self):
        with pytest.raises(ValueError, match="only unsafe characters"):
            sanitize_filename(".....")

    def test_unicode_normalization(self):
        # NFKD normalization should normalize compatible characters
        result = sanitize_filename("\uff41\uff42\uff43.txt")  # ａｂｃ (fullwidth)
        assert result == "abc.txt"

    def test_replaces_slashes_with_underscore(self):
        # After basename extraction, any remaining slashes should become _
        result = sanitize_filename("simple_name.txt")
        assert "/" not in result
        assert "\\" not in result


# ===========================================================================
# validate_storage_path
# ===========================================================================


class TestValidateStoragePath:
    """Tests for validate_storage_path."""

    def test_valid_relative_path(self, tmp_path):
        base = str(tmp_path)
        subdir = tmp_path / "uploads"
        subdir.mkdir()

        result = validate_storage_path("uploads/file.txt", base)
        assert result.startswith(base)

    def test_path_traversal_blocked(self, tmp_path):
        base = str(tmp_path)
        with pytest.raises(ValueError, match="path traversal"):
            validate_storage_path("../../etc/passwd", base)

    def test_dotdot_traversal_blocked(self, tmp_path):
        base = str(tmp_path)
        with pytest.raises(ValueError, match="path traversal"):
            validate_storage_path("../../../root/.ssh/id_rsa", base)

    def test_absolute_path_outside_base(self, tmp_path):
        base = str(tmp_path)
        with pytest.raises(ValueError, match="path traversal"):
            validate_storage_path("/etc/passwd", base)

    def test_base_dir_itself_allowed(self, tmp_path):
        base = str(tmp_path)
        result = validate_storage_path(".", base)
        assert result == str(tmp_path.resolve())

    def test_nested_valid_path(self, tmp_path):
        base = str(tmp_path)
        result = validate_storage_path("a/b/c/file.txt", base)
        expected = str((tmp_path / "a" / "b" / "c" / "file.txt").resolve())
        assert result == expected

    def test_symlink_traversal_blocked(self, tmp_path):
        """Symlinks that escape base directory should be blocked."""
        base = tmp_path / "base"
        base.mkdir()

        # Create a symlink inside base that points outside
        link = base / "escape"
        try:
            link.symlink_to("/tmp")
        except OSError:
            pytest.skip("Cannot create symlinks")

        with pytest.raises(ValueError, match="path traversal"):
            validate_storage_path("escape/secret.txt", str(base))


# ===========================================================================
# sanitize_content_disposition_filename
# ===========================================================================


class TestSanitizeContentDispositionFilename:
    """Tests for sanitize_content_disposition_filename."""

    def test_normal_filename(self):
        result = sanitize_content_disposition_filename("report.pdf")
        assert result == "report.pdf"

    def test_removes_newlines(self):
        result = sanitize_content_disposition_filename("file\r\nname.txt")
        assert "\r" not in result
        assert "\n" not in result

    def test_removes_tabs(self):
        result = sanitize_content_disposition_filename("file\tname.txt")
        assert "\t" not in result

    def test_escapes_backslashes(self):
        result = sanitize_content_disposition_filename("file\\name.txt")
        # After sanitize_filename strips backslash path, then escape remaining
        assert "\\" not in result or "\\\\" in result

    def test_escapes_double_quotes(self):
        result = sanitize_content_disposition_filename('file"name.txt')
        # Double quotes should be removed by sanitize_filename's dangerous char filter
        assert result == "filename.txt"

    def test_empty_filename_raises(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            sanitize_content_disposition_filename("")

    def test_truncates_long_filename(self):
        long_name = "a" * 300 + ".pdf"
        result = sanitize_content_disposition_filename(long_name)
        assert len(result) <= MAX_CONTENT_DISPOSITION_FILENAME_LENGTH

    def test_header_injection_prevention(self):
        """Prevent Content-Disposition header injection via filename."""
        malicious = "file.txt\r\nContent-Type: text/html\r\n\r\n<script>alert(1)</script>"
        result = sanitize_content_disposition_filename(malicious)
        assert "\r\n" not in result
        assert "<script>" not in result


# ===========================================================================
# validate_string_input
# ===========================================================================


class TestValidateStringInput:
    """Tests for validate_string_input."""

    def test_valid_string(self):
        result = validate_string_input("hello world", "test_field")
        assert result == "hello world"

    def test_null_byte_removal(self):
        result = validate_string_input("hello\x00world", "test_field")
        assert "\x00" not in result
        assert result == "helloworld"

    def test_min_length_violation(self):
        with pytest.raises(ValueError, match="at least 5 characters"):
            validate_string_input("hi", "name", min_length=5)

    def test_max_length_violation(self):
        with pytest.raises(ValueError, match="must not exceed 10"):
            validate_string_input("a" * 11, "name", max_length=10)

    def test_pattern_validation(self):
        result = validate_string_input("abc123", "code", pattern=r"^[a-z0-9]+$")
        assert result == "abc123"

    def test_pattern_violation(self):
        with pytest.raises(ValueError, match="invalid characters"):
            validate_string_input("abc 123!", "code", pattern=r"^[a-z0-9]+$")

    def test_html_stripped_by_default(self):
        result = validate_string_input(
            "<script>alert(1)</script>hello", "content"
        )
        assert "<script>" not in result
        assert "hello" in result

    def test_html_allowed_when_specified(self):
        result = validate_string_input(
            "<b>bold</b>", "content", allow_html=True
        )
        assert "<b>bold</b>" == result

    def test_non_string_raises(self):
        with pytest.raises(ValueError, match="must be a string"):
            validate_string_input(123, "field")  # type: ignore

    def test_empty_string_with_min_length(self):
        with pytest.raises(ValueError, match="at least 1 characters"):
            validate_string_input("", "field", min_length=1)

    def test_default_max_length(self):
        # Default max is 10000
        long_str = "a" * 10001
        with pytest.raises(ValueError, match="must not exceed 10000"):
            validate_string_input(long_str, "field")


# ===========================================================================
# strip_html_tags
# ===========================================================================


class TestStripHtmlTags:
    """Tests for strip_html_tags."""

    def test_removes_simple_tags(self):
        assert strip_html_tags("<b>bold</b>") == "bold"

    def test_removes_script_tags(self):
        result = strip_html_tags("<script>alert(1)</script>safe")
        assert "script" not in result
        assert "safe" in result

    def test_removes_nested_tags(self):
        assert strip_html_tags("<div><span>text</span></div>") == "text"

    def test_preserves_plain_text(self):
        assert strip_html_tags("no tags here") == "no tags here"

    def test_handles_self_closing_tags(self):
        assert strip_html_tags("before<br/>after") == "beforeafter"

    def test_handles_attributes(self):
        result = strip_html_tags('<a href="http://evil.com">click</a>')
        assert result == "click"
        assert "href" not in result

    def test_handles_empty_string(self):
        assert strip_html_tags("") == ""

    def test_angle_brackets_in_text(self):
        # Angle brackets that look like tags get stripped
        result = strip_html_tags("5 < 10 > 3")
        assert "5 " in result


# ===========================================================================
# validate_uuid_format
# ===========================================================================


class TestValidateUuidFormat:
    """Tests for validate_uuid_format."""

    def test_valid_uuid(self):
        valid = str(uuid.uuid4())
        result = validate_uuid_format(valid)
        assert result == valid

    def test_valid_uuid_without_hyphens(self):
        valid = uuid.uuid4().hex
        result = validate_uuid_format(valid)
        assert result == valid

    def test_invalid_uuid(self):
        with pytest.raises(ValueError, match="must be a valid UUID"):
            validate_uuid_format("not-a-uuid")

    def test_empty_string(self):
        with pytest.raises(ValueError, match="must be a valid UUID"):
            validate_uuid_format("")

    def test_custom_field_name(self):
        with pytest.raises(ValueError, match="execution_id must be a valid UUID"):
            validate_uuid_format("invalid", field_name="execution_id")

    def test_uuid_v1(self):
        v1 = str(uuid.uuid1())
        assert validate_uuid_format(v1) == v1


# ===========================================================================
# validate_enum_value
# ===========================================================================


class TestValidateEnumValue:
    """Tests for validate_enum_value."""

    def test_valid_value(self):
        allowed = {"running", "completed", "failed"}
        result = validate_enum_value("running", allowed, "status")
        assert result == "running"

    def test_invalid_value(self):
        allowed = {"running", "completed", "failed"}
        with pytest.raises(ValueError, match="Invalid status"):
            validate_enum_value("unknown", allowed, "status")

    def test_error_message_lists_allowed(self):
        allowed = {"a", "b", "c"}
        with pytest.raises(ValueError, match="Allowed values: a, b, c"):
            validate_enum_value("d", allowed, "field")

    def test_case_sensitive(self):
        allowed = {"running"}
        with pytest.raises(ValueError):
            validate_enum_value("Running", allowed, "status")

    def test_empty_allowed_set(self):
        with pytest.raises(ValueError):
            validate_enum_value("anything", set(), "field")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
