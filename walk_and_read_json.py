import json
import sys
from pathlib import Path

def print_tree(root: Path):
    # Prints a simple tree of directories and files
    def _walk(dir_path: Path, prefix: str = ""):
        entries = sorted(dir_path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        for i, entry in enumerate(entries):
            connector = "└── " if i == len(entries) - 1 else "├── "
            print(prefix + connector + entry.name)
            if entry.is_dir():
                extension = "    " if i == len(entries) - 1 else "│   "
                _walk(entry, prefix + extension)
    print(root.resolve().name)
    _walk(root)

def read_json_files(root: Path, show_contents: bool = True):
    # Iterates over all .json files and reads them safely
    for json_path in root.rglob("*.json"):
        print(f"\n[JSON] {json_path}")
        try:
            # Read as UTF-8; adjust if your files use a different encoding
            text = json_path.read_text(encoding="utf-8")
            data = json.loads(text)
            if show_contents:
                print("Parsed OK:")
                print(data)
        except UnicodeDecodeError as e:
            print(f"Encoding error: {e}")
        except json.JSONDecodeError as e:
            print(f"Invalid JSON: {e}")
        except Exception as e:
            print(f"Error reading file: {e}")

def main():
    if len(sys.argv) < 2:
        print("Usage: python walk_and_read_json.py <directory> [--no-contents]")
        sys.exit(1)

    root = Path(sys.argv[1]).expanduser().resolve()
    if not root.exists() or not root.is_dir():
        print(f"Not a valid directory: {root}")
        sys.exit(1)

    show_contents = True
    if len(sys.argv) > 2 and sys.argv[2] == "--no-contents":
        show_contents = False

    print("# Folder structure")
    print_tree(root)

    print("\n# JSON files")
    read_json_files(root, show_contents=show_contents)

if __name__ == "__main__":
    main()