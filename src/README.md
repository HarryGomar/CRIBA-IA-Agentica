# Aplicación Grants

El comando `grants` entra por [cli.py](grants/cli.py). [agents.py](grants/agents.py) contiene los tres roles del proyecto y el modo de agente único. Los dos investigadores trabajan en paralelo y entregan sus notas al revisor.

[mcp_server.py](grants/mcp_server.py) publica las herramientas de lectura de [research.py](grants/research.py). La ingesta en [corpus.py](grants/corpus.py) genera el índice de páginas con SQLite FTS5. [checks.py](grants/checks.py) implementa las condiciones verificables de los anuncios del piloto. [projects.py](grants/projects.py) registra la aprobación, el proyecto y las tareas en una transacción.

Consulta la [guía del piloto](../README.md) para ejecutar ejemplos y el [plan de implementación](../docs/IMPLEMENTACION.md) para ampliar el corpus y las pruebas.
