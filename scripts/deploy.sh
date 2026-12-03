#!/usr/bin/env bash
# Executado na EC2 via SSH; recebe configuracao do banco pelo stdin.
set -euo pipefail
IMAGE="$1"
REGISTRY="$2"
NAME="projeto-final-nuvem"
ENV_FILE=$(mktemp)
trap 'rm -f "$ENV_FILE"; docker logout "$REGISTRY" >/dev/null 2>&1 || true' EXIT
chmod 600 "$ENV_FILE"
cat > "$ENV_FILE"
echo "Baixando a imagem testada"
docker pull "$IMAGE"
docker rm -f "$NAME" 2>/dev/null || true
docker run -d --name "$NAME" --restart unless-stopped \
  --publish 8000:8000 --env-file "$ENV_FILE" "$IMAGE"
rm -f "$ENV_FILE"
for attempt in {1..50}; do
  if curl -fsS --max-time 7 http://127.0.0.1:8000/health; then
    echo; echo "Deploy e conexao com RDS confirmados"
    exit 0
  fi
  sleep 2
done
echo "Falha no health check" >&2
docker logs --tail 80 "$NAME" >&2
exit 1
