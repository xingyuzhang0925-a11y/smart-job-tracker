const { Client } = require("ssh2");
const conn = new Client();
conn.on("ready", () => {
  conn.exec(
    "iptables -L INPUT -n | head -n 30; echo '--- nginx servers ---'; ls /etc/nginx/conf.d; echo '--- curl local ---'; curl -sS -o /dev/null -w '%{http_code} %{content_type}\\n' http://127.0.0.1/; curl -sS http://127.0.0.1/ | head -c 200; echo",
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
});
