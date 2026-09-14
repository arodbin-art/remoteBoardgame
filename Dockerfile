FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 26000

CMD ["gunicorn", "--bind", "0.0.0.0:26000", "app:app"]

