FROM python:3.9-slim-bullseye
RUN apt update && apt install -y build-essential python3-dev nano vim curl
RUN pip3 install pipenv && mkdir /config
ADD . /TDP-L1
WORKDIR /TDP-L1
RUN pip3 install -r requirements.txt
RUN python -m nltk.downloader punkt
ARG PORT=5500
ENV PORT_NUMBER=$PORT
EXPOSE $PORT_NUMBER
ARG DEBUG=False
ENV DEBUG_MODE=$DEBUG
ARG CONSUL_HOST=None
ARG CONSUL_PORT=None
ARG CONSUL_PATH=None
ARG CONSUL_HTTP=None
ENV CONSUL_HOST=$CONSUL_HOST
ENV CONSUL_PORT=$CONSUL_PORT
ENV CONSUL_PATH=$CONSUL_PATH
ENV CONSUL_HTTP_SCHEME=$CONSUL_HTTP
ARG L1_CONFIG_PATH=None
ENV L1_CONFIG_PATH=$L1_CONFIG_PATH
ARG WORKERS=10
ENV WORKERS=$WORKERS
ENV OTEL_RESOURCE_ATTRIBUTES=service.name=pathfinder-L1
ENV OTEL_EXPORTER_OTLP_ENDPOINT=$SIGNOZ_ENDPOINT
ARG REQUEST_TIMEOUT=300
ENV REQUEST_TIMEOUT=$REQUEST_TIMEOUT
RUN opentelemetry-bootstrap --action=install
CMD opentelemetry-instrument --traces_exporter otlp_proto_http --metrics_exporter otlp_proto_http gunicorn --workers $WORKERS --bind 0.0.0.0:$PORT_NUMBER app:app --timeout $REQUEST_TIMEOUT
