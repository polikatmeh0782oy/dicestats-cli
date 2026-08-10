# dicestats-cli

A small academic exercise in empirical distributions: roll an NdM dice expression with a fixed seed and inspect the observed totals. The CLI prints an ASCII histogram with mean, standard deviation, and range.

```sh
python dicestats.py 3d6 --rolls 1000 --seed 7
```

Use `--json summary.json` to save the same counts for later analysis. The simulator relies on Python's `random.Random`, so identical seeds produce identical sequences on the same interpreter; invalid expressions exit with status 2.
