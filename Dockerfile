FROM python:3.12.8-slim

WORKDIR /app
COPY src /app/src
COPY tests /app/tests
COPY benchmark.py /app/benchmark.py
COPY sample_evaluation.json /app/sample_evaluation.json
COPY pyproject.toml /app/pyproject.toml

RUN python -m unittest discover -s tests -v

ENTRYPOINT ["python", "-m", "src.cli"]
