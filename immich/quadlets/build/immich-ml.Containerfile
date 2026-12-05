FROM ghcr.io/immich-app/immich-machine-learning:v3-cuda as immich-ml
FROM docker.io/library/alpine:latest as build

RUN apk add --no-cache patch

COPY --from=immich-ml /usr/src/immich_ml/sessions/ort.py ./ort.py
COPY ./ort.patch ./ort.patch

RUN patch ./ort.py < ./ort.patch

FROM immich-ml

COPY --from=build ./ort.py /usr/src/immich_ml/sessions/ort.py 
