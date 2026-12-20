# NodeShift — Production Diagnostics

A Streamlit research prototype for **steady-state production-loss diagnosis**. Instead of treating rate decline as a unique diagnosis, it compares inflow and outflow pressure signatures and closes a four-factor modeled rate budget.

## What it does

The light Overview exposes six editable well inputs and a Play animation control with a schematic flow indicator. It replays 121 matched operating points and exports their pressure signatures. Well tests and Scenario lab include a 441-case PI/WHP sweep and independent one-factor restoration comparisons. The Pressure traverse tab retains the paired depth animation.

- **Matched-loss demo:** construct two distinct changes at the exact same rate decline (apparent PI reduction vs effective outflow resistance increase).
- **Presentation replay:** play or scrub a 31-frame paired nodal operating-point and pressure-traverse animation. A sequence of steady-state states, not a transient simulator.
- **Field-data diagnostics:** upload stabilized well test observations in CSV, estimate apparent PI and effective resistance, validate pressure consistency, and inspect signed modeled rate contributions.
- **Scenario lab:** simulate independent or combined changes in reservoir pressure, productivity, wellhead pressure and effective resistance.
- **Rate attribution:** exact four-factor Shapley calculation over all 16 hybrid states. Contributions sum to the modeled rate delta and distribute parameter interactions symmetrically.
- Export attribution CSV, inspect pressure budgets and model assumptions.

## Run locally

Python 3.12 recommended.

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Create a GitHub repository (e.g. `nodeshift`).
2. Upload the **contents** of this project, preserving `nodeshift/`, `data/`, `.streamlit/`, `.github/` and `tests/`.
3. Visit https://share.streamlit.io/ and connect your repository.
4. Create an app; select repository, branch `main`, file `app.py`; select Python 3.12 in advanced settings.
5. Deploy. No secrets or external data service is needed.

Official instructions: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy

## CSV schema

Each row is one stabilized, independently observed operating point for the same well.

| Column | Unit / meaning |
|---|---|
| label | Unique observation identifier |
| rate_bpd | In-situ liquid bbl/day (not stock tank without conversion) |
| reservoir_bar | Average reservoir pressure, bar absolute |
| pwf_bar | Flowing bottomhole pressure, bar absolute |
| whp_bar | Flowing wellhead pressure, bar absolute |

Use `data/demo_wells.csv` as the template. The four supplied cases are synthetic and have no link to a real field. For calibration, model assumes the same constant density and TVD for both observations. All values must be finite. Positive production and Pr > Pwf > 0 are required. Pwf must be no lower than WHP plus assumed hydrostatic pressure.

## Engineering method

Pressure is in bar absolute; rate q is in liquid bbl/day.

- IPR: Pwf = Pr − q/J
- Outflow: Pwf = Pwh + rho*g*H/100000 + K*(q/1000)^2
- Apparent PI: J = q/(Pr − Pwf)
- Effective outflow coefficient: K = (Pwf − Pwh − rho*g*H/100000)/(q/1000)^2

The engine solves the quadratic analytically using a numerically stable positive-root form. When reservoir pressure cannot overcome hydrostatic pressure plus wellhead pressure, it returns zero production and no flowing BHP. Attribution averages marginal effects across all factor subsets. Calibration is an identity under this simplified model, not independent validation of the real well. Replay and pressure profile assume steady-state uniform distributed losses.

### Limits & responsible use

Single-phase liquid, linear IPR, fixed density, quadratic pressure resistance. No multiphase PVT, gas lift, ESP, choke-flow model, transient well effects, well integrity, or operational limits. The model cannot uniquely identify formation damage, tubing deposits or other failure mechanisms. Apparent PI and K may also absorb model mismatch or measurement error. The Shapley decomposition describes counterfactual model contributions, not causal truth. Do not use for operational decisions. Never upload proprietary production data to a public deployment without authorization.

## Validation

```bash
python -m unittest discover -s tests -v
```

Sixteen deterministic tests cover units, analytic balance, calibration, no-positive-flow handling, matched-rate construction, monotonic sensitivity, attribution closure and replay endpoints. A Streamlit smoke test executes all five workspaces and both matched scenarios. GitHub Actions installs dependencies and runs all tests on every push and pull request. The smoke test does not verify graphical rendering or browser-side animation.

## References

- [SLB: Defining integrated asset modeling — Nodal system analysis](https://www.slb.com/resource-library/oilfield-review/defining-series/defining-integrated-asset-modeling)
- [Darcy–Weisbach pressure loss background](https://www.engineeringtoolbox.com/minor-pressure-loss-ducts-pipes-d_624.html)

## Project layout

```
app.py                 Streamlit interface
nodeshift/engine.py     Physics, calibration & attribution
nodeshift/studio.py     Synchronized overview replay
nodeshift/charts.py     Nodal, waterfall & animated figures
data/demo_wells.csv     Synthetic well observations
tests/test_engine.py    Deterministic unit checks
.streamlit/config.toml  Theme and upload size
.github/workflows/     CI
requirements.txt       Pinned dependencies
```

Version 0.3. Source is supplied for the user's portfolio; choose a license before publishing if you want others to reuse the code.
