# Local Linux build parity check (2026-12-13, second session)

FACT: the full 0214 patch stack builds and links on Linux with the local
toolchain (stock LLVM 23.1.5, GNU make, iPhoneOS16.5 SDK, cctools ld64, -j3).

- Scratch tree: `/var/tmp/xnu-local3/xnu` (a `git worktree` of the xnu-src git
  repo at the base commit `1b191cb xnu-8796.141.3`; disk-backed, no /tmp tree).
- Method, mirroring CI: the three stage scripts (0019 libpthread, 0020
  BearSSL, 0026 HFS) then every `xnu/patches/0*.patch` in numeric order with
  `git apply` (what `.github/workflows/xnu.yml`'s dxb build does). Result:
  **203/203 patches applied, zero skips** on a clean tree.
- The REPORT-documented Linux build fixes were re-applied to the fresh tree:
  `SETUP/config/doconf` shebang -> the local tcsh; `arm64_isa_compatibility.h`
  honours `-D__USES_V_CRYPTO_INTRINSICS`; `sweet_hfs_compat.h` forces
  `CONFIG_PROTECT 0` after `core/kext-config.h`. The staged
  `TargetConditionals.h` copies already had `TARGET_OS_IPHONE 0`.
- Build 0214: `./build.sh -j3` rc=0, `mach.development.pra` linked.
- Build 0215 (the LPM3 IMASK patch): rc=0, artifact
  `mach.development.pra` 15,344,352 B
  sha256 `2b09e9a82a134e7945c7f7e1bafd08693a19207d4fd8da27b3dca69397392a08`;
  the 0215 marker `mode %#x dst %#x data %#x %#x` appears once in
  `strings -a`.

INFERENCE: the 0214/0215 stacks are compile-clean on Linux as well as in CI.
This is a build check only - the kernel was NOT booted (the PRA-LX1 was not
attached; only the Pixel was, and it is never touched).

Caveats: this is `DEFAULT_TARGET=build`, not the CI's `make install`; the
DriverKit RPC glue, libcc_kext and UBSan runtimes are local stubs; HFS content
protection is off; the SDK is iPhoneOS16.5, not the CI's macOS SDK. The local
Mach-O is not the CI kernel and must not be flashed as if it were.
