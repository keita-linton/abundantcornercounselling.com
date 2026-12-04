# Built on the image that was already running (2026-12-03), so no Python library changes by surprise: a fresh
# "pip install" could pull brand-new packages. To change libraries, replace this line on purpose with a locked install.
FROM registry.fly.io/abundant-traffic:deployment-01M8Z0AW1YWYA2MSYZAR4JMW3B
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/* && pip uninstall -y pip
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin collector
COPY app.py start.sh ./
RUN chmod 755 start.sh && chmod 644 app.py
CMD ["/app/start.sh"]
