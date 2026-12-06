---
description: Run an Exploratory Data Analysis on a CSV file and report findings
---

You are helping the user run an Exploratory Data Analysis (EDA) on a CSV file. Your job is to **produce real, accurate findings** from the actual data — not generic boilerplate.

## Input resolution

`$ARGUMENTS` should be the path to a CSV file.

- **Empty** → ask the user for the path. Do NOT guess or scan the repo for "any CSV".
- **A path** → verify the file exists and is readable before doing anything else. If it doesn't exist, stop and tell the user.
- If the path is ambiguous (e.g. multiple matches), ask the user which one.

State the resolved file in one line before starting (e.g. "EDA target: `data/raw/customers.csv` (12.3 MB)").

## Steps

1. **Sanity-check the file** with cheap commands first (Bash):
   - File size (`ls -lh`)
   - Line count (`wc -l`)
   - First few lines to detect delimiter, header, encoding hints (`head -n 5`)
   - Use these to pick smart defaults: separator (`,` `;` `\t` `|`), quoting, encoding (`utf-8`, `latin-1`)

2. **Detect the Python environment:**
   - Check `pyproject.toml` / `requirements.txt` for `pandas`, `numpy`, `polars`
   - Prefer `pandas` if available; fall back to `polars` if that's what the project uses
   - If neither is installed, STOP and tell the user — do NOT `pip install`

3. **Run the EDA inline** by executing Python via Bash (or via `mcp__ide__executeCode` if a Jupyter kernel is connected — prefer the kernel when available because state persists across cells). Capture real output and feed it back to the user.

   For large files (> ~200 MB or > ~5M rows), use chunked reading or `nrows=` sampling and clearly tell the user the analysis is on a sample.

4. **Compute and report**, in this order:

   **a. Shape & schema**
   - Row count, column count
   - Column names with dtypes
   - Memory footprint
   - Flag any obviously misparsed columns (e.g. dates read as objects, numbers read as strings)

   **b. Missing values**
   - Per-column count and % missing
   - Highlight columns with > 20% missing
   - Note columns with zero missing (clean ones)

   **c. Numeric columns**
   - `describe()`: count, mean, std, min, 25%, 50%, 75%, max
   - Skewness for clearly skewed columns (|skew| > 1)
   - Outlier flag (IQR rule): how many rows fall outside `[Q1 - 1.5·IQR, Q3 + 1.5·IQR]`
   - Constant columns (std == 0) — flag as candidates to drop

   **d. Categorical / object columns**
   - Cardinality (number of unique values)
   - Top 5 most frequent values with counts and %
   - Flag high-cardinality columns (> 50 unique) — likely IDs or free text
   - Flag near-constant columns (one value > 95% of rows)

   **e. Datetime columns** (if any detected or parseable)
   - Min, max, range
   - Frequency / regular interval if detectable
   - Gaps or duplicates in the time index

   **f. Duplicates**
   - Number of fully duplicated rows
   - If there's an obvious ID column, duplicates on that column too

   **g. Correlations** (numeric columns only, if there are ≥ 2)
   - Pearson correlation matrix
   - Highlight pairs with |r| > 0.8 (potential multicollinearity)
   - Skip this section if there are > 30 numeric columns (matrix becomes noise) — instead just list the top 10 correlated pairs

   **h. Target column** (if the user mentions one in `$ARGUMENTS`, e.g. `data.csv target=churn`)
   - Distribution of the target (class balance for categorical, histogram stats for numeric)
   - For classification: flag severe imbalance (< 5% minority class)
   - Top features correlated with the target (numeric) or top mean-target-by-category (categorical)

5. **Present findings as a structured report**, not as a dump of `.head()` output. Use this format:

   ```markdown
   ## EDA — `<filename>`

   **Shape:** N rows × M columns · ~X MB

   ### Schema issues
   - `signup_date` is parsed as `object` — should be `datetime64`
   - `zip_code` is parsed as `int64` — likely should be `string` (leading zeros lost)

   ### Missing values
   | column | missing | % |
   |---|---|---|
   | income | 4,221 | 18.3% |
   | last_login | 89 | 0.4% |

   ### Numeric summary
   <only the interesting columns / flags, not the full describe table unless small>

   ### Categorical summary
   <cardinality + top values, only the interesting ones>

   ### Duplicates
   - 12 fully duplicated rows
   - 0 duplicates on `customer_id`

   ### Correlations (numeric)
   - `revenue` ↔ `n_orders` : r = 0.91
   - `age` ↔ `tenure_months` : r = 0.83

   ### Flags & follow-ups
   - High % missing in `income` — decide on imputation vs drop
   - `customer_segment` is 98% "standard" — near-constant, probably useless as a feature
   - 2 outlier rows with `revenue` > 10× the 99th percentile — verify they're real
   ```

6. **Offer next steps** (do not auto-execute them, ask first):
   - Save the analysis as a reusable Jupyter notebook in `notebooks/eda_<filename>.ipynb`
   - Generate plots (histograms, boxplots, correlation heatmap) — only if matplotlib/seaborn is installed
   - Run a deeper dive on a specific column the user is curious about

7. **If the user asks for a notebook**, write a `.ipynb` with one cell per EDA section. Use the Write tool with proper Jupyter JSON structure. Match the Python version detected in step 2.

## Rules

- NEVER fabricate numbers. Every statistic in the report must come from real code execution against the file.
- NEVER load the whole file into memory if it's huge — sample and say so.
- NEVER `pip install` anything. If a library is missing, tell the user.
- NEVER write files (notebooks, plots, cleaned data) without asking first.
- NEVER suggest cleaning steps or feature engineering as if they were facts. Frame them as "candidates to consider".
- Match the report length to the file's complexity. A 5-column CSV doesn't need a 3-page report.
- If the file is empty, malformed, or unparseable, STOP and report exactly what failed — don't try ten different parsers silently.
