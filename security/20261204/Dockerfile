# kkong 3.10.2 runtime on distroless (Debian 13, glibc).
# Extra executables are limited to what Kong's CLI calls internally:
#   minimal Perl 5.42.3 built from source without Pod::* or Archive::Tar (for OpenResty's `resty`),
#   dash as /bin/sh and coreutils ln/chmod/rm/cat/tr/env (pl.utils.executeex and entrypoint).

FROM debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0 AS perl
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      ca-certificates curl xz-utils gcc libc6-dev make binutils \
    && rm -rf /var/lib/apt/lists/*
RUN set -eu; cd /tmp; \
    curl -fsSLO https://www.cpan.org/src/5.0/perl-5.42.3.tar.xz; \
    echo 'c9387e1473a1866935cb047ece7c2e0a80767a3acdecb79d4a375f8a95970ddc  perl-5.42.3.tar.xz' | sha256sum -c; \
    tar xf perl-5.42.3.tar.xz; cd perl-5.42.3; \
    ./Configure -des -Dprefix=/usr -Dman1dir=none -Dman3dir=none -Duseshrplib=false >/dev/null; \
    make -j4 >/dev/null; \
    make install DESTDIR=/perl-out >/dev/null; \
    # Keep only the perl interpreter binary and core modules needed by resty;
    # remove Pod::* (CVE-2026-82560) and Archive::Tar (CVE-2026-9538) and all POD/CLI tools.
    find /perl-out/usr/bin -mindepth 1 ! -name perl -delete; \
    rm -rf /perl-out/usr/lib/perl5/*/Pod /perl-out/usr/lib/perl5/*/Archive \
           /perl-out/usr/lib/perl5/*/CPAN* /perl-out/usr/lib/perl5/*/ExtUtils \
           /perl-out/usr/lib/perl5/*/Test* /perl-out/usr/lib/perl5/*/unicore \
           /perl-out/usr/lib/perl5/*/pod /perl-out/usr/lib/perl5/*/*/CORE; \
    find /perl-out/usr/lib/perl5 -type f \( -name '*.pod' -o -name '*.h' -o -name '*.a' \) -delete; \
    strip --strip-unneeded /perl-out/usr/bin/perl; \
    find /perl-out/usr/lib/perl5 -name '*.so' -exec strip --strip-unneeded {} +

FROM debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0 AS deps
RUN apt-get update && apt-get -y upgrade \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
       libyaml-0-2 libcrypt1 \
    && rm -rf /var/lib/apt/lists/*
RUN set -eu; mkdir -p /out/usr/bin /out/bin /out/usr/lib/x86_64-linux-gnu /out/var/lib/dpkg/status.d; \
    cp -aL /usr/lib/x86_64-linux-gnu/libyaml-0.so.2 /usr/lib/x86_64-linux-gnu/libcrypt.so.1 /out/usr/lib/x86_64-linux-gnu/; \
    cp -a /bin/dash /out/bin/dash; ln -s dash /out/bin/sh; \
    for a in ln chmod rm cat; do cp -a "/bin/$a" "/out/bin/$a"; done; \
    cp -a /usr/bin/tr /usr/bin/env /out/usr/bin/; \
    mkdir -p /out/empty-kong-prefix /out/etc; for p in libyaml-0-2 libcrypt1 dash coreutils; do \
      dpkg-query -s "$p" > "/out/var/lib/dpkg/status.d/$p"; done
# Keep the distroless account files (root, nobody, nonroot, ...) and only append:
#   kong (10001) for the default unprivileged run, nogroup (65534) because this nginx
#   was configured with the Debian default group "nogroup" and needs it when started as root.
COPY --from=gcr.io/distroless/cc-debian13:nonroot@sha256:29ee70762214fe8190cea04ef1c0a84a8365879e047ce8f911ae5a5ab2355fa2 /etc/passwd /etc/group /dist/
RUN set -eu; cp /dist/passwd /out/passwd; cp /dist/group /out/group; \
    grep -q '^nobody:' /out/passwd; \
    echo 'kong:x:10001:10001:kong:/usr/local/kong:/sbin/nologin' >> /out/passwd; \
    grep -q '^nogroup:' /out/group || echo 'nogroup:x:65534:' >> /out/group; \
    echo 'kong:x:10001:' >> /out/group

FROM gcr.io/distroless/cc-debian13:nonroot@sha256:29ee70762214fe8190cea04ef1c0a84a8365879e047ce8f911ae5a5ab2355fa2
COPY --from=perl /perl-out/usr /usr
COPY --from=deps /out/usr /usr
COPY --from=deps /out/bin /bin
COPY --from=deps /out/var/lib/dpkg/status.d /var/lib/dpkg/status.d
COPY --from=deps /out/passwd /etc/passwd
COPY --from=deps /out/group /etc/group
# Mozilla 2026-12-03 bundle (113 roots; emSign Root CA - C1/C3 removed upstream).
COPY security/20261204/mozilla-cacert-20261203.pem /etc/ssl/certs/ca-certificates.crt
COPY --chown=0:0 runtime/ /usr/local/
COPY bin/kong bin/kong-health /usr/local/bin/
COPY security/20261204/entrypoint.sh /entrypoint.sh
USER 0:0
# Only the prefix directory itself is writable by kong (sockets/logs); runtime files stay root-owned.
COPY --from=deps /bin/chown /tmp/chown
RUN ["/tmp/chown", "10001:10001", "/usr/local/kong"]
RUN ["/bin/rm", "/tmp/chown"]
# The base image's Debian OpenSSL is not used: Kong, nginx and luasec load the bundled
# OpenSSL 3.5.10 from /usr/local/kong/lib (RUNPATH). Remove it with its package record.
RUN ["/bin/rm", "-rf", "/usr/lib/x86_64-linux-gnu/libssl.so.3", "/usr/lib/x86_64-linux-gnu/libcrypto.so.3", \
     "/usr/share/doc/libssl3t64", "/usr/share/lintian/overrides/libssl3t64", \
     "/var/lib/dpkg/status.d/libssl3t64", "/var/lib/dpkg/status.d/libssl3t64.md5sums"]
USER 10001:10001
ENV PATH=/usr/local/openresty/luajit/bin:/usr/local/openresty/nginx/sbin:/usr/local/openresty/bin:/usr/local/bin:/usr/bin:/bin \
    KONG_DATABASE=off KONG_ADMIN_LISTEN=127.0.0.1:8001 KONG_NGINX_WORKER_PROCESSES=2 \
    KONG_ANONYMOUS_REPORTS=off KONG_ADMIN_GUI_LISTEN=off \
    KONG_LUA_SSL_TRUSTED_CERTIFICATE=system
EXPOSE 8000 8443 8001 8444
STOPSIGNAL SIGQUIT
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s CMD ["/usr/local/bin/kong-health"]
ENTRYPOINT ["/bin/sh", "/entrypoint.sh"]
CMD ["kong", "docker-start"]
