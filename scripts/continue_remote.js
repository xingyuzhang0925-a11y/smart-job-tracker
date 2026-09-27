const { Client } = require("ssh2");
const fs = require("fs");
const path = require("path");

const conn = new Client();
const local = path.resolve(__dirname, "bootstrap.sh");

function exec(command, timeout = 1500000) {
  return new Promise((resolve, reject) => {
    console.log(">>", command.slice(0, 160));
    conn.exec(command, { pty: true }, (err, stream) => {
      if (err) return reject(err);
      let out = "";
      const timer = setTimeout(() => reject(new Error("timeout")), timeout);
      stream.on("close", (code) => {
        clearTimeout(timer);
        if (code !== 0) reject(new Error(`failed ${code}\n${out.slice(-1500)}`));
        else resolve(out);
      });
      stream.on("data", (d) => process.stdout.write(d));
      stream.stderr.on("data", (d) => process.stdout.write(d));
    });
  });
}

conn.on("ready", async () => {
  try {
    await new Promise((resolve, reject) => {
      conn.sftp((err, sftp) => {
        if (err) return reject(err);
        sftp.fastPut(local, "/opt/jobtrack/scripts/bootstrap.sh", (e) => {
          sftp.end();
          e ? reject(e) : resolve();
        });
      });
    });
    await exec("sed -i 's/\\r$//' /opt/jobtrack/scripts/bootstrap.sh && bash /opt/jobtrack/scripts/bootstrap.sh");
    await exec("systemctl is-active jobtrack nginx; curl -sS http://127.0.0.1/api/health; echo");
    console.log("done");
    conn.end();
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
