from pathlib import Path

import pytest

from finder import DEFAULT_THRESHOLD, calculate_similarity, find_partial_duplicates, main

EXAMPLES = Path(__file__).parent / "examples"


def read(name):
    return (EXAMPLES / name).read_text(encoding="utf-8")


def test_identical_files_have_ratio_one():
    assert calculate_similarity(read("garden-notice.txt"), read("garden-notice-copy.txt")) == 1.0


def test_revised_notice_is_a_partial_duplicate():
    ratio = calculate_similarity(read("garden-notice.txt"), read("garden-notice-revised.txt"))
    assert ratio == pytest.approx(0.9213, abs=0.0005)


def test_unrelated_text_is_far_below_threshold():
    ratio = calculate_similarity(read("garden-notice.txt"), read("soup-recipe.txt"))
    assert ratio < 0.1


def test_example_folder_at_default_threshold():
    assert find_partial_duplicates(str(EXAMPLES), DEFAULT_THRESHOLD) == {
        "garden-notice-copy.txt": ["garden-notice-revised.txt", "garden-notice.txt"],
        "garden-notice-revised.txt": ["garden-notice.txt"],
    }


def test_high_threshold_keeps_only_the_exact_copy():
    assert find_partial_duplicates(str(EXAMPLES), 0.99) == {
        "garden-notice-copy.txt": ["garden-notice.txt"],
    }


def test_folder_without_duplicates_returns_empty_dict(tmp_path):
    (tmp_path / "a.txt").write_text(read("garden-notice.txt"), encoding="utf-8")
    (tmp_path / "b.txt").write_text(read("soup-recipe.txt"), encoding="utf-8")
    assert find_partial_duplicates(str(tmp_path), DEFAULT_THRESHOLD) == {}


def test_subfolders_are_skipped(tmp_path):
    (tmp_path / "a.txt").write_text(read("garden-notice.txt"), encoding="utf-8")
    (tmp_path / "b.txt").write_text(read("garden-notice.txt"), encoding="utf-8")
    (tmp_path / "nested").mkdir()
    assert find_partial_duplicates(str(tmp_path), DEFAULT_THRESHOLD) == {"a.txt": ["b.txt"]}


def test_undecodable_bytes_are_dropped(tmp_path):
    notice = read("garden-notice.txt").encode("utf-8")
    (tmp_path / "a.txt").write_bytes(notice)
    (tmp_path / "b.txt").write_bytes(b"\xff\xfe" + notice)
    assert find_partial_duplicates(str(tmp_path), 1.0) == {"a.txt": ["b.txt"]}


def test_cli_reports_the_example_folder(capsys):
    main([str(EXAMPLES)])
    assert capsys.readouterr().out.splitlines()[-3:] == [
        "Partial duplicate files found:",
        "garden-notice-copy.txt partial duplicates: ['garden-notice-revised.txt', 'garden-notice.txt']",
        "garden-notice-revised.txt partial duplicates: ['garden-notice.txt']",
    ]


@pytest.mark.parametrize("value", ["0", "1"])
def test_cli_accepts_threshold_bounds(value, tmp_path, capsys):
    main([str(tmp_path), "--threshold", value])
    assert capsys.readouterr().out == "No partial duplicate files found.\n"


@pytest.mark.parametrize("value", ["-0.1", "1.5", "nan", "high"])
def test_cli_rejects_threshold_outside_zero_to_one(value, tmp_path, capsys):
    with pytest.raises(SystemExit) as exit_info:
        main([str(tmp_path), "--threshold", value])
    assert exit_info.value.code == 2
    assert "--threshold" in capsys.readouterr().err


def test_cli_rejects_missing_folder(tmp_path, capsys):
    missing = str(tmp_path / "missing")
    with pytest.raises(SystemExit) as exit_info:
        main([missing])
    assert exit_info.value.code == 2
    error = capsys.readouterr().err
    assert "folder" in error and missing in error and "does not exist" in error


def test_cli_rejects_file_as_folder(tmp_path, capsys):
    file_path = tmp_path / "sample.txt"
    file_path.write_text("synthetic sample", encoding="utf-8")
    with pytest.raises(SystemExit) as exit_info:
        main([str(file_path)])
    assert exit_info.value.code == 2
    error = capsys.readouterr().err
    assert "folder" in error and str(file_path) in error and "not a directory" in error


def test_direct_finder_keeps_os_errors(tmp_path):
    with pytest.raises(FileNotFoundError):
        find_partial_duplicates(str(tmp_path / "missing"))
    file_path = tmp_path / "sample.txt"
    file_path.write_text("synthetic sample", encoding="utf-8")
    with pytest.raises(NotADirectoryError):
        find_partial_duplicates(str(file_path))
