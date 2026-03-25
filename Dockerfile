ARG CUDA_VERSION=13.0
ARG TORCH_VERSION=2.9.1
ARG ENABLE_GRIDUI=1
ARG PYTHON_VERSION=3.10

FROM nvidia/cuda:${CUDA_VERSION}.0-runtime-ubuntu22.04

ARG CUDA_VERSION
ARG TORCH_VERSION
ARG ENABLE_GRIDUI
ARG PYTHON_VERSION
ENV PYTHON_VERSION=${PYTHON_VERSION}
ENV CUDA_VERSION=${CUDA_VERSION}
ENV TORCH_VERSION=${TORCH_VERSION}

############################
# System dependencies
############################
RUN apt-get update && apt-get install -y \
    nvtop htop screen nano vim tree \
    wget git curl ca-certificates build-essential \
    python3.10 \
    python3-pip \
    python3.10-venv \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m pip install --no-cache-dir --upgrade pip

############################
# Install PyTorch (CUDA-aware)
############################
RUN set -eux; \
    case "${CUDA_VERSION}" in \
        12.0) echo "https://download.pytorch.org/whl/cu120" > /tmp/torch_index.txt ;; \
        12.1) echo "https://download.pytorch.org/whl/cu121" > /tmp/torch_index.txt ;; \
        12.4) echo "https://download.pytorch.org/whl/cu124" > /tmp/torch_index.txt ;; \
        12.6) echo "https://download.pytorch.org/whl/cu126" > /tmp/torch_index.txt ;; \
        12.8) echo "https://download.pytorch.org/whl/cu128" > /tmp/torch_index.txt ;; \
        13.0) echo "https://download.pytorch.org/whl/cu130" > /tmp/torch_index.txt ;; \
        *) echo "https://download.pytorch.org/whl/cpu" > /tmp/torch_index.txt ;; \
    esac; \
    case "${TORCH_VERSION}" in \
        2.9.1) echo "torch==2.9.1 torchvision==0.24.1 torchaudio==2.9.1" > /tmp/torch_install.txt ;; \
        2.8.0) echo "torch==2.8.0 torchvision==0.23.0 torchaudio==2.8.0" > /tmp/torch_install.txt ;; \
        2.7.1) echo "torch==2.7.1 torchvision==0.22.1 torchaudio==2.7.1" > /tmp/torch_install.txt ;; \
        2.6.0) echo "torch==2.6.0 torchvision==0.21.0 torchaudio==2.6.0" > /tmp/torch_install.txt ;; \
        2.5.1) echo "torch==2.5.1 torchvision==0.20.1 torchaudio==2.5.1" > /tmp/torch_install.txt ;; \
        2.4.1) echo "torch==2.4.1 torchvision==0.19.1 torchaudio==2.4.1" > /tmp/torch_install.txt ;; \
        2.3.1) echo "pytorch==2.3.1 torchvision==0.18.1 torchaudio==2.3.1" > /tmp/torch_install.txt ;; \
        2.2.2) echo "pytorch==2.2.2 torchvision==0.17.2 torchaudio==2.2.2" > /tmp/torch_install.txt ;; \
        2.1.2) echo "torch==2.1.2 torchvision==0.16.2 torchaudio==2.1.2" > /tmp/torch_install.txt ;; \
        2.0.1) echo "torch==2.0.1 torchvision==0.15.2 torchaudio==2.0.2" > /tmp/torch_install.txt ;; \
        *) echo "torch torchvision torchaudio" > /tmp/torch_install.txt ;; \
    esac

COPY ./src/check-versions.py /tmp/check-versions.py
RUN python3 /tmp/check-versions.py --cuda $CUDA_VERSION --torch $TORCH_VERSION --tmp-dir /tmp/

############################
# Optional GPU visibility
############################
RUN if [ "${ENABLE_GRIDUI}" = "1" ]; then \
        echo "Enabling GPU visibility defaults"; \
        echo "export NVIDIA_VISIBLE_DEVICES=0" >> /etc/bash.bashrc; \
        echo "export CUDA_VISIBLE_DEVICES=0" >> /etc/bash.bashrc; \
    fi

############################
# Install miniconda
############################
ENV DEBIAN_FRONTEND=noninteractive
# ---- Install Miniforge (includes Mamba & avoids Anaconda ToS) ----
ENV CONDA_DIR=/opt/conda
RUN wget "https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh" -O miniforge.sh && \
    bash miniforge.sh -b -p $CONDA_DIR && \
    rm miniforge.sh && \
    $CONDA_DIR/bin/conda clean -afy

ENV PATH=$CONDA_DIR/bin:$PATH

# Create env
COPY ./src/base-requirements.txt /tmp/base-requirements.txt
RUN mamba create -y -n torch-env -c conda-forge python=$PYTHON_VERSION && \
    mamba clean -afy

# ---- Auto-activate env for all users ----
RUN echo "source $CONDA_DIR/etc/profile.d/conda.sh && conda activate -n torch-env" >> /root/.bashrc 2>/dev/null || true
RUN /opt/conda/envs/torch-env/bin/pip install $(cat /tmp/torch_install.txt) --index-url $(cat /tmp/torch_index.txt)
RUN /opt/conda/envs/torch-env/bin/pip install -r /tmp/base-requirements.txt 

############################
# Clean tmp dir
############################
RUN rm -rf /tmp/*

############################
# User setup
############################
RUN useradd -m user
USER user
WORKDIR /home/user

RUN echo "source $CONDA_DIR/etc/profile.d/conda.sh && conda activate torch-env" >> /home/user/.bashrc 2>/dev/null || true

# FIXED: Changed ENTRYPOINT to CMD so commands passed via docker run aren't forced into bash as text scripts.
CMD ["/bin/bash"]
