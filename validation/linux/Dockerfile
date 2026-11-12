FROM ubuntu:22.04
ARG DEBIAN_FRONTEND=noninteractive
ARG ORFS_COMMIT=bfcc1895a7a1d9ff6e677066825812e549b72421
ARG OPENSTA_COMMIT=2947a0cab3c01713def012381577f1d45decb87c
ARG BUILD_THREADS=4
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates git sudo build-essential cmake tcl-dev zlib1g-dev python3 python3-venv && rm -rf /var/lib/apt/lists/*
WORKDIR /opt
RUN git clone https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts.git orfs && cd orfs && git checkout --detach "$ORFS_COMMIT" && git submodule update --init --recursive
WORKDIR /opt/orfs
RUN ./setup.sh
RUN ./build_openroad.sh --local --threads "$BUILD_THREADS"
WORKDIR /opt
RUN git clone https://github.com/The-OpenROAD-Project/OpenSTA.git opensta && cd opensta && git checkout --detach "$OPENSTA_COMMIT" && git submodule update --init --recursive && cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/opt/opensta/install && cmake --build build --parallel "$BUILD_THREADS" && cmake --install build
ENV PATH="/opt/opensta/install/bin:/opt/orfs/tools/install/OpenROAD/bin:/opt/orfs/tools/install/yosys/bin:${PATH}"
ENV FYP_LIBERTY="/opt/orfs/flow/platforms/nangate45/lib/NangateOpenCellLibrary_typical.lib"
COPY preflight.sh /usr/local/bin/validation-preflight
RUN chmod +x /usr/local/bin/validation-preflight
WORKDIR /workspace
CMD ["validation-preflight"]
