const { Client } = require("ssh2");
const path = require("path");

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

function put(conn, local, remote) {
  return new Promise((resolve, reject) => {
    conn.sftp((err, sftp) => {
      if (err) return reject(err);
      sftp.fastPut(local, remote, (e) => {
        sftp.end();
        e ? reject(e) : resolve();
      });
    });
  });
}

const conn = new Client();
conn.on("ready", async () => {
  try {
    await put(conn, path.resolve(__dirname, "offline_pip.sh"), "/tmp/offline_pip.sh");
    await put(conn, path.resolve(__dirname, "bootstrap.sh"), "/opt/jobtrack/scripts/bootstrap.sh");
    await exec(conn, "sed -i 's/\\r$//' /tmp/offline_pip.sh /opt/jobtrack/scripts/bootstrap.sh && bash /tmp/offline_pip.sh");
    await exec(conn, "bash /opt/jobtrack/scripts/bootstrap.sh");
    await exec(conn, "systemctl is-active jobtrack nginx; curl -sS http://127.0.0.1/api/health; echo");
    console.log("all done");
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
