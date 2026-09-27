const { Client } = require("ssh2");
const conn = new Client();
conn.on("ready", () => {
  conn.exec(
    `echo '--- ssl headers ---'; ls -la /usr/include/openssl11 2>/dev/null | head; ls /usr/include/openssl 2>/dev/null | head; echo '--- libs ---'; ls -la /usr/lib64/libssl* /usr/lib64/libcrypto* 2>/dev/null; echo '--- setup ssl ---'; grep -n ssl /tmp/Python-3.11.11/Modules/Setup 2>/dev/null | head; echo '--- scl ---'; yum list rh-python38 2>/dev/null | tail; echo '--- python38 ---'; yum list python38 2>/dev/null | tail`,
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
