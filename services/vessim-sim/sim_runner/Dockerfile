FROM vessim:grundlage

WORKDIR /runner

RUN pip install --no-cache-dir pyyaml

COPY sim_runner/runner.py /runner/runner.py

ENTRYPOINT ["python", "/runner/runner.py"]
