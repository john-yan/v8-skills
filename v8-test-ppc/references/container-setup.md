# Container Setup

Run these steps on the remote host if the container does not exist.

## 1. Pull the image

**Always pull the latest image first**, even if an older version exists
locally

```bash
docker pull quay.io/mfarazma_ibm/rt-nodejs-v8-ppc64le:latest
```

## 2. Start the container

```bash
MY_IMAGE=quay.io/mfarazma_ibm/rt-nodejs-v8-ppc64le:latest
NPROC=$(nproc)

docker run -it -v $HOME/v8work:/workdir \
  --security-opt seccomp=unconfined \
  --privileged \
  --ulimit core=-1 \
  --cap-add=SYS_PTRACE \
  --name johnyan \
  --entrypoint bash \
  -e NPROC=$NPROC \
  -v /etc/rhsm:/etc/rhsm \
  -v /etc/pki/entitlement:/etc/pki/entitlement \
  -v /etc/pki/consumer:/etc/pki/consumer \
  $MY_IMAGE
```

## 3. Prepare the container

Run inside the container after it starts:

```bash
bash /home/install_toolchain.sh
cp /home/cc_wrapper.sh /bin
```

## 4. Fetch V8 repo

If `/workdir/v8` does not exist:

```bash
cd /workdir
fetch v8
```

## 5. Install rsync

Required for incremental sync from the local machine:

```bash
dnf -y install rsync
```
