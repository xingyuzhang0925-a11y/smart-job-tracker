#!/bin/bash
set -e
APP_DIR=/opt/jobtrack
PY=/opt/python311/bin/python3
PIP=/opt/python311/bin/pip3
NODE_DIR=/opt/node
export PATH="$NODE_DIR/bin:/opt/python311/bin:$PATH"

echo "==> install nginx and tools"
if command -v yum >/dev/null 2>&1; then
  yum install -y epel-release || true
  yum install -y nginx wget curl tar xz unzip || true
fi

echo "==> python 3.11"
if [ ! -x "$PY" ]; then
  if [ ! -f /tmp/python311-linux.tgz ]; then
    echo "missing uploaded python tarball /tmp/python311-linux.tgz"
    exit 1
  fi
  echo "install standalone python from uploaded tarball"
  rm -rf /tmp/python-standalone /opt/python311
  mkdir -p /tmp/python-standalone
  tar -xzf /tmp/python311-linux.tgz -C /tmp/python-standalone
  if [ -x /tmp/python-standalone/python/bin/python3 ]; then
    mv /tmp/python-standalone/python /opt/python311
  else
    echo "unexpected tarball layout"
    find /tmp/python-standalone -maxdepth 3 -type f -name 'python3*' || true
    exit 1
  fi
fi
if ! "$PY" --version; then
  echo "python binary cannot run"
  ldd "$PY" || true
  exit 1
fi

echo "==> python deps"
if "$PY" -c "import fastapi, uvicorn, sqlalchemy, pandas" 2>/dev/null; then
  echo "python deps already installed"
else
  "$PY" -m ensurepip --upgrade || true
  "$PY" -m pip install -U pip -i https://pypi.tuna.tsinghua.edu.cn/simple
  "$PY" -m pip install -r "$APP_DIR/backend/requirements.txt" -i https://pypi.tuna.tsinghua.edu.cn/simple
fi

echo "==> frontend"
if [ ! -f "$APP_DIR/frontend/dist/index.html" ]; then
  echo "frontend dist missing, abort"
  exit 1
fi
echo "using prebuilt frontend dist"

echo "==> backend env"
mkdir -p "$APP_DIR/backend/uploads"
if [ ! -f "$APP_DIR/backend/.env" ]; then
  SECRET=$(head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n')
  cat > "$APP_DIR/backend/.env" << EOF
SECRET_KEY=$SECRET
DATABASE_URL=sqlite:////opt/jobtrack/backend/jobtrack.db
CORS_ORIGINS=http://124.220.102.179,http://localhost,http://127.0.0.1
UPLOAD_DIR=/opt/jobtrack/backend/uploads
LLM_API_KEY=
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
EOF
fi

echo "==> seed"
cd "$APP_DIR/backend"
"$PY" seed.py

echo "==> systemd"
cat > /etc/systemd/system/jobtrack.service << 'EOF'
[Unit]
Description=JobTrack API
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/jobtrack/backend
Environment=PYTHONUNBUFFERED=1
ExecStart=/opt/python311/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

echo "==> nginx"
cat > /etc/nginx/conf.d/jobtrack.conf << 'EOF'
server {
    listen 80 default_server;
    server_name _;
    root /opt/jobtrack/frontend/dist;
    client_max_body_size 20m;

    location /api/ {
        proxy_pass http://127.0.0.1:8000/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 120s;
    }
    location /docs {
        proxy_pass http://127.0.0.1:8000/docs;
        proxy_set_header Host $host;
    }
    location /redoc {
        proxy_pass http://127.0.0.1:8000/redoc;
        proxy_set_header Host $host;
    }
    location /openapi.json {
        proxy_pass http://127.0.0.1:8000/openapi.json;
        proxy_set_header Host $host;
    }
    location /uploads/ {
        proxy_pass http://127.0.0.1:8000/uploads/;
        proxy_set_header Host $host;
    }
    location / {
        try_files $uri $uri/ /index.html;
    }
}
EOF
rm -f /etc/nginx/conf.d/default.conf
if [ -f /etc/nginx/nginx.conf ]; then
  sed -i 's/default_server//g' /etc/nginx/nginx.conf || true
fi

systemctl daemon-reload
systemctl enable jobtrack nginx
systemctl restart jobtrack
nginx -t
systemctl restart nginx

if command -v firewall-cmd >/dev/null 2>&1; then
  firewall-cmd --permanent --add-service=http || true
  firewall-cmd --reload || true
fi

sleep 2
curl -sS http://127.0.0.1/api/health || curl -sS http://127.0.0.1:8000/api/health
echo
echo "bootstrap done"
