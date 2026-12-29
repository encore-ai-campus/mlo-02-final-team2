# account: 계정·기기 관리 서버

[← 전체 README](../README.md)

기관·가구·기기·권한을 관리한다. 로그인은 Keycloak이, 가구별 권한은 이 서버가 답한다.

- **담당:** 파트 7 · 서정길
- **실행 환경:** Java 25 · Spring Boot · PostgreSQL · Keycloak

## 아키텍처

![파트 7 계정·기기 관리·보안 상세 아키텍처](../docs/images/architecture/10-part7-account.png)

파트 7 계정·기기 관리·보안 상세 아키텍처

## 지키는 기준

- Keycloak은 누구인지를, 계정 서버는 그 사람이 그 집에서 무엇을 할 수 있는지를 답한다.
- 서버는 원본 영상을 열 수 없다. 키는 엣지가 보호자 기기마다 감싸고, 폰과 PC에서만 푼다.
- 다른 기관이나 다른 가구의 요청은 403으로 막고, 사용자 토큰으로는 내부 API를 부를 수 없다.
- 수신자 목록은 주보호자 폰이 서명하고 서버는 전달만 한다.
- PC는 비밀번호 없이 2분 만료 QR을 폰이 승인해 로그인한다. 민감한 동작은 다시 인증한다.
- 기기 차단은 다음 사건부터 적용하고, 원본 열람은 모두 기록한다.

## 기술 스택

| 구분 | 사용 기술 | 쓰는 곳 |
|---|---|---|
| 언어 | Java 25 (LTS), SQL | 계정 서버 |
| API 서버 | Spring Boot 4.2, Spring MVC, Bean Validation | 외부 API, 내부 API |
| 인증·권한 | Spring Security (OAuth2 리소스 서버) | Keycloak 토큰 검증, 가구별 권한, 재인증 |
| API 문서·이벤트 | springdoc-openapi 3.3, Spring Kafka | Swagger 문서, registry.v1 발행 |
| DB | PostgreSQL, Spring Data JPA, Flyway | keycloak DB와 account DB 분리 |
| 로그인 | Keycloak 26.8, OIDC + PKCE, TOTP, 패스키 | 폰 로그인과 MFA |
| PC 로그인 | OAuth 2.0 장치 승인(RFC 8628) | QR 2분, 토큰 15분 |
| 캐시 | Redis 8.12, Spring Data Redis | 권한 캐시, 요청 제한 |
| 기관 연동 | Keycloak SSO 연동(SAML, OIDC) | 기관 계정으로 로그인 |
| 원본 암호화 | AES-256-GCM + HPKE(X25519), RFC 9180 | 클립 키를 기기마다 감싸기 |
| 서명 | Ed25519 | 수신자 목록, 메시지, 모델 패키지 |
| 기기 인증 | mTLS, 내부 인증기관 | 엣지마다 인증서 |
| 비밀값 | 저장소 밖 보관, CI 비밀값 검사 | 전 서비스 |
| 시험 | JUnit, Testcontainers, 보안 점검 스크립트 | 차단 기기·위조 목록·재인증·권한 |

## 폴더 구조

| 폴더 | 내용 |
|---|---|
| `src/main/java/com/viewongi/account/org/` | 기관, 지점, 기관 관리자·보호사 |
| `src/main/java/com/viewongi/account/home/` | 가구, 어르신, 동의, 구성원, 초대 |
| `src/main/java/com/viewongi/account/device/` | 엣지 등록, 보호자 기기, 수신자 목록 |
| `src/main/java/com/viewongi/account/zone/` | 방 구역 |
| `src/main/java/com/viewongi/account/contact/` | 긴급 연락처, 알림 설정 |
| `src/main/java/com/viewongi/account/internal/` | recipients, authz, activated (서비스 전용 API) |
| `src/main/java/com/viewongi/account/audit/` | 원본 열람·승인·차단 기록 |
| `src/main/java/com/viewongi/account/security/` | 토큰 검증, 권한, 재인증 |
| `src/main/java/com/viewongi/account/registry/` | 등록 변경 이벤트 발행 |
| `src/main/resources/db/migration/` | Flyway 스크립트 |
| `src/test/java/` | 권한·보안 테스트 |
| `keycloak/` | realm 설정, 로그인 화면(비밀값 제외) |

## 다른 파트와 주고받는 것

| 방향 | 내용 | 상대·형식 |
|---|---|---|
| 나감 | 수신자 목록, 방 구역 | 엣지 |
| 나감 | 수신 기기 | 알림 서비스 |
| 나감 | 열람 허용 여부 | 재생 서비스 |
| 나감 | 등록 변경 | registry.v1 |
| 주고받음 | 인증서 발급·폐기 | 파트 4 |

**관련 README:** [edge/](../edge/README.md) · [app/](../app/README.md) · [viewer/](../viewer/README.md) · [services/notify/](../services/notify/README.md) · [services/replay/](../services/replay/README.md) · [infra/](../infra/README.md) · [schemas/](../schemas/README.md)

---

이전: [services/](../services/README.md) · 다음: [app/](../app/README.md)
