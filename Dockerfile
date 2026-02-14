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
COPY scripts /app/scripts

RUN pip install --no-cache-dir -e .

ENV PYTHONUNBUFFERED=1

# Default command overridden in docker-compose for each service
CMD ["python", "-c", "print('ctf-automator image built')"]
