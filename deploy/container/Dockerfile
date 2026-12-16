FROM mcr.microsoft.com/dotnet/aspnet:10.0@sha256:e4f02c02f087efd118ac2d279306df7ef2c686945dd9e42e53a5666564830cd7
# Avoid stale HTTP intermediary metadata in clean container builds.
RUN sed -i 's|URIs: http://|URIs: https://|' /etc/apt/sources.list.d/ubuntu.sources \
    && apt-get update -o APT::Update::Error-Mode=any \
    && apt-get install -y --no-install-recommends python3 \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /state/suricata /state/hawk /state/spider /state/shepherd \
    && chown 62001:1003 /state/suricata && chown 62002:1003 /state/hawk \
    && chown 62003:1003 /state/spider && chown 62004:1003 /state/shepherd \
    && chmod 700 /state/* \
    && mkdir -p /state/slots \
    && python3 -c "import os; [(os.mkdir('/state/slots/'+str(u), 0o700), os.chown('/state/slots/'+str(u), u, 1003)) for u in range(62100,62116)]"
WORKDIR /app
COPY app/ /app/
COPY container_agent.py isolate_agent.py /app/
RUN chmod -R a+rX /app
ENV DOTNET_EnableDiagnostics=0
EXPOSE 8080
USER 62001:1003
ENTRYPOINT ["/usr/bin/python3", "/app/container_agent.py"]
CMD ["suricata"]
