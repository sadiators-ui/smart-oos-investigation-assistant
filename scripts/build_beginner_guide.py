from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.report_export import build_pdf_report

SOURCE = ROOT / "docs" / "Beginner_User_Guide.md"
OUTPUT = ROOT / "docs" / "Smart_OOS_Beginner_User_Guide.pdf"


def main() -> None:
    report_markdown = SOURCE.read_text(encoding="utf-8")
    OUTPUT.write_bytes(build_pdf_report(report_markdown))
    print(OUTPUT)


if __name__ == "__main__":
    main()
