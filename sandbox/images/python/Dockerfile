FROM python:3.12-slim
RUN pip install --no-cache-dir pytest==9.2.0 ruff==0.17.6 \
    && useradd -m -u 10001 runner && mkdir /workspace && chown runner:runner /workspace
WORKDIR /workspace
COPY run.py /opt/devopsai-runner.py
COPY load.py /opt/devopsai-load.py
ENV PYTHONPATH=/workspace PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
USER 10001:10001
CMD ["python", "--version"]
