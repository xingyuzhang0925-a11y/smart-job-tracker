const { Client } = require("ssh2");
const conn = new Client();
conn.on("ready", () => {
  conn.exec(
    "echo '--- tools ---'; (command -v python3; python3 --version; command -v python; command -v nginx; command -v node; command -v npm; command -v docker; command -v gcc; command -v wget; command -v curl; command -v git) 2>/dev/null; echo '--- ports ---'; ss -lntp 2>/dev/null | head -n 40 || netstat -lntp | head -n 40; echo '--- mem ---'; free -h; echo '--- disk ---'; df -h /; echo '--- yum ---'; yum --version | head -n 1",
    (err, stream) => {
      if (err) throw err;
      stream.pipe(process.stdout);
      stream.stderr.pipe(process.stderr);
      stream.on("close", () => conn.end());
    }
  );
});
conn.connect({
  host: process.env.DEPLOY_HOST,
  username: process.env.DEPLOY_USER || "root",
  password: process.env.DEPLOY_PASS,
  readyTimeout: 30000,
});
