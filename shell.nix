{pkgs ? import <nixpkgs> {}}: let
  qtLibs = with pkgs; [
    stdenv.cc.cc.lib
    zlib
    glib
    libGL
    libxkbcommon
    fontconfig
    freetype
    dbus
    wayland
    libx11
    libxcb
    libxext
    libxi
    libxrender
    libxcursor
    libxrandr
    libxcb-cursor
    libxcb-image
    libxcb-keysyms
    libxcb-render-util
    libxcb-wm
    zstd
  ];
in
  pkgs.mkShell {
    packages = with pkgs; [
      python3
      uv
    ];

    buildInputs = qtLibs;

    shellHook = ''
      export LD_LIBRARY_PATH=${pkgs.lib.makeLibraryPath qtLibs}:$LD_LIBRARY_PATH

      # Use the Nix-provided Python rather than letting uv download one
      export UV_PYTHON_DOWNLOADS=never
    '';
  }
