{ pkgs ? import <nixpkgs> {} }:

pkgs.mkShell {
  packages = [
    pkgs.python313
    pkgs.python313Packages.pip
    pkgs.gcc.cc.lib
    pkgs.zlib
    pkgs.glibc
    pkgs.xorg.libxcb
    pkgs.libGL
    pkgs.glib
  ];

  LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath [
    pkgs.gcc.cc.lib
    pkgs.zlib
    pkgs.glibc
    pkgs.xorg.libxcb
    pkgs.libGL
    pkgs.glib
  ];
}
