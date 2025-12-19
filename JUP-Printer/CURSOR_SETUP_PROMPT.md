# Cursor Setup Prompt

Copy and paste this entire prompt into a new Cursor chat to complete the setup:

---

**I need help setting up the JUP-Printer trading algorithm project. Here's what I need:**

1. **Check the current state**: I've downloaded/extracted the GitHub repository. Please check:
   - What files are present in the project
   - If Python dependencies are installed
   - If data ZIP files exist (JUPUSDT-1m-*.zip)
   - If processed data exists (data/processed/JUPUSDT_1m.parquet)
   - If feature cache exists (data/processed/JUPUSDT_1m_features.parquet)

2. **Install dependencies**: If requirements.txt exists, install all Python packages needed

3. **Process data**: If ZIP files exist but processed data doesn't:
   - Run `python3 scripts/smoke_test.py --data_dir .` to process ZIP files into Parquet format
   - This creates `data/processed/JUPUSDT_1m.parquet`

4. **Compute features**: If processed data exists but features don't:
   - Run `python3 scripts/test_features.py` to compute and cache all indicators
   - This creates `data/processed/JUPUSDT_1m_features.parquet` (takes 5-10 minutes)

5. **Verify setup**: Run a quick test to make sure everything works:
   - Try `python3 scripts/run_baseline.py` or
   - Try `python3 scripts/run_tp_sl_search.py --trials 3 --time-period 2m`

6. **Create missing directories**: Ensure these directories exist:
   - `data/processed/` (for processed data)
   - `results/` (for backtest results)

7. **Report status**: Tell me what's set up, what's missing, and what the next steps are.

**Please check everything systematically and help me get this running!**

---
