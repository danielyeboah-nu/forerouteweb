# Lightweight image that mirrors the COPY surfaces of Dockerfile and Dockerfile.model
# so CI can assert ml/data/new_england never enters either image context (RM-3).
FROM busybox:1.36

WORKDIR /check

# Web runner copies Boston lookup JSON under ml/data (see root Dockerfile).
COPY ml/data/boston_recent_crashes.json /check/web-ml-data/boston_recent_crashes.json
COPY ml/data/verdict_thresholds.json /check/web-ml-data/verdict_thresholds.json
COPY ml/data/boston_crash_density.json /check/web-ml-data/boston_crash_density.json

# Model image copies the ml/ tree (see Dockerfile.model); .dockerignore must strip NE data.
COPY ml/ /check/model-ml/
