# the web version in a box. docker build -t delivery-checker . && docker run -p 8000:8000 delivery-checker
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt uvicorn
COPY api api
COPY checker checker
COPY public public
COPY serve.py .
RUN useradd --no-create-home visitor
USER visitor
CMD ["uvicorn", "serve:app", "--host", "0.0.0.0", "--port", "8000"]
