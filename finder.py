"""Find text files in one folder that are partial duplicates of each other.

Every file is compared with every other file using difflib's SequenceMatcher
ratio. Pairs at or above the threshold are reported. Subfolders are skipped.
"""

import argparse
import difflib
import os

DEFAULT_THRESHOLD = 0.8


def calculate_similarity(text1, text2):
    d = difflib.SequenceMatcher(None, text1, text2)
    return d.ratio()


def find_partial_duplicates(folder_path, similarity_threshold=DEFAULT_THRESHOLD):
    file_list = sorted(
        name for name in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, name))
    )
    duplicates = {}

    for i, file1 in enumerate(file_list):
        print("File " + str(i) + " " + file1)
        with open(os.path.join(folder_path, file1), 'r', encoding='utf-8', errors='ignore') as f1:
            text1 = f1.read()

            for file2 in file_list[i + 1:]:
                with open(os.path.join(folder_path, file2), 'r', encoding='utf-8', errors='ignore') as f2:
                    text2 = f2.read()

                    similarity = calculate_similarity(text1, text2)
                    if similarity >= similarity_threshold:
                        duplicates[file1] = duplicates.get(file1, []) + [file2]

    return duplicates


def threshold(value):
    ratio = float(value)
    if not 0 <= ratio <= 1:
        raise argparse.ArgumentTypeError(f"must be between 0 and 1, got {value}")
    return ratio


def existing_folder(value):
    if not os.path.exists(value):
        raise argparse.ArgumentTypeError(f"folder does not exist: {value}")
    if not os.path.isdir(value):
        raise argparse.ArgumentTypeError(f"not a directory: {value}")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Find partial duplicate text files in a folder. Subfolders are skipped."
    )
    parser.add_argument("folder", type=existing_folder, help="Folder that contains the text files to compare")
    parser.add_argument(
        "--threshold",
        type=threshold,
        default=DEFAULT_THRESHOLD,
        help="Similarity ratio between 0 and 1 at or above which two files count as "
             "partial duplicates (default: %(default)s)",
    )
    args = parser.parse_args(argv)

    partial_duplicate_files = find_partial_duplicates(args.folder, args.threshold)

    if partial_duplicate_files:
        print("Partial duplicate files found:")
        for file, duplicates in partial_duplicate_files.items():
            print(f"{file} partial duplicates: {duplicates}")
    else:
        print("No partial duplicate files found.")


if __name__ == "__main__":
    main()
