FROM python:3.13-slim-trixie
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/studio
COPY *.py index.html ./
ENV PYTHONDONTWRITEBYTECODE=1
ENTRYPOINT ["python","studio.py"]
