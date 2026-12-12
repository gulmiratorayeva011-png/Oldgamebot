FROM node:22-bookworm-slim AS node

FROM python:3.12-slim-bookworm
# O'yin natijalarini tekshirish uchun Node.js kerak
COPY --from=node /usr/local/bin/node /usr/local/bin/node
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && node --version
COPY . .
# Windows qator oxirlari bo'lsa ham start.sh ishlashi uchun
RUN sed -i 's/\r$//' start.sh && useradd --create-home app
USER app
CMD ["sh", "start.sh"]
