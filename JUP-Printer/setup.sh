#!/bin/bash
# Setup script for JUP-Printer trading algorithm
# This script helps you get started quickly

set -e  # Exit on error

echo "=========================================="
echo "JUP-Printer Setup Script"
echo "=========================================="
echo ""

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python 3 is not installed"
    echo "Please install Python 3.8 or higher from https://www.python.org/"
    exit 1
fi

PYTHON_VERSION=$(python3 --version)
echo "✓ Found Python: $PYTHON_VERSION"
echo ""

# Check if pip is installed
if ! command -v pip3 &> /dev/null; then
    echo "❌ Error: pip3 is not installed"
    echo "Please install pip3"
    exit 1
fi

echo "✓ Found pip3"
echo ""

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

echo "Working directory: $SCRIPT_DIR"
echo ""

# Install dependencies
echo "=========================================="
echo "Step 1: Installing Python dependencies..."
echo "=========================================="
pip3 install -q -r requirements.txt
echo "✓ Dependencies installed"
echo ""

# Check if data ZIP files exist
ZIP_COUNT=$(ls -1 JUPUSDT-1m-*.zip 2>/dev/null | wc -l)
if [ "$ZIP_COUNT" -eq 0 ]; then
    echo "⚠️  Warning: No data ZIP files found (JUPUSDT-1m-*.zip)"
    echo "   You'll need to download the data files separately"
    echo "   Place them in this directory: $SCRIPT_DIR"
    echo ""
else
    echo "✓ Found $ZIP_COUNT data ZIP file(s)"
    echo ""
fi

# Check if processed data exists
if [ -f "data/processed/JUPUSDT_1m.parquet" ]; then
    echo "✓ Processed data already exists"
    SKIP_DATA_PROCESSING=true
else
    echo "⚠️  Processed data not found - will need to process ZIP files"
    SKIP_DATA_PROCESSING=false
fi

# Check if features exist
if [ -f "data/processed/JUPUSDT_1m_features.parquet" ]; then
    echo "✓ Feature cache already exists"
    SKIP_FEATURES=true
else
    echo "⚠️  Feature cache not found - will need to compute features"
    SKIP_FEATURES=false
fi

echo ""
echo "=========================================="
echo "Step 2: Processing data (if needed)..."
echo "=========================================="

if [ "$SKIP_DATA_PROCESSING" = false ]; then
    if [ "$ZIP_COUNT" -eq 0 ]; then
        echo "⚠️  Skipping data processing - no ZIP files found"
    else
        echo "Processing ZIP files into Parquet format..."
        python3 scripts/smoke_test.py --data_dir .
        echo "✓ Data processed"
    fi
else
    echo "✓ Skipping data processing (already done)"
fi

echo ""
echo "=========================================="
echo "Step 3: Computing features (if needed)..."
echo "=========================================="

if [ "$SKIP_FEATURES" = false ]; then
    if [ ! -f "data/processed/JUPUSDT_1m.parquet" ]; then
        echo "⚠️  Skipping feature computation - processed data not found"
        echo "   Run: python3 scripts/smoke_test.py --data_dir ."
    else
        echo "Computing indicators and caching features..."
        echo "This may take 5-10 minutes..."
        python3 scripts/test_features.py
        echo "✓ Features computed"
    fi
else
    echo "✓ Skipping feature computation (already done)"
fi

echo ""
echo "=========================================="
echo "Setup Complete! 🎉"
echo "=========================================="
echo ""
echo "You can now run backtests:"
echo ""
echo "  # Quick test (10-30 minutes)"
echo "  python3 scripts/run_tp_sl_search.py --trials 100 --time-period 2m"
echo ""
echo "  # Overnight comprehensive search"
echo "  python3 scripts/run_tp_sl_search.py --trials 0 --time-period 2m"
echo ""
echo "  # Run baseline backtest"
echo "  python3 scripts/run_baseline.py"
echo ""
echo "  # Analyze indicator ranges"
echo "  python3 scripts/analyze_indicator_ranges.py --sample 0.1"
echo ""
echo "For more information, see:"
echo "  - README.md"
echo "  - QUICK_START.md"
echo "  - TP_SL_SEARCH_GUIDE.md"
echo ""
