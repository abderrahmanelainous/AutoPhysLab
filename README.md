# AutoPhysLab

**How many measurements does it take to test a physical law?** AutoPhysLab lets you give four agents a trial budget, watch them choose measurements and inspect the evidence behind their conclusion.

[Quick start](#quick-start) · [Architecture](docs/architecture.md) · [Scientific method](docs/scientific_methodology.md) · [External benchmarks](docs/benchmarking.md)

![Laboratory view with measurements from a simulated experiment](docs/screenshots/laboratoire.png)

## Try a pendulum experiment

Can the period of a pendulum tell us the local value of gravity? In **New experiment**, select **pendulum**, **scaling**, **adaptive** and **offline**. Set seed **42**, noise **0.01** and budget **8**.

1. Open **Laboratory** to see which length the planner selects next and how the simulated period changes.
2. Open **Reports** to compare predicted and measured periods. In a reference run the agents stopped after six trials and estimated gravity at 9.769 m/s². The simulator used 9.79 m/s².
3. Repeat with a budget of **3**. Even a close fit leaves the result inconclusive because the protocol requires at least six trials.

The same workflow supports spring motion, projectile motion and cooling. All measurements come from numerical simulations. Offline mode requires no account or API key.

## Quick start

Install Python 3.12 and Node.js 22. From the repository root, run setup once with an internet connection.

**Windows PowerShell**

~~~powershell
.\scripts\setup.ps1
.\scripts\start.ps1
~~~

**Linux or macOS**

~~~sh
sh scripts/setup.sh
sh scripts/start.sh
~~~

Open [the laboratory](http://127.0.0.1:8765) or [the HTTP API documentation](http://127.0.0.1:8765/docs). For subsequent sessions run only the start script.

## How the agents work together

| Role | Decision or output |
| --- | --- |
| Hypothesis generator | Proposes the relationship to test. |
| Experiment planner | Chooses the next input using earlier observations. |
| Simulator controller | Executes a seeded trial and records its measurement. |
| Results analyst | Evaluates prediction errors and decides whether to continue, revise or stop. |

LangGraph coordinates the loop. FastAPI serves the React and TypeScript interface and stores run history locally in SQLite. For optional live reasoning, set GROQ_API_KEY in the server environment and select live mode. Provider charges may apply. Never commit credentials or local run data.

## Reproduce the comparison

Activate the virtual environment created by setup, then run the following commands.

~~~sh
python -m pytest -q
python benchmark.py --seeds 42 43 --strategies random sobol adaptive uncertainty
~~~

Compare strategies at the same seed, noise level and budget. In the reference pendulum comparison all four strategies stopped after six trials for both seeds. These results do not establish a winning strategy.

## Academic project

**Abderrahman ELAINOUS** · Master Intelligence Artificielle · 2026–2027  
Faculté des Sciences Ben M’Sick, Université Hassan II de Casablanca  
Supervised by Pr. Chemlal Yman
