# Architecture

A browser submits a validated Config to FastAPI. The API creates a queued SQLite row before submitting the job to a single worker. Each completed analysis checkpoint replaces the saved run snapshot in one transaction. The browser polls the selected run. A restart marks queued or running records interrupted.

```mermaid
flowchart LR
 H[Hypothesis generator] --> P[Experiment planner] --> C[Simulator controller] --> A[Results analyst]
 A -->|more evidence| P
 A -->|contradiction at checkpoint| H
 A -->|stop| R[Saved report]
```

In offline mode the same graph uses explicit numerical rules. In live mode the four role prompts share a Groq client and an allowlisted function declaration. All observed values originate from the local simulator.
