# account: 계정·기기 관리 서버

기관·가구·기기·권한을 관리한다. 로그인은 Keycloak이, 가구별 권한은 이 서버가 답한다.

- 담당: 파트 7 · 서정길
- 기술: Java 25, Spring Boot, Spring Security, JPA, Flyway, PostgreSQL, Redis, Keycloak

## 폴더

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
