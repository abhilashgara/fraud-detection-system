#!/usr/bin/env python3
"""Convert HTML report to PDF using Chrome headless mode."""

import subprocess
import os
import sys
from pathlib import Path

def convert_html_to_pdf():
    """Convert HTML file to PDF using Chrome."""

    script_dir = Path(__file__).parent
    html_file = script_dir / 'FRAUD_DETECTION_REPORT_WITH_DIAGRAMS.html'
    pdf_file = script_dir / 'FRAUD_DETECTION_SYSTEM_DESIGN_REPORT.pdf'

    if not html_file.exists():
        print(f"❌ Error: HTML file not found: {html_file}")
        sys.exit(1)

    print("🚀 Starting PDF conversion...")
    print(f"📄 Source: {html_file}")
    print(f"📊 Target: {pdf_file}")

    # Convert HTML to PDF using Chrome
    chrome_path = '/usr/bin/google-chrome'

    if not os.path.exists(chrome_path):
        print(f"❌ Error: Chrome not found at {chrome_path}")
        sys.exit(1)

    try:
        print("🎨 Rendering diagrams and generating PDF...")

        cmd = [
            chrome_path,
            '--headless',
            '--disable-gpu',
            '--print-to-pdf=' + str(pdf_file),
            '--print-to-pdf-no-header',
            '--print-to-pdf-no-footer',
            str(html_file)
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

        if result.returncode != 0:
            print(f"⚠️  Chrome output: {result.stderr}")

        if pdf_file.exists():
            size_mb = pdf_file.stat().st_size / (1024 * 1024)
            print(f"✅ PDF created successfully!")
            print(f"📊 File size: {size_mb:.2f} MB")
            print(f"📄 Output: {pdf_file}")
            return True
        else:
            print("❌ PDF file was not created")
            return False

    except subprocess.TimeoutExpired:
        print("❌ Conversion timed out")
        return False
    except Exception as e:
        print(f"❌ Error during conversion: {e}")
        return False

if __name__ == '__main__':
    success = convert_html_to_pdf()
    sys.exit(0 if success else 1)
