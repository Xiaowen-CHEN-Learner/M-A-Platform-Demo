# M&A Diligence Platform prototype: built site + Drive API backend (Cloud Run)
FROM python:3.12-slim AS build
WORKDIR /src
COPY screens/ screens/
COPY projects/ projects/
COPY tools/build_static.py tools/app_guide.py tools/deal_nav.py tools/
COPY backend/app/access.py backend/app/
COPY backend/app/projects.json backend/app/
COPY backend/app/deals/ backend/app/deals/
COPY backend/live/ backend/live/
RUN python tools/build_static.py --live

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 SITE_DIR=/app/site PORT=8080
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app/ app/
COPY --from=build /src/site/ site/
RUN useradd --uid 10001 --create-home appuser
USER appuser
CMD exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'
