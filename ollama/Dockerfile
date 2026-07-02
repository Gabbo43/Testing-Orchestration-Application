FROM ollama/ollama:latest

COPY entrypoint.sh /entrypoint.sh
# Windows checkouts may convert this to CRLF, which breaks the shebang in the
# Linux container - strip any stray \r regardless of the host's line endings.
RUN sed -i 's/\r$//' /entrypoint.sh && chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
