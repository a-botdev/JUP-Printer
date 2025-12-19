# Setup Guide - Getting Started with JUP-Printer

## Quick Setup (Automated)

The easiest way to get started is using the automated setup script:

### On Mac/Linux:

```bash
# Clone the repository
git clone https://github.com/a-botdev/JUP-Printer.git
cd JUP-Printer/JUP-Printer

# Run the setup script
chmod +x setup.sh
./setup.sh
```

### On Windows:

```powershell
# Clone the repository
git clone https://github.com/a-botdev/JUP-Printer.git
cd JUP-Printer\JUP-Printer

# Run setup (if you have Git Bash)
bash setup.sh

# Or manually run the steps below
```

## Manual Setup

If you prefer to set up manually:

### 1. Get the Code

**Option A: Using Git (Recommended)**
```bash
git clone https://github.com/a-botdev/JUP-Printer.git
cd JUP-Printer/JUP-Printer
```

**Option B: Download ZIP**
1. Go to https://github.com/a-botdev/JUP-Printer
2. Click "Code" → "Download ZIP"
3. Extract the ZIP file
4. Navigate to `JUP-Printer/JUP-Printer` folder

### 2. Install Dependencies

```bash
# Make sure you're in the JUP-Printer directory
cd JUP-Printer/JUP-Printer

# Install Python packages
pip3 install -r requirements.txt

# Or if you prefer a virtual environment (recommended):
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Prepare Data Files

You need the data ZIP files (`JUPUSDT-1m-*.zip`) in the `JUP-Printer` directory.

**If you have the ZIP files:**
- Place them in the `JUP-Printer` directory
- Then run: `python3 scripts/smoke_test.py --data_dir .`

**If you don't have the ZIP files:**
- You'll need to download them from Binance or your data source
- Place them in the `JUP-Printer` directory

### 4. Process Data

```bash
# Process ZIP files into Parquet format
python3 scripts/smoke_test.py --data_dir .
```

This will:
- Load all ZIP files
- Process and validate the data
- Save to `data/processed/JUPUSDT_1m.parquet`

### 5. Compute Features

```bash
# Compute and cache all indicators
python3 scripts/test_features.py
```

This will:
- Compute all indicators (stochastic, ATR, RSI, EMA, etc.)
- Cache them for fast backtesting
- Save to `data/processed/JUPUSDT_1m_features.parquet`
- Takes 5-10 minutes

### 6. Run Your First Backtest

```bash
# Quick test
python3 scripts/run_tp_sl_search.py --trials 10 --time-period 2m

# Or run baseline
python3 scripts/run_baseline.py
```

## Getting the Latest Code from GitHub

If you already have the code and want to get the latest updates:

```bash
# Navigate to your project directory
cd JUP-Printer/JUP-Printer

# Pull the latest changes
git pull origin cursor/trading-algorithm-github-upload-e68b

# Or if you're on main branch
git pull origin main
```

**Note**: The latest code is on the `cursor/trading-algorithm-github-upload-e68b` branch.

## Troubleshooting

### "Python not found"
- Install Python 3.8+ from https://www.python.org/
- Make sure `python3` is in your PATH

### "pip3 not found"
- Install pip: `python3 -m ensurepip --upgrade`
- Or install pip separately

### "No module named 'pandas'"
- Run: `pip3 install -r requirements.txt`

### "Data file not found"
- Make sure ZIP files are in the `JUP-Printer` directory
- Run: `python3 scripts/smoke_test.py --data_dir .`

### "Features file not found"
- Run: `python3 scripts/test_features.py`
- This will compute features automatically

### "Permission denied" (on Mac/Linux)
- Make setup script executable: `chmod +x setup.sh`

## File Structure

```
JUP-Printer/
├── setup.sh              # Automated setup script
├── requirements.txt      # Python dependencies
├── scripts/              # All Python scripts
│   ├── run_tp_sl_search.py      # Main parameter search
│   ├── run_baseline.py           # Baseline backtest
│   ├── analyze_indicator_ranges.py  # Indicator analysis
│   └── ...
├── src/                  # Source code
│   ├── backtest/         # Backtesting engine
│   ├── features/         # Indicators and caching
│   ├── strategies/       # Trading strategies
│   └── ...
├── data/                 # Data files (not in git)
│   └── processed/        # Generated files (created locally)
├── results/              # Backtest results (created locally)
└── *.zip                 # Data ZIP files (you need these)
```

## Next Steps

After setup:
1. **Run a quick test**: `python3 scripts/run_tp_sl_search.py --trials 10 --time-period 2m`
2. **Analyze indicators**: `python3 scripts/analyze_indicator_ranges.py --sample 0.1`
3. **Run comprehensive search**: `python3 scripts/run_tp_sl_search.py --trials 0 --time-period 2m`

See `QUICK_START.md` and `TP_SL_SEARCH_GUIDE.md` for more details.
