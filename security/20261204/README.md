# kkong 3.10.2 보안 갱신 (2026-12-04): OpenSSL 3.5.10 + nginx 1.31.10 + Trivy HIGH/CRITICAL 0건

## 보정판 b (`kkong:3.10.2-sec20261204b`) — 권장판

암호화·TLS·DNS 관련 추가 보안 패치를 모두 반영한 보정판입니다.

- **`CVE-2026-128967` (`ldap-auth` TLS 인증서 검증 우회)**: `kong/plugins/ldap-auth/access.lua`의 자격 증명 캐시 키와 TCP 커넥션 풀에 `ldaps`, `start_tls`, `verify_ldap_host` 설정을 포함해 TLS 검증 여부별 캐시·풀 격리를 보장합니다.
- **JWT·HMAC 타이밍 사이드채널 완화**: `kong/plugins/jwt/jwt_parser.lua`(`HS256`/`HS384`/`HS512`)와 `kong/plugins/hmac-auth/access.lua`의 서명 비교를 일반 문자열 `==`에서 상수 시간 비교(`constant_time_equal`)로 바꿨습니다.
- **`CVE-2026-116013` (`lua-resty-dns` 0.23 → 0.24)**: 잘린 DNS 응답으로 인한 서비스 거부 수정이 포함된 OpenResty 1.31.9.1의 `lua-resty-dns-0.24`를 번들에 반영했습니다.
- **검증**: Trivy HIGH/CRITICAL 0건, 패치 단위 검증(DNS 0.24 truncated 검사, JWT HS256/384/512 상수 시간 검증, `ldap-auth`/`hmac-auth` 로드) 및 전체 회귀 시험 통과.
- **기술 메모 (b판)**: 이미지 ID `sha256:7b7967e29fd397aa65ed9c0943d51cfbb5b480344986296ef469a0d262f54e55`, 보관 파일 `kkong-3.10.2-sec20261204b.tgz` SHA-256 `050f6ea071278c0141feafc960d7696eb98d925d71925d1d061645d77810752d`, 소스 묶음 SHA-256 `f61ebc7345718e8d3a8948000ea1888106cd6d801e577af614241112df3b8f00`.

---

2026년 12월 1일 공개된 OpenSSL 3.5.10과 nginx 1.31.10, Expat 2.11.0, OpenResty 1.31.9.1 모듈을 반영해 다시 빌드했습니다. 또한 기존 이미지에서 취약점으로 보고되던 Debian `perl-base` 패키지를 제거하고, `Pod::*`와 `Archive::Tar` 모듈을 뺀 최소 Perl 5.42.3으로 교체해 **Trivy HIGH/CRITICAL 취약점 0건**을 달성했습니다. 버전은 3.10.1에서 **3.10.2**로 올렸습니다.

## 바뀐 것

- **OpenSSL 3.5.9 → 3.5.10 (2026-12-01)**: DANE TLS 클라이언트 비정상 종료(`CVE-2026-84786`), QUIC 프레임·스트림 서비스 거부(`CVE-2026-107494`, `CVE-2026-124709`), `CVE-2026-121482` 등을 수정했습니다.
- **nginx 1.31.9 → 1.31.10**: `ssl_early_data` 과도한 CPU 소모(`CVE-2026-132779`)를 수정했습니다.
- **OpenResty 1.31.9.1 모듈**: LuaJIT `20261117`, `ngx_lua 0.10.32rc8`, `ngx_stream_lua 0.0.20rc4`, `lua-resty-core 0.1.35rc3`를 반영했습니다.
- **Expat 2.10.0 → 2.11.0 (2026-11-23)**: 알 수 없는 인코딩 초과 읽기(`CVE-2026-124317`), `xmlwf` 심볼릭 링크 공격(`CVE-2026-128241`), UTF-16 서로게이트 처리 오류(`CVE-2026-134703`)를 수정했습니다.
- **Perl 교체 (`perl-base` 제거)**: Kong CLI(`resty`) 실행에 필요한 최소 Perl 5.42.3만 소스에서 빌드해 넣고, 취약점이 있던 `Pod::*`(`CVE-2026-82560`)와 `Archive::Tar`(`CVE-2026-9538`) 모듈을 완전히 제거했습니다.
- **실행 기반(distroless) 갱신**: 최신 `gcr.io/distroless/cc-debian13:nonroot`로 올려 `libzstd1` 정보 노출(`CVE-2026-124851`)을 해결했습니다. 쓰지 않는 Debian OpenSSL(`libssl3t64`)은 그대로 제거하고, root 실행(`--user 0:0`) 시 `nobody`/`nogroup` 호환도 유지했습니다.
- **신뢰 CA 묶음**: Mozilla 2026-12-03 묶음(113개 루트, `emSign Root CA - C1/C3` 없음)으로 갱신했습니다.

## 검사·시험 결과

| 항목 | 결과 |
|---|---|
| Trivy 0.76.2, HIGH/CRITICAL, OS+언어 패키지, 무시 목록 없음 | **CRITICAL 0, HIGH 0** |
| 보고된 4개 CVE (`CVE-2025-5222`, `CVE-2026-25679`, `CVE-2026-84786`, `CVE-2026-82560`) 전체 등급 검사 | **0건** |
| `Pod::Text` / `Archive::Tar` 모듈 부재 확인 | 둘 다 ABSENT |
| DB-less 기동, 관리 API·상태·라우트, 프록시 GET/POST, 요청 밀수 회귀, 404, `kong health` | 통과 |
| TLS 인증서 처리 중 Lua 대기·재개 21회 | 통과 |
| HTTPS 업스트림: 정상 200, 이름 불일치 502, 신뢰 안 되는 인증서 502 | 통과 |
| 시스템 CA로 `https://example.com` 검증 | 통과 |
| 상류 호스트 이름 검증 63건 | 통과 |
| root 실행(`--user 0:0`) 기동 및 `kong-health` | 통과 |

## 사용법 (linux/amd64)

```bash
sha256sum -c kkong-3.10.2-sec20261204.tgz.sha256
docker load -i kkong-3.10.2-sec20261204.tgz
docker run --rm -p 127.0.0.1:8000:8000 \
  -v "$PWD/config.yml:/config/config.yml:ro" \
  -e KONG_DECLARATIVE_CONFIG=/config/config.yml \
  kkong:3.10.2-sec20261204
```

## 기술 메모

- 이미지 ID: `sha256:ba3200945d43b700634e09c7bd326b0292f4b102fb78e7a6804fdd02ad2da157` (풀린 크기 231.5 MiB, 압축 65 MiB)
- 보관 파일 `kkong-3.10.2-sec20261204.tgz` SHA-256: `125bbe87a0efab221247b6758408e18d5be7f6c32669dafacfc1372d25c0ab4f`
- 소스 묶음 `vendor/openresty/openresty-1.29.2.3-nginx-1.31.10-sec20261204.tar.gz` SHA-256: `0c82ef1f7eab8f9935194a2020dbb23afa73b1e27829b73d276177baf3e798e7`
- OpenSSL 3.5.10 SHA-256: `809c73022dfbda5dc7c6c6908cb838d59cbbace61c02f4e6b5cbf0b3c456ca03`
- Expat 2.11.0 SHA-256: `b3e3fcbb629e4d357a9cc0af5b146b85959bcf1cefe87e529d2c0a9234be737f`
- Perl 5.42.3 SHA-256: `c9387e1473a1866935cb047ece7c2e0a80767a3acdecb79d4a375f8a95970ddc`
- Mozilla CA 묶음 SHA-256: `e356a5219f234da64b8589947e3a6f1ed9fc0906358c8d354d804bf3c0ff2f12`
- 기반: `gcr.io/distroless/cc-debian13:nonroot@sha256:29ee70762214fe8190cea04ef1c0a84a8365879e047ce8f911ae5a5ab2355fa2`, `debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0`
