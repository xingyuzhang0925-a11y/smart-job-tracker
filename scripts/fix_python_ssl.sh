#!/bin/bash
set -e
mkdir -p /opt/openssl11-root/lib
ln -sfn /usr/include/openssl11 /opt/openssl11-root/include
ln -sfn /usr/lib64/libssl.so.1.1 /opt/openssl11-root/lib/libssl.so
ln -sfn /usr/lib64/libssl.so.1.1 /opt/openssl11-root/lib/libssl.so.1.1
ln -sfn /usr/lib64/libcrypto.so.1.1 /opt/openssl11-root/lib/libcrypto.so
ln -sfn /usr/lib64/libcrypto.so.1.1 /opt/openssl11-root/lib/libcrypto.so.1.1
cd /tmp/Python-3.11.11
make clean || true
export CPPFLAGS="-I/usr/include/openssl11"
export LDFLAGS="-L/opt/openssl11-root/lib -Wl,-rpath,/usr/lib64"
./configure --prefix=/opt/python311 --with-openssl=/opt/openssl11-root --with-openssl-rpath=auto
make -j1
make install
/opt/python311/bin/python3 -c "import ssl; print('SSL OK', ssl.OPENSSL_VERSION)"
