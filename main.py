import os
import sys
import subprocess
import argparse
import itertools
try:
    from tqdm import tqdm
except ImportError:
    print("[ ERROR ] tqdm is not installed. Please run: pip install tqdm")
    sys.exit(1)

# Default options
CUDA_VERSIONS = ['13.0', '12.8', '12.6',
                 '12.4', '12.1', '11.8']
CUDA_VERSION = CUDA_VERSIONS[0]
TORCH_VERSIONS = ['2.10.0', '2.9.1', '2.8.0',
                  '2.7.1', '2.6.0', '2.5.1',
                  '2.4.1', '2.3.1', '2.2.2',
                  '2.1.2', '2.0.1']
TORCH_VERSION = TORCH_VERSIONS[0]
PYTHON_VERSIONS = ['3.13', '3.11', '3.10']
PYTHON_VERSION = PYTHON_VERSIONS[0]
ENABLE_GRIDUI = 1

torch_docker_dir = os.path.dirname(__file__)
# Fallback to current directory if the script path is empty
if not torch_docker_dir:
    torch_docker_dir = "."

def docker(cuda_version,
           torch_version,
           python_version,
           enable_gridui: bool = True,
           image_name: str = "torch",
           image_tag: str = None,
           verbose: bool = True):
    
    if image_tag is None:
        image_tag = f"{torch_version}-cu{cuda_version.replace('.', '')}-py{python_version}"
    
    _enable_gridui = int(enable_gridui)
    
    cmd = ['docker',
           'build',
           '--build-arg', f'CUDA_VERSION={cuda_version}',
           '--build-arg', f'TORCH_VERSION={torch_version}',
           '--build-arg', f'PYTHON_VERSION={python_version}',
           '--build-arg', f'ENABLE_GRIDUI={_enable_gridui}',
           '-t', f'{image_name}:{image_tag}',
           torch_docker_dir]
    
    if verbose:
        print(f"[ INFO ] Running: {' '.join(cmd)}")
        
    try:
        # Removed capture_output=True so build logs stream to the terminal
        subprocess.run(cmd, check=True)
        print(f"[ SUCCESS ] Created docker image {image_name}:{image_tag}")
        return f'{image_name}:{image_tag}'
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"[ ERROR ] Docker build failed with exit code {e.returncode}.")

def apptainer(docker_name,
              output_name: str = None,
              output_path: str = os.getcwd(),
              verbose: bool = True):
    
    if output_name is None:
        # Replace problematic characters and append standard .sif extension
        clean_name = docker_name.replace(":", "_").replace(".", "_")
        output_name = f"{clean_name}.sif"
        
    full_output_path = os.path.join(output_path, output_name)
    
    cmd = [
        'apptainer',
        'build',
        # -F forces overwrite if the .sif file already exists
        '-F',
        full_output_path,
        f'docker-daemon://{docker_name}'
    ]
    
    if verbose:
        print(f"[ INFO ] Running: {' '.join(cmd)}")
        
    try:
        subprocess.run(cmd, check=True)
        print(f"[ SUCCESS ] Created SIF image and saved in {full_output_path}")
        return full_output_path
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"[ ERROR ] Apptainer build failed with exit code {e.returncode}.")

def build(cuda_version=CUDA_VERSION,
          torch_version=TORCH_VERSION,
          python_version=PYTHON_VERSION,
          enable_gridui=ENABLE_GRIDUI,
          image_name="torch",
          image_tag="latest",
          output_path=os.getcwd(),
          skip_apptainer=False):
    """
    Builds the Docker image and subsequently the Apptainer SIF image.
    """
    # 1. Start with Docker Build
    print("=== Starting Docker Build ===")
    docker_image = docker(
        cuda_version=cuda_version,
        torch_version=torch_version,
        python_version=python_version,
        enable_gridui=enable_gridui,
        image_name=image_name,
        image_tag=image_tag
    )
    
    # 2. Use Apptainer to create the SIF image
    if not skip_apptainer:
        print("\n=== Starting Apptainer Build ===")
        apptainer(
            docker_name=docker_image,
            output_path=output_path
        )
    else:
        print("\n[ INFO ] Skipping Apptainer build as requested.")
        
    print("\n=== Build Process Complete ===")

def main():
    # Setup argparse to grab configurations from the command line
    parser = argparse.ArgumentParser(description="Build Docker and Apptainer PyTorch images.")
    
    parser.add_argument('-c', '--cuda', default=CUDA_VERSION, 
                        help=f"CUDA version to use (default: {CUDA_VERSION}).\nOptions: [13.0,12.8,12.6,12.4,12.1,11.8]")
    parser.add_argument('-t', '--torch', default=TORCH_VERSION, 
                        help=f"PyTorch version to use (default: {TORCH_VERSION}).\nOptions: [2.10.0,2.9.1,2.8.0,2.7.1,2.6.0,2.5.1,2.4.1,2.3.1,2.2.2,2.1.2,2.0.1]")
    parser.add_argument('-py', '--python', default=PYTHON_VERSION, 
                        help=f"Python version to use (default: {PYTHON_VERSION}).\nOptions: [3.13,3.11,3.10]")
    parser.add_argument('-dg', '--disable-gridui', action='store_true', 
                        help="Disable GridUI in the build arguments")
    parser.add_argument('-na', '--no-apptainer', action='store_true', 
                        help="Skip the Apptainer SIF image creation step")
    parser.add_argument('-img', '--image-name', default="torch", type=str, 
                        help="The base name for the docker image")
    parser.add_argument('-tag', '--image-tag', default="latest", type=str, 
                        help="The tag for the docker image")
    parser.add_argument('-o', '--output-path', default=os.getcwd(), type=str, 
                        help="Directory to save the Apptainer .sif image")
    parser.add_argument('--all', action='store_true',
                        help="Build all possible images. JUST FOR DEVELOPERS!")
    
    args = parser.parse_args()
    
    if not args.all:
        build(
              cuda_version=args.cuda,
              torch_version=args.torch,
              python_version=args.python,
              enable_gridui=not args.disable_gridui,
              image_name=args.image_name,
              image_tag=args.image_tag,
              output_path=args.output_path,
              skip_apptainer=args.no_apptainer
              )
    else:
        # Flatten the loops into a single list of combinations
        combinations = list(itertools.product(CUDA_VERSIONS, TORCH_VERSIONS, PYTHON_VERSIONS))
        total_builds = len(combinations)
        
        print(f"\n[ WARNING ] You are about to build {total_builds} images sequentially.")
        print("This process will take a significant amount of time and disk space.")
        
        # Ask for confirmation
        confirm = input("Are you sure you want to proceed? (y/N): ")
        if confirm.lower() != 'y':
            print("Aborting build process.")
            sys.exit(0)
            
        # Wrap the flattened list with tqdm
        for cuda_version, torch_version, python_version in tqdm(combinations, desc="Overall Progress", unit="build"):
            print(f"\n--- Starting build for CU:{cuda_version} | PT:{torch_version} | PY:{python_version} ---")
            
            try:
                build(
                    cuda_version=cuda_version,
                    torch_version=torch_version,
                    python_version=python_version,
                    enable_gridui=not args.disable_gridui,
                    image_name=args.image_name,
                    image_tag=args.image_tag,
                    output_path=args.output_path,
                    skip_apptainer=args.no_apptainer
                )
            except Exception as e:
                # Catching exceptions so one failed build doesn't crash the entire 198-image queue
                print(f"\n[ ERROR ] Build failed for CU:{cuda_version} | PT:{torch_version} | PY:{python_version}. Reason: {e}")
                continue # Move on to the next combination

if __name__ == "__main__":
    main()