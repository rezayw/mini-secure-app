#!/usr/bin/env bash
set -euo pipefail
# Usage: ./deploy_vps.sh your-dockerhub-user/secure-streamlit-app:tag

IMAGE=${1:-}
if [ -z "$IMAGE" ]; then
  echo "Usage: $0 <docker-image:tag>" >&2
  exit 2
fi

CONTAINER_NAME=secure-streamlit-app
PORT=8501

echo "Stopping existing container (if any)"
docker rm -f $CONTAINER_NAME || true

echo "Pulling image: $IMAGE"
docker pull $IMAGE

echo "Starting container"
docker run -d --name $CONTAINER_NAME -p ${PORT}:8501 -v $(pwd)/data:/app/data --restart unless-stopped $IMAGE

echo "App started and should be reachable on port $PORT"
