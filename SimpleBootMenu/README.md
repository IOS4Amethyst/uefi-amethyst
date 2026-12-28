# Simple boot menu for amethyst

The boot menu of the amethyst iOS 27 images since `gpu42-16kaud34-ui`: large icons and plain text instead of the UniXNU look.

- `simple-menu.patch`: for `package/UniXNUPkg` of the UniXNU core at 4798b891 (`git apply` or `patch -p1` from the core's root)
- `gen-ui-assets.py UiSimpleAssets.h BootLogo.bmp`: makes the icons, the font table and the boot logo. Needs Pillow and DejaVu Sans Bold.
  Put `UiSimpleAssets.h` in `package/UniXNUPkg/Library/UniXNULib/`
- `patch-ui.py PATCH-DARWINBOOT IN.fd UniXNU.efi BootLogo.bmp OUT.fd`: swaps the menu app and the logo in a built firmware volume and leaves
  every other file as it is. PATCH-DARWINBOOT is `scripts/patch-darwinboot.py` of IOS4Amethyst/UniXNU-amethyst

Build the menu app in a Mu_Basecore tree that holds `UniXNUPkg` and `DarwinBootPkg`:

    build -p UniXNUPkg/UniXNUPkg.dsc -m UniXNUPkg/Application/UniXNU/UniXNU.inf -a AARCH64 -t CLANGPDB -b RELEASE

Checked 2026-12-28: the patch gives the source tree the menu was built from, and `patch-ui.py` gives the firmware used on the phone
(sha256 26ffcc030fffaebf...) byte for byte. The app itself was not compiled again.
RAM boot only. Never flash.
