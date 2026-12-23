# APEX Levine variable velocity reference

This ZIP contains a complete Levine RK4×8 Exploratory SDK with a velocity-only
reference derivative. It targets the existing APEX SDK integration at
Simulation revision `a888fb5dfc9fce44c2d5ab4dc6ce0e68194d3b14`. The SDK
reference, associated metadata and protected manifests are already installed
inside the extracted SDK. A CSV-only replacement would fail integrity checks.

## Install and switch

Run these commands in the shell that already uses the constant-reference SDK.
Start in the directory containing the downloaded ZIP. The original SDK must
remain in its current directory.

```sh
export ORIGINAL_APEX_SIM_SDK_ROOT="${APEX_SIM_SDK_ROOT:?Set this to your current constant-reference SDK root}"
export ORIGINAL_APEX_SIM_SDK_PYTHON="${APEX_SIM_SDK_PYTHON:-$ORIGINAL_APEX_SIM_SDK_ROOT/.venv/bin/python}"

package_zip="$PWD/APEX_Levine_Variable_Velocity_Reference.zip"
install_parent="$HOME/apex-levine-variable-sdk"
mkdir "$install_parent" &&
unzip -q "$package_zip" -d "$install_parent" &&
(
  cd "$install_parent/APEX_Levine_Variable_Velocity_Reference" &&
  shasum -a 256 -c SHA256SUMS &&
  sh APEX_M1_Simulation_SDK/install.sh
)
```

If the integrity and install commands succeed, select the derivative.

```sh
export APEX_SIM_SDK_ROOT="$HOME/apex-levine-variable-sdk/APEX_Levine_Variable_Velocity_Reference/APEX_M1_Simulation_SDK"
export APEX_SIM_SDK_PYTHON="$APEX_SIM_SDK_ROOT/.venv/bin/python"
"$APEX_SIM_SDK_PYTHON" -EBs "$APEX_SIM_SDK_ROOT/verify.py"
```

On Linux, `sha256sum -c SHA256SUMS` is equivalent to the outer `shasum` command.
`install.sh` needs CPython 3.12 and the pinned wheels. Set
`APEX_SDK_PYTHON312` to an absolute interpreter path when needed. For an
offline wheelhouse, pass `--no-index --find-links /absolute/path/to/wheelhouse`
to `install.sh`.

Keep the already-applied SDK coordinator patch. It reads the expected reference
identity from the selected SDK's composition manifest. Set the two SDK exports
in the shell or launch environment that starts the existing coordinator. The
effective file is `$APEX_SIM_SDK_ROOT/_apex_sdk/assets/reference/planning_reference.csv`.
Use a fresh SDK process and session on switching. The delivered installation and
verification commands authorize no driving run.

## Rollback

Select the preserved SDK in the coordinator launch environment. Start a fresh
SDK process and session for its next use.

```sh
export APEX_SIM_SDK_ROOT="$ORIGINAL_APEX_SIM_SDK_ROOT"
export APEX_SIM_SDK_PYTHON="$ORIGINAL_APEX_SIM_SDK_PYTHON"
"$APEX_SIM_SDK_PYTHON" -EBs "$APEX_SIM_SDK_ROOT/verify.py"
```

The original archive is
`APEX_M1_Simulation_SDK_Levine_RK8_Exploratory.zip` with SHA-256
`ce8face5122ea47c04f5e1ca0435c10bffe708d73aa04a6e4777a9a9c3e2c19f`.
Use it to recover a fresh original install if needed.

See [validation](VALIDATION.md) and the [speed plot](velocity_vs_progress.png)
before interpreting downstream results.
