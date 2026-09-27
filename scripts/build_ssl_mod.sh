#!/bin/bash
set -e
SSL_LIB=/usr/lib64/libssl.so.1.1.1k
CRYPTO_LIB=/usr/lib64/libcrypto.so.1.1.1k

echo "==> openssl link test"
cat > /tmp/ssltest.c << 'EOF'
#include <openssl/ssl.h>
#include <stdio.h>
int main(void) {
    printf("%s\n", OpenSSL_version(OPENSSL_VERSION));
    SSL_CTX *ctx = SSL_CTX_new(TLS_method());
    return ctx ? 0 : 1;
}
EOF
gcc -I/usr/include/openssl11 /tmp/ssltest.c "$SSL_LIB" "$CRYPTO_LIB" -Wl,-rpath,/usr/lib64 -o /tmp/ssltest
/tmp/ssltest

echo "==> build _ssl module"
SRC=/tmp/Python-3.11.11
PYINC=/opt/python311/include/python3.11
DEST=/opt/python311/lib/python3.11/lib-dynload
INCS="-I$PYINC -I$SRC -I$SRC/Include -I$SRC/Include/internal -I/usr/include/openssl11"
gcc -pthread -shared -fPIC -std=c11 -DPy_BUILD_CORE_MODULE $INCS \
  $SRC/Modules/_ssl.c \
  -o "$DEST/_ssl.cpython-311-x86_64-linux-gnu.so" \
  "$SSL_LIB" "$CRYPTO_LIB" -Wl,-rpath,/usr/lib64
gcc -pthread -shared -fPIC -std=c11 -DPy_BUILD_CORE_MODULE $INCS \
  $SRC/Modules/_hashopenssl.c \
  -o "$DEST/_hashlib.cpython-311-x86_64-linux-gnu.so" \
  "$CRYPTO_LIB" -Wl,-rpath,/usr/lib64 || echo "hashlib optional failed"
/opt/python311/bin/python3 -c "import ssl; print('SSL OK', ssl.OPENSSL_VERSION)"
/opt/python311/bin/python3 -c "import fastapi; print('fastapi ok')"
echo "ssl module done"
