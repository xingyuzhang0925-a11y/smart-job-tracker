const fs = require("fs");
const os = require("os");
const path = require("path");
const { execSync } = require("child_process");
const { Client } = require("ssh2");

const HOST = process.env.DEPLOY_HOST;
const USER = process.env.DEPLOY_USER || "root";
const PASSWORD = process.env.DEPLOY_PASS;
const PORT = Number(process.env.DEPLOY_PORT || 22);
const REMOTE_DIR = "/opt/jobtrack";
const ROOT = path.resolve(__dirname, "..");
const ARCHIVE = path.join(os.tmpdir(), "jobtrack-deploy.tar.gz");

function pack() {
  const exclude = [
    "--exclude=node_modules",
    "--exclude=.venv",
    "--exclude=__pycache__",
    "--exclude=.git",
    "--exclude=dist",
    "--exclude=uploads",
    "--exclude=*.db",
    "--exclude=jobtrack-deploy.tar.gz",
    "--exclude=scripts/node_modules",
  ];
  if (fs.existsSync(ARCHIVE)) fs.unlinkSync(ARCHIVE);
  execSync(`tar -czf "${ARCHIVE}" ${exclude.join(" ")} .`, { cwd: ROOT, stdio: "inherit" });
  console.log("packed", ARCHIVE, fs.statSync(ARCHIVE).size);
}

function sshExec(conn, command, timeout = 900000) {
  return new Promise((resolve, reject) => {
    console.log(">>", command.slice(0, 200).replace(/\n/g, " | "));
    conn.exec(command, { pty: true }, (err, stream) => {
      if (err) return reject(err);
      let out = "";
      const timer = setTimeout(() => reject(new Error(`timeout: ${command}`)), timeout);
      stream.on("close", (code) => {
        clearTimeout(timer);
        if (code !== 0) reject(new Error(`failed (${code}): ${command}\n${out.slice(-2000)}`));
        else resolve(out);
      });
      stream.on("data", (d) => {
        const text = d.toString();
        out += text;
        process.stdout.write(text);
      });
      stream.stderr.on("data", (d) => process.stdout.write(d.toString()));
    });
  });
}

function upload(conn, local, remote) {
  return new Promise((resolve, reject) => {
    conn.sftp((err, sftp) => {
      if (err) return reject(err);
      sftp.fastPut(local, remote, (putErr) => {
        sftp.end();
        if (putErr) reject(putErr);
        else resolve();
      });
    });
  });
}

async function main() {
  if (!HOST || !PASSWORD) throw new Error("missing DEPLOY_HOST or DEPLOY_PASS");
  pack();
  const conn = new Client();
  await new Promise((resolve, reject) => {
    conn.on("ready", resolve);
    conn.on("error", reject);
    conn.connect({ host: HOST, port: PORT, username: USER, password: PASSWORD, readyTimeout: 30000 });
  });
  try {
    await sshExec(conn, "uname -a");
    console.log("uploading archive");
    await upload(conn, ARCHIVE, "/tmp/jobtrack-deploy.tar.gz");
    await sshExec(conn, `rm -rf ${REMOTE_DIR} && mkdir -p ${REMOTE_DIR} && tar -xzf /tmp/jobtrack-deploy.tar.gz -C ${REMOTE_DIR}`);
    await sshExec(conn, `sed -i 's/\\r$//' ${REMOTE_DIR}/scripts/bootstrap.sh && bash ${REMOTE_DIR}/scripts/bootstrap.sh`, 1200000);
    await sshExec(conn, "systemctl is-active jobtrack nginx; curl -sS http://127.0.0.1/api/health; echo");
    console.log("deploy finished: http://" + HOST);
  } finally {
    conn.end();
    if (fs.existsSync(ARCHIVE)) fs.unlinkSync(ARCHIVE);
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
