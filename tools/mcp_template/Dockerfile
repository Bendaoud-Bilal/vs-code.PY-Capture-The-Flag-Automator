FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml README.md /app/
COPY agents /app/agents
COPY availability_checker /app/availability_checker
COPY classifiers /app/classifiers
COPY ctfd_client /app/ctfd_client
COPY infra /app/infra
COPY solvers /app/solvers
COPY tools /app/tools
COPY writeups /app/writeups
COPY tests /app/tests

RUN pip install --no-cache-dir -e .

EXPOSE 8000

CMD ["uvicorn", "tools.mcp_template.service:app", "--host", "0.0.0.0", "--port", "8000"]
