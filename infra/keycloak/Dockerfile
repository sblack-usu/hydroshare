FROM quay.io/keycloak/keycloak:26.4.7 AS server
FROM maven:3.9-eclipse-temurin-21 AS compiler
COPY --from=server /opt/keycloak/lib/lib/main /deps
COPY --from=server /opt/keycloak/lib/lib/boot /deps
COPY src/main /src
RUN mkdir /classes && javac -cp '/deps/*' -d /classes $(find /src/java -name '*.java') && jar cf /provider.jar -C /classes . -C /src/resources .
FROM server
COPY --from=compiler /provider.jar /opt/keycloak/providers/hydroshare.jar
