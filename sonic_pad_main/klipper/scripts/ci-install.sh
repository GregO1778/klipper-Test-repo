#!/bin/bash
# Build setup script for continuous integration testing.
# See ci-build.sh for the actual test steps.

# Stop script early on any error; check variables; be verbose
set -eux

MAIN_DIR=${PWD}
BUILD_DIR=${PWD}/ci_build
CACHE_DIR=${PWD}/ci_cache
mkdir -p ${BUILD_DIR} ${CACHE_DIR}


######################################################################
# Install system dependencies
######################################################################

echo -e "\n\n=============== Install system dependencies\n\n"
PKGS="python3-venv python3-dev libffi-dev build-essential"
PKGS="${PKGS} gcc-avr avr-libc"
PKGS="${PKGS} libnewlib-arm-none-eabi gcc-arm-none-eabi binutils-arm-none-eabi"
PKGS="${PKGS} pv libmpfr-dev libgmp-dev libmpc-dev texinfo bison flex"
sudo apt-get update
sudo apt-get install -y ${PKGS}


######################################################################
# Use the upstream GNU PRU toolchain with a verified target compiler.
pru="$CACHE_DIR/pru-elf-2024.05.amd64.tar.xz"
if [ ! -f "$pru" ]; then
    curl -fsSL --retry 3 --connect-timeout 15 \
        'https://github.com/dinuxbg/gnupru/releases/download/2024.05/pru-elf-2024.05.amd64.tar.xz' \
        -o "$pru"
fi
echo "019375e916399d1f527bd9b3f145e25ff8c8dc822441c0c1c83436773b3c033f  $pru" | sha256sum -c -
mkdir -p "$BUILD_DIR/pru-gcc"
tar -xJf "$pru" --strip-components=1 -C "$BUILD_DIR/pru-gcc"
test -x "$BUILD_DIR/pru-gcc/bin/pru-gcc"

# Use the complete OpenRISC toolchain, including target libc headers.
archive="$CACHE_DIR/or1k-elf-12.0.1-20220210-20220304.tar.xz"
if [ ! -f "$archive" ]; then
    curl -fsSL --retry 3 --connect-timeout 15 \
        'https://github.com/openrisc/or1k-gcc/releases/download/or1k-12.0.1-20220210-20220304/or1k-elf-12.0.1-20220210-20220304.tar.xz' \
        -o "$archive"
fi
echo "07df21560a39625c3e015cfcd8b52b3160cb8a881201e09af24d04f62037d9b6  $archive" | sha256sum -c -
tar -xJf "$archive" -C "$BUILD_DIR"
test -x "$BUILD_DIR/or1k-elf/bin/or1k-elf-gcc"
test -f "$BUILD_DIR/or1k-elf/or1k-elf/include/setjmp.h"

# Create python3 virtualenv environment
######################################################################

echo -e "\n\n=============== Install python3 virtualenv\n\n"
cd ${MAIN_DIR}
python3 -m venv ${BUILD_DIR}/python-env
${BUILD_DIR}/python-env/bin/pip install -r ${MAIN_DIR}/scripts/klippy-requirements.txt
