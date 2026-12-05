FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py index.html style.css app.js ./
ENV PYTHONUNBUFFERED=1 PORT=8080
USER 65532:65532
EXPOSE 8080
CMD ["python","server.py"]
