# Move the FLA ED2 workflow to a Mac, then prepare an HPC run

This checkout uses Linux container images. Preparing inputs on macOS and running
ED2 on an HPC Linux cluster are separate steps. The commands below transfer the
working source and inputs without the 158 GB of existing FLA outputs and runs.

## 1. Copy the working files to the Mac

Run these commands in a **Mac Terminal** after enabling SSH access to the Linux
computer and setting its hostname. Replace the example hostname with the real
one. A shallow Git clone transfers the current tracked source and inputs
without the large local Git history. `rsync` can resume an interrupted data or
image transfer by running the same command again.

```bash
LINUX_HOST=your-linux-hostname
git clone --depth 1 "hlim@${LINUX_HOST}:/home/hlim/ED2" "$HOME/ED2"
rsync -aP \
  "hlim@${LINUX_HOST}:/home/hlim/ED2/projects/fla/scripts/MAC_HPC_MIGRATION.md" \
  "$HOME/ED2/projects/fla/scripts/"
rsync -aP \
  "hlim@${LINUX_HOST}:/home/hlim/ED2/projects/fla/scripts/hpc2n_ed2_smoke.sbatch" \
  "$HOME/ED2/projects/fla/scripts/"
mkdir -p "$HOME/ecmwf_tools"
rsync -aP \
  "hlim@${LINUX_HOST}:/home/hlim/ecmwf_tools/" "$HOME/ecmwf_tools/"
```

The ED2 repository includes the model source, Dockerfiles, scripts, namelists,
and the 2011–2015 ED2-ready meteorology. The separate `ecmwf_tools` directory
contains 2,880 hourly ERA5-Land NetCDF files for eight variables, 1991–2020.
The ERA5 grid is 19.7–19.9°E; the current FLA namelist uses 19.37–19.67°E.
Resolve this location mismatch before using those ERA5 files for the FLA run.

Copy the current images separately for local testing and later HPC transfer.
Together they require about 4.7 GB; copying them does not require the Mac to
be able to run them:

```bash
rsync -aP \
  "hlim@${LINUX_HOST}:/home/hlim/ED2/containers/ed2-intel.sif" \
  "$HOME/ED2/containers/"
rsync -aP \
  "hlim@${LINUX_HOST}:/home/hlim/ED2/containers/ed2-mpi-intel.sif" \
  "$HOME/ED2/containers/"
```

The existing SIF images are Linux amd64 images. On this Apple Silicon Mac, use
native macOS tools for input preparation and the HPC2N x86_64 nodes for ED2
execution. An arm64 build is needed for native local ED2 execution.

## 2. Check the Mac copy

Check that `~/ED2/projects/fla/config`, `~/ED2/projects/fla/data`, and
`~/ecmwf_tools/svartberget/downloads` are present. The FLA namelists use paths
relative to `config/`, so the ED2 tree can live under a different home path.

Apptainer on macOS runs inside a Linux virtual machine, commonly Lima. Running
the existing amd64 image on Apple Silicon would require emulation; the first
ED2 smoke test is therefore planned on HPC2N. If you later build an arm64
image for local tests, configure the Mac project directory as a **writable** VM
mount because Lima's default home mount may be read-only.

## 3. Transfer to HPC2N Kebnekaise

HPC2N is Linux x86_64, so it matches the architecture of the existing SIF
images. Apptainer is available there without loading a module. HPC2N uses
Slurm and recommends project storage under `/proj/nobackup/` for images,
inputs, and batch output; the default home quota is 25 GB. The project path and
the Slurm compute account may have different names.

On the **Mac**, set your HPC2N login name and actual project storage directory:

```bash
HPC_HOST=kebnekaise.hpc2n.umu.se
HPC_USER=your-hpc2n-username
HPC_PROJECT_DIR=/proj/nobackup/your-project
ssh "${HPC_USER}@${HPC_HOST}"
```

On the **HPC2N login node**, create a destination and then exit:

```bash
mkdir -p /proj/nobackup/your-project/ED2
exit
```

Back on the **Mac**, transfer the prepared ED2 tree. This includes the SIF
images and any new ED2-ready forcing you added on the Mac. It omits Git
metadata and old outputs:

```bash
rsync -aP \
  --exclude='/.git/' \
  --exclude='/projects/fla/outputs/' \
  --exclude='/projects/fla/runs/' \
  "$HOME/ED2/" \
  "${HPC_USER}@${HPC_HOST}:${HPC_PROJECT_DIR}/ED2/"
```

On the **HPC2N login node**, confirm that ED2 is in the image. Then submit the
one-month serial smoke case from the config directory using your compute
account (not necessarily the same name as your storage directory):

```bash
cd /proj/nobackup/your-project/ED2
apptainer exec containers/ed2-intel.sif which ed2
cd projects/fla/config
sbatch -A your-compute-account ../scripts/hpc2n_ed2_smoke.sbatch
```

The Slurm script is `projects/fla/scripts/hpc2n_ed2_smoke.sbatch`. It uses the
existing 2011–2015 ED2-ready forcing and one node. It has not been submitted
on HPC2N yet. Check the job output before increasing the run length.

For MPI, the current `run_ed2_mpi.sh` starts `mpirun` **inside** the image.
That image contains Intel MPI 2021.9. HPC2N's documented MPI container pattern
uses `srun apptainer exec` and a host MPI implementation compatible with the
one in the image. Validate that
compatibility before adapting this script for multi-node ED2; do not assume
that the local `mpirun` launch will distribute ranks across nodes.
