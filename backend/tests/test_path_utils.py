import pytest

from backend.utils.path_utils import (
    MAX_FILE_SIZE_BYTES,
    normalize_storage_path,
    safe_join,
    sanitize_filename,
    validate_area,
    validate_file_extension,
    validate_file_size,
)


class TestSafeJoin:
    def test_simple_join(self):
        assert safe_join("/base", "a") == "/base/a"

    def test_nested_join(self):
        assert safe_join("/base", "a/b", "c") == "/base/a/b/c"

    @pytest.mark.parametrize("part", ["..", "a/../b", "../../x"])
    def test_dotdot_raises(self, part):
        with pytest.raises(ValueError):
            safe_join("/base", part)

    def test_tilde_raises(self):
        with pytest.raises(ValueError):
            safe_join("/base", "~/x")

    def test_empty_parts_ignored(self):
        assert safe_join("/base", "", "a") == "/base/a"

    def test_dot_parts_ignored(self):
        assert safe_join("/base", ".", "a") == "/base/a"

    def test_backslash_normalized(self):
        assert safe_join("/base", "a\\b") == "/base/a/b"

    def test_multiple_slashes_collapsed_by_segment_split(self):
        assert safe_join("/base", "a//b") == "/base/a/b"


class TestSanitizeFilename:
    def test_normal_filename(self):
        assert sanitize_filename("file.csv") == "file.csv"

    def test_spaces_to_underscores(self):
        assert sanitize_filename("my file.csv") == "my_file.csv"

    def test_special_chars_removed(self):
        assert sanitize_filename("bad<>name?.csv") == "badname.csv"

    def test_unicode_normalized(self):
        assert sanitize_filename("naïve.csv")

    def test_leading_dots_stripped(self):
        assert sanitize_filename("..hidden.csv") == "hidden.csv"

    def test_empty_filename_raises(self):
        with pytest.raises(ValueError):
            sanitize_filename("")

    def test_only_special_chars_raises(self):
        with pytest.raises(ValueError):
            sanitize_filename("<>:\\|?*")


class TestValidateFileExtension:
    @pytest.mark.parametrize("name", ["a.csv", "a.xlsx", "a.XLS"])
    def test_allowed(self, name):
        ext = validate_file_extension(name)
        assert ext.startswith(".")

    @pytest.mark.parametrize("name", ["a.exe", "a", "a.sh"])
    def test_blocked(self, name):
        with pytest.raises(ValueError):
            validate_file_extension(name)


class TestValidateFileSize:
    def test_under_limit(self):
        validate_file_size(MAX_FILE_SIZE_BYTES - 1)

    def test_at_limit(self):
        validate_file_size(MAX_FILE_SIZE_BYTES)

    def test_over_limit(self):
        with pytest.raises(ValueError):
            validate_file_size(MAX_FILE_SIZE_BYTES + 1)


class TestValidateArea:
    def test_valid_areas(self):
        assert validate_area("inputs") == "inputs"
        assert validate_area("outputs") == "outputs"
        assert validate_area("output_share") == "output_share"

    def test_invalid_area_raises(self):
        with pytest.raises(ValueError):
            validate_area("bad")


class TestNormalizeStoragePath:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("a/b", "a/b"),
            ("a\\b", "a/b"),
            ("/a/b/", "a/b"),
            ("a//b///c", "a/b/c"),
            ("a/./b", "a/b"),
            ("", ""),
        ],
    )
    def test_normalize(self, raw, expected):
        assert normalize_storage_path(raw) == expected
