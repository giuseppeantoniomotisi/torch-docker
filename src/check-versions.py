import argparse

CUDA_TO_TORCH = {
    '13.0': ['2.10.0', '2.9.1', '2.8.0', '2.7.1', '2.6.0'],
    '12.8': ['2.10.0', '2.9.1', '2.8.0', '2.7.1', '2.6.0'],
    '12.6': ['2.10.0', '2.9.1', '2.8.0', '2.7.1', '2.6.0'],
    '12.4': ['2.5.1', '2.4.1', '2.3.1'],
    '12.1': ['2.5.1', '2.4.1', '2.3.1', '2.2.2'],
    '11.8': ['2.7.1', '2.6.0', '2.5.1', '2.4.1', '2.3.1', '2.2.2', '2.1.2', '2.0.1'],
}

TORCH_TO_TORCHVISION = {
    '2.10.0': '0.25.0',
    '2.9.1': '0.24.1',
    '2.8.0': '0.23.0',
    '2.7.1': '0.22.1',
    '2.6.0': '0.21.0',
    '2.5.1': '0.20.1',
    '2.4.1': '0.19.1',
    '2.3.1': '0.18.1',
    '2.2.2': '0.17.2',
    '2.1.2': '0.16.2',
    '2.0.1': '0.15.2',
}

def _check(cuda_version: str, torch_version: str):
    if cuda_version not in CUDA_TO_TORCH:
        raise ValueError(f"Unsupported CUDA version: {cuda_version}")

    available_versions = CUDA_TO_TORCH[cuda_version]

    if torch_version.strip().lower() == "latest":
        return True, cuda_version, available_versions[0]

    # Extract major.minor (e.g., "2.5" from "2.5.0")
    requested_prefix = ".".join(torch_version.split(".")[:2])

    for v in available_versions:
        if v.startswith(requested_prefix):
            return True, cuda_version, v  # return canonical version

    # fallback to latest supported for that CUDA
    return False, cuda_version, available_versions[0]


def _replace(output, tmp_dir='/tmp'):
    success, cuda_version, torch_version = output

    install_txt = f'{tmp_dir}/torch_install.txt'

    if not success:
        print("[ WARNING ] Invalid torch version for selected CUDA.")
        print("[ INFO ] Replacing with:")
        print(f"         - CUDA: {cuda_version}")
        print(f"         - PyTorch: {torch_version}")

    correct_line = (
        f'torch=={torch_version} '
        f'torchvision=={TORCH_TO_TORCHVISION[torch_version]} '
        f'torchaudio=={torch_version}'
    )

    with open(install_txt, 'w') as f:
        f.write(correct_line)

    print(f"[ OK ] Written to {install_txt}")
    print(f"       {correct_line}")


def main():
    parser = argparse.ArgumentParser(
        description="Validate CUDA/PyTorch compatibility and generate torch_install.txt"
    )

    parser.add_argument(
        "--cuda",
        type=str,
        default="11.8",
        help="CUDA version. Options: 13.0 or latest, 12.8, 12.6, 12.4, 12.1, 11.8"
    )

    parser.add_argument(
        "--torch",
        type=str,
        default="latest",
        help="PyTorch version (e.g. 2.5.1) or 'latest'. Check here all versions: https://pytorch.org/get-started/previous-versions/"
    )

    parser.add_argument(
        "--tmp-dir",
        type=str,
        default="/tmp",
        help="Directory where torch_install.txt will be written"
    )

    args = parser.parse_args()

    output = _check(args.cuda, args.torch)
    _replace(output=output, tmp_dir=args.tmp_dir)


if __name__ == "__main__":
    main()