# earthQ — finite-mesh decision stability companion

Companion to *When should a checkshot survey continue? Conditional precision, model compatibility, and sonic-pass discrimination* (manuscript under author review). The established field-archive results remain unchanged. This is a constructed numerical stress test, not a prospective field trial.

**[Open the HTML/JavaScript application](https://shaikhamalkawi-ux.github.io/earthq/publication/R23/)** (existing nominal fixed-design planner, not a seismic simulator). Python is used for scientific calculations and reproduction, not for the application interface.

## Reproduce the decision results

With Python 3.11+ and NumPy installed, run:

```sh
python -m pip install -r data/requirements.txt
python reproduce.py --out results
```

The script regenerates 145 design scores, verifies the original frozen 435-row prediction file byte-for-byte against a newly generated record, reproduces all 435 earlier and 435 new-mesh comparisons and the 435 post-hoc target assessments, and runs 886 boundary and 180 asymmetric-box tests. It uses all 180 archived ray-arrival values, at 20/10/5/2.5 m across the same five synthetic geometries and nine receiver depths. The JSON contains round-trip binary64 representations, checked against the original NPZ arrays; decisions use the original nine-decimal convention. The published data are synthetic, not historical borehole observations.

The earlier, post-hoc 20/10-to-5 m guard: 412/435 stable within the declared box, 357/435 next records inside, 334 both; eight observed membership changes, all among the 23 sensitive lens cases. The later guard was frozen before the new 2.5 m computation: 423 stable, 381 inside, 371 both, no membership changes. No positive change event occurred in the new test; detection sensitivity cannot be estimated. Of 197 nonempty realized unions on the new mesh, 37 exclude the simulated target (all outside stipulated premises); 116/116 premise-qualified rows contain the comparator. Stable rejection is not a successful model admission. The guards are not certified continuum-error enclosures; row counts share geometry, noise patterns and measurement subsets.

## Original solver protocol and archived diagnostics

`simulation.py`, `stability.py`, `refine.py`, the two `src/` reference modules, `locked_vectors.json`, the frozen predictions and their SHA-256 file are unmodified historical source artifacts; their original version/hold wording describes the time of execution. `data/original_protocol.json` defines the velocity models, source/receivers, registered criteria and timing patterns. The original scripts can be run in a suitable environment with ttcrpy 1.5.3, Devito 4.8.23, NumPy 2.4.3, SciPy 1.18.1, Matplotlib 3.11.2 and pytest, on Python 3.13.18 (the recorded runtime); environment and compiler compatibility must be checked. Run `python simulation.py --mode external --out solver_output` for the initial solver experiment and `python refine.py --out refined_output` for the later mesh. These commands require external solvers and are not executed by the replay above. The latter uses the preserved 10/5 m inputs, not results of a fresh initial rerun. No claim of byte-identical external solver rerun on other hardware is made.

The archived ray criteria pass in all five geometries at both comparisons. Devito's absolute-pressure-peak diagnostic passes four of five at 10/5 m; H_offset remains HOLD (2.075999912879297 ms > 2 ms registered limit). The peak is not a first-arrival truth label. There is no Devito 2.5 m run. The original per-receiver diagnostic CSV and all numerical gate tables are preserved. The original full synthetic grid and trace arrays, solver execution logs, and independent latent-chain audit remain in the protected research archive; this compact public companion is a replay from archived arrivals, not a complete byte-for-byte solver archive.

## References and scope

- Giroux (2021), ttcrpy, https://doi.org/10.1016/j.softx.2021.100834
- Zhao (2005), fast sweeping, https://doi.org/10.1090/S0025-5718-04-01678-3
- Louboutin et al. (2019), Devito, https://doi.org/10.5194/gmd-12-1165-2019
- Dechter, Meiri and Pearl (1991), temporal constraint networks, https://doi.org/10.1016/0004-3702(91)90006-6

The exact box and boundary tests specialize closed difference constraints, not a claim of a new general shortest-path theorem. No physical accuracy, probabilistic confidence, field stopping authority, cost saving or independent field validation is claimed. The existing [R19 research code and source register](https://github.com/shaikhamalkawi-ux/earthq/tree/d362530b491b42946c45f7360b499fcb91de95bd/publication/R19), [extended supplementary controls](https://github.com/shaikhamalkawi-ux/earthq/tree/ca30bf2da30f356fbd8cfaa5ec093f4cc795d047/publication/R22), and [application source](https://github.com/shaikhamalkawi-ux/earthq/tree/21a8c703a7a4c8ba27a472579d339480e3667ec9/publication/R23) are preserved. No historical third-party raw data are redistributed; formal code licence and author approvals remain pending.
