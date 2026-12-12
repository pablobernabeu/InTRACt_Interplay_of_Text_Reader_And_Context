# InTRACt analysis and reproducibility

The study uses simulation to assess precision for the reading-time and
difficulty-rating hypotheses. The code and design specifications here are
those of the design analysis of October 2026, made for the hypotheses of that
version of the protocol. The protocol was revised in November 2026. The revised
protocol, its supplement, the later design runs behind its current
requirements and the story texts are held in the private project archive. The
pilot sample, its derived summaries and calibration values, and the archived
preregistration tables are withheld during the licence review. The
[conference poster](../poster/) includes its own simulation outputs.

## Design analysis

Run the commands below from this directory. The original R environment is
recorded in [renv.lock](renv.lock) for R 4.6.1.

```bash
Rscript -e 'renv::restore(lockfile = "renv.lock", library = "renv-library", prompt = FALSE)'
```

Set `R_LIBS` to this directory's `renv-library` before running the scripts.

```bash
Rscript design_analysis/run_design_analysis.R
Rscript design_analysis/solve_at_095.R
Rscript design_analysis/solve_at_bf10.R
Rscript design_analysis/run_variance_sensitivity.R
```

The first script generates simulated readings and produces the sweeps used by
the subsequent scripts. Each sweep is cached with the settings that generated
it. `INTRACT_WORKERS`, `INTRACT_N_SIMS` and `INTRACT_N_SIMS_2` set the worker
and replicate counts. The [precision figure script](figures/make_precision_figure.R)
reads the resulting precision sweep.

To run [the ordinal simulation](design_analysis/run_ordinal_analysis.R), set
`INTRACT_RATED_RATE` explicitly to an assumed fraction in (0, 1]. Sweeps for a
different assumption should use a fresh local cache. The script calls
[summarise_ordinal.R](design_analysis/summarise_ordinal.R) after running the
grid. Ordinal outputs stay local.

## Count script and theory

The [count script](count_script/lets_story_summary.py) is distributed with
[synthetic test scenarios](count_script/tests/README.md). Run it with
`--help` for input and output options. The script and its tests need Python
3.8 or later and nothing outside the standard library. Keep real exports,
summaries and manifests in controlled storage.

The [theory object](theory/intract.theory.yaml), in its version of October
2026, the [prior-derivation rules](priors/prior_derivation.md), and the
[literature search record](literature/scopus_search_record.md) document the
study's theoretical and bibliographic inputs. The prior-derivation rules are
frozen, and the SHA-256 checksum of the file, with LF line endings, is
`fcbd560887ab847e9ff85b5785340ecaa151b6e017cfa2db4bce30bfb10240e3`.
