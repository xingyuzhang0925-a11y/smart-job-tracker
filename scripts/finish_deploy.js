const { Client } = require("ssh2");
const { execSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

const ROOT = path.resolve(__dirname, "..");
const ARCHIVE = path.join(os.tmpdir(), "jobtrack-dist.tar.gz");
const PYTAR = path.join(os.tmpdir(), "python311-linux.tgz");

function exec(conn, command, timeout = 1500000) {
  return new Promise((resolve, reject) => {
    console.log(">>", command.slice(0, 180));
    conn.exec(command, { pty: true }, (err, stream) => {
      if (err) return reject(err);
      const timer = setTimeout(() => reject(new Error("timeout")), timeout);
      stream.on("close", (code) => {
        clearTimeout(timer);
        if (code) reject(new Error("failed " + code));
        else resolve();
      });
      stream.on("data", (d) => process.stdout.write(d));
      stream.stderr.on("data", (d) => process.stdout.write(d));
    });
  });
}

const conn = new Client();
conn.on("ready", async () => {
  try {
    if (!fs.existsSync(PYTAR)) throw new Error("missing " + PYTAR);
    execSync(`tar -czf "${ARCHIVE}" dist`, { cwd: path.join(ROOT, "frontend"), stdio: "inherit" });
    await exec(conn, "mkdir -p /opt/jobtrack/scripts /opt/jobtrack/frontend /tmp", 60000);
    await new Promise((resolve, reject) => {
      conn.sftp((err, sftp) => {
        if (err) return reject(err);
        sftp.fastPut(PYTAR, "/tmp/python311-linux.tgz", (e) => {
          sftp.end();
          e ? reject(e) : resolve();
        });
      });
    });
    await new Promise((resolve, reject) => {
      conn.sftp((err, sftp) => {
        if (err) return reject(err);
        sftp.fastPut(ARCHIVE, "/tmp/jobtrack-dist.tar.gz", (e) => {
          sftp.end();
          e ? reject(e) : resolve();
        });
      });
    });
    await new Promise((resolve, reject) => {
      conn.sftp((err, sftp) => {
        if (err) return reject(err);
        sftp.fastPut(path.resolve(__dirname, "bootstrap.sh"), "/opt/jobtrack/scripts/bootstrap.sh", (e) => {
          sftp.end();
          e ? reject(e) : resolve();
        });
      });
    });
    await exec(conn, "mkdir -p /opt/jobtrack/frontend && tar -xzf /tmp/jobtrack-dist.tar.gz -C /opt/jobtrack/frontend");
    await exec(conn, "sed -i 's/\\r$//' /opt/jobtrack/scripts/bootstrap.sh && bash /opt/jobtrack/scripts/bootstrap.sh");
    await exec(conn, "systemctl is-active jobtrack nginx; curl -sS http://127.0.0.1/api/health; echo; curl -sS -o /dev/null -w '%{http_code}\\n' http://127.0.0.1/");
    console.log("all done");
    conn.end();
    if (fs.existsSync(ARCHIVE)) fs.unlinkSync(ARCHIVE);
  } catch (e) {
    console.error(e);
    conn.end();
    process.exit(1);
  }
});
conn.connect({
  host: process.env.DEPLOY_HOST,
  username: process.env.DEPLOY_USER || "root",
  password: process.env.DEPLOY_PASS,
});
