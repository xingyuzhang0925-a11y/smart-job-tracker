const { Client } = require("ssh2");
const conn = new Client();
const cmd = `
set -e
echo 'before'
ls -la /usr/lib64/libssl.so* /usr/lib64/libcrypto.so* || true
# restore real 1.1 sonames
if [ -f /usr/lib64/libssl.so.1.1.1k ]; then
  ln -sfn libssl.so.1.1.1k /usr/lib64/libssl.so.1.1
fi
if [ -f /usr/lib64/libcrypto.so.1.1.1k ]; then
  ln -sfn libcrypto.so.1.1.1k /usr/lib64/libcrypto.so.1.1
fi
# keep default 1.0 devel names as they were
if [ -f /usr/lib64/libssl.so.1.0.2k ]; then
  ln -sfn libssl.so.1.0.2k /usr/lib64/libssl.so
  ln -sfn libssl.so.1.0.2k /usr/lib64/libssl.so.10
fi
if [ -f /usr/lib64/libcrypto.so.1.0.2k ]; then
  ln -sfn libcrypto.so.1.0.2k /usr/lib64/libcrypto.so
  ln -sfn libcrypto.so.1.0.2k /usr/lib64/libcrypto.so.10
fi
echo 'after'
ls -la /usr/lib64/libssl.so* /usr/lib64/libcrypto.so*
`;
conn.on("ready", () => {
  conn.exec(cmd, (err, stream) => {
    if (err) throw err;
    stream.pipe(process.stdout);
    stream.stderr.pipe(process.stderr);
    stream.on("close", (code) => {
      console.log("exit", code);
      conn.end();
      process.exit(code || 0);
    });
  });
});
conn.connect({
  host: process.env.DEPLOY_HOST,
  username: process.env.DEPLOY_USER || "root",
  password: process.env.DEPLOY_PASS,
});
