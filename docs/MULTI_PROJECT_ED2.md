# Organizing multiple ED2 projects

Each project gets its own run settings, small inputs, scripts, records, and large-file scratch area. The ED2 source and reusable container images remain shared at the workspace root.

```text
ED2/
├── ED/                         shared model source
├── containers/                 shared runtime images
├── projects/
│   ├── fla/
│   │   ├── config/              ED2IN-fla
│   │   ├── data/                small, version-controlled project data
│   │   ├── scripts/             FLA-specific tools
│   │   ├── logs/                compact logs and reports
│   │   └── scratch/             forcing, support data, outputs, transfer bundles
│   └── another-project/         same project-level pattern
└── docs/                        shared workspace and scientific documentation
```

The project scratch directory is ignored by Git and can be synchronized by scope. Keep small initial-condition files, observation schemas, analysis code, and project decisions in Git. Track provenance and licensing for measured data; keep restricted observations outside the repository and document their location without copying them.

For standard ED2 projects, record the exact shared runtime image and checksum. For source changes, use a separate worktree and build so another project's source is not changed implicitly. A project launcher should set its own working directory and use project-local relative paths.

The FLA example is documented in [its project README](../projects/fla/README.md). Use [the Mac/Linux/HPC guide](MAC_LINUX_HPC.md) for scoped transfers.
