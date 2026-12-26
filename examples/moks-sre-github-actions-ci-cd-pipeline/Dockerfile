FROM python:3.12-slim
# The commit is inside the image and not in its tag, so a running pod can say what it is.
ARG GIT_COMMIT=dev
ENV GIT_COMMIT=$GIT_COMMIT PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
LABEL org.opencontainers.image.revision=$GIT_COMMIT
COPY app.py /app/app.py
USER 10001:10001
EXPOSE 8080
ENTRYPOINT ["python", "/app/app.py"]
