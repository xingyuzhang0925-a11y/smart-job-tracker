#!/bin/bash
set -e
APP_DIR=/opt/jobtrack
PY311=/opt/python311/bin/python3
SYS_PY=/usr/bin/python3

echo "==> system python ssl"
$SYS_PY -c "import ssl; print(ssl.OPENSSL_VERSION)"

echo "==> get a usable pip on python3.6"
$SYS_PY -m pip --version || true
curl -L -o /tmp/get-pip.py https://bootstrap.pypa.io/pip/3.6/get-pip.py
$SYS_PY /tmp/get-pip.py -i https://pypi.tuna.tsinghua.edu.cn/simple

echo "==> download linux cp311 wheels"
rm -rf /tmp/pywheels
mkdir -p /tmp/pywheels
$SYS_PY -m pip download \
  -r "$APP_DIR/backend/requirements.txt" \
  -d /tmp/pywheels \
  --python-version 311 \
  --implementation cp \
  --abi cp311 \
  --platform manylinux2014_x86_64 \
  --only-binary=:all: \
  -i https://pypi.tuna.tsinghua.edu.cn/simple

echo "==> install into python 3.11 from local wheels"
$PY311 -m pip install --no-index --find-links=/tmp/pywheels -r "$APP_DIR/backend/requirements.txt"
$PY311 -c "import fastapi, uvicorn, sqlalchemy, jwt, bcrypt, pandas; print('imports ok')"
echo "offline pip done"
