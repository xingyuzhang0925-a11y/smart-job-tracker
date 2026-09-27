const { Client } = require("ssh2");
const urls = [
  "https://mirrors.aliyun.com/anaconda/miniconda/Miniconda3-py311_24.9.2-0-Linux-x86_64.sh",
  "https://mirrors.cloud.tencent.com/anaconda/miniconda/Miniconda3-latest-Linux-x86_64.sh",
  "https://www.python.org/ftp/python/3.11.11/Python-3.11.11.tgz",
  "https://mirrors.huaweicloud.com/python/3.11.11/Python-3.11.11.tgz",
  "https://npmmirror.com/mirrors/python/3.11.11/Python-3.11.11.tgz",
  "https://github.com/indygreg/python-build-standalone/releases/download/20241016/cpython-3.11.10%2B20241016-x86_64-unknown-linux-gnu-install_only.tar.gz",
].join(" ");
const conn = new Client();
conn.on("ready", () => {
  conn.exec(
    `for u in ${urls}; do echo "==== $u"; curl -I -m 12 -sS -o /dev/null -w '%{http_code} %{size_download} %{content_type}\\n' -L "$u" || echo fail; done`,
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
