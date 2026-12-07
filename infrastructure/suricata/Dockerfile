FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
    && apt-get install -y --no-install-recommends suricata python3-scapy \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /logs \
    && chmod 0777 /logs
WORKDIR /workspace
