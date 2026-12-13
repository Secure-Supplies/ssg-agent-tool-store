FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir .
RUN useradd -m app
USER app
ENV MCP_TRANSPORT=http HOST=0.0.0.0 PORT=7860
EXPOSE 7860
CMD ["python", "-m", "src.server.app"]
