# Torch Docker

Torch Docker is a simple and efficient CLI tool that allows you to build customized PyTorch environments. It automatically builds a Docker image and subsequently converts it into an Apptainer (`.sif`) image by selecting your desired combinations of CUDA, PyTorch, and Python versions.

## Features
* **Custom Builds:** Select exact versions for CUDA, PyTorch, and Python.
* **Apptainer Integration:** Automatically generates a `.sif` file from the Docker daemon. NOTE: [Apptainer](https://apptainer.org/docs/admin/main/installation.html) can be installed only on Linux machines.
* **Batch Building:** Generate all possible combinations for massive testing matrices.
* **Auto-Cleanup (Optional):** Efficiently manages disk space by removing intermediate Docker images (if configured in your script).

## Prerequisites
Before running the script, ensure you have the following installed on your system:
* **Python 3.x**
* **Docker** (must be running)
* **Apptainer** (required unless you use the `--no-apptainer` flag)
* **tqdm** (for progress tracking): `pip install tqdm`

## Usage

The tool can be easily run using the Python script `main.py`.

```bash
python3 main.py --help
```

**Output:**
```text
Build Docker and Apptainer PyTorch images.

options:
  -h, --help            show this help message and exit
  --cuda {13.0,12.8,12.6,12.4,12.1,11.8}
                        CUDA version to use (default: 13.0)
  --torch {2.10.0,2.9.1,2.8.0,2.7.1,2.6.0,2.5.1,2.4.1,2.3.1,2.2.2,2.1.2,2.0.1}
                        PyTorch version to use (default: 2.10.0)
  --python {3.13,3.11,3.10}
                        Python version to use (default: 3.13)
  --disable-gridui      Disable GridUI in the build arguments
  --no-apptainer        Skip the Apptainer SIF image creation step
  --image-name IMAGE_NAME
                        The base name for the docker image
  --output-path OUTPUT_PATH
                        Directory to save the Apptainer .sif image
  --all                 Build all possible images. JUST FOR DEVELOPERS!
```

## Examples

### 1. Build a Specific Image
Build a single image using CUDA 11.8, PyTorch 2.5.1, and Python 3.10, and save the resulting Apptainer `.sif` file to a specific folder:

```bash
python3 main.py --cuda 11.8 --torch 2.5.1 --python 3.10 --output-path ./my_images
```

### 2. Docker Only (Skip Apptainer)
If you only need the local Docker image and want to skip the `.sif` generation:

```bash
python3 main.py --cuda 12.1 --torch 2.4.1 --no-apptainer
```

### 3. Build All Possible Images (For Developers)
> **WARNING:** This command will build nearly 200 separate images. It requires a significant amount of time and hundreds of gigabytes of disk space.

```bash
python3 main.py --all
```

## Cleanup

Docker images for PyTorch and CUDA are very large. If your disk fills up during testing or after running `--all`, you can clear out the unused Docker images and containers using the following commands:

**Remove all stopped containers:**
```bash
docker rm -f $(docker ps -aq)
```

**Remove all Docker images:**
```bash
docker rmi -f $(docker images -aq)
```

**Remove all generated Apptainer images:**
```bash
rm *.sif
```
