# Contributing to Lifeline

This guide covers the repository's existing setup and validation workflow.

## Set up locally

1. Use Python 3.12 or newer.
2. From the repository root, install the listed dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Download the `master_release_v1` dataset from the source and place its CSV files in
   `data/master/`. The dataset is not stored in this repository. See
   [data/README.md](data/README.md) for the release details and checksums.
4. Verify the dataset before running data-backed commands:

   ```bash
   python -m src.main verify
   ```

## Make and check a change

- Keep the four decision modules and shared algorithm code in `src/`; the browser
  interface in `ui/` is a thin layer over the same engine.
- Preserve the documented tie-breaking rules and input validation. Add or update a
  focused test under `tests/` when changing algorithm behavior.
- Run the existing test suite from the repository root:

  ```bash
  python -m unittest discover -s tests -t .
  ```

- Keep experiments reproducible with the group seed (21). Record predictions and
  outcomes in `prediction_log.md`, and keep generated results aligned with the
  experiment scripts and report.
- Do not commit the downloaded master dataset; it is about 358 MB and is intentionally
  kept outside version control.

For the full command list and algorithm notes, see the [project README](README.md).
