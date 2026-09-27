import os
import posixpath
import tarfile
import time
from pathlib import Path

import paramiko

HOST = os.environ["DEPLOY_HOST"]
USER = os.environ.get("DEPLOY_USER", "root")
PASSWORD = os.environ["DEPLOY_PASS"]
PORT = int(os.environ.get("DEPLOY_PORT", "22"))
REMOTE_DIR = "/opt/jobtrack"
ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "jobtrack-deploy.tar.gz"

SKIP_PARTS = {
    "node_modules",
    ".venv",
    "__pycache__",
    ".git",
    "dist",
    "uploads",
    ".idea",
    ".vscode",
}


def pack() -> None:
    if ARCHIVE.exists():
        ARCHIVE.unlink()
    with tarfile.open(ARCHIVE, "w:gz") as tar:
        for path in ROOT.rglob("*"):
            if path.is_dir():
                continue
            rel = path.relative_to(ROOT)
            if any(part in SKIP_PARTS for part in rel.parts):
                continue
            if path.suffix == ".db" or path.name == "jobtrack-deploy.tar.gz":
                continue
            tar.add(path, arcname=rel.as_posix())
    print("packed", ARCHIVE, "size", ARCHIVE.stat().st_size)


def connect() -> paramiko.SSHClient:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(HOST, port=PORT, username=USER, password=PASSWORD, timeout=30)
    return client


def run(client: paramiko.SSHClient, command: str, timeout: int = 600) -> str:
    print(">>", command)
    stdin, stdout, stderr = client.exec_command(command, timeout=timeout)
    out = stdout.read().decode("utf-8", errors="ignore")
    err = stderr.read().decode("utf-8", errors="ignore")
    code = stdout.channel.recv_exit_status()
    if out.strip():
        print(out)
    if err.strip():
        print(err)
    if code != 0:
        raise RuntimeError(f"command failed ({code}): {command}\n{err}")
    return out


def upload(client: paramiko.SSHClient) -> None:
    sftp = client.open_sftp()
    try:
        remote_tar = "/tmp/jobtrack-deploy.tar.gz"
        print("uploading", remote_tar)
        sftp.put(str(ARCHIVE), remote_tar)
        run(client, f"mkdir -p {REMOTE_DIR} && tar -xzf {remote_tar} -C {REMOTE_DIR}")
    finally:
        sftp.close()


INSTALL_DOCKER = r"""
set -e
if command -v docker >/dev/null 2>&1; then
  docker --version
  docker compose version || true
  exit 0
fi
if [ -f /etc/os-release ]; then
  . /etc/os-release
  echo "OS=$ID $VERSION_ID"
fi
if command -v apt-get >/dev/null 2>&1; then
  apt-get update
  apt-get install -y ca-certificates curl
  curl -fsSL https://get.docker.com | sh
elif command -v yum >/dev/null 2>&1; then
  yum install -y yum-utils
  curl -fsSL https://get.docker.com | sh
else
  echo "unsupported os"
  exit 1
fi
systemctl enable --now docker
docker --version
docker compose version
"""


def main() -> None:
    pack()
    client = connect()
    try:
        run(client, "uname -a && cat /etc/os-release | head -n 5")
        run(client, INSTALL_DOCKER, timeout=600)
        upload(client)
        secret = os.urandom(24).hex()
        env = (
            f"SECRET_KEY={secret}\n"
            f"LLM_API_KEY={os.environ.get('LLM_API_KEY', '')}\n"
            "LLM_BASE_URL=https://api.deepseek.com\n"
            "LLM_MODEL=deepseek-chat\n"
        )
        run(client, f"cat > {REMOTE_DIR}/.env << 'EOF'\n{env}EOF")
        run(client, "command -v ufw >/dev/null && ufw allow 80/tcp || true")
        run(client, f"cd {REMOTE_DIR} && docker compose down || true")
        run(client, f"cd {REMOTE_DIR} && docker compose up -d --build", timeout=1200)
        time.sleep(8)
        run(client, "docker ps")
        run(client, "curl -sS -o /dev/null -w '%{http_code}' http://127.0.0.1/api/health || true")
        print("deploy finished")
    finally:
        client.close()
        if ARCHIVE.exists():
            ARCHIVE.unlink()


if __name__ == "__main__":
    main()
