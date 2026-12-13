
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1

# Install a required system library
RUN apt-get update && apt-get install -y libatomic1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

RUN playwright install --with-deps chromium

COPY . .

CMD ["python", "bot.py"]
