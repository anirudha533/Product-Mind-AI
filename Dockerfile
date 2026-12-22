FROM python:3.12-slim@sha256:0f59c3b79279cf86522808185036a94dea807d1588f3c954763aeb2b380e15d6
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PM_MAC_WORKER=1
RUN mkdir /state && chown 10001:10001 /state
COPY *.py *.html nova.css landscape.svg final_release.json products.json return-policy.md ./
COPY knowledge/ knowledge/
COPY data/inventory.json data/orders.sqlite3 data/
COPY training/sample-en.jsonl training/
COPY training/evaluation/benchmark.json training/evaluation/
COPY training/evaluation/clean-v2/scores.json training/evaluation/clean-v2/
USER 10001:10001
EXPOSE 8780
CMD ["python","chat.py"]
