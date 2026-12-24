# JARVIS-PY Recovery Notes

This repository contains the source-code recovery snapshot, project documentation,
tests, and local development checkpoints.

Not stored in this GitHub repository:
- Python virtual environments and generated caches.
- Downloaded model weights.
- Private operational database files.
- Personal runtime profile data.
- Local logs and environment/credential files.

The separate disaster-recovery folder contains the full project copy,
including data/company/company.db and the local model cache.

For a full machine recovery, preserve both:
1. This GitHub repository.
2. The separate JARVIS-DISASTER-RECOVERY folder.

Do not publish private database files, credentials, or environment files.
Recreate the Python environment using the project's requirements files.
Consult README.md and the model documentation for setup instructions.
